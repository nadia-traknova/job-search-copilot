from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-based configuration, validated by Pydantic.

    Values come from environment variables first, then from `api/.env`.
    Settings are built on first use (see `get_settings`), not at import time,
    so tests and CI can import the app without any secrets.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    anthropic_api_key: SecretStr


@lru_cache
def get_settings() -> Settings:
    """Build the settings once and reuse them (raises ValidationError if invalid)."""
    return Settings()
