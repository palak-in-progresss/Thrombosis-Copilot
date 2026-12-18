"""FastAPI application entry point for Thrombosis Copilot."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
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
        lifespan=_lifespan,
    )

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
    application.include_router(cases_router)
    application.include_router(cases_audit_router)
    application.include_router(evaluations_router)
    return application


app = create_app()
