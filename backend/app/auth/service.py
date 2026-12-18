"""Core server-side opaque session, CSRF derivation, user provisioning, and auth audit service."""

from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import re
import secrets
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth.passwords import (
    PasswordPolicyError,
    hash_password,
    normalize_username,
    validate_password_strength,
    verify_dummy_password,
    verify_password,
)
from app.config import Settings
from app.models.auth import AuthAuditEventRecord, UserRecord, UserSessionRecord

_SENSITIVE_DETAIL_RE = re.compile(
    r"(?:\$argon2[a-z0-9$=,/+-]+|password\s*=|token\s*=|secret\s*=|[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/:@]+:[^\s/@]+@)",
    re.IGNORECASE,
)


class AuthenticationError(Exception):
    """Raised when credentials or session verification fail."""


class UserProvisioningError(ValueError):
    """Raised when safe initial-user provisioning fails."""


def ensure_utc(dt: datetime) -> datetime:
    """Normalize SQLite naive datetimes and timezone-aware PostgreSQL datetimes to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def generate_opaque_session_token() -> str:
    """Generate a high-entropy URL-safe opaque session token."""
    return secrets.token_urlsafe(32)


def generate_csrf_nonce() -> str:
    """Generate a high-entropy per-session CSRF derivation nonce."""
    return secrets.token_urlsafe(24)


def hash_session_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of an opaque session token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_client_ip(client_ip: str | None) -> str | None:
    """Hash client IP before storing in authentication audit logs."""
    if not client_ip or not client_ip.strip():
        return None
    return hashlib.sha256(client_ip.strip().encode("utf-8")).hexdigest()


def derive_csrf_token(raw_session_token: str, csrf_nonce: str) -> str:
    """Derive a per-session CSRF token without storing the usable CSRF secret in the database."""
    return hmac.new(
        raw_session_token.encode("utf-8"),
        csrf_nonce.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def purge_stale_sessions(
    session: Session,
    *,
    grace_seconds: int = 3600,
    max_rows: int = 100,
) -> int:
    """Delete up to max_rows expired or revoked sessions safely without touching active sessions or audit history."""
    if max_rows <= 0:
        return 0
    cutoff = datetime.now(UTC) - timedelta(seconds=max(0, grace_seconds))
    stale_ids = list(
        session.scalars(
            select(UserSessionRecord.id)
            .where(
                (UserSessionRecord.expires_at <= cutoff)
                | (
                    UserSessionRecord.revoked_at.is_not(None)
                    & (UserSessionRecord.revoked_at <= cutoff)
                )
            )
            .order_by(UserSessionRecord.expires_at.asc())
            .limit(max_rows)
        ).all()
    )
    if not stale_ids:
        return 0
    result = session.execute(
        delete(UserSessionRecord).where(UserSessionRecord.id.in_(stale_ids))
    )
    session.flush()
    return int(result.rowcount or len(stale_ids))
def _sanitize_audit_detail(detail: str) -> str:
    cleaned = " ".join(detail.strip().split())
    if _SENSITIVE_DETAIL_RE.search(cleaned):
        return "Authentication event recorded (sensitive detail redacted)."
    return cleaned[:255] if cleaned else "Authentication event recorded."


def revoke_user_active_sessions(
    session: Session,
    *,
    user_id: uuid.UUID,
    now_utc: datetime | None = None,
) -> int:
    """Revoke every active non-revoked session belonging to user_id."""
    ts = now_utc or datetime.now(UTC)
    active_sessions = list(
        session.scalars(
            select(UserSessionRecord).where(
                UserSessionRecord.user_id == user_id,
                UserSessionRecord.revoked_at.is_(None),
            )
        ).all()
    )
    for sess in active_sessions:
        sess.revoked_at = ts
    if active_sessions:
        session.flush()
    return len(active_sessions)


def record_auth_audit_event(
    session: Session,
    *,
    event_type: str,
    outcome: str,
    detail: str,
    user_id: uuid.UUID | None = None,
    username_attempted: str | None = None,
    client_ip: str | None = None,
) -> AuthAuditEventRecord:
    """Persist a sanitized, append-only authentication audit event."""
    safe_username: str | None = None
    if username_attempted is not None:
        trimmed = username_attempted.strip().lower()[:64]
        safe_username = trimmed or None

    record = AuthAuditEventRecord(
        user_id=user_id,
        username_attempted=safe_username,
        event_type=event_type[:64],
        outcome=outcome if outcome in {"success", "failure"} else "failure",
        client_ip_hash=hash_client_ip(client_ip),
        detail=_sanitize_audit_detail(detail),
    )
    session.add(record)
    session.flush()
    return record


def provision_user(
    session: Session,
    *,
    username: str,
    password: str,
    role: str = "research_reviewer",
    update_existing_password: bool = False,
) -> tuple[UserRecord, str]:
    """Create or safely rotate password for an authorized demo user (no public self-signup)."""
    try:
        clean_username = normalize_username(username)
        validate_password_strength(password)
    except PasswordPolicyError as exc:
        raise UserProvisioningError(str(exc)) from exc

    if role not in {"research_reviewer", "admin"}:
        raise UserProvisioningError("Role must be 'research_reviewer' or 'admin'.")

    password_digest = hash_password(password)
    existing = session.execute(
        select(UserRecord).where(UserRecord.username == clean_username)
    ).scalar_one_or_none()

    if existing is not None:
        if not update_existing_password:
            raise UserProvisioningError(
                f"User '{clean_username}' already exists. Pass --update-password to rotate credentials."
            )
        existing.password_hash = password_digest
        existing.role = role
        existing.is_active = True
        now_utc = datetime.now(UTC)
        existing.updated_at = now_utc
        revoked_count = revoke_user_active_sessions(
            session,
            user_id=existing.id,
            now_utc=now_utc,
        )
        session.flush()
        record_auth_audit_event(
            session,
            user_id=existing.id,
            username_attempted=clean_username,
            event_type="user_credentials_updated",
            outcome="success",
            detail=(
                f"Authorized account '{clean_username}' password updated via provisioning CLI "
                f"(revoked {revoked_count} active session(s))."
            ),
        )
        return existing, "updated"

    user = UserRecord(
        username=clean_username,
        password_hash=password_digest,
        role=role,
        is_active=True,
    )
    session.add(user)
    session.flush()
    record_auth_audit_event(
        session,
        user_id=user.id,
        username_attempted=clean_username,
        event_type="user_provisioned",
        outcome="success",
        detail=f"Authorized account '{clean_username}' provisioned with role '{role}'.",
    )
    return user, "created"


def authenticate_user_and_create_session(
    session: Session,
    settings: Settings,
    *,
    username: str,
    password: str,
    client_ip: str | None = None,
    existing_raw_token: str | None = None,
) -> tuple[UserRecord, UserSessionRecord, str, str]:
    """Verify credentials with Argon2id, rotate session (preventing fixation), and audit outcome."""
    cleaned_input = username.strip().lower()[:64]
    user: UserRecord | None = None
    try:
        normalized = normalize_username(username)
    except PasswordPolicyError:
        normalized = None

    if normalized is not None:
        user = session.execute(
            select(UserRecord).where(UserRecord.username == normalized)
        ).scalar_one_or_none()

    if user is None or not user.is_active:
        verify_dummy_password(password)
        record_auth_audit_event(
            session,
            user_id=user.id if user is not None else None,
            username_attempted=cleaned_input,
            event_type="login_failed",
            outcome="failure",
            client_ip=client_ip,
            detail="Authentication rejected due to invalid credentials or inactive account.",
        )
        raise AuthenticationError("Invalid username or password.")

    valid, needs_rehash = verify_password(password, user.password_hash)
    if not valid:
        record_auth_audit_event(
            session,
            user_id=user.id,
            username_attempted=user.username,
            event_type="login_failed",
            outcome="failure",
            client_ip=client_ip,
            detail="Authentication rejected due to invalid credentials.",
        )
        raise AuthenticationError("Invalid username or password.")

    now_utc = datetime.now(UTC)
    if needs_rehash:
        user.password_hash = hash_password(password)
    user.last_login_at = now_utc
    user.updated_at = now_utc

    # Prevent session fixation by invalidating any prior cookie-bound session on re-authentication.
    if existing_raw_token and existing_raw_token.strip():
        prior_digest = hash_session_token(existing_raw_token.strip())
        prior_session = session.execute(
            select(UserSessionRecord).where(UserSessionRecord.session_token_hash == prior_digest)
        ).scalar_one_or_none()
        if prior_session is not None and prior_session.revoked_at is None:
            prior_session.revoked_at = now_utc

    # Bounded opportunistic cleanup of expired/revoked sessions beyond 1-hour grace window.
    purge_stale_sessions(session, grace_seconds=3600, max_rows=50)

    raw_token = generate_opaque_session_token()
    csrf_nonce = generate_csrf_nonce()
    expires_at = now_utc + timedelta(minutes=settings.auth_session_ttl_minutes)

    session_row = UserSessionRecord(
        user_id=user.id,
        session_token_hash=hash_session_token(raw_token),
        csrf_nonce=csrf_nonce,
        expires_at=expires_at,
        last_seen_at=now_utc,
        revoked_at=None,
    )
    session.add(session_row)
    session.flush()

    record_auth_audit_event(
        session,
        user_id=user.id,
        username_attempted=user.username,
        event_type="login_succeeded",
        outcome="success",
        client_ip=client_ip,
        detail="Opaque session created after credential verification.",
    )

    csrf_token = derive_csrf_token(raw_token, csrf_nonce)
    return user, session_row, raw_token, csrf_token


def validate_session_token(
    session: Session,
    raw_token: str | None,
) -> tuple[UserRecord, UserSessionRecord, str] | None:
    """Validate an opaque cookie token against active, non-expired server sessions."""
    if not raw_token or not isinstance(raw_token, str):
        return None
    stripped = raw_token.strip()
    if len(stripped) < 16 or len(stripped) > 256:
        return None

    token_digest = hash_session_token(stripped)
    row = session.execute(
        select(UserSessionRecord, UserRecord)
        .join(UserRecord, UserSessionRecord.user_id == UserRecord.id)
        .where(UserSessionRecord.session_token_hash == token_digest)
    ).one_or_none()
    if row is None:
        return None

    session_row, user = row
    if not user.is_active or session_row.revoked_at is not None:
        return None

    now_utc = datetime.now(UTC)
    if now_utc >= ensure_utc(session_row.expires_at):
        return None

    session_row.last_seen_at = now_utc
    session.flush()
    csrf_token = derive_csrf_token(stripped, session_row.csrf_nonce)
    return user, session_row, csrf_token


def revoke_session(
    session: Session,
    *,
    session_id: uuid.UUID,
    user_id: uuid.UUID,
    username: str,
    client_ip: str | None = None,
) -> None:
    """Revoke an existing server-side session and record append-only logout audit event."""
    session_row = session.execute(
        select(UserSessionRecord).where(UserSessionRecord.id == session_id)
    ).scalar_one_or_none()
    if session_row is not None and session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(UTC)
        session.flush()

    record_auth_audit_event(
        session,
        user_id=user_id,
        username_attempted=username,
        event_type="logout_succeeded",
        outcome="success",
        client_ip=client_ip,
        detail="Session revoked by operator sign-out.",
    )
