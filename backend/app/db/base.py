"""SQLAlchemy 2.x declarative base, naming conventions, and cross-dialect types."""

from sqlalchemy import JSON, MetaData
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Use PostgreSQL JSONB on Postgres while preserving SQLite JSON compatibility for unit tests.
JSON_METADATA_TYPE = JSONB().with_variant(JSON(), "sqlite")


class Base(DeclarativeBase):
    """Shared SQLAlchemy 2.x declarative base for Thrombosis Copilot models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
