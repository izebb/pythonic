from pathlib import Path

import pytest
from pydantic import ValidationError

from churn_service.config import Settings, unknown_settings


def test_defaults_without_variables() -> None:
    settings = Settings.from_env({})
    assert settings.model_dir == Path("models")
    assert settings.model_sha256 is None
    assert settings.max_batch_size == 100
    assert settings.log_level == "INFO"


def test_variables_override_defaults() -> None:
    env = {
        "CHURN_MODEL_DIR": "/srv/models/1.0.0",
        "CHURN_MODEL_SHA256": "ab" * 32,
        "CHURN_MAX_BATCH_SIZE": "250",
        "HOME": "/home/app",  # not ours: ignored
    }
    settings = Settings.from_env(env)
    assert settings.model_dir == Path("/srv/models/1.0.0")
    assert settings.model_sha256 == "ab" * 32
    assert settings.max_batch_size == 250


@pytest.mark.parametrize(
    "env",
    [
        {"CHURN_MAX_BATCH_SIZE": "0"},
        {"CHURN_MAX_BATCH_SIZE": "many"},
        {"CHURN_LOG_LEVEL": "LOUD"},
        {"CHURN_MODEL_SHA256": "8deded"},  # a truncated hash
    ],
)
def test_invalid_settings_stop_the_service(env: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        Settings.from_env(env)


def test_unknown_names_are_listed_not_fatal() -> None:
    env = {
        "CHURN_MAX_BATCH": "50",  # a typo
        "CHURN_PORT": "tcp://10.0.0.7:80",  # added by Kubernetes
        "CHURN_SERVICE_HOST": "10.0.0.7",
        "CHURN_LOG_LEVEL": "DEBUG",
    }
    assert Settings.from_env(env).max_batch_size == 100
    unknown = unknown_settings(env)
    assert unknown == ["CHURN_MAX_BATCH", "CHURN_PORT", "CHURN_SERVICE_HOST"]
