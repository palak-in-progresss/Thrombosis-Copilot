"""Synthetic case walking-skeleton endpoint (non-clinical foundation)."""

from fastapi import APIRouter, Depends

from app.audit import build_case_audit_metadata
from app.auth.dependencies import require_authenticated_session, require_csrf_protection
from app.config import Settings, get_settings
from app.rag import run_mock_retrieval
from app.rules import (
    assess_structural_scope,
    run_mock_rules,
    summarize_missing_and_states,
)
from app.schemas.case import (
    SyntheticCaseEvaluationResponse,
    SyntheticCaseRequest,
)

router = APIRouter(prefix="/api/v1/cases", tags=["cases"])


@router.post(
    "/evaluate",
    response_model=SyntheticCaseEvaluationResponse,
    summary="Evaluate synthetic case through non-clinical walking skeleton",
    dependencies=[
        Depends(require_authenticated_session),
        Depends(require_csrf_protection),
    ],
)
def evaluate_synthetic_case(
    request: SyntheticCaseRequest,
    settings: Settings = Depends(get_settings),
) -> SyntheticCaseEvaluationResponse:
    """Validate synthetic inputs, run placeholder components, and emit audit metadata.

    No clinical eligibility checks, drug-interaction rules, LLM inference, or
    treatment recommendations are executed at this stage.
    """
    missing_summary = summarize_missing_and_states(request)
    scope_status, scope_reasons, processing_status = assess_structural_scope(
        request, missing_summary
    )
    mock_rules = run_mock_rules(request)
    mock_retrieval = run_mock_retrieval(request)
    human_review_status = "pending_clinician_review"

    audit_metadata = build_case_audit_metadata(
        request=request,
        app_version=settings.app_version,
        processing_status=processing_status,
        scope_status=scope_status,
        scope_reasons=scope_reasons,
        missing_unknown_summary=missing_summary,
        mock_rules=mock_rules,
        mock_retrieval=mock_retrieval,
        human_review_status=human_review_status,
        research_notice=settings.research_notice,
    )

    return SyntheticCaseEvaluationResponse(
        case_id=request.synthetic_case_id,
        processing_status=processing_status,
        scope_status=scope_status,
        scope_reasons=scope_reasons,
        missing_unknown_summary=missing_summary,
        mock_rules=mock_rules,
        mock_retrieval=mock_retrieval,
        human_review_status=human_review_status,
        treatment_recommendation_emitted=False,
        research_notice=settings.research_notice,
        audit_metadata=audit_metadata,
    )
