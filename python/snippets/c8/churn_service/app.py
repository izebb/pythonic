"""The FastAPI application: endpoints, error answers and request logging.

GET  /live            200 while the process runs (liveness)
GET  /health          200 when a model is loaded, else 503 (readiness)
GET  /model-info      the loaded model's version, hashes, threshold and scores
POST /predict         one customer
POST /predict/batch   1 to max_batch_size customers
Errors: 422 invalid input, 503 no model, 500 the model or the code failed.
"""

import logging
import re
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import __version__
from .config import Settings
from .logging_setup import LOGGER_NAME, log_event, request_id_var
from .model import ChurnModel, ModelLoadError, load_model
from .schemas import (
    CATEGORIES,
    BatchResponse,
    Customer,
    ErrorBody,
    ErrorDetail,
    Health,
    Live,
    ModelInfo,
    Prediction,
    PredictionResponse,
    batch_request_model,
)

logger = logging.getLogger(LOGGER_NAME)
SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
ERROR_DOCS = {
    422: "Invalid request: see details",
    500: "The model or the service failed",
    503: "No model loaded: try another copy, or later",
}


def documented(*codes: int) -> dict[int | str, dict[str, Any]]:
    """The error answers of a route, for the OpenAPI schema."""
    return {
        code: {"model": ErrorBody, "description": ERROR_DOCS[code]} for code in codes
    }


class ModelUnavailable(Exception):
    """No model is loaded: answer 503."""


class PredictionFailed(Exception):
    """The model raised while scoring: answer 500."""


def error_response(
    request: Request,
    status_code: int,
    error: str,
    message: str,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorBody(
        error=error,
        message=message,
        request_id=request.state.request_id,
        details=details,
    )
    return JSONResponse(
        body.model_dump(exclude_none=True), status_code=status_code, headers=headers
    )


def score(model: ChurnModel, customers: list[Customer]) -> list[Prediction]:
    """Score customers with one model call; any model error becomes a 500."""
    try:
        probabilities = model.predict_proba([c.features() for c in customers])
    except Exception as exc:
        raise PredictionFailed(model.version) from exc
    predictions = [
        Prediction(
            customer_id=customer.customer_id,
            churn_probability=round(float(p), 4),
            will_churn=bool(p >= model.threshold),
        )
        for customer, p in zip(customers, probabilities, strict=True)
    ]
    log_event(
        logger,
        logging.INFO,
        "predictions",
        model_version=model.version,
        n=len(predictions),
        n_flagged=sum(p.will_churn for p in predictions),
    )
    return predictions


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Tests pass their own settings; production reads the env."""
    settings = settings or Settings.from_env()
    BatchRequest = batch_request_model(settings.max_batch_size)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # A bad model folder does not stop the process: /health answers 503,
        # so the platform keeps routing to the old version.
        app.state.model = None
        try:
            model = load_model(settings.model_dir, CATEGORIES, settings.model_sha256)
        except ModelLoadError as exc:
            log_event(logger, logging.ERROR, "model_load_failed", reason=str(exc))
        else:
            app.state.model = model
            log_event(
                logger,
                logging.INFO,
                "model_loaded",
                model_version=model.version,
                manifest_sha256=model.manifest_sha256[:12],
            )
        yield
        app.state.model = None

    app = FastAPI(title="Churn service", version=__version__, lifespan=lifespan)

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        header = request.headers.get("x-request-id", "")
        request_id = header if SAFE_REQUEST_ID.match(header) else uuid.uuid4().hex
        request.state.request_id = request_id
        token = request_id_var.set(request_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:  # a bug: log it, answer a generic 500
            log_event(
                logger,
                logging.ERROR,
                "unhandled_error",
                exc_info=exc,
                path=request.url.path,
            )
            response = error_response(request, 500, "internal_error", "internal error")
        response.headers["X-Request-ID"] = request_id
        quiet = request.url.path in ("/live", "/health")
        log_event(
            logger,
            logging.DEBUG if quiet else logging.INFO,
            "request",
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round(1000 * (time.perf_counter() - start), 2),
        )
        request_id_var.reset(token)
        return response

    @app.exception_handler(RequestValidationError)
    async def on_invalid_request(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            ErrorDetail(loc=list(e["loc"]), msg=e["msg"], type=e["type"])
            for e in exc.errors()
        ]
        # Log the error types only, never the values (personal data).
        log_event(
            logger,
            logging.WARNING,
            "validation_failed",
            n_errors=len(details),
            types=sorted({d.type for d in details}),
        )
        message = f"{len(details)} invalid field(s)"
        return error_response(request, 422, "validation_error", message, details)

    @app.exception_handler(ModelUnavailable)
    async def on_no_model(request: Request, exc: ModelUnavailable) -> JSONResponse:
        return error_response(
            request, 503, "model_unavailable", str(exc), headers={"Retry-After": "30"}
        )

    @app.exception_handler(PredictionFailed)
    async def on_model_error(request: Request, exc: PredictionFailed) -> JSONResponse:
        log_event(
            logger,
            logging.ERROR,
            "prediction_failed",
            exc_info=exc.__cause__,
            model_version=str(exc),
        )
        return error_response(request, 500, "prediction_failed", "prediction failed")

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = exc.status_code
        return error_response(request, code, f"http_{code}", str(exc.detail))

    def get_model(request: Request) -> ChurnModel:
        model = request.app.state.model
        if model is None:
            raise ModelUnavailable("model not loaded")
        return model

    LoadedModel = Annotated[ChurnModel, Depends(get_model)]

    @app.get("/live")
    def live() -> Live:
        return Live(status="alive")

    @app.get("/health", responses=documented(503))
    def health(model: LoadedModel) -> Health:
        return Health(status="ok", model_version=model.version)

    @app.get("/model-info", responses=documented(503))
    def model_info(model: LoadedModel) -> ModelInfo:
        meta = model.metadata
        return ModelInfo(
            model_name=meta.model_name,
            model_version=meta.model_version,
            trained_at=meta.trained_at,
            n_train=meta.n_train,
            sha256=model.sha256,
            manifest_sha256=model.manifest_sha256,
            threshold=meta.threshold,
            threshold_rule=meta.threshold_rule,
            features=meta.features,
            metrics=meta.metrics,
            sklearn_version=meta.sklearn_version,
            lightgbm_version=meta.lightgbm_version,
            max_batch_size=settings.max_batch_size,
        )

    @app.post("/predict", responses=documented(422, 500, 503))
    def predict(customer: Customer, model: LoadedModel) -> PredictionResponse:
        prediction = score(model, [customer])[0]
        return PredictionResponse(
            **prediction.model_dump(),
            threshold=model.threshold,
            model_version=model.version,
        )

    @app.post("/predict/batch", responses=documented(422, 500, 503))
    def predict_batch(body: BatchRequest, model: LoadedModel) -> BatchResponse:
        predictions = score(model, body.customers)
        return BatchResponse(
            model_version=model.version,
            threshold=model.threshold,
            n_customers=len(predictions),
            n_flagged=sum(p.will_churn for p in predictions),
            predictions=predictions,
        )

    return app
