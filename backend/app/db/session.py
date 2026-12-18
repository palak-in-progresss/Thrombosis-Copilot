"""Database engine, session lifecycle, and transaction helpers.

Module import never opens database connections. Existing liveness (/health) and
walking-skeleton routes remain usable when PostgreSQL is unavailable or unconfigured.
"""

from collections.abc import Iterator
from contextlib import contextmanager
import re
from typing import Any

from alembic.config import Config as AlembicConfig
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.util.exc import CommandError
from fastapi import Depends
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, InterfaceError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR, Settings, get_settings


class DatabaseError(RuntimeError):
    """Base error for database configuration and connectivity failures."""


class DatabaseConfigurationError(DatabaseError):
    """Raised when the database URL is missing or invalid."""


class DatabaseUnavailableError(DatabaseError):
    """Raised when the database cannot be reached or is unconfigured for a DB route."""


def normalize_database_url(raw_url: str | None) -> str:
    """Validate and normalize a database URL for SQLAlchemy 2.x + psycopg v3."""
    if raw_url is None or not raw_url.strip():
        raise DatabaseConfigurationError(
            "TC_DATABASE_URL is not configured. Set TC_DATABASE_URL to connect to PostgreSQL."
        )

    cleaned = raw_url.strip()
    if cleaned.startswith("postgres://"):
        cleaned = "postgresql+psycopg://" + cleaned.removeprefix("postgres://")
    elif cleaned.startswith("postgresql://"):
        cleaned = "postgresql+psycopg://" + cleaned.removeprefix("postgresql://")

    try:
        make_url(cleaned)
    except ArgumentError as exc:
        raise DatabaseConfigurationError("Configured database URL has invalid syntax.") from exc

    return cleaned


def mask_database_url(raw_url: str | None) -> str:
    """Return a password-redacted representation of a database URL for diagnostics."""
    if raw_url is None or not raw_url.strip():
        return "<unconfigured>"
    try:
        return make_url(raw_url.strip()).render_as_string(hide_password=True)
    except ArgumentError:
        return "<invalid-database-url>"


def resolve_database_url(
    settings: Settings | None = None,
    *,
    database_url: str | None = None,
) -> str:
    """Resolve and normalize the target SQLAlchemy database URL."""
    active_settings = settings or get_settings()
    raw = database_url if database_url is not None else active_settings.database_url
    return normalize_database_url(raw)


def create_db_engine(
    database_url: str | None = None,
    *,
    settings: Settings | None = None,
    **engine_kwargs: Any,
) -> Engine:
    """Construct a SQLAlchemy Engine without eagerly connecting to the database."""
    active_settings = settings or get_settings()
    resolved_url = resolve_database_url(active_settings, database_url=database_url)
    url_obj = make_url(resolved_url)
    backend_name = url_obj.get_backend_name()

    kwargs: dict[str, Any] = dict(engine_kwargs)
    kwargs.setdefault("echo", active_settings.database_echo)
    kwargs.setdefault("future", True)

    connect_args = dict(kwargs.pop("connect_args", {}) or {})
    if backend_name == "sqlite":
        connect_args.setdefault("check_same_thread", False)
    else:
        kwargs.setdefault("pool_pre_ping", active_settings.database_pool_pre_ping)
        if backend_name == "postgresql":
            connect_args.setdefault(
                "connect_timeout", active_settings.database_connect_timeout_seconds
            )

    if connect_args:
        kwargs["connect_args"] = connect_args

    engine = create_engine(resolved_url, **kwargs)
    if backend_name == "sqlite":

        @event.listens_for(engine, "connect")
        def _sqlite_disable_implicit_tx(dbapi_connection: Any, _connection_record: Any) -> None:
            # Preserve explicit BEGIN/SAVEPOINT semantics for atomic rollback in SQLite tests.
            dbapi_connection.isolation_level = None

        @event.listens_for(engine, "begin")
        def _sqlite_explicit_begin(conn: Any) -> None:
            conn.exec_driver_sql("BEGIN")

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a configured SQLAlchemy sessionmaker bound to an Engine."""
    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


@contextmanager
def transaction_scope(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    """Provide an atomic session transaction scope with automatic rollback on failure."""
    with session_factory() as session, session.begin():
        yield session


@contextmanager
def managed_transaction(session: Session) -> Iterator[Session]:
    """Execute an atomic block on an existing Session using a savepoint if already active."""
    context_manager = session.begin_nested() if session.in_transaction() else session.begin()
    with context_manager:
        yield session


def check_database_connection(engine: Engine) -> dict[str, Any]:
    """Perform a lightweight, non-throwing database connectivity check."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "available": True,
            "dialect": engine.dialect.name,
            "error": None,
        }
    except SQLAlchemyError as exc:
        return {
            "available": False,
            "dialect": engine.dialect.name,
            "error": type(exc).__name__,
        }


def get_expected_alembic_heads() -> tuple[str, ...]:
    """Read expected Alembic head revision(s) directly from backend/alembic.ini."""
    ini_path = BACKEND_DIR / "alembic.ini"
    if not ini_path.exists():
        return ()
    cfg = AlembicConfig(str(ini_path))
    script = ScriptDirectory.from_config(cfg)
    return tuple(sorted(script.get_heads()))


def get_expected_alembic_head() -> str | None:
    """Return comma-joined expected Alembic head revision(s) for diagnostics."""
    heads = get_expected_alembic_heads()
    return ",".join(heads) if heads else None


def _check_pgvector_readiness(connection: Any, dialect_name: str) -> dict[str, Any]:
    """Verify pgvector >= 0.8.2 and < 1.0.0 is actually installed on PostgreSQL."""
    if dialect_name != "postgresql":
        return {
            "ok": False,
            "pgvector_status": "unsupported_dialect",
            "pgvector_version": None,
            "detail": (
                f"TC_REQUIRE_PGVECTOR=true requires PostgreSQL with pgvector, "
                f"not dialect '{dialect_name}'."
            ),
        }

    ext_version = connection.execute(
        text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
    ).scalar_one_or_none()
    if ext_version is None:
        return {
            "ok": False,
            "pgvector_status": "missing",
            "pgvector_version": None,
            "detail": (
                "TC_REQUIRE_PGVECTOR=true requires installed PostgreSQL extension "
                "'vector' in pg_extension."
            ),
        }

    ver_str = str(ext_version).strip()
    ver_parts = tuple(int(part) for part in re.findall(r"\d+", ver_str))
    if not ver_parts or ver_parts < (0, 8, 2) or ver_parts >= (1, 0, 0):
        return {
            "ok": False,
            "pgvector_status": "unsupported_version",
            "pgvector_version": ver_str or None,
            "detail": (
                f"Installed pgvector version '{ver_str}' does not satisfy required "
                "range (>=0.8.2, <1.0.0)."
            ),
        }

    return {
        "ok": True,
        "pgvector_status": "ok",
        "pgvector_version": ver_str,
        "detail": None,
    }


def check_database_readiness(settings: Settings | None = None) -> dict[str, Any]:
    """Verify DB connectivity, Alembic head, and (when enabled) installed pgvector readiness."""
    active_settings = settings or get_settings()
    fallback_pgvector_status = "unknown" if active_settings.require_pgvector else "skipped"
    try:
        expected_heads = get_expected_alembic_heads()
    except (CommandError, OSError):
        expected_heads = ()
    expected_head_str = ",".join(expected_heads) if expected_heads else None

    if not active_settings.enable_database_readiness_check:
        return {
            "ready": True,
            "database_status": "skipped",
            "migration_status": "skipped",
            "pgvector_status": "skipped",
            "pgvector_version": None,
            "current_revision": None,
            "expected_head_revision": expected_head_str,
            "detail": "Database readiness check disabled by configuration flag.",
        }

    if not active_settings.database_url or not active_settings.database_url.strip():
        return {
            "ready": False,
            "database_status": "unconfigured",
            "migration_status": "unknown",
            "pgvector_status": fallback_pgvector_status,
            "pgvector_version": None,
            "current_revision": None,
            "expected_head_revision": expected_head_str,
            "detail": "TC_DATABASE_URL is not configured.",
        }

    pgvector_probe: dict[str, Any] = {
        "ok": True,
        "pgvector_status": "skipped",
        "pgvector_version": None,
        "detail": None,
    }
    try:
        engine = _database_manager.get_engine(settings=active_settings)
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            current_heads = tuple(
                sorted(MigrationContext.configure(connection).get_current_heads())
            )
            if current_heads and expected_heads and current_heads == expected_heads:
                if active_settings.require_pgvector:
                    pgvector_probe = _check_pgvector_readiness(connection, engine.dialect.name)
    except DatabaseConfigurationError:
        return {
            "ready": False,
            "database_status": "unconfigured",
            "migration_status": "unknown",
            "pgvector_status": fallback_pgvector_status,
            "pgvector_version": None,
            "current_revision": None,
            "expected_head_revision": expected_head_str,
            "detail": "Database URL configuration is invalid.",
        }
    except (SQLAlchemyError, CommandError) as exc:
        return {
            "ready": False,
            "database_status": "unavailable",
            "migration_status": "unknown",
            "pgvector_status": fallback_pgvector_status,
            "pgvector_version": None,
            "current_revision": None,
            "expected_head_revision": expected_head_str,
            "detail": f"Database readiness probe failed ({type(exc).__name__}).",
        }

    if not current_heads:
        return {
            "ready": False,
            "database_status": "ok",
            "migration_status": "uninitialized",
            "pgvector_status": fallback_pgvector_status,
            "pgvector_version": None,
            "current_revision": None,
            "expected_head_revision": expected_head_str,
            "detail": "Database connected, but Alembic version table is uninitialized.",
        }

    current_rev_str = ",".join(current_heads)
    if not expected_heads or current_heads != expected_heads:
        return {
            "ready": False,
            "database_status": "ok",
            "migration_status": "mismatch",
            "pgvector_status": fallback_pgvector_status,
            "pgvector_version": None,
            "current_revision": current_rev_str,
            "expected_head_revision": expected_head_str,
            "detail": (
                f"Database schema revision(s) '{current_rev_str}' do not match "
                f"expected head(s) '{expected_head_str}'."
            ),
        }

    if not pgvector_probe["ok"]:
        return {
            "ready": False,
            "database_status": "ok",
            "migration_status": "head",
            "pgvector_status": pgvector_probe["pgvector_status"],
            "pgvector_version": pgvector_probe["pgvector_version"],
            "current_revision": current_rev_str,
            "expected_head_revision": expected_head_str,
            "detail": pgvector_probe["detail"],
        }

    return {
        "ready": True,
        "database_status": "ok",
        "migration_status": "head",
        "pgvector_status": pgvector_probe["pgvector_status"],
        "pgvector_version": pgvector_probe["pgvector_version"],
        "current_revision": current_rev_str,
        "expected_head_revision": expected_head_str,
        "detail": "Database reachable and schema matches expected Alembic head(s).",
    }


class DatabaseLifecycleManager:
    """Lazy runtime holder for engine and session factory lifecycle."""

    def __init__(self) -> None:
        self._engine: Engine | None = None
        self._session_factory: sessionmaker[Session] | None = None
        self._configured_url: str | None = None

    def get_engine(self, settings: Settings | None = None) -> Engine:
        """Return a lazily initialized SQLAlchemy Engine for current settings."""
        active_settings = settings or get_settings()
        resolved_url = resolve_database_url(active_settings)
        if self._engine is None or self._configured_url != resolved_url:
            self.dispose()
            self._engine = create_db_engine(database_url=resolved_url, settings=active_settings)
            self._session_factory = create_session_factory(self._engine)
            self._configured_url = resolved_url
        return self._engine

    def get_session_factory(self, settings: Settings | None = None) -> sessionmaker[Session]:
        """Return a lazily initialized sessionmaker bound to the active Engine."""
        self.get_engine(settings=settings)
        assert self._session_factory is not None
        return self._session_factory

    def dispose(self) -> None:
        """Dispose the active Engine pool if initialized."""
        if self._engine is not None:
            self._engine.dispose()
        self._engine = None
        self._session_factory = None
        self._configured_url = None


_database_manager = DatabaseLifecycleManager()


def get_database_manager() -> DatabaseLifecycleManager:
    """Return the process-wide lazy database lifecycle manager."""
    return _database_manager


def reset_database_state() -> None:
    """Dispose any cached engine/session factory (intended for tests and shutdown)."""
    _database_manager.dispose()


def commit_session_fail_closed(session: Session) -> None:
    """Commit active transaction before sending an HTTP response, mapping driver outages to 503."""
    try:
        if session.in_transaction():
            session.commit()
    except (OperationalError, InterfaceError) as exc:
        if session.in_transaction():
            session.rollback()
        raise DatabaseUnavailableError(
            "Database connection failed while committing transaction."
        ) from exc
    except Exception:
        if session.in_transaction():
            session.rollback()
        raise


def get_db_session(settings: Settings = Depends(get_settings)) -> Iterator[Session]:
    """FastAPI dependency yielding a transactional database session when DB is available."""
    try:
        session_factory = _database_manager.get_session_factory(settings=settings)
        session = session_factory()
    except DatabaseConfigurationError as exc:
        raise DatabaseUnavailableError(
            "Database service is not configured for this environment."
        ) from exc
    except SQLAlchemyError as exc:
        raise DatabaseUnavailableError("Database connection initialization failed.") from exc

    try:
        yield session
        commit_session_fail_closed(session)
    except DatabaseUnavailableError:
        raise
    except (OperationalError, InterfaceError) as exc:
        if session.in_transaction():
            session.rollback()
        raise DatabaseUnavailableError(
            "Database connection failed during request execution."
        ) from exc
    except Exception:
        if session.in_transaction():
            session.rollback()
        raise
    finally:
        session.close()
