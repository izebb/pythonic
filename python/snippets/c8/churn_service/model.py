"""Load the churn model safely and score customers with it.

A model folder holds the two files of Capstone 4's train_churn.py, plus two
files that package_model.py adds:
    churn_model.joblib   the fitted scikit-learn pipeline
    metadata.json        version, threshold, scores and input schema
    golden_cases.json    customers and the scores the pipeline gave them
    MANIFEST.sha256      the SHA-256 of each file above, in `sha256sum` format
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import lightgbm
import numpy as np
import pandas as pd
import sklearn
from pydantic import BaseModel, ConfigDict, Field, ValidationError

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
MODEL_FILE = "churn_model.joblib"
METADATA_FILE = "metadata.json"
GOLDEN_FILE = "golden_cases.json"
MANIFEST_FILE = "MANIFEST.sha256"
SHA256_RE = re.compile(r"[0-9a-f]{64}")


class ModelLoadError(RuntimeError):
    """The model folder cannot be used safely."""


class ModelMetadata(BaseModel):
    """The metadata keys that the service uses, with their types."""

    model_config = ConfigDict(extra="allow", frozen=True)

    model_name: str
    model_version: str
    trained_at: str
    n_train: int
    features: list[str]
    categories: dict[str, list[str]]
    threshold: float = Field(gt=0, lt=1)
    threshold_rule: str
    metrics: dict[str, float]
    sklearn_version: str
    lightgbm_version: str


def file_sha256(path: Path, chunk_size: int = 1 << 16) -> str:
    """Return the SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(model_dir: Path, names: list[str]) -> Path:
    """Write '<sha256>  <name>' lines, the format that `sha256sum -c` reads."""
    lines = [f"{file_sha256(model_dir / name)}  {name}\n" for name in names]
    manifest = model_dir / MANIFEST_FILE
    manifest.write_text("".join(lines))
    return manifest


def read_manifest(path: Path) -> dict[str, str]:
    """Return {file name: expected SHA-256}; refuse a malformed manifest."""
    hashes = {}
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        parts = line.split()
        if len(parts) != 2 or not SHA256_RE.fullmatch(parts[0]):
            raise ModelLoadError(f"{path.name} line {number} is not '<sha256>  <file>'")
        hashes[parts[1]] = parts[0]
    if not hashes:
        raise ModelLoadError(f"{path.name} is empty")
    return hashes


@dataclass(frozen=True)
class ChurnModel:
    """A loaded pipeline with its checked metadata and hashes."""

    pipeline: Any
    metadata: ModelMetadata
    sha256: str
    manifest_sha256: str

    @property
    def version(self) -> str:
        return self.metadata.model_version

    @property
    def threshold(self) -> float:
        return self.metadata.threshold

    def predict_proba(self, rows: list[dict[str, Any]]) -> np.ndarray:
        """Return P(churn) for feature dicts, in the input order."""
        frame = pd.DataFrame(rows, columns=FEATURES)
        # The model learned 0/1 and NaN: True -> 1.0, None -> NaN.
        frame[NUMERIC] = frame[NUMERIC].astype(float)
        return self.pipeline.predict_proba(frame)[:, 1]


def load_model(
    model_dir: Path,
    categories: dict[str, list[str]],
    manifest_sha256: str | None = None,
) -> ChurnModel:
    """Check the model folder, then unpickle the pipeline.

    Every problem, even an unreadable or half-copied file, raises
    ModelLoadError, so the service can refuse the folder instead of crashing.
    """
    try:
        return _check_and_load(model_dir, categories, manifest_sha256)
    except ModelLoadError:
        raise
    except Exception as exc:  # OSError, UnicodeDecodeError, ...: still refuse
        raise ModelLoadError(f"cannot read {model_dir}: {type(exc).__name__}") from exc


def _check_and_load(
    model_dir: Path, categories: dict[str, list[str]], manifest_sha256: str | None
) -> ChurnModel:
    manifest = model_dir / MANIFEST_FILE
    if not manifest.is_file():
        raise ModelLoadError(f"not found in {model_dir}: {MANIFEST_FILE}")
    actual_manifest_hash = file_sha256(manifest)
    if manifest_sha256 is not None and actual_manifest_hash != manifest_sha256:
        raise ModelLoadError(f"{MANIFEST_FILE} differs from the release hash")

    hashes = read_manifest(manifest)
    for name in (MODEL_FILE, METADATA_FILE):
        if name not in hashes:
            raise ModelLoadError(f"{MANIFEST_FILE} does not list {name}")
    missing = [name for name in hashes if not (model_dir / name).is_file()]
    if missing:
        raise ModelLoadError(f"not found in {model_dir}: {', '.join(missing)}")
    for name, expected in hashes.items():
        if file_sha256(model_dir / name) != expected:
            raise ModelLoadError(f"{name} hash mismatch: the file changed")

    try:
        metadata = ModelMetadata.model_validate_json(
            (model_dir / METADATA_FILE).read_bytes()
        )
    except ValidationError as exc:
        error = exc.errors()[0]
        if error["type"] == "json_invalid":  # for example a half-copied file
            message = f"{METADATA_FILE} is not valid JSON: {error['ctx']['error']}"
        else:
            where = ".".join(str(part) for part in error["loc"])
            message = f"{METADATA_FILE} is invalid at {where}: {error['msg']}"
        raise ModelLoadError(message) from exc
    if metadata.features != FEATURES:
        raise ModelLoadError("the model's feature list differs from FEATURES")
    trained = {name: sorted(values) for name, values in metadata.categories.items()}
    if trained != {name: sorted(values) for name, values in categories.items()}:
        raise ModelLoadError("the model's categories differ from the request schema")
    for library, saved, running in [
        ("sklearn", metadata.sklearn_version, sklearn.__version__),
        ("lightgbm", metadata.lightgbm_version, lightgbm.__version__),
    ]:
        if saved != running:
            raise ModelLoadError(
                f"model saved with {library} {saved}, running {running}"
            )

    try:  # only now: unpickling runs code from the file
        pipeline = joblib.load(model_dir / MODEL_FILE)
    except Exception as exc:
        raise ModelLoadError(f"cannot unpickle {MODEL_FILE}") from exc
    return ChurnModel(
        pipeline=pipeline,
        metadata=metadata,
        sha256=hashes[MODEL_FILE],
        manifest_sha256=actual_manifest_hash,
    )
