from pathlib import Path

import pytest

from churn_service import model as model_module
from churn_service.model import (
    CATEGORICAL,
    FEATURES,
    NUMERIC,
    ModelLoadError,
    file_sha256,
    load_model,
    write_manifest,
)
from churn_service.schemas import CATEGORIES

from .breakages import BREAKAGES, FILES, append_byte, edit_metadata


def test_load_checks_and_returns_the_model(model_dir: Path) -> None:
    model = load_model(model_dir, CATEGORIES)
    assert model.version == "1.0.0"
    assert model.threshold == 0.335
    assert model.metadata.threshold_rule.startswith("break-even")


def test_service_and_training_share_the_columns() -> None:
    import train_churn  # Capstone 4's script, in the same project folder

    assert (FEATURES, CATEGORICAL, NUMERIC) == (
        train_churn.FEATURES,
        train_churn.CATEGORICAL,
        train_churn.NUMERIC,
    )


@pytest.mark.parametrize("breakage", BREAKAGES, ids=list(BREAKAGES))
def test_bad_model_folder_is_refused(model_copy: Path, breakage: str) -> None:
    break_it, message = BREAKAGES[breakage]
    break_it(model_copy)
    with pytest.raises(ModelLoadError, match=message):
        load_model(model_copy, CATEGORIES)


def test_release_hash_catches_a_rewritten_manifest(
    model_dir: Path, model_copy: Path
) -> None:
    release_hash = file_sha256(model_dir / "MANIFEST.sha256")
    assert load_model(model_copy, CATEGORIES, release_hash).version == "1.0.0"
    edit_metadata(threshold=0.01)(model_copy)
    write_manifest(model_copy, FILES)  # whoever edited the file fixed the manifest
    assert load_model(model_copy, CATEGORIES).threshold == 0.01  # not pinned: loads
    with pytest.raises(ModelLoadError, match="differs from the release hash"):
        load_model(model_copy, CATEGORIES, release_hash)


def test_hash_is_checked_before_unpickling(
    model_copy: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def never(path: Path) -> None:
        raise AssertionError("joblib.load ran on an unverified file")

    monkeypatch.setattr(model_module.joblib, "load", never)
    append_byte(model_copy / "churn_model.joblib")
    with pytest.raises(ModelLoadError, match="hash mismatch"):
        load_model(model_copy, CATEGORIES)
