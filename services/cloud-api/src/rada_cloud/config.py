"""Environment-backed Cloud API settings."""

from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings loaded from RADA_* environment variables or the local .env file."""

    model_config = SettingsConfigDict(
        env_prefix="RADA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    environment: Literal["local", "test", "production"] = Field(
        default="local", validation_alias="RADA_ENV"
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", validation_alias="RADA_LOG_LEVEL"
    )
    database_url: SecretStr | None = Field(default=None, validation_alias="RADA_DATABASE_URL")

    @model_validator(mode="after")
    def validate_database_url(self) -> "Settings":
        if self.database_url is None:
            if self.environment != "test":
                raise ValueError("RADA_DATABASE_URL is required unless RADA_ENV=test")
            return self
        scheme = urlsplit(self.database_url.get_secret_value()).scheme
        if scheme not in {"postgresql", "postgresql+psycopg"}:
            raise ValueError("RADA_DATABASE_URL must use PostgreSQL with psycopg")
        return self


class MigrationSettings(BaseSettings):
    """Alembic-only settings, separate from application runtime credentials."""

    model_config = SettingsConfigDict(
        env_prefix="RADA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    migration_database_url: SecretStr = Field(validation_alias="RADA_MIGRATION_DATABASE_URL")

    @model_validator(mode="after")
    def validate_migration_database_url(self) -> "MigrationSettings":
        scheme = urlsplit(self.migration_database_url.get_secret_value()).scheme
        if scheme not in {"postgresql", "postgresql+psycopg"}:
            raise ValueError("RADA_MIGRATION_DATABASE_URL must use PostgreSQL with psycopg")
        return self


def psycopg_database_url(database_url: SecretStr) -> str:
    """Normalize PostgreSQL's generic URL scheme to the installed psycopg 3 driver."""
    value = database_url.get_secret_value()
    if value.startswith("postgresql://"):
        return value.replace("postgresql://", "postgresql+psycopg://", 1)
    return value
