"""Pydantic schemas for service metadata, liveness (/health), and readiness (/ready) endpoints."""

from typing import Literal

from pydantic import BaseModel


class RootResponse(BaseModel):
    """Response model for the root service metadata endpoint."""

    service: str
    version: str
    status: str
    notice: str


class HealthResponse(BaseModel):
    """Response model for the DB-independent liveness health check endpoint."""

    status: str
    service: str
    version: str
    environment: str


class ReadinessResponse(BaseModel):
    """Response model for database and migration readiness checks."""

    status: Literal["ready", "not_ready"]
    service: str
    version: str
    environment: str
    database_status: Literal["ok", "unconfigured", "unavailable", "skipped", "redacted"]
    migration_status: Literal["head", "mismatch", "uninitialized", "unknown", "skipped", "redacted"]
    pgvector_status: Literal[
        "ok",
        "missing",
        "unsupported_version",
        "unsupported_dialect",
        "skipped",
        "unknown",
        "redacted",
    ] = "skipped"
    pgvector_version: str | None = None
    current_revision: str | None = None
    expected_head_revision: str | None = None
    detail: str
