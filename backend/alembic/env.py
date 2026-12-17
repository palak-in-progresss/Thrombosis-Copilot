"""Alembic migration environment for Thrombosis Copilot.

Resolves TC_DATABASE_URL without connecting during module import and never
requires live PostgreSQL connectivity for offline SQL generation (--sql).
"""

from logging.config import fileConfig
from pathlib import Path
import sys

from alembic import context
from sqlalchemy import engine_from_config, pool

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.db.session import normalize_database_url  # noqa: E402
from app.models import Base  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

_OFFLINE_POSTGRES_PLACEHOLDER_URL = "postgresql+psycopg://localhost:5432/thrombosis_copilot"


def _resolve_alembic_url(*, offline: bool) -> str:
    configured = config.get_main_option("sqlalchemy.url")
    if configured and configured.strip():
        return normalize_database_url(configured)

    settings = get_settings()
    if settings.database_url and settings.database_url.strip():
        return normalize_database_url(settings.database_url)

    if offline:
        return _OFFLINE_POSTGRES_PLACEHOLDER_URL

    raise RuntimeError(
        "No database URL configured for online Alembic migration. "
        "Set TC_DATABASE_URL or pass sqlalchemy.url explicitly."
    )


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode to inspect SQL without a DB connection."""
    url = _resolve_alembic_url(offline=True)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        output_buffer=config.stdout,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode against a configured database."""
    url = _resolve_alembic_url(offline=False)
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = url

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        future=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
