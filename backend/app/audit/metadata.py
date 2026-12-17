"""Deterministic audit metadata and canonical hashing helpers."""

from datetime import UTC, datetime
import hashlib
import json
from typing import Any

from app.schemas.case import (
    CaseAuditMetadata,
    MissingUnknownSummary,
    MockRetrievalResult,
    MockRulesResult,
    ProcessingStatus,
    ScopeStatus,
    SyntheticCaseRequest,
)


def canonical_sha256(payload: Any) -> str:
    """Compute a deterministic SHA-256 hex digest from canonical JSON serialization."""
    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        default=str,
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_case_audit_metadata(
    *,
    request: SyntheticCaseRequest,
    app_version: str,
    processing_status: ProcessingStatus,
    scope_status: ScopeStatus,
    scope_reasons: list[str],
    missing_unknown_summary: MissingUnknownSummary,
    mock_rules: MockRulesResult,
    mock_retrieval: MockRetrievalResult,
    human_review_status: str,
    research_notice: str,
    request_timestamp: datetime | None = None,
) -> CaseAuditMetadata:
    """Generate non-PHI audit metadata with deterministic input and response hashes."""
    timestamp = request_timestamp or datetime.now(UTC)

    # Hash the canonical JSON representation of the request payload.
    # Normalize per-case default timestamps out only if caller relies on server-default recorded_at?
    # Wait: if the caller explicitly supplies recorded_at or calls model_dump(mode="json") on the same object,
    # keeping request.model_dump(mode="json") hashes the exact validated request snapshot faithfully.
    # Let's hash request.model_dump(mode="json") for exact request snapshot fidelity!
    input_snapshot_hash = canonical_sha256(request.model_dump(mode="json"))

    deterministic_response_payload = {
        "case_id": request.synthetic_case_id,
        "input_snapshot_hash": input_snapshot_hash,
        "processing_status": processing_status.value,
        "scope_status": scope_status.value,
        "scope_reasons": scope_reasons,
        "missing_unknown_summary": missing_unknown_summary.model_dump(mode="json"),
        "mock_rules": mock_rules.model_dump(mode="json"),
        "mock_retrieval": mock_retrieval.model_dump(mode="json"),
        "human_review_status": human_review_status,
        "treatment_recommendation_emitted": False,
        "research_notice": research_notice,
        "schema_version": request.schema_version,
        "app_version": app_version,
        "rules_version_placeholder": mock_rules.rules_version,
        "retrieval_version_placeholder": mock_retrieval.retrieval_version,
    }
    response_hash = canonical_sha256(deterministic_response_payload)

    return CaseAuditMetadata(
        synthetic_case_id=request.synthetic_case_id,
        request_timestamp=timestamp,
        input_snapshot_hash=input_snapshot_hash,
        schema_version=request.schema_version,
        app_version=app_version,
        rules_version_placeholder=mock_rules.rules_version,
        retrieval_version_placeholder=mock_retrieval.retrieval_version,
        response_hash=response_hash,
        processing_status=processing_status,
        raw_payload_logged=False,
    )
