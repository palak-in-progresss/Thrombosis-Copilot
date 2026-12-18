"""Root, liveness (/health), and database/migration readiness (/ready) API routes."""

from fastapi import APIRouter, Depends, Response, status

from app.auth.dependencies import AuthenticatedSessionContext, get_optional_authenticated_session
from app.config import Settings, get_settings
from app.db.session import check_database_readiness
from app.orchestration.safety import UnsafeConfigurationError, assert_settings_safety_gates
from app.schemas.health import HealthResponse, ReadinessResponse, RootResponse

router = APIRouter(tags=["system"])


def _redacted_readiness_response(
    *,
    ready: bool,
    settings: Settings,
) -> ReadinessResponse:
    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        service=settings.app_name,
        version=settings.app_version,
        environment="redacted",
        database_status="redacted",
        migration_status="redacted",
        pgvector_status="redacted",
        pgvector_version=None,
        current_revision=None,
        expected_head_revision=None,
        detail="Service is ready." if ready else "Service is not ready.",
    )


@router.get("/", response_model=RootResponse, summary="Service overview")
def read_root(settings: Settings = Depends(get_settings)) -> RootResponse:
    """Return basic service metadata and the research-prototype notice."""
    return RootResponse(
        service=settings.app_name,
        version=settings.app_version,
        status="ok",
        notice=settings.research_notice,
    )


@router.get("/health", response_model=HealthResponse, summary="Liveness health check")
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return liveness status independent of database availability."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness check (database connectivity and Alembic head verification)",
)
def readiness_check(
    response: Response,
    auth_ctx: AuthenticatedSessionContext | None = Depends(get_optional_authenticated_session),
    settings: Settings = Depends(get_settings),
) -> ReadinessResponse:
    """Verify runtime safety gates, database connectivity, and Alembic schema revision.

    Anonymous callers receive coarse redacted readiness output when
    TC_EXPOSE_PUBLIC_READINESS_DETAILS is false (default), while authenticated
    operators receive full operational diagnostics.
    """
    include_details = auth_ctx is not None or settings.expose_public_readiness_details

    try:
        assert_settings_safety_gates(settings)
    except UnsafeConfigurationError as exc:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        if not include_details:
            return _redacted_readiness_response(ready=False, settings=settings)
        return ReadinessResponse(
            status="not_ready",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.environment,
            database_status="skipped",
            migration_status="skipped",
            pgvector_status="skipped",
            pgvector_version=None,
            current_revision=None,
            expected_head_revision=None,
            detail=str(exc),
        )

    probe = check_database_readiness(settings=settings)
    is_ready = bool(probe["ready"])
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    if not include_details:
        return _redacted_readiness_response(ready=is_ready, settings=settings)

    return ReadinessResponse(
        status="ready" if is_ready else "not_ready",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        database_status=probe["database_status"],
        migration_status=probe["migration_status"],
        pgvector_status=probe.get("pgvector_status", "skipped"),
        pgvector_version=probe.get("pgvector_version"),
        current_revision=probe["current_revision"],
        expected_head_revision=probe["expected_head_revision"],
        detail=probe["detail"],
    )
