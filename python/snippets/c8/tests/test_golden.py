"""Golden predictions: the service must give the scores that training gave.

package_model.py scored these customers straight from the CSV rows. The service gets
them as JSON (0/1 for has_autopay, null for a missing total), so any skew
between training and serving input handling shows up here.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient


def test_golden_cases_through_the_batch_endpoint(
    client: TestClient, golden: list[dict[str, Any]]
) -> None:
    batch = {"customers": [case["customer"] for case in golden]}
    body = client.post("/predict/batch", json=batch).json()
    for case, prediction in zip(golden, body["predictions"], strict=True):
        assert prediction["customer_id"] == case["customer"]["customer_id"]
        # The service rounds to 4 decimals: allow half a unit of rounding.
        assert prediction["churn_probability"] == pytest.approx(
            case["churn_probability"], abs=5e-5
        )
        assert prediction["will_churn"] == case["will_churn"]


def test_single_and_batch_endpoints_agree(
    client: TestClient, golden: list[dict[str, Any]]
) -> None:
    single = [
        client.post("/predict", json=case["customer"]).json()["churn_probability"]
        for case in golden
    ]
    batch = {"customers": [case["customer"] for case in golden]}
    predictions = client.post("/predict/batch", json=batch).json()["predictions"]
    assert single == [p["churn_probability"] for p in predictions]
