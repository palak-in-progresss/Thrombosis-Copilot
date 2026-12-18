"""FastAPI application entry point for Thrombosis Copilot."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.cases import router as cases_router
from app.api.evaluations import cases_audit_router
from app.api.evaluations import router as evaluations_router
from app.api.health import router as system_router
from app.audit.allowlist import MetadataAllowlistError
from app.audit.errors import (
    AuditIntegrityError,
    AuditRecordNotFoundError,
    AuditValidationError,
    SyntheticCaseConflictError,
    VersionChecksumConflictError,
)
from app.auth.rate_limit import AuthAuditThrottle, LoginRateLimiter
from app.auth.routes import clear_session_cookie
from app.auth.routes import router as auth_router
from app.config import get_settings
from app.db.session import DatabaseUnavailableError, reset_database_state
from app.logging_config import configure_logging
from app.orchestration.safety import UnsafeConfigurationError, assert_settings_safety_gates


@asynccontextmanager
async def _lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown cleanly without eager DB connections."""
    settings = get_settings()
    logger = configure_logging(settings)
    assert_settings_safety_gates(settings)
    logger.info(
        "Thrombosis Copilot API starting (environment=%s, mock_only=%s)",
        settings.environment,
        settings.enable_mock_pipeline_only,
    )
    try:
        yield
    finally:
        reset_database_state()
        logger.info("Thrombosis Copilot API shutdown complete")


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings)
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=settings.research_notice,
        docs_url="/docs" if settings.enable_api_docs else None,
        redoc_url="/redoc" if settings.enable_api_docs else None,
        openapi_url="/openapi.json" if settings.enable_api_docs else None,
        lifespan=_lifespan,
    )
    application.state.login_rate_limiter = LoginRateLimiter(
        max_buckets=settings.auth_rate_limit_max_buckets
    )
    application.state.auth_audit_throttle = AuthAuditThrottle()

    if settings.cors_allowed_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "X-CSRF-Token"],
        )

    @application.middleware("http")
    async def _security_headers_and_cookie_hygiene(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/api/") or path in {"/ready", "/health"}:
            response.headers["Cache-Control"] = "no-store, max-age=0"
            response.headers["Pragma"] = "no-cache"
            if path.startswith("/api/") or path == "/ready":
                existing_vary = response.headers.get("Vary", "")
                vary_parts = [p.strip() for p in existing_vary.split(",") if p.strip()]
                if "Cookie" not in vary_parts:
                    vary_parts.append("Cookie")
                response.headers["Vary"] = ", ".join(vary_parts)

        active_settings = get_settings()
        if (
            response.status_code == 401
            and path != "/api/v1/auth/login"
            and active_settings.auth_session_cookie_name in request.cookies
            and "set-cookie" not in {k.lower() for k in response.headers.keys()}
        ):
            clear_session_cookie(response, active_settings)
        return response

    @application.exception_handler(DatabaseUnavailableError)
    async def _handle_database_unavailable(
        _request: Request,
        _exc: DatabaseUnavailableError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"detail": "Database service is unavailable or not configured."},
        )

    @application.exception_handler(UnsafeConfigurationError)
    async def _handle_unsafe_configuration(
        _request: Request,
        exc: UnsafeConfigurationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"detail": str(exc)},
        )

    @application.exception_handler(SyntheticCaseConflictError)
    async def _handle_synthetic_case_conflict(
        _request: Request,
        _exc: SyntheticCaseConflictError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={
                "detail": "Synthetic case ID already exists with a different canonical input hash."
            },
        )

    @application.exception_handler(VersionChecksumConflictError)
    async def _handle_version_checksum_conflict(
        _request: Request,
        _exc: VersionChecksumConflictError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={
                "detail": "Component version identifier conflicts with an existing registered checksum."
            },
        )

    @application.exception_handler(AuditRecordNotFoundError)
    async def _handle_audit_record_not_found(
        _request: Request,
        _exc: AuditRecordNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": "Requested audit event or synthetic case record was not found."},
        )

    @application.exception_handler(AuditIntegrityError)
    async def _handle_audit_integrity_error(
        _request: Request,
        _exc: AuditIntegrityError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": "Stored audit record failed integrity verification."},
        )

    @application.exception_handler(AuditValidationError)
    async def _handle_audit_validation_error(
        _request: Request,
        _exc: AuditValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": "Audit payload failed structural or allowlist validation."},
        )

    @application.exception_handler(MetadataAllowlistError)
    async def _handle_metadata_allowlist_error(
        _request: Request,
        _exc: MetadataAllowlistError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": "Audit metadata violated the non-PHI allowlist policy."},
        )

    application.include_router(system_router)
    application.include_router(auth_router)
    application.include_router(cases_router)
    application.include_router(cases_audit_router)
    application.include_router(evaluations_router)
    return application


app = create_app()
