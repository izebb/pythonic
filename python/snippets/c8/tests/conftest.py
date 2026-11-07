"""Shared fixtures. They use the real model folder: run python train_churn.py
and python package_model.py first."""

import json
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from churn_service.app import create_app
from churn_service.config import Settings
from churn_service.model import MANIFEST_FILE

MODEL_DIR = Path(__file__).resolve().parents[1] / "models"
MAX_BATCH = 8


@pytest.fixture(scope="session")
def model_dir() -> Path:
    if not (MODEL_DIR / MANIFEST_FILE).is_file():
        pytest.fail("no packaged model in models/: see the conftest docstring")
    return MODEL_DIR


@pytest.fixture(scope="session")
def golden(model_dir: Path) -> list[dict[str, Any]]:
    return json.loads((model_dir / "golden_cases.json").read_text())


@pytest.fixture(scope="module")
def client(model_dir: Path) -> Iterator[TestClient]:
    """One app for a whole test file; "with" runs the lifespan (model load)."""
    app = create_app(Settings(model_dir=model_dir, max_batch_size=MAX_BATCH))
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def model_copy(model_dir: Path, tmp_path: Path) -> Path:
    """A private copy of the model folder that a test may break."""
    return Path(shutil.copytree(model_dir, tmp_path / "models"))


@pytest.fixture
def customer() -> dict[str, Any]:
    """A valid request body: a new, risky customer."""
    return {
        "customer_id": "C09999",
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
