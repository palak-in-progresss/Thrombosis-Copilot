"""Pydantic v2 API response schemas for Step B2 persisted evaluations and audit reconstruction."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.audit.allowlist import AllowlistedEvaluationSnapshot
from app.models.version import ComponentType
from app.schemas.evaluation import NonEmptyStr


class RegisteredComponentVersionSummary(BaseModel):
    """Persisted `component_versions` row reference verified during audit reconstruction."""

    model_config = ConfigDict(extra="forbid")

    version_record_id: uuid.UUID
    component_type: ComponentType
    component_identifier: NonEmptyStr
    version_identifier: NonEmptyStr
    revision_or_checksum: str | None = None


class ReconstructedEvaluationResponse(BaseModel):
    """Read-only response reconstructed strictly from PostgreSQL audit records."""

    model_config = ConfigDict(extra="forbid")

    audit_event_id: uuid.UUID
    case_record_id: uuid.UUID
    synthetic_case_id: NonEmptyStr
    event_type: NonEmptyStr
    event_timestamp: datetime
    input_hash: NonEmptyStr
    output_hash: NonEmptyStr
    verification_status: str | None = None
    human_review_status: NonEmptyStr
    integrity_verified: Literal[True] = True
    reconstructed_from: Literal["persisted_audit_snapshot"] = "persisted_audit_snapshot"
    reconstructed_without_reexecution: Literal[True] = True
    snapshot: AllowlistedEvaluationSnapshot
    registered_component_versions: list[RegisteredComponentVersionSummary] = Field(
        default_factory=list
    )
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    research_notice: NonEmptyStr


class CaseAuditEventSummary(BaseModel):
    """Summary entry for a persisted audit event belonging to a synthetic case."""

    model_config = ConfigDict(extra="forbid")

    audit_event_id: uuid.UUID
    event_type: NonEmptyStr
    event_timestamp: datetime
    input_hash: NonEmptyStr
    output_hash: NonEmptyStr
    verification_status: str | None = None
    human_review_status: NonEmptyStr


class PersistedCaseResponse(BaseModel):
    """Read-only persisted synthetic case metadata and linked audit summary."""

    model_config = ConfigDict(extra="forbid")

    case_record_id: uuid.UUID
    synthetic_case_id: NonEmptyStr
    is_synthetic_only: Literal[True] = True
    canonical_input_sha256: NonEmptyStr
    input_schema_version: NonEmptyStr
    processing_status: NonEmptyStr
    created_at: datetime
    audit_event_count: int = Field(ge=0)
    latest_audit_event_id: uuid.UUID | None = None
    audit_events: list[CaseAuditEventSummary] = Field(default_factory=list)
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    research_notice: NonEmptyStr


class CaseAuditHistoryResponse(BaseModel):
    """Verified chronological audit reconstruction history for a synthetic case."""

    model_config = ConfigDict(extra="forbid")

    case_record_id: uuid.UUID
    synthetic_case_id: NonEmptyStr
    is_synthetic_only: Literal[True] = True
    canonical_input_sha256: NonEmptyStr
    input_schema_version: NonEmptyStr
    processing_status: NonEmptyStr
    created_at: datetime
    total_events: int = Field(ge=0)
    integrity_verified_all: Literal[True] = True
    reconstructed_without_reexecution: Literal[True] = True
    evaluations: list[ReconstructedEvaluationResponse] = Field(default_factory=list)
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    research_notice: NonEmptyStr
