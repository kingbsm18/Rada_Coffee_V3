"""Alembic migration environment; connection URL is never printed."""

from logging.config import fileConfig

from alembic import context
from pydantic import SecretStr
from sqlalchemy import engine_from_config, pool

from rada_cloud.config import MigrationSettings, psycopg_database_url
from rada_cloud.db import models  # noqa: F401
from rada_cloud.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
configured_url = config.attributes.get("migration_database_url")
migration_settings = (
    MigrationSettings(RADA_MIGRATION_DATABASE_URL=SecretStr(configured_url), _env_file=None)
    if configured_url
    else MigrationSettings()
)
database_url = psycopg_database_url(migration_settings.migration_database_url)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
