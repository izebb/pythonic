"""Ways a model folder breaks in real life, for the loader and API tests.

Each entry: (function that breaks a copied folder, expected message regex).
"Rehashed" cases also rewrite the manifest, like a buggy release job would,
so the hash check passes and the later checks must catch the problem.
"""

import json
from collections.abc import Callable
from pathlib import Path

from churn_service.model import write_manifest
from churn_service.schemas import CATEGORIES

FILES = ["churn_model.joblib", "metadata.json", "golden_cases.json"]


def append_byte(path: Path) -> None:
    """Change a file the way an interrupted copy or a bad upload can."""
    path.write_bytes(path.read_bytes() + b"\0")


def rehashed(change: Callable[[Path], object]) -> Callable[[Path], None]:
    def apply(folder: Path) -> None:
        change(folder)
        write_manifest(folder, FILES)

    return apply


def edit_metadata(**changes: object) -> Callable[[Path], None]:
    def apply(folder: Path) -> None:
        path = folder / "metadata.json"
        path.write_text(json.dumps(json.loads(path.read_text()) | changes))

    return apply


def write(name: str, text: str) -> Callable[[Path], None]:
    return lambda folder: (folder / name).write_text(text)


BREAKAGES: dict[str, tuple[Callable[[Path], object], str]] = {
    "manifest missing": (
        lambda d: (d / "MANIFEST.sha256").unlink(),
        r"not found in .*: MANIFEST\.sha256$",
    ),
    "manifest empty": (write("MANIFEST.sha256", ""), "is empty"),
    "manifest truncated": (write("MANIFEST.sha256", "8dede2"), "line 1 is not"),
    "model file missing": (
        lambda d: (d / "churn_model.joblib").unlink(),
        r"not found in .*: churn_model\.joblib$",
    ),
    "model file changed": (
        lambda d: append_byte(d / "churn_model.joblib"),
        "churn_model.joblib hash mismatch",
    ),
    "threshold edited": (
        edit_metadata(threshold=0.01),
        "metadata.json hash mismatch",
    ),
    "metadata not JSON": (
        rehashed(write("metadata.json", '{"model_name": "churn')),
        "metadata.json is not valid JSON: EOF while parsing",
    ),
    "metadata wrong type": (
        rehashed(edit_metadata(categories=["East", "West"])),
        "invalid at categories: Input should be an object",
    ),
    "threshold out of range": (
        rehashed(edit_metadata(threshold=1.5)),
        "invalid at threshold: Input should be less than 1",
    ),
    "other scikit-learn": (
        rehashed(edit_metadata(sklearn_version="1.0.0")),
        "sklearn 1.0.0",
    ),
    "other features": (rehashed(edit_metadata(features=["age"])), "feature list"),
    "other categories": (
        rehashed(edit_metadata(categories=CATEGORIES | {"plan": ["gold"]})),
        "categories differ",
    ),
    "model not a pickle": (
        rehashed(write("churn_model.joblib", "not a pickle")),
        "cannot unpickle churn_model.joblib",
    ),
}
