"""Initial Phase 2A.1 foundation: synthetic_cases, audit_events, and component_versions.

Revision ID: 20261217_0001
Revises: None
Create Date: 2026-12-17 22:30:00
"""

from collections.abc import Sequence
import logging
import os
import warnings

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261217_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

logger = logging.getLogger("alembic.phase2a1")
_JSON_METADATA_TYPE = postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), "sqlite")


def _parse_bool_flag(raw: str | None) -> bool:
    return (raw or "").strip().lower() in {"1", "true", "yes"}


def _handle_pgvector_extension() -> None:
    """Enable pgvector explicitly on PostgreSQL when available, or warn clearly when absent."""
    x_args = context.get_x_argument(as_dictionary=True)
    require_pgvector = _parse_bool_flag(
        x_args.get("require_pgvector") or os.getenv("TC_REQUIRE_PGVECTOR")
    )

    if context.is_offline_mode():
        dialect_name = context.get_context().dialect.name
        if dialect_name == "postgresql":
            if require_pgvector:
                op.execute("CREATE EXTENSION IF NOT EXISTS vector")
            else:
                op.execute(
                    "DO $$ BEGIN "
                    "IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'vector') THEN "
                    "CREATE EXTENSION IF NOT EXISTS vector; "
                    "ELSE RAISE WARNING 'pgvector extension not available on server; "
                    "skipping vector setup (no vector columns in Phase 2A.1).'; "
                    "END IF; END $$"
                )
        return

    bind = op.get_bind()
    dialect_name = bind.dialect.name
    if dialect_name != "postgresql":
        message = (
            f"Skipping PostgreSQL pgvector extension check on dialect '{dialect_name}'. "
            "SQLite execution does not test PostgreSQL or pgvector."
        )
        logger.warning(message)
        warnings.warn(message, UserWarning, stacklevel=2)
        return

    available = bind.execute(
        sa.text("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")
    ).scalar()
    if available:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        return

    missing_msg = (
        "pgvector extension is not installed or unavailable on target PostgreSQL server "
        "(pg_available_extensions has no 'vector' entry). Phase 2A.1 tables do not yet require "
        "vector columns; install pgvector >= 0.8.7 before RAG Phase 2A.2."
    )
    if require_pgvector:
        raise RuntimeError(missing_msg)
    logger.warning(missing_msg)
    warnings.warn(missing_msg, UserWarning, stacklevel=2)


def _assert_safe_downgrade() -> None:
    """Block silent data loss on populated tables unless explicitly overridden."""
    if context.is_offline_mode():
        return

    x_args = context.get_x_argument(as_dictionary=True)
    allow_destructive = _parse_bool_flag(x_args.get("allow_destructive_downgrade"))
    if allow_destructive:
        return

    bind = op.get_bind()
    for table_name in ("component_versions", "audit_events", "synthetic_cases"):
        row_count = bind.execute(sa.text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
        if row_count > 0:
            raise RuntimeError(
                f"Refusing downgrade because '{table_name}' contains {row_count} row(s). "
                "Silent data deletion during downgrade is forbidden; pass "
                "'-x allow_destructive_downgrade=true' only if intentional teardown is required."
            )


def upgrade() -> None:
    """Create initial Phase 2A.1 foundation schema."""
    _handle_pgvector_extension()

    op.create_table(
        "synthetic_cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("synthetic_case_id", sa.String(length=64), nullable=False),
        sa.Column(
            "is_synthetic_only",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("canonical_input_sha256", sa.String(length=64), nullable=False),
        sa.Column("input_schema_version", sa.String(length=64), nullable=False),
        sa.Column("processing_status", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "is_synthetic_only = true",
            name=op.f("ck_synthetic_cases_synthetic_only_required"),
        ),
        sa.CheckConstraint(
            "length(canonical_input_sha256) = 64",
            name=op.f("ck_synthetic_cases_canonical_hash_sha256_len"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_synthetic_cases")),
    )
    op.create_index(
        op.f("ix_synthetic_cases_canonical_input_sha256"),
        "synthetic_cases",
        ["canonical_input_sha256"],
        unique=False,
    )
    op.create_index(
        op.f("ix_synthetic_cases_processing_status"),
        "synthetic_cases",
        ["processing_status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_synthetic_cases_synthetic_case_id"),
        "synthetic_cases",
        ["synthetic_case_id"],
        unique=True,
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_record_id", sa.Uuid(), nullable=True),
        sa.Column("synthetic_case_id", sa.String(length=64), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column(
            "event_timestamp",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("input_hash", sa.String(length=64), nullable=False),
        sa.Column("output_hash", sa.String(length=64), nullable=True),
        sa.Column("ruleset_version", sa.String(length=64), nullable=True),
        sa.Column("evidence_corpus_version", sa.String(length=64), nullable=True),
        sa.Column("model_identifier", sa.String(length=128), nullable=True),
        sa.Column("model_revision", sa.String(length=128), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=True),
        sa.Column("verifier_version", sa.String(length=64), nullable=True),
        sa.Column("verification_status", sa.String(length=64), nullable=True),
        sa.Column(
            "human_review_status",
            sa.String(length=64),
            server_default="pending_clinician_review",
            nullable=False,
        ),
        sa.Column("structured_metadata", _JSON_METADATA_TYPE, nullable=False),
        sa.CheckConstraint(
            "length(input_hash) = 64",
            name=op.f("ck_audit_events_input_hash_sha256_len"),
        ),
        sa.CheckConstraint(
            "output_hash IS NULL OR length(output_hash) = 64",
            name=op.f("ck_audit_events_output_hash_sha256_len"),
        ),
        sa.ForeignKeyConstraint(
            ["case_record_id"],
            ["synthetic_cases.id"],
            name=op.f("fk_audit_events_case_record_id_synthetic_cases"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_events")),
    )
    op.create_index(
        op.f("ix_audit_events_case_record_id"),
        "audit_events",
        ["case_record_id"],
        unique=False,
    )
    op.create_index(
        "ix_audit_events_case_record_id_event_ts",
        "audit_events",
        ["case_record_id", "event_timestamp"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_event_timestamp"),
        "audit_events",
        ["event_timestamp"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_event_type"),
        "audit_events",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_input_hash"),
        "audit_events",
        ["input_hash"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_synthetic_case_id"),
        "audit_events",
        ["synthetic_case_id"],
        unique=False,
    )

    op.create_table(
        "component_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("component_type", sa.String(length=64), nullable=False),
        sa.Column("component_identifier", sa.String(length=128), nullable=False),
        sa.Column("version_identifier", sa.String(length=64), nullable=False),
        sa.Column("revision_or_checksum", sa.String(length=128), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("structured_metadata", _JSON_METADATA_TYPE, nullable=False),
        sa.CheckConstraint(
            "component_type IN ('ruleset', 'evidence_corpus', 'model', 'prompt', "
            "'verifier', 'input_schema', 'output_schema')",
            name=op.f("ck_component_versions_valid_component_type"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_component_versions")),
        sa.UniqueConstraint(
            "component_type",
            "component_identifier",
            "version_identifier",
            name="type_identifier_version",
        ),
    )
    op.create_index(
        op.f("ix_component_versions_component_identifier"),
        "component_versions",
        ["component_identifier"],
        unique=False,
    )
    op.create_index(
        op.f("ix_component_versions_component_type"),
        "component_versions",
        ["component_type"],
        unique=False,
    )


def downgrade() -> None:
    """Revert Phase 2A.1 schema safely without dropping pgvector extension."""
    _assert_safe_downgrade()

    op.drop_index(op.f("ix_component_versions_component_type"), table_name="component_versions")
    op.drop_index(
        op.f("ix_component_versions_component_identifier"),
        table_name="component_versions",
    )
    op.drop_table("component_versions")

    op.drop_index(op.f("ix_audit_events_synthetic_case_id"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_input_hash"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_event_type"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_event_timestamp"), table_name="audit_events")
    op.drop_index("ix_audit_events_case_record_id_event_ts", table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_case_record_id"), table_name="audit_events")
    op.drop_table("audit_events")

    op.drop_index(op.f("ix_synthetic_cases_synthetic_case_id"), table_name="synthetic_cases")
    op.drop_index(op.f("ix_synthetic_cases_processing_status"), table_name="synthetic_cases")
    op.drop_index(op.f("ix_synthetic_cases_canonical_input_sha256"), table_name="synthetic_cases")
    op.drop_table("synthetic_cases")
