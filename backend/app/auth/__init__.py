"""Authentication, opaque session, CSRF, rate-limiting, and provisioning package."""

from app.auth.dependencies import (
    AuthenticatedSessionContext,
    get_optional_authenticated_session,
    require_authenticated_session,
    require_csrf_protection,
)
from app.auth.passwords import hash_password, normalize_username, validate_password_strength, verify_password
from app.auth.rate_limit import LoginRateLimiter, extract_client_ip, get_login_rate_limiter
from app.auth.routes import router

__all__ = [
    "AuthenticatedSessionContext",
    "LoginRateLimiter",
    "extract_client_ip",
    "get_login_rate_limiter",
    "get_optional_authenticated_session",
    "hash_password",
    "normalize_username",
    "require_authenticated_session",
    "require_csrf_protection",
    "router",
    "validate_password_strength",
    "verify_password",
]
