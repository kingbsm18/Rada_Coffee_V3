"""Synchronous SQLAlchemy engine and tenant-scoped unit of work."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from rada_cloud.config import Settings, psycopg_database_url


def make_engine(settings: Settings | None = None) -> Engine:
    """Create a sync engine without exposing the secret URL in repr or logs."""
    configured = settings or Settings()
    if configured.database_url is None:
        raise RuntimeError("RADA_DATABASE_URL is required to create the database engine")
    return create_engine(psycopg_database_url(configured.database_url), pool_pre_ping=True)


engine: Engine | None
try:
    engine = make_engine()
except (RuntimeError, ValueError):
    engine = None

SessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


@contextmanager
def tenant_transaction(session: Session, tenant_id: UUID) -> Iterator[Session]:
    """Run a unit of work with transaction-local tenant context set safely."""
    with session.begin():
        session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )
        yield session
