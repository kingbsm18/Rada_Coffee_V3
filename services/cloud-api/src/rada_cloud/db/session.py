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
    if session.in_transaction():
        raise RuntimeError("tenant_transaction requires a session with no active transaction")
    with session.begin():
        session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )
        yield session


@contextmanager
def tenant_session(database_engine: Engine, tenant_id: UUID) -> Iterator[Session]:
    """Open a fresh session and tenant-scoped transaction for one unit of work."""
    with Session(database_engine, expire_on_commit=False) as session:
        with tenant_transaction(session, tenant_id):
            yield session


def verify_runtime_role(database_engine: Engine) -> None:
    """Refuse runtime credentials that can bypass or own the tenant root RLS table."""
    with database_engine.connect() as connection:
        role_state = connection.execute(
            text(
                "SELECT role.rolsuper, role.rolbypassrls, "
                "relation.relowner = role.oid AS owns_tenant_table "
                "FROM pg_roles AS role "
                "JOIN pg_class AS relation ON relation.oid = to_regclass('org.tenant') "
                "WHERE role.rolname = current_user"
            )
        ).one_or_none()
    if role_state is None:
        raise RuntimeError("runtime database role check failed: org.tenant is unavailable")
    if role_state.rolsuper or role_state.rolbypassrls or role_state.owns_tenant_table:
        raise RuntimeError(
            "runtime database role must not be superuser, have BYPASSRLS, or own org.tenant"
        )
