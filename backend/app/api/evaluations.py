"""Stage B persisted synthetic-case evaluation and audit reconstruction API routes (Step B2)."""

from datetime import datetime
from typing import Annotated, Literal
import uuid

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.audit.service import AppendOnlyAuditService
from app.auth.dependencies import require_authenticated_session, require_csrf_protection
from app.config import Settings, get_settings
from app.db.session import commit_session_fail_closed, get_db_session
from app.llm.contracts import LLMResponse
from app.orchestration.factory import get_evaluation_orchestrator
from app.orchestration.orchestrator import (
    CaseEvaluationOrchestrator,
    ComponentStatusSummary,
    PipelineDisposition,
)
from app.rag.contracts import RetrievalResult
from app.rules.contracts import RuleExecutionResult
from app.schemas.case import MissingUnknownSummary, ScopeStatus, SyntheticCaseRequest
from app.schemas.evaluation import NonEmptyStr
from app.schemas.reconstruction import (
    CaseAuditHistoryResponse,
    PersistedCaseResponse,
    ReconstructedEvaluationResponse,
)
from app.schemas.versions import PipelineVersionManifest
from app.verification.contracts import VerificationBatchResult

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluations"])
cases_audit_router = APIRouter(prefix="/api/v1/cases", tags=["cases-audit"])

_audit_service = AppendOnlyAuditService()

SyntheticCaseIdPath = Annotated[
    str,
    Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]{1,64}$"),
]


class OrchestratedEvaluationResponse(BaseModel):
    """Persisted non-clinical orchestrated evaluation response preserving component states and hashes."""

    model_config = ConfigDict(extra="forbid")

    audit_event_id: uuid.UUID
    case_record_id: uuid.UUID
    event_type: NonEmptyStr
    event_timestamp: datetime
    case_id: NonEmptyStr
    disposition: PipelineDisposition
    disposition_reasons: list[str]
    scope_status: ScopeStatus
    scope_reasons: list[str]
    missing_unknown_summary: MissingUnknownSummary
    unknown_fields_preserved: list[str]
    not_applicable_fields_preserved: list[str]
    unlisted_cited_chunk_ids: list[str]
    rules_result: RuleExecutionResult
    retrieval_result: RetrievalResult
    llm_response: LLMResponse
    verification_result: VerificationBatchResult
    component_statuses: ComponentStatusSummary
    versions: PipelineVersionManifest
    input_hash: NonEmptyStr
    output_hash: NonEmptyStr
    persistence_status: Literal["persisted"] = "persisted"
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    human_review_status: Literal["pending_clinician_review"] = "pending_clinician_review"
    research_notice: NonEmptyStr
    mock_pipeline_notice: NonEmptyStr


@router.post(
    "",
    response_model=OrchestratedEvaluationResponse,
    summary="Evaluate synthetic case through Stage B safety-gated orchestrator and persist audit trail",
    dependencies=[
        Depends(require_authenticated_session),
        Depends(require_csrf_protection),
    ],
)
def evaluate_orchestrated_case(
    request: SyntheticCaseRequest,
    session: Session = Depends(get_db_session),
    orchestrator: CaseEvaluationOrchestrator = Depends(get_evaluation_orchestrator),
    settings: Settings = Depends(get_settings),
) -> OrchestratedEvaluationResponse:
    """Run safety-gated non-clinical orchestration and atomically persist case, versions, and audit event."""
    package = orchestrator.evaluate(request)
    res = package.result
    bundle = package.audit_bundle

    case_record, audit_record, _ = _audit_service.persist_orchestrated_evaluation(
        session, bundle
    )
    commit_session_fail_closed(session)

    return OrchestratedEvaluationResponse(
        audit_event_id=audit_record.id,
        case_record_id=case_record.id,
        event_type=audit_record.event_type,
        event_timestamp=audit_record.event_timestamp,
        case_id=res.case_id,
        disposition=res.disposition,
        disposition_reasons=res.disposition_reasons,
        scope_status=res.scope_status,
        scope_reasons=res.scope_reasons,
        missing_unknown_summary=res.missing_unknown_summary,
        unknown_fields_preserved=res.unknown_fields_preserved,
        not_applicable_fields_preserved=res.not_applicable_fields_preserved,
        unlisted_cited_chunk_ids=res.unlisted_cited_chunk_ids,
        rules_result=res.rules_result,
        retrieval_result=res.retrieval_result,
        llm_response=res.llm_response,
        verification_result=res.verification_result,
        component_statuses=res.component_statuses,
        versions=res.versions,
        input_hash=bundle.input_snapshot_hash,
        output_hash=bundle.output_snapshot_hash,
        persistence_status="persisted",
        treatment_recommendation_emitted=False,
        clinical_safety_verified=False,
        human_review_status=res.human_review_status,
        research_notice=settings.research_notice,
        mock_pipeline_notice=(
            "Non-clinical mock pipeline execution persisted to the audit store; "
            "clinical rules, external LLM calls, and clinician approval remain disabled or pending."
        ),
    )


@router.get(
    "/{audit_event_id}",
    response_model=ReconstructedEvaluationResponse,
    summary="Reconstruct a persisted historical evaluation strictly from stored audit records",
    dependencies=[Depends(require_authenticated_session)],
)
def get_reconstructed_evaluation(
    audit_event_id: uuid.UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> ReconstructedEvaluationResponse:
    """Reconstruct evaluation state and verify input, output, allowlist, and version integrity."""
    return _audit_service.reconstruct_evaluation(
        session,
        audit_event_id,
        research_notice=settings.research_notice,
    )


@cases_audit_router.get(
    "/{synthetic_case_id}",
    response_model=PersistedCaseResponse,
    summary="Retrieve persisted synthetic case metadata and linked audit summary",
    dependencies=[Depends(require_authenticated_session)],
)
def get_persisted_case(
    synthetic_case_id: SyntheticCaseIdPath,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PersistedCaseResponse:
    """Return stored synthetic case metadata without mutating records or exposing PHI."""
    return _audit_service.get_case_summary(
        session,
        synthetic_case_id,
        research_notice=settings.research_notice,
    )


@cases_audit_router.get(
    "/{synthetic_case_id}/audit",
    response_model=CaseAuditHistoryResponse,
    summary="Reconstruct and verify complete chronological audit history for a synthetic case",
    dependencies=[Depends(require_authenticated_session)],
)
def get_persisted_case_audit_history(
    synthetic_case_id: SyntheticCaseIdPath,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> CaseAuditHistoryResponse:
    """Reconstruct and cryptographically verify every historical audit event for a case."""
    return _audit_service.reconstruct_case_audit_history(
        session,
        synthetic_case_id,
        research_notice=settings.research_notice,
    )
