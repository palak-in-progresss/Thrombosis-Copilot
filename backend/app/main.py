"""FastAPI application entry point for Thrombosis Copilot."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.cases import router as cases_router
from app.api.health import router as system_router
from app.config import get_settings
from app.db.session import DatabaseUnavailableError, reset_database_state
from app.logging_config import configure_logging


@asynccontextmanager
async def _lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown cleanly without eager DB connections."""
    settings = get_settings()
    logger = configure_logging(settings)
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

    application.include_router(system_router)
    application.include_router(cases_router)
    return application


app = create_app()
