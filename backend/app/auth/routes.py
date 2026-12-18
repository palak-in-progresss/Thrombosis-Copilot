"""FastAPI routes for operator login, session status inspection, and logout."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import (
    AuthenticatedSessionContext,
    get_optional_authenticated_session,
    require_authenticated_session,
    require_csrf_protection,
    validate_trusted_request_origin,
)
from app.auth.rate_limit import extract_client_ip, get_login_rate_limiter
from app.auth.schemas import (
    AuthenticatedUserInfo,
    AuthSessionResponse,
    AuthSessionStatusResponse,
    LoginRequest,
    LogoutResponse,
)
from app.auth.service import (
    AuthenticationError,
    authenticate_user_and_create_session,
    ensure_utc,
    record_auth_audit_event,
    revoke_session,
)
from app.config import Settings, get_settings
from app.db.session import commit_session_fail_closed, get_db_session

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
_logger = logging.getLogger("thrombosis_copilot")


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.auth_session_cookie_name,
        path="/",
        secure=settings.auth_session_cookie_secure,
        httponly=True,
        samesite=settings.auth_session_cookie_samesite,
    )


def _require_json_content_type(request: Request) -> None:
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type must be application/json.",
        )


def _require_trusted_login_origin(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> None:
    validate_trusted_request_origin(request, settings=settings)


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Authenticate authorized demo operator and create HttpOnly server-side session",
    dependencies=[
        Depends(_require_json_content_type),
        Depends(_require_trusted_login_origin),
    ],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> AuthSessionResponse:
    """Verify Argon2id credentials with bounded multi-key throttling and issue opaque session cookie."""

    client_ip = extract_client_ip(
        request,
        trust_proxy_headers=settings.auth_trust_proxy_headers,
    )
    limiter = get_login_rate_limiter(request)
    allowed, retry_after = limiter.check_allowed(
        client_ip=client_ip,
        username=payload.username,
        max_attempts=settings.auth_login_rate_limit_max_attempts,
        per_user_max_attempts=settings.auth_login_per_user_max_attempts,
        global_max_attempts=settings.auth_login_global_max_attempts,
        window_seconds=settings.auth_login_rate_limit_window_seconds,
    )
    if not allowed:
        record_auth_audit_event(
            session,
            username_attempted=payload.username,
            event_type="login_rate_limited",
            outcome="failure",
            client_ip=client_ip,
            detail="Login attempt blocked by rate limiter.",
        )
        commit_session_fail_closed(session)
        _logger.warning("Login rate limited for client attempt")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        user, session_row, raw_token, csrf_token = authenticate_user_and_create_session(
            session,
            settings,
            username=payload.username,
            password=payload.password,
            client_ip=client_ip,
            existing_raw_token=request.cookies.get(settings.auth_session_cookie_name),
        )
    except AuthenticationError as exc:
        limiter.record_failure(
            client_ip=client_ip,
            username=payload.username,
            window_seconds=settings.auth_login_rate_limit_window_seconds,
            max_buckets=settings.auth_rate_limit_max_buckets,
        )
        commit_session_fail_closed(session)
        _logger.info("Authentication attempt failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Cookie"},
        ) from exc

    commit_session_fail_closed(session)
    limiter.clear_success(client_ip=client_ip, username=user.username)
    _logger.info("Operator session established (user_id=%s)", user.id)

    max_age_seconds = settings.auth_session_ttl_minutes * 60
    response.set_cookie(
        key=settings.auth_session_cookie_name,
        value=raw_token,
        max_age=max_age_seconds,
        expires=max_age_seconds,
        path="/",
        secure=settings.auth_session_cookie_secure,
        httponly=True,
        samesite=settings.auth_session_cookie_samesite,
    )

    role_val = "admin" if user.role == "admin" else "research_reviewer"
    return AuthSessionResponse(
        authenticated=True,
        user=AuthenticatedUserInfo(
            user_id=user.id,
            username=user.username,
            role=role_val,
        ),
        csrf_token=csrf_token,
        expires_at=ensure_utc(session_row.expires_at),
        research_notice=settings.research_notice,
    )


@router.get(
    "/session",
    response_model=AuthSessionStatusResponse,
    summary="Inspect active session status and retrieve session-bound CSRF token",
)
def get_session_status(
    request: Request,
    response: Response,
    auth_ctx: AuthenticatedSessionContext | None = Depends(get_optional_authenticated_session),
    settings: Settings = Depends(get_settings),
) -> AuthSessionStatusResponse:
    """Return current authentication state without persisting secrets client-side."""
    if auth_ctx is None:
        if settings.auth_session_cookie_name in request.cookies:
            clear_session_cookie(response, settings)
        return AuthSessionStatusResponse(
            authenticated=False,
            user=None,
            csrf_token=None,
            expires_at=None,
            research_notice=settings.research_notice,
        )

    return AuthSessionStatusResponse(
        authenticated=True,
        user=AuthenticatedUserInfo(
            user_id=auth_ctx.user_id,
            username=auth_ctx.username,
            role=auth_ctx.role,
        ),
        csrf_token=auth_ctx.csrf_token,
        expires_at=auth_ctx.expires_at,
        research_notice=settings.research_notice,
    )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Revoke the active server-side session and clear session cookie",
)
def logout(
    request: Request,
    response: Response,
    auth_ctx: AuthenticatedSessionContext = Depends(require_authenticated_session),
    _csrf_ctx: AuthenticatedSessionContext = Depends(require_csrf_protection),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> LogoutResponse:
    """Revoke server-side session token, emit audit event, and clear HttpOnly cookie."""
    client_ip = extract_client_ip(
        request,
        trust_proxy_headers=settings.auth_trust_proxy_headers,
    )
    revoke_session(
        session,
        session_id=auth_ctx.session_id,
        user_id=auth_ctx.user_id,
        username=auth_ctx.username,
        client_ip=client_ip,
    )
    commit_session_fail_closed(session)
    clear_session_cookie(response, settings)
    _logger.info("Operator session revoked (user_id=%s)", auth_ctx.user_id)
    return LogoutResponse(authenticated=False, detail="Signed out.")
