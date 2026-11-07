"""Shared code for the churn model: features, pipeline, save and load.

train.py, app.py and the tests import this module, so training and serving
use exactly the same column lists and the same loading checks.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CATEGORICAL = ["region", "plan", "contract", "payment_method"]
NUMERIC = [
    "age",
    "has_autopay",
    "tenure_months",
    "monthly_charges",
    "total_charges",
    "support_tickets",
    "logins_last_30d",
    "avg_session_minutes",
]
FEATURES = CATEGORICAL + NUMERIC
TARGET = "churned"
REQUIRED_METADATA = {"model_version", "trained_at", "sklearn_version", "features"}


class ModelLoadError(RuntimeError):
    """The saved model bundle cannot be used safely."""


def build_pipeline(C: float = 1.0) -> Pipeline:
    """Return an unfitted pipeline: preprocessing plus logistic regression."""
    preprocess = ColumnTransformer(
        [
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            (
                "num",
                make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                NUMERIC,
            ),
        ]
    )
    return Pipeline(
        [("prep", preprocess), ("model", LogisticRegression(C=C, max_iter=1000))]
    )


def file_sha256(path: Path, chunk_size: int = 1 << 16) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def sidecar_path(path: Path) -> Path:
    """Return the JSON file that describes a bundle: models/x.joblib -> x.json."""
    return path.with_suffix(".json")


def save_bundle(pipeline: Pipeline, metadata: dict[str, Any], path: Path) -> None:
    """Save the pipeline and its metadata in one file, plus a JSON sidecar.

    The sidecar repeats the metadata and adds the SHA-256 of the bundle file,
    so a loader can check both before it unpickles anything.
    """
    missing = REQUIRED_METADATA - metadata.keys()
    if missing:
        raise ValueError(f"metadata is missing {sorted(missing)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metadata": metadata}, path)
    sidecar = metadata | {"bundle_sha256": file_sha256(path)}
    sidecar_path(path).write_text(json.dumps(sidecar, indent=2))


def load_bundle(path: Path) -> dict[str, Any]:
    """Check a bundle with its sidecar, then load it.

    Every check runs before joblib.load(), because unpickling can run code.
    The hash proves that the file is the one that save_bundle() wrote. Load
    only bundles that your own pipeline created.
    """
    sidecar = sidecar_path(path)
    if not path.exists() or not sidecar.exists():
        raise ModelLoadError(f"{path} or its sidecar not found: run python train.py")
    metadata = json.loads(sidecar.read_text())
    if metadata["sklearn_version"] != sklearn.__version__:
        raise ModelLoadError(
            f"model saved with scikit-learn {metadata['sklearn_version']}, "
            f"running {sklearn.__version__}: retrain or pin the version"
        )
    if metadata["features"] != FEATURES:
        raise ModelLoadError("feature list differs from churn_model.FEATURES")
    if file_sha256(path) != metadata["bundle_sha256"]:
        raise ModelLoadError(f"{path.name} changed since it was saved: hash mismatch")
    return joblib.load(path)
