import io
import json
import logging
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from churn_service.app import create_app
from churn_service.config import Settings
from churn_service.logging_setup import LOGGER_NAME, configure_logging

from .breakages import BREAKAGES
from .conftest import MAX_BATCH


def test_health_reports_the_model(client: TestClient) -> None:
    assert client.get("/live").json() == {"status": "alive"}
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_version": "1.0.0"}


def test_model_info_identifies_the_artifact(
    client: TestClient, model_dir: Path
) -> None:
    info = client.get("/model-info").json()
    manifest = (model_dir / "MANIFEST.sha256").read_text()
    assert info["sha256"] == manifest.split()[0]  # first line: the model
    assert info["threshold"] == 0.335
    assert info["max_batch_size"] == MAX_BATCH
    assert len(info["features"]) == 12


def test_predict_one_customer(client: TestClient, customer: dict[str, Any]) -> None:
    response = client.post("/predict", json=customer)
    assert response.status_code == 200
    body = response.json()
    assert body["customer_id"] == "C09999"
    assert 0.0 <= body["churn_probability"] <= 1.0
    assert body["will_churn"] == (body["churn_probability"] >= body["threshold"])


def test_request_id_is_echoed_or_created(
    client: TestClient, customer: dict[str, Any]
) -> None:
    echoed = client.post("/predict", json=customer, headers={"X-Request-ID": "abc-1"})
    assert echoed.headers["X-Request-ID"] == "abc-1"
    unsafe = client.post("/predict", json=customer, headers={"X-Request-ID": "a b\n"})
    assert len(unsafe.headers["X-Request-ID"]) == 32  # replaced by a new uuid4 hex


def test_customer_id_and_total_charges_are_optional(
    client: TestClient, customer: dict[str, Any]
) -> None:
    del customer["customer_id"], customer["total_charges"]
    response = client.post("/predict", json=customer | {"tenure_months": 0})
    assert response.status_code == 200
    assert response.json()["customer_id"] is None


@pytest.mark.parametrize(
    ("field", "value", "error_type"),
    [
        ("age", 12, "greater_than_equal"),
        ("plan", "gold", "literal_error"),
        ("monthly_charges", -5, "greater_than"),
        ("tenure_months", "ten", "int_parsing"),
        ("total_charges", "Infinity", "finite_number"),
        ("customer_id", "12345", "string_pattern_mismatch"),
        ("region", "", "literal_error"),  # blank: the pipeline would raise
        ("region", None, "literal_error"),
        ("coupon", "SAVE10", "extra_forbidden"),
    ],
)
def test_invalid_field_gives_422(
    client: TestClient,
    customer: dict[str, Any],
    field: str,
    value: object,
    error_type: str,
) -> None:
    response = client.post("/predict", json=customer | {field: value})
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"
    assert body["details"] == [
        {"loc": ["body", field], "msg": body["details"][0]["msg"], "type": error_type}
    ]


@pytest.mark.parametrize(
    ("field", "value"), [("has_autopay", "yes"), ("has_autopay", 1), ("age", "34")]
)
def test_lax_mode_converts_simple_types(
    client: TestClient, customer: dict[str, Any], field: str, value: object
) -> None:
    """Characterization: the contract accepts these conversions on purpose."""
    assert client.post("/predict", json=customer | {field: value}).status_code == 200


def test_openapi_documents_the_error_shape(client: TestClient) -> None:
    responses = client.get("/openapi.json").json()["paths"]["/predict"]["post"]
    for code in ["422", "500", "503"]:
        schema = responses["responses"][code]["content"]["application/json"]
        assert schema["schema"]["$ref"].endswith("/ErrorBody")


def test_malformed_json_gives_422(client: TestClient) -> None:
    response = client.post(
        "/predict", content=b"{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["details"][0]["type"] == "json_invalid"


def test_batch_keeps_the_input_order(
    client: TestClient, customer: dict[str, Any]
) -> None:
    ids = ["C00003", "C00001", "C00002"]
    batch = {"customers": [customer | {"customer_id": i} for i in ids]}
    body = client.post("/predict/batch", json=batch).json()
    assert [p["customer_id"] for p in body["predictions"]] == ids
    assert body["n_customers"] == 3
    assert body["n_flagged"] == sum(p["will_churn"] for p in body["predictions"])


@pytest.mark.parametrize(
    ("size", "status"), [(1, 200), (MAX_BATCH, 200), (MAX_BATCH + 1, 422), (0, 422)]
)
def test_batch_size_limits(
    client: TestClient, customer: dict[str, Any], size: int, status: int
) -> None:
    response = client.post("/predict/batch", json={"customers": [customer] * size})
    assert response.status_code == status


def test_one_bad_customer_rejects_the_batch_and_names_it(
    client: TestClient, customer: dict[str, Any]
) -> None:
    batch = {"customers": [customer, customer | {"age": 150}]}
    response = client.post("/predict/batch", json=batch)
    assert response.status_code == 422
    assert response.json()["details"][0]["loc"] == ["body", "customers", 1, "age"]


def test_missing_model_gives_503_everywhere(
    tmp_path: Path, customer: dict[str, Any]
) -> None:
    app = create_app(Settings(model_dir=tmp_path))  # an empty folder
    with TestClient(app) as client:  # the service still starts
        assert client.get("/live").status_code == 200
        health = client.get("/health")
        assert health.status_code == 503
        assert health.headers["Retry-After"] == "30"
        assert health.json()["message"] == "model not loaded"  # no paths
        assert client.get("/model-info").status_code == 503
        assert client.post("/predict", json=customer).status_code == 503
        batch = {"customers": [customer]}
        assert client.post("/predict/batch", json=batch).status_code == 503


@pytest.mark.parametrize(
    "breakage", ["manifest empty", "metadata not JSON", "model not a pickle"]
)
def test_broken_model_folder_gives_503(model_copy: Path, breakage: str) -> None:
    BREAKAGES[breakage][0](model_copy)
    with TestClient(create_app(Settings(model_dir=model_copy))) as client:
        assert client.get("/health").status_code == 503


@pytest.fixture
def log_lines() -> Iterator[Callable[[], list[dict[str, Any]]]]:
    """Capture the service's JSON lines; restore the logger afterwards."""
    logger = logging.getLogger(LOGGER_NAME)
    saved = logger.handlers[:], logger.level
    stream = io.StringIO()
    configure_logging("INFO", stream=stream)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    logger.handlers[:] = saved[0]
    logger.setLevel(saved[1])


def test_logs_carry_the_request_id_and_no_values(
    client: TestClient,
    customer: dict[str, Any],
    log_lines: Callable[[], list[dict[str, Any]]],
) -> None:
    secret = customer | {"customer_id": "C31337", "monthly_charges": 987.65}
    client.post("/predict", json=secret, headers={"X-Request-ID": "ok-1"})
    bad = secret | {"plan": "SECRET-PLAN", "age": 777}
    client.post("/predict", json=bad, headers={"X-Request-ID": "bad-1"})
    lines = log_lines()
    assert {line["event"] for line in lines} == {
        "predictions",
        "request",
        "validation_failed",
    }
    assert all(line["request_id"] in ("ok-1", "bad-1") for line in lines)
    text = json.dumps(lines)
    for value in ["C31337", "987.65", "SECRET-PLAN", "777"]:
        assert value not in text


class BrokenPipeline:
    def predict_proba(self, X: object) -> None:
        raise ValueError("corrupted model")


def test_model_failure_gives_500_and_an_error_log(
    model_dir: Path, customer: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app(Settings(model_dir=model_dir))
    with TestClient(app) as client:
        app.state.model = replace(app.state.model, pipeline=BrokenPipeline())
        response = client.post("/predict", json=customer)
    assert response.status_code == 500
    assert response.json()["error"] == "prediction_failed"
    assert "corrupted" not in response.text  # no internal details for the client
    [record] = [r for r in caplog.records if r.getMessage() == "prediction_failed"]
    assert record.levelno == logging.ERROR
    assert record.exc_info is not None and record.exc_info[0] is ValueError


def test_unexpected_bug_gives_generic_500(
    model_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app(Settings(model_dir=model_dir))

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("bug")

    with TestClient(app) as client:
        response = client.get("/boom")
    assert response.status_code == 500
    assert response.json()["error"] == "internal_error"
    [record] = [r for r in caplog.records if r.getMessage() == "unhandled_error"]
    assert record.exc_info is not None and record.exc_info[0] is RuntimeError


def test_unknown_path_uses_the_error_shape(client: TestClient) -> None:
    response = client.get("/predictions")
    assert response.status_code == 404
    assert set(response.json()) == {"error", "message", "request_id"}
