"""Explicit test-only authentication dependency override helper for non-auth unit suites.

Never imported or enabled in production application code. Tests covering authentication,
authorization, CSRF, cookies, and rate limiting must NOT use this helper.
"""

from datetime import UTC, datetime, timedelta
import uuid

from fastapi import FastAPI

from app.auth.dependencies import (
    AuthenticatedSessionContext,
    require_authenticated_session,
    require_csrf_protection,
)

TEST_AUTH_CONTEXT = AuthenticatedSessionContext(
    user_id=uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
    username="test_operator",
    role="research_reviewer",
    session_id=uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"),
    csrf_token="test-only-csrf-token",
    expires_at=datetime.now(UTC) + timedelta(hours=8),
)


def apply_test_auth_override(target_app: FastAPI) -> None:
    """Override session and CSRF checks solely inside isolated non-auth unit tests."""
    target_app.dependency_overrides[require_authenticated_session] = lambda: TEST_AUTH_CONTEXT
    target_app.dependency_overrides[require_csrf_protection] = lambda: TEST_AUTH_CONTEXT
