"""Service settings, read once at start-up from CHURN_* environment variables."""

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field

PREFIX = "CHURN_"


class Settings(BaseModel):
    """Every setting has a safe default; an invalid value stops the service."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    model_dir: Path = Path("models")
    # The SHA-256 of MANIFEST.sha256, from the release record. None: not pinned.
    model_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    max_batch_size: int = Field(default=100, ge=1, le=10_000)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Self:
        """Build the settings from CHURN_<NAME> variables (default: os.environ).

        CHURN_MAX_BATCH_SIZE=250 sets max_batch_size. Other CHURN_ names are
        skipped here; unknown_settings() lists them for a start-up warning.
        """
        environ = os.environ if environ is None else environ
        values = {
            name: environ[key]
            for key in environ
            if key.startswith(PREFIX)
            and (name := key.removeprefix(PREFIX).lower()) in cls.model_fields
        }
        return cls.model_validate(values)


def unknown_settings(environ: Mapping[str, str] | None = None) -> list[str]:
    """Return the CHURN_ names that are no setting: typos, or platform variables.

    Kubernetes adds CHURN_PORT and CHURN_SERVICE_HOST for a Service named
    "churn", so these names must not stop the service.
    """
    environ = os.environ if environ is None else environ
    return sorted(
        key
        for key in environ
        if key.startswith(PREFIX)
        and key.removeprefix(PREFIX).lower() not in Settings.model_fields
    )
