"""Tests for the churn API. Run: pytest -q test_app.py (after python train.py)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app import app, ml_models

VALID = {
    "age": 34,
    "region": "East",
    "plan": "premium",
    "contract": "month-to-month",
    "payment_method": "electronic_check",
    "has_autopay": False,
    "tenure_months": 3,
    "monthly_charges": 99.5,
    "total_charges": 298.5,
    "support_tickets": 4,
    "logins_last_30d": 2,
    "avg_session_minutes": 6.5,
}


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:  # "with" runs the lifespan: loads the model
        yield test_client


def test_health_reports_model_version(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_version"] == "1.0.0"


def test_predict_returns_a_probability(client: TestClient) -> None:
    response = client.post("/predict", json=VALID)
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["churn_probability"] <= 1.0
    assert body["will_churn"] == (body["churn_probability"] >= body["threshold"])


def test_risky_customer_scores_higher_than_loyal_one(client: TestClient) -> None:
    loyal = VALID | {
        "contract": "two-year",
        "payment_method": "credit_card",
        "has_autopay": True,
        "tenure_months": 60,
        "total_charges": 5970.0,
        "support_tickets": 0,
        "logins_last_30d": 25,
    }
    risky = client.post("/predict", json=VALID).json()["churn_probability"]
    safe = client.post("/predict", json=loyal).json()["churn_probability"]
    assert risky > safe


def test_total_charges_may_be_missing(client: TestClient) -> None:
    new_customer = VALID | {"tenure_months": 0}
    del new_customer["total_charges"]
    assert client.post("/predict", json=new_customer).status_code == 200


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("age", 12),
        ("plan", "gold"),
        ("monthly_charges", -5),
        ("tenure_months", "ten"),
        ("total_charges", "Infinity"),
        ("total_charges", 1e308),
    ],
)
def test_invalid_value_is_rejected(
    client: TestClient, field: str, value: object
) -> None:
    response = client.post("/predict", json=VALID | {field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


def test_missing_and_unknown_fields_are_rejected(client: TestClient) -> None:
    missing = {k: v for k, v in VALID.items() if k != "contract"}
    assert client.post("/predict", json=missing).status_code == 422
    extra = VALID | {"customer_id": "C00001"}
    assert client.post("/predict", json=extra).status_code == 422


class BrokenModel:
    """A stand-in for a model that fails, such as a corrupted file."""

    def predict_proba(self, X: object) -> None:
        raise ValueError("broken model")


def test_model_failure_returns_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(ml_models["churn"], "pipeline", BrokenModel())
    response = client.post("/predict", json=VALID)
    assert response.status_code == 500
    assert response.json() == {"detail": "prediction failed"}


def test_missing_model_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(ml_models, "churn")
    assert client.get("/health").status_code == 503
    assert client.post("/predict", json=VALID).status_code == 503
