"""FastAPI dependencies enforcing fail-closed server-side sessions, Origin checks, and CSRF verification."""

from contextlib import contextmanager
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
import secrets
from typing import Literal
from urllib.parse import urlsplit
import uuid

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.rate_limit import extract_client_ip, get_auth_audit_throttle
from app.auth.service import (
    ensure_utc,
    record_auth_audit_event,
    validate_session_token,
)
from app.config import Settings, get_settings
from app.db.session import commit_session_fail_closed, get_db_session

_LOCAL_DIRECT_HOSTS = frozenset({"127.0.0.1", "localhost", "testserver"})


@dataclass(frozen=True)
class AuthenticatedSessionContext:
    """Verified server-side user and session metadata for protected handlers."""

    user_id: uuid.UUID
    username: str
    role: Literal["research_reviewer", "admin"]
    session_id: uuid.UUID
    csrf_token: str
    expires_at: datetime


@contextmanager
def _resolve_db_session(request: Request, settings: Settings) -> Iterator[Session]:
    """Yield a transactional DB session using test overrides if present, else get_db_session."""
    override = request.app.dependency_overrides.get(get_db_session)
    dep_result = override() if override is not None else get_db_session(settings=settings)
    if not hasattr(dep_result, "__next__"):
        yield dep_result
        return

    session = next(dep_result)
    try:
        yield session
    except Exception as exc:
        try:
            dep_result.throw(exc)
        except StopIteration:
            pass
        raise
    else:
        try:
            next(dep_result)
        except StopIteration:
            pass
    finally:
        dep_result.close()


def _parse_exact_origin(raw_value: str | None) -> str | None:
    """Parse an Origin or Referer URL strictly into normalized 'scheme://host[:port]', or None."""
    if not raw_value:
        return None
    cleaned = raw_value.strip()
    if not cleaned or cleaned.lower() == "null":
        return None
    parts = urlsplit(cleaned)
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"} or not parts.netloc:
        return None
    if parts.username is not None or parts.password is not None:
        return None
    return f"{scheme}://{parts.netloc.lower()}"


def _trusted_origins_set(request: Request, settings: Settings) -> set[str]:
    """Compute exact allowed browser origins without blindly trusting arbitrary Host/forwarded headers."""
    allowed = set(settings.auth_trusted_origins) | set(settings.cors_allowed_origins)
    if not allowed and request.url.hostname and request.url.hostname.lower() in _LOCAL_DIRECT_HOSTS:
        scheme = request.url.scheme.lower()
        if settings.auth_trust_proxy_headers:
            forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
            if forwarded_proto in {"http", "https"}:
                scheme = forwarded_proto
        allowed.add(f"{scheme}://{request.url.netloc.lower()}")
    return allowed


def validate_trusted_request_origin(request: Request, *, settings: Settings) -> None:
    """Validate browser Origin / Fetch Metadata / Referer strictly against configured trusted origins."""
    sec_fetch_site = request.headers.get("sec-fetch-site")
    normalized_fetch_site = sec_fetch_site.strip().lower() if sec_fetch_site is not None else None
    if normalized_fetch_site == "cross-site":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin verification failed.",
        )

    allowed = _trusted_origins_set(request, settings)
    origin_header = request.headers.get("origin")
    if origin_header is not None:
        normalized_origin = _parse_exact_origin(origin_header)
        if not normalized_origin or normalized_origin not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Origin verification failed.",
            )
        return

    # Browser Fetch Metadata present without Origin on a state-changing request -> reject missing Origin
    # unless a valid trusted Referer matches (or non-browser caller omitted both).
    referer_header = request.headers.get("referer")
    if referer_header is not None:
        parsed_referer = _parse_exact_origin(referer_header)
        if not parsed_referer or parsed_referer not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Origin verification failed.",
            )
        return

    if normalized_fetch_site is not None and normalized_fetch_site not in {"same-origin", "none"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin verification failed.",
        )

    if normalized_fetch_site == "same-origin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin verification failed.",
        )


def get_optional_authenticated_session(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> AuthenticatedSessionContext | None:
    """Return verified session context when a valid cookie exists, or None cleanly."""
    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    if not raw_token or not raw_token.strip():
        return None

    with _resolve_db_session(request, settings) as session:
        validated = validate_session_token(session, raw_token)
        if validated is None:
            return None
        user, session_row, csrf_token = validated
        role_val: Literal["research_reviewer", "admin"] = (
            "admin" if user.role == "admin" else "research_reviewer"
        )
        return AuthenticatedSessionContext(
            user_id=user.id,
            username=user.username,
            role=role_val,
            session_id=session_row.id,
            csrf_token=csrf_token,
            expires_at=ensure_utc(session_row.expires_at),
        )


def require_authenticated_session(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> AuthenticatedSessionContext:
    """Fail-closed dependency requiring an active, valid server-side session cookie."""
    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    if not raw_token or not raw_token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Cookie"},
        )

    with _resolve_db_session(request, settings) as session:
        validated = validate_session_token(session, raw_token)
        if validated is None:
            client_ip = extract_client_ip(
                request, trust_proxy_headers=settings.auth_trust_proxy_headers
            )
            if get_auth_audit_throttle(request).should_record_rejection(client_ip):
                record_auth_audit_event(
                    session,
                    event_type="session_rejected",
                    outcome="failure",
                    client_ip=client_ip,
                    detail="Presented session cookie was invalid, expired, or revoked.",
                )
                commit_session_fail_closed(session)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required.",
                headers={"WWW-Authenticate": "Cookie"},
            )
        user, session_row, csrf_token = validated
        role_val: Literal["research_reviewer", "admin"] = (
            "admin" if user.role == "admin" else "research_reviewer"
        )
        return AuthenticatedSessionContext(
            user_id=user.id,
            username=user.username,
            role=role_val,
            session_id=session_row.id,
            csrf_token=csrf_token,
            expires_at=ensure_utc(session_row.expires_at),
        )


def require_csrf_protection(
    request: Request,
    auth_ctx: AuthenticatedSessionContext = Depends(require_authenticated_session),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedSessionContext:
    """Enforce exact trusted Origin validation and session-bound X-CSRF-Token verification on mutations."""
    try:
        validate_trusted_request_origin(request, settings=settings)
    except HTTPException as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF verification failed.",
        ) from exc

    csrf_header = request.headers.get("x-csrf-token", "").strip()
    if not csrf_header or not secrets.compare_digest(csrf_header, auth_ctx.csrf_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF verification failed.",
        )
    return auth_ctx
