"""Strict allowlist validation and canonical output snapshot helpers for Step B2 audit persistence.

Only explicitly allowlisted non-PHI metadata required to verify hashes and reconstruct
historical evaluations is permitted inside `audit_events.structured_metadata`.
Unrestricted request bodies, raw clinical values, secrets, and arbitrary text payloads
are rejected fail-closed before database writes and upon reconstruction.
"""

import json
import re
from typing import TYPE_CHECKING, Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.audit.metadata import canonical_sha256
from app.rag.contracts import RetrievalMethod, RetrievalStatus
from app.rules.contracts import RuleEvaluationStatus, RuleExecutionStatus
from app.schemas.case import (
    SUSPECTED_PHI_MARKERS,
    MissingUnknownSummary,
    ProcessingStatus,
    ScopeStatus,
)
from app.schemas.evaluation import NonEmptyStr
from app.schemas.orchestration import ComponentStatusSummary, PipelineDisposition
from app.schemas.versions import PipelineVersionManifest
from app.verification.contracts import VerificationStatus

if TYPE_CHECKING:
    from app.orchestration.orchestrator import OrchestratedCaseResult

MAX_STRUCTURED_METADATA_BYTES = 65536
_MAX_REASON_LENGTH = 300
_MAX_ID_LENGTH = 128
_MAX_CITATION_LENGTH = 600

BoundedStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=_MAX_REASON_LENGTH),
]
BoundedIdStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=_MAX_ID_LENGTH),
]
BoundedAttributionStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=_MAX_CITATION_LENGTH),
]

FORBIDDEN_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "raw_payload",
        "raw_request",
        "request_body",
        "patient_name",
        "patient_record",
        "real_patient_data",
        "phi",
        "pii",
        "ssn",
        "aadhaar",
        "mrn",
        "dob",
        "date_of_birth",
        "api_key",
        "apikey",
        "authorization",
        "bearer_token",
        "access_token",
        "secret",
        "secret_key",
        "password",
        "token",
        "database_url",
        "tc_database_url",
        "traceback",
        "generated_content",
        "structured_payload",
        "clinical_values",
    }
)

_CREDENTIAL_URI_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/:@]+:[^\s/@]+@")
_TRACEBACK_RE = re.compile(r"traceback\s*\(most recent call last\)", re.IGNORECASE)


class MetadataAllowlistError(ValueError):
    """Raised when structured audit metadata violates the explicit Step B2 allowlist."""


def _bound_text(value: str | None, *, max_length: int = _MAX_REASON_LENGTH) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    if len(cleaned) <= max_length:
        return cleaned
    return f"{cleaned[: max_length - 3]}..."


def validate_no_forbidden_metadata(value: Any, *, path: str = "structured_metadata") -> None:
    """Recursively reject forbidden keys, PHI markers, credential URIs, and tracebacks."""
    if isinstance(value, dict):
        for raw_key, nested in value.items():
            key_str = str(raw_key)
            norm_key = key_str.strip().lower()
            if norm_key in FORBIDDEN_METADATA_KEYS:
                raise MetadataAllowlistError(
                    f"Audit metadata at '{path}' must not include forbidden key '{key_str}'."
                )
            if SUSPECTED_PHI_MARKERS.search(key_str):
                raise MetadataAllowlistError(
                    f"Audit metadata key at '{path}' triggered PHI marker guard."
                )
            validate_no_forbidden_metadata(nested, path=f"{path}.{key_str}")
        return

    if isinstance(value, list):
        for idx, item in enumerate(value):
            validate_no_forbidden_metadata(item, path=f"{path}[{idx}]")
        return

    if isinstance(value, str):
        if SUSPECTED_PHI_MARKERS.search(value):
            raise MetadataAllowlistError(
                f"Audit metadata string at '{path}' triggered PHI marker guard."
            )
        if _CREDENTIAL_URI_RE.search(value):
            raise MetadataAllowlistError(
                f"Audit metadata string at '{path}' must not contain credentialed URIs."
            )
        if _TRACEBACK_RE.search(value):
            raise MetadataAllowlistError(
                f"Audit metadata string at '{path}' must not contain stack tracebacks."
            )


class AllowlistedRuleRecordSummary(BaseModel):
    """Non-clinical per-rule status provenance without raw input values."""

    model_config = ConfigDict(extra="forbid")

    rule_id: BoundedIdStr
    status: RuleEvaluationStatus
    affected_fields: list[BoundedIdStr] = Field(default_factory=list)
    unknown_fields_preserved: list[BoundedIdStr] = Field(default_factory=list)
    not_applicable_fields_preserved: list[BoundedIdStr] = Field(default_factory=list)
    reason: BoundedStr
    error_detail: BoundedStr | None = None


class AllowlistedRulesSummary(BaseModel):
    """Allowlisted deterministic rules execution summary."""

    model_config = ConfigDict(extra="forbid")

    status: RuleExecutionStatus
    ruleset_id: BoundedIdStr
    ruleset_version: BoundedIdStr
    ruleset_checksum: str | None = None
    clinical_approved: bool
    rule_count: int = Field(ge=0)
    clinical_safety_status: Literal[
        "not_evaluated",
        "no_configured_rule_trigger_detected",
        "rules_flagged_issues",
    ]
    rules_executed: bool
    coverage_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    evaluated_rule_ids: list[BoundedIdStr] = Field(default_factory=list)
    not_evaluated_rule_ids: list[BoundedIdStr] = Field(default_factory=list)
    rule_records: list[AllowlistedRuleRecordSummary] = Field(default_factory=list)
    error_message: BoundedStr | None = None


def _meta_bounded_text(
    meta: dict[str, Any],
    key: str,
    *,
    max_length: int = _MAX_REASON_LENGTH,
) -> str | None:
    raw = meta.get(key)
    if not isinstance(raw, str):
        return None
    return _bound_text(raw, max_length=max_length)


def _meta_year(meta: dict[str, Any]) -> int | None:
    raw = meta.get("publication_year")
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    return None


class AllowlistedEvidenceProvenanceItem(BaseModel):
    """Allowlisted evidence citation & licence provenance without unrestricted passage bodies."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: BoundedIdStr
    document_id: BoundedIdStr
    source_id: BoundedIdStr
    document_version: BoundedIdStr
    section_path: BoundedStr | None = None
    page_label: BoundedIdStr | None = None
    content_checksum: str | None = None
    score: float = Field(ge=0.0)
    rank: int = Field(ge=1)
    retrieval_method: RetrievalMethod
    supports_claim_verified: Literal[False] = False
    title: BoundedAttributionStr | None = None
    authors: BoundedStr | None = None
    publication_year: int | None = Field(default=None, ge=1950, le=2100)
    doi: BoundedIdStr | None = None
    source_url: BoundedStr | None = None
    licence: BoundedIdStr | None = None
    licence_url: BoundedStr | None = None
    licence_verification_status: (
        Literal["verified_in_source_record", "pending_human_verification"] | None
    ) = None
    source_inspection_scope: Literal["full_text_reviewed", "abstract_only"] | None = None
    excerpt_type: Literal["derived_summary", "verbatim_excerpt"] | None = None
    modification_status: (
        Literal["modified_derived_summary", "unmodified_verbatim_excerpt"] | None
    ) = None
    modification_notice: BoundedStr | None = None
    citation: BoundedAttributionStr | None = None


class AllowlistedRetrievalProvenance(BaseModel):
    """Allowlisted retrieval status and source provenance summary."""

    model_config = ConfigDict(extra="forbid")

    status: RetrievalStatus
    corpus_version: BoundedIdStr
    retrieval_method: RetrievalMethod
    executed: bool
    total_candidates: int = Field(ge=0)
    items: list[AllowlistedEvidenceProvenanceItem] = Field(default_factory=list)
    incomplete_reason: BoundedStr | None = None
    error_message: BoundedStr | None = None


class AllowlistedLLMOutcome(BaseModel):
    """Allowlisted LLM execution metadata (excludes raw generated prose/payloads)."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["success", "not_configured", "skipped", "failed", "timeout"]
    model_id: BoundedIdStr
    provider_id: BoundedIdStr
    model_revision: BoundedIdStr | None = None
    prompt_version: BoundedIdStr
    structured_output_status: Literal[
        "valid_json_schema",
        "unstructured_text",
        "invalid_json",
        "not_applicable",
        "not_evaluated",
    ]
    cited_chunk_ids: list[BoundedIdStr] = Field(default_factory=list)
    has_malformed_citations: bool = False
    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    latency_ms: float | None = Field(default=None, ge=0.0)
    error_type: BoundedIdStr | None = None
    error_message: BoundedStr | None = None
    raw_text_omitted: Literal[True] = True


class AllowlistedClaimVerificationOutcome(BaseModel):
    """Allowlisted per-claim verification summary."""

    model_config = ConfigDict(extra="forbid")

    claim_id: BoundedIdStr
    evidence_ids: list[BoundedIdStr] = Field(default_factory=list)
    verification_method: BoundedIdStr
    verifier_version: BoundedIdStr
    status: VerificationStatus
    reason: BoundedStr
    limitations: list[BoundedStr] = Field(default_factory=list)
    guarantees_factual_correctness: Literal[False] = False


class AllowlistedVerificationSummary(BaseModel):
    """Allowlisted claim verification summary."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["completed", "partial", "not_configured", "skipped", "failed"]
    verifier_id: BoundedIdStr
    verifier_version: BoundedIdStr
    verification_method: BoundedIdStr
    results: list[AllowlistedClaimVerificationOutcome] = Field(default_factory=list)
    error_message: BoundedStr | None = None


class AllowlistedEvaluationSnapshot(BaseModel):
    """Strict non-PHI allowlisted snapshot stored inside `audit_events.structured_metadata`.

    Every field is derived strictly from canonical `OrchestratedCaseResult` fields
    and version provenance so reconstruction verifies `output_hash` and preserves the
    exact historical disposition without re-running live pipeline components.
    """

    model_config = ConfigDict(extra="forbid")

    snapshot_schema_version: Literal["b2-allowlist-v1"] = "b2-allowlist-v1"
    raw_payload_logged: Literal[False] = False
    case_id: NonEmptyStr
    disposition: PipelineDisposition
    disposition_reasons: list[BoundedStr] = Field(default_factory=list)
    processing_status: ProcessingStatus
    scope_status: ScopeStatus
    scope_reasons: list[BoundedStr] = Field(default_factory=list)
    missing_unknown_summary: MissingUnknownSummary
    unknown_fields_preserved: list[BoundedIdStr] = Field(default_factory=list)
    not_applicable_fields_preserved: list[BoundedIdStr] = Field(default_factory=list)
    unlisted_cited_chunk_ids: list[BoundedIdStr] = Field(default_factory=list)
    component_statuses: ComponentStatusSummary
    rules_summary: AllowlistedRulesSummary
    retrieval_provenance: AllowlistedRetrievalProvenance
    llm_outcome: AllowlistedLLMOutcome
    verification_summary: AllowlistedVerificationSummary
    versions: PipelineVersionManifest
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    human_review_status: Literal["pending_clinician_review"] = "pending_clinician_review"
    research_notice: BoundedStr


def _extract_allowlisted_citations(result: "OrchestratedCaseResult") -> tuple[list[str], bool]:
    payload = result.llm_response.structured_payload
    if not isinstance(payload, dict) or "cited_chunk_ids" not in payload:
        return [], False
    raw_cited = payload["cited_chunk_ids"]
    if not isinstance(raw_cited, list):
        return [], True
    valid: list[str] = []
    malformed = False
    for entry in raw_cited:
        if isinstance(entry, str) and entry.strip():
            valid.append(entry.strip()[:_MAX_ID_LENGTH])
        else:
            malformed = True
    return valid, malformed


def build_allowlisted_snapshot(result: "OrchestratedCaseResult") -> AllowlistedEvaluationSnapshot:
    """Project an `OrchestratedCaseResult` into its canonical allowlisted audit snapshot."""
    cited_ids, has_malformed_citations = _extract_allowlisted_citations(result)
    rules_res = result.rules_result
    retrieval_res = result.retrieval_result
    llm_res = result.llm_response
    verify_res = result.verification_result

    snapshot = AllowlistedEvaluationSnapshot(
        case_id=result.case_id,
        disposition=result.disposition,
        disposition_reasons=[
            reason
            for item in result.disposition_reasons
            if (reason := _bound_text(item)) is not None
        ],
        processing_status=result.processing_status,
        scope_status=result.scope_status,
        scope_reasons=[
            reason for item in result.scope_reasons if (reason := _bound_text(item)) is not None
        ],
        missing_unknown_summary=result.missing_unknown_summary,
        unknown_fields_preserved=list(result.unknown_fields_preserved),
        not_applicable_fields_preserved=list(result.not_applicable_fields_preserved),
        unlisted_cited_chunk_ids=[
            cid[:_MAX_ID_LENGTH] for cid in result.unlisted_cited_chunk_ids if cid.strip()
        ],
        component_statuses=result.component_statuses,
        rules_summary=AllowlistedRulesSummary(
            status=rules_res.status,
            ruleset_id=rules_res.ruleset.ruleset_id,
            ruleset_version=rules_res.ruleset.ruleset_version,
            ruleset_checksum=rules_res.ruleset.checksum,
            clinical_approved=rules_res.ruleset.clinical_approved,
            rule_count=rules_res.ruleset.rule_count,
            clinical_safety_status=rules_res.clinical_safety_status,
            rules_executed=rules_res.rules_executed,
            coverage_ratio=rules_res.coverage_ratio,
            evaluated_rule_ids=list(rules_res.evaluated_rule_ids),
            not_evaluated_rule_ids=list(rules_res.not_evaluated_rule_ids),
            rule_records=[
                AllowlistedRuleRecordSummary(
                    rule_id=rec.rule_id,
                    status=rec.status,
                    affected_fields=list(rec.affected_fields),
                    unknown_fields_preserved=list(rec.unknown_fields_preserved),
                    not_applicable_fields_preserved=list(rec.not_applicable_fields_preserved),
                    reason=_bound_text(rec.reason) or "Rule evaluation recorded.",
                    error_detail=_bound_text(rec.error_detail),
                )
                for rec in rules_res.rule_records
            ],
            error_message=_bound_text(rules_res.error_message),
        ),
        retrieval_provenance=AllowlistedRetrievalProvenance(
            status=retrieval_res.status,
            corpus_version=retrieval_res.corpus_version,
            retrieval_method=retrieval_res.retrieval_method,
            executed=retrieval_res.executed,
            total_candidates=retrieval_res.total_candidates,
            items=[
                AllowlistedEvidenceProvenanceItem(
                    chunk_id=item.chunk.chunk_id,
                    document_id=item.chunk.document_id,
                    source_id=item.chunk.source_id,
                    document_version=item.chunk.document_version,
                    section_path=_bound_text(item.chunk.section_path),
                    page_label=_bound_text(item.chunk.page_label, max_length=_MAX_ID_LENGTH),
                    content_checksum=item.chunk.content_checksum,
                    score=item.score,
                    rank=item.rank,
                    retrieval_method=item.retrieval_method,
                    supports_claim_verified=False,
                    title=_meta_bounded_text(
                        item.chunk.metadata, "title", max_length=_MAX_CITATION_LENGTH
                    ),
                    authors=_meta_bounded_text(item.chunk.metadata, "authors"),
                    publication_year=_meta_year(item.chunk.metadata),
                    doi=_meta_bounded_text(
                        item.chunk.metadata, "doi", max_length=_MAX_ID_LENGTH
                    ),
                    source_url=_meta_bounded_text(item.chunk.metadata, "source_url"),
                    licence=_meta_bounded_text(
                        item.chunk.metadata, "licence", max_length=_MAX_ID_LENGTH
                    ),
                    licence_url=_meta_bounded_text(item.chunk.metadata, "licence_url"),
                    licence_verification_status=item.chunk.metadata.get(
                        "licence_verification_status"
                    ),
                    source_inspection_scope=item.chunk.metadata.get("source_inspection_scope"),
                    excerpt_type=item.chunk.metadata.get("excerpt_type"),
                    modification_status=item.chunk.metadata.get("modification_status"),
                    modification_notice=_meta_bounded_text(
                        item.chunk.metadata, "modification_notice"
                    ),
                    citation=_meta_bounded_text(
                        item.chunk.metadata, "citation", max_length=_MAX_CITATION_LENGTH
                    ),
                )
                for item in retrieval_res.items
            ],
            incomplete_reason=_bound_text(retrieval_res.incomplete_reason),
            error_message=_bound_text(retrieval_res.error_message),
        ),
        llm_outcome=AllowlistedLLMOutcome(
            status=llm_res.status.value,
            model_id=llm_res.model_id,
            provider_id=llm_res.provider_id,
            model_revision=llm_res.model_revision,
            prompt_version=llm_res.prompt_version,
            structured_output_status=llm_res.structured_output_status.value,
            cited_chunk_ids=cited_ids,
            has_malformed_citations=has_malformed_citations,
            prompt_tokens=llm_res.usage.prompt_tokens if llm_res.usage else None,
            completion_tokens=llm_res.usage.completion_tokens if llm_res.usage else None,
            total_tokens=llm_res.usage.total_tokens if llm_res.usage else None,
            latency_ms=llm_res.latency_ms,
            error_type=llm_res.error.error_type if llm_res.error else None,
            error_message=_bound_text(llm_res.error.message) if llm_res.error else None,
            raw_text_omitted=True,
        ),
        verification_summary=AllowlistedVerificationSummary(
            status=verify_res.status,
            verifier_id=verify_res.verifier_id,
            verifier_version=verify_res.verifier_version,
            verification_method=verify_res.verification_method,
            results=[
                AllowlistedClaimVerificationOutcome(
                    claim_id=res.claim_id,
                    evidence_ids=list(res.evidence_ids),
                    verification_method=res.verification_method,
                    verifier_version=res.verifier_version,
                    status=res.status,
                    reason=_bound_text(res.reason) or "Claim verification recorded.",
                    limitations=[
                        bounded
                        for lim in res.limitations
                        if (bounded := _bound_text(lim)) is not None
                    ],
                    guarantees_factual_correctness=False,
                )
                for res in verify_res.results
            ],
            error_message=_bound_text(verify_res.error_message),
        ),
        versions=result.versions,
        treatment_recommendation_emitted=False,
        clinical_safety_verified=False,
        human_review_status=result.human_review_status,
        research_notice=_bound_text(result.research_notice)
        or "Research prototype only; not for clinical use.",
    )
    validate_allowlisted_metadata(snapshot.model_dump(mode="json"))
    return snapshot


def validate_allowlisted_metadata(
    raw_metadata: dict[str, Any],
    *,
    max_bytes: int = MAX_STRUCTURED_METADATA_BYTES,
) -> AllowlistedEvaluationSnapshot:
    """Validate structured metadata against strict allowlist, PHI/secret guards, and size limits."""
    if not isinstance(raw_metadata, dict):
        raise MetadataAllowlistError("Audit structured_metadata must be a JSON object.")

    validate_no_forbidden_metadata(raw_metadata)

    try:
        serialized = json.dumps(raw_metadata, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise MetadataAllowlistError("Audit structured_metadata is not JSON serializable.") from exc

    if len(serialized.encode("utf-8")) > max_bytes:
        raise MetadataAllowlistError(
            f"Audit structured_metadata exceeds maximum allowed size of {max_bytes} bytes."
        )

    try:
        return AllowlistedEvaluationSnapshot.model_validate(raw_metadata)
    except Exception as exc:
        raise MetadataAllowlistError(
            f"Audit structured_metadata violates allowlist schema: {type(exc).__name__}"
        ) from exc


def canonical_snapshot_hash(snapshot: AllowlistedEvaluationSnapshot) -> str:
    """Compute canonical SHA-256 hex digest over the allowlisted evaluation snapshot."""
    return canonical_sha256(snapshot.model_dump(mode="json"))
