"""A FastAPI service that predicts churn for one customer.

Run python train.py first, then start the service with:
    uvicorn app:app --reload

Endpoints:
    GET  /health   200 with the model version, or 503 if no model is loaded
    POST /predict  200 with a churn probability, 422 for invalid input,
                   503 if no model is loaded, 500 if the model itself fails
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from churn_model import FEATURES, load_bundle

MODEL_PATH = Path("models/churn_model.joblib")
logger = logging.getLogger("churn_api")
ml_models: dict[str, Any] = {}  # filled once by lifespan()

# The allowed values are exactly the categories of the training data.
Region = Literal["East", "North", "South", "West"]
Plan = Literal["basic", "standard", "premium"]
Contract = Literal["month-to-month", "one-year", "two-year"]
PaymentMethod = Literal["electronic_check", "credit_card", "bank_transfer", "paypal"]


class Customer(BaseModel):
    """The features of one customer, exactly as the client sends them."""

    # Reject unknown fields, and reject inf and NaN in every float field.
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    age: int = Field(ge=18, le=100)
    region: Region
    plan: Plan
    contract: Contract
    payment_method: PaymentMethod
    has_autopay: bool
    tenure_months: int = Field(ge=0, le=120)
    monthly_charges: float = Field(gt=0, le=1000)
    # None for brand-new customers; at most 120 months x 1000 per month.
    total_charges: float | None = Field(default=None, ge=0, le=120_000)
    support_tickets: int = Field(ge=0, le=100)
    logins_last_30d: int = Field(ge=0, le=1000)
    avg_session_minutes: float = Field(ge=0, le=1440)


class Prediction(BaseModel):
    churn_probability: float
    will_churn: bool
    threshold: float
    model_version: str


class Health(BaseModel):
    status: Literal["ok"]
    model_version: str
    trained_at: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load and check the model once, at start-up; a bad bundle stops the app."""
    ml_models["churn"] = load_bundle(MODEL_PATH)
    yield
    ml_models.clear()


app = FastAPI(title="Churn API", version="1.0.0", lifespan=lifespan)


def get_bundle() -> dict[str, Any]:
    """Return the loaded bundle, or answer 503 when the service is not ready."""
    bundle = ml_models.get("churn")
    if bundle is None:
        raise HTTPException(status_code=503, detail="model not loaded")
    return bundle


@app.get("/health")
def health() -> Health:
    metadata = get_bundle()["metadata"]
    return Health(
        status="ok",
        model_version=metadata["model_version"],
        trained_at=metadata["trained_at"],
    )


@app.post("/predict")
def predict(customer: Customer) -> Prediction:
    bundle = get_bundle()
    metadata = bundle["metadata"]
    row = pd.DataFrame([customer.model_dump()], columns=FEATURES)
    row["has_autopay"] = row["has_autopay"].astype(int)  # the model saw 0/1
    try:
        probability = float(bundle["pipeline"].predict_proba(row)[0, 1])
    except Exception as exc:
        # Log what operators need; send the client no internal details.
        logger.error(
            "prediction failed: model=%s error=%s",
            metadata["model_version"],
            type(exc).__name__,
        )
        raise HTTPException(status_code=500, detail="prediction failed") from exc
    return Prediction(
        churn_probability=round(probability, 4),
        will_churn=probability >= metadata["threshold"],
        threshold=metadata["threshold"],
        model_version=metadata["model_version"],
    )
