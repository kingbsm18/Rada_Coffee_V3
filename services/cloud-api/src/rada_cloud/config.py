"""Environment-backed Cloud API settings."""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings loaded from RADA_* environment variables or the local .env file."""

    model_config = SettingsConfigDict(
        env_prefix="RADA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["local", "test", "production"] = Field(
        default="local", validation_alias="RADA_ENV"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", validation_alias="RADA_LOG_LEVEL"
    )
