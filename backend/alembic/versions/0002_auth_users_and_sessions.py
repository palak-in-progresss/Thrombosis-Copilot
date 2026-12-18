"""Add authentication tables: users, user_sessions, and auth_audit_events.

Revision ID: 20261218_0002
Revises: 20261217_0001
Create Date: 2026-12-18 22:30:00
"""

from collections.abc import Sequence
import os

from alembic import context, op
import sqlalchemy as sa

revision: str = "20261218_0002"
down_revision: str | Sequence[str] | None = "20261217_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _parse_bool_flag(raw: str | None) -> bool:
    return (raw or "").strip().lower() in {"1", "true", "yes"}


def _assert_safe_downgrade() -> None:
    """Block silent data loss on populated authentication tables unless explicitly overridden."""
    if context.is_offline_mode():
        return

    x_args = context.get_x_argument(as_dictionary=True)
    allow_destructive = _parse_bool_flag(
        x_args.get("allow_destructive_downgrade") or os.getenv("TC_ALLOW_DESTRUCTIVE_DOWNGRADE")
    )
    if allow_destructive:
        return

    bind = op.get_bind()
    for table_name in ("auth_audit_events", "user_sessions", "users"):
        row_count = bind.execute(sa.text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
        if row_count > 0:
            raise RuntimeError(
                f"Refusing downgrade because '{table_name}' contains {row_count} row(s). "
                "Silent data deletion during downgrade is forbidden; pass "
                "'-x allow_destructive_downgrade=true' only if intentional teardown is required."
            )


def upgrade() -> None:
    """Create authorized user, opaque session, and minimal auth audit tables."""
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.String(length=32),
            server_default="research_reviewer",
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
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
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("length(trim(username)) >= 3", name=op.f("ck_users_username_min_len")),
        sa.CheckConstraint(
            "role IN ('research_reviewer', 'admin')",
            name=op.f("ck_users_valid_user_role"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
    )
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("session_token_hash", sa.String(length=64), nullable=False),
        sa.Column("csrf_nonce", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "length(session_token_hash) = 64",
            name=op.f("ck_user_sessions_session_token_hash_sha256_len"),
        ),
        sa.CheckConstraint(
            "length(csrf_nonce) >= 16",
            name=op.f("ck_user_sessions_csrf_nonce_min_len"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_sessions")),
    )
    op.create_index(op.f("ix_user_sessions_expires_at"), "user_sessions", ["expires_at"], unique=False)
    op.create_index(
        op.f("ix_user_sessions_session_token_hash"),
        "user_sessions",
        ["session_token_hash"],
        unique=True,
    )
    op.create_index(op.f("ix_user_sessions_user_id"), "user_sessions", ["user_id"], unique=False)
    op.create_index(
        "ix_user_sessions_user_id_expires_at",
        "user_sessions",
        ["user_id", "expires_at"],
        unique=False,
    )

    op.create_table(
        "auth_audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("username_attempted", sa.String(length=64), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("client_ip_hash", sa.String(length=64), nullable=True),
        sa.Column("detail", sa.String(length=255), nullable=False),
        sa.Column(
            "event_timestamp",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "outcome IN ('success', 'failure')",
            name=op.f("ck_auth_audit_events_valid_auth_outcome"),
        ),
        sa.CheckConstraint(
            "client_ip_hash IS NULL OR length(client_ip_hash) = 64",
            name=op.f("ck_auth_audit_events_client_ip_hash_sha256_len"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_auth_audit_events_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_audit_events")),
    )
    op.create_index(
        op.f("ix_auth_audit_events_event_timestamp"),
        "auth_audit_events",
        ["event_timestamp"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_event_type"),
        "auth_audit_events",
        ["event_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_user_id"),
        "auth_audit_events",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_audit_events_username_attempted"),
        "auth_audit_events",
        ["username_attempted"],
        unique=False,
    )


def downgrade() -> None:
    """Revert authentication tables safely without touching clinical evaluation tables."""
    _assert_safe_downgrade()

    op.drop_index(op.f("ix_auth_audit_events_username_attempted"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_user_id"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_event_type"), table_name="auth_audit_events")
    op.drop_index(op.f("ix_auth_audit_events_event_timestamp"), table_name="auth_audit_events")
    op.drop_table("auth_audit_events")

    op.drop_index("ix_user_sessions_user_id_expires_at", table_name="user_sessions")
    op.drop_index(op.f("ix_user_sessions_user_id"), table_name="user_sessions")
    op.drop_index(op.f("ix_user_sessions_session_token_hash"), table_name="user_sessions")
    op.drop_index(op.f("ix_user_sessions_expires_at"), table_name="user_sessions")
    op.drop_table("user_sessions")

    op.drop_index(op.f("ix_users_username"), table_name="users")
    op.drop_table("users")
