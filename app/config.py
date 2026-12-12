"""Application settings, read from environment variables."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str
    environment: str
    log_level: str


def get_settings() -> Settings:
    """Build settings from the current environment, with safe defaults."""
    return Settings(
        app_name=os.getenv("APP_NAME", "daggerheart-assistant"),
        environment=os.getenv("ENVIRONMENT", "local"),
        log_level=os.getenv("LOG_LEVEL", "info"),
    )
