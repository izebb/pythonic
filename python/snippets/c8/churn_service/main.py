"""The process entry point: uvicorn churn_service.main:app

Reads the settings from the environment, sets up JSON logging and builds the
app. Tests import create_app() instead, with their own settings.
"""

import logging

from .app import create_app, logger
from .config import Settings, unknown_settings
from .logging_setup import configure_logging, log_event

settings = Settings.from_env()
configure_logging(settings.log_level)
if names := unknown_settings():
    log_event(logger, logging.WARNING, "unknown_settings", names=names)
app = create_app(settings)
