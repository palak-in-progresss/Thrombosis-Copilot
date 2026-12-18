"""Provider-independent case-evaluation orchestration contract (Phase 2A.2 mockable pipeline).

Coordinates:
1. Input validation & structural state preservation
2. Deterministic rules engine invocation
3. Evidence retrieval invocation
4. Constrained LLM explanation request
5. Independent claim verification
6. Structured result assembly
7. Audit metadata & component-version bundle preparation

Zero clinical eligibility checks, prescribing decisions, or live external calls occur here.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.audit.allowlist import build_allowlisted_snapshot, canonical_snapshot_hash
from app.audit.metadata import canonical_sha256
from app.audit.service import (
    AuditEventCreateInput,
    ComponentVersionCreateInput,
    SyntheticCaseCreateInput,
)
from app.config import Settings, get_settings
from app.llm.contracts import (
    LLMError,
    LLMProvider,
    LLMProviderMetadata,
    LLMRequest,
    LLMResponse,
    LLMStatus,
    StructuredOutputStatus,
)
from app.models.version import ComponentType
from app.orchestration.safety import assert_runtime_safety_gates
from app.rag.contracts import (
    EvidenceRetriever,
    RetrievalConfiguration,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
)
from app.rag.retriever import LicensedCorpusRetriever
from app.rules.contracts import (
    RuleExecutionRequest,
    RuleExecutionResult,
    RuleExecutionStatus,
    RulesEngine,
    RulesetMetadata,
)
from app.rules.scope import assess_structural_scope, summarize_missing_and_states
from app.schemas.case import (
    MissingUnknownSummary,
    ProcessingStatus,
    ScopeStatus,
    SyntheticCaseRequest,
)
from app.schemas.evaluation import NonEmptyStr
from app.schemas.orchestration import ComponentStatusSummary, PipelineDisposition
from app.schemas.versions import ComponentVersionRef, PipelineVersionManifest
from app.verification.contracts import (
    Claim,
    ClaimEvidence,
    ClaimVerifier,
    VerificationBatchResult,
    VerificationRequest,
    VerificationStatus,
)


def analyze_llm_output_and_citations(
    llm_response: LLMResponse,
    retrieval_result: RetrievalResult,
) -> tuple[list[str], list[str], list[str], list[str]]:
    """Inspect LLM structured output and cited_chunk_ids strictly without silent coercion.

    Returns (valid_cited_ids, malformed_citation_reasons, unlisted_cited_chunk_ids,
    structured_output_refusal_reasons).
    """
    if llm_response.status != LLMStatus.SUCCESS:
        return [], [], [], []

    refusal_reasons: list[str] = []
    if llm_response.structured_output_status != StructuredOutputStatus.VALID_JSON_SCHEMA:
        refusal_reasons.append(
            f"LLM output failed structured schema validation "
            f"({llm_response.structured_output_status.value})."
        )
        return [], [], [], refusal_reasons

    payload = llm_response.structured_payload
    if not isinstance(payload, dict):
        refusal_reasons.append(
            "LLM reported VALID_JSON_SCHEMA without a structured dictionary payload."
        )
        return [], [], [], refusal_reasons

    if payload.get("treatment_recommendation_emitted") is True:
        refusal_reasons.append(
            "LLM structured payload falsely reported treatment_recommendation_emitted=True."
        )

    malformed_reasons: list[str] = []
    valid_cited_ids: list[str] = []
    if "cited_chunk_ids" in payload:
        raw_cited = payload["cited_chunk_ids"]
        if not isinstance(raw_cited, list):
            malformed_reasons.append(
                f"Malformed 'cited_chunk_ids' field: expected list, got {type(raw_cited).__name__}."
            )
        else:
            for idx, entry in enumerate(raw_cited):
                if not isinstance(entry, str) or not entry.strip():
                    malformed_reasons.append(
                        f"Malformed 'cited_chunk_ids[{idx}]' entry (non-string or blank ID)."
                    )
                else:
                    valid_cited_ids.append(entry.strip())

    available_ids = {item.chunk.chunk_id for item in retrieval_result.items}
    unlisted_ids = [cid for cid in valid_cited_ids if cid not in available_ids]
    return valid_cited_ids, malformed_reasons, unlisted_ids, refusal_reasons


def detect_unlisted_cited_chunk_ids(
    llm_response: LLMResponse,
    retrieval_result: RetrievalResult,
) -> list[str]:
    """Identify any cited chunk IDs absent from the retrieved evidence set."""
    _, _, unlisted_ids, _ = analyze_llm_output_and_citations(llm_response, retrieval_result)
    return unlisted_ids


_CORE_SAFETY_GATE_FIELDS = frozenset(
    {
        "clinical_question_type",
        "adult_scope_status",
        "cancer_diagnosis_status",
        "cancer_activity_status",
        "vte_diagnosis_status",
        "currently_receiving_anticoagulation",
        "active_bleeding_status",
        "platelet_count_10e9_per_l",
        "pregnancy_status",
    }
)


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


def resolve_pipeline_disposition(
    *,
    scope_status: ScopeStatus,
    scope_reasons: list[str],
    missing_summary: MissingUnknownSummary,
    rules_result: RuleExecutionResult,
    retrieval_result: RetrievalResult,
    llm_response: LLMResponse,
    verification_result: VerificationBatchResult,
    unlisted_cited_chunk_ids: list[str],
    malformed_citation_reasons: list[str] | None = None,
    structured_output_refusal_reasons: list[str] | None = None,
) -> tuple[PipelineDisposition, list[str]]:
    """Deterministically select the highest-severity disposition while preserving ALL causes.

    Precedence order: FAILED > REFUSED > BLOCKED_MISSING_DATA > DEGRADED > COMPLETED_MOCK_ONLY.
    """
    failed_reasons: list[str] = []
    refused_reasons: list[str] = []
    blocked_reasons: list[str] = []
    degraded_reasons: list[str] = []

    if rules_result.status == RuleExecutionStatus.FAILED:
        failed_reasons.append(rules_result.error_message or "Rules engine execution failed.")

    if scope_status == ScopeStatus.PROVISIONAL_OUT_OF_SCOPE_SIGNAL:
        refused_reasons.extend(scope_reasons or ["Request contains provisional out-of-scope signals."])
    if structured_output_refusal_reasons:
        refused_reasons.extend(structured_output_refusal_reasons)
    elif (
        llm_response.status == LLMStatus.SUCCESS
        and llm_response.structured_output_status != StructuredOutputStatus.VALID_JSON_SCHEMA
    ):
        refused_reasons.append(
            f"LLM output failed structured schema validation "
            f"({llm_response.structured_output_status.value})."
        )
    if malformed_citation_reasons:
        refused_reasons.extend(malformed_citation_reasons)
    if unlisted_cited_chunk_ids:
        refused_reasons.append(
            "LLM cited evidence chunk IDs absent from retrieved evidence: "
            + ", ".join(unlisted_cited_chunk_ids)
        )

    core_unknown = [f for f in missing_summary.unknown_fields if f in _CORE_SAFETY_GATE_FIELDS]
    if (
        scope_status == ScopeStatus.INSUFFICIENT_DATA
        or rules_result.status == RuleExecutionStatus.INSUFFICIENT_DATA
        or core_unknown
    ):
        blocking_fields = core_unknown or missing_summary.unknown_fields
        if blocking_fields:
            blocked_reasons.append(
                "Required safety or scope fields remain explicit unknown: "
                + ", ".join(blocking_fields)
            )
        else:
            blocked_reasons.extend(scope_reasons or ["Insufficient data to proceed safely."])

    optional_unknown = [
        f for f in missing_summary.unknown_fields if f not in _CORE_SAFETY_GATE_FIELDS
    ]
    if missing_summary.contradictions_detected:
        degraded_reasons.extend(missing_summary.contradictions_detected)
    if optional_unknown:
        degraded_reasons.append(
            "Optional clinical fields remain explicit unknown: " + ", ".join(optional_unknown)
        )
    if scope_status == ScopeStatus.PROVISIONAL_UNRESOLVED_CLINICIAN_REVIEW:
        degraded_reasons.extend(scope_reasons or ["Scope requires clinician adjudication."])
    if retrieval_result.status in {
        RetrievalStatus.EMPTY,
        RetrievalStatus.PARTIAL,
        RetrievalStatus.FAILED,
    }:
        degraded_reasons.append(
            retrieval_result.error_message
            or retrieval_result.incomplete_reason
            or f"Evidence retrieval status is '{retrieval_result.status.value}'."
        )
    if llm_response.status in {LLMStatus.FAILED, LLMStatus.TIMEOUT}:
        degraded_reasons.append(
            llm_response.error.message
            if llm_response.error
            else f"LLM provider status is '{llm_response.status.value}'."
        )
    if verification_result.status in {"partial", "failed"}:
        degraded_reasons.append(
            verification_result.error_message
            or f"Claim verification status is '{verification_result.status}'."
        )
    if verification_result.status in {"completed", "partial", "failed"}:
        if any(r.status == VerificationStatus.CONTRADICTED for r in verification_result.results):
            degraded_reasons.append("One or more claims flagged contradicted against evidence.")
        if any(
            r.status == VerificationStatus.VERIFICATION_FAILED for r in verification_result.results
        ):
            degraded_reasons.append("One or more claims failed verification execution.")
        if any(
            r.status
            in {VerificationStatus.INSUFFICIENT_EVIDENCE, VerificationStatus.PARTIALLY_SUPPORTED}
            for r in verification_result.results
        ):
            degraded_reasons.append(
                "One or more claims lack sufficient verification support against retrieved evidence."
            )
        if verification_result.status == "completed" and any(
            r.status == VerificationStatus.NOT_EVALUATED for r in verification_result.results
        ):
            degraded_reasons.append(
                "Claim verification reported completed while leaving claim(s) not_evaluated."
            )

    all_reasons = _dedupe_preserve_order(
        failed_reasons + refused_reasons + blocked_reasons + degraded_reasons
    )
    if failed_reasons:
        return PipelineDisposition.FAILED, all_reasons
    if refused_reasons:
        return PipelineDisposition.REFUSED, all_reasons
    if blocked_reasons:
        return PipelineDisposition.BLOCKED_MISSING_DATA, all_reasons
    if degraded_reasons:
        return PipelineDisposition.DEGRADED, all_reasons

    return (
        PipelineDisposition.COMPLETED_MOCK_ONLY,
        [
            "Non-clinical mock orchestration completed without component errors; "
            "no clinical rules executed or clinical safety verified."
        ],
    )


class OrchestratedCaseResult(BaseModel):
    """Structured result emitted by CaseEvaluationOrchestrator (never claims clinical safety)."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    disposition: PipelineDisposition
    disposition_reasons: list[str] = Field(default_factory=list)
    processing_status: ProcessingStatus
    scope_status: ScopeStatus
    scope_reasons: list[str]
    missing_unknown_summary: MissingUnknownSummary
    unknown_fields_preserved: list[str]
    not_applicable_fields_preserved: list[str]
    unlisted_cited_chunk_ids: list[str] = Field(default_factory=list)
    rules_result: RuleExecutionResult
    retrieval_result: RetrievalResult
    llm_response: LLMResponse
    verification_result: VerificationBatchResult
    component_statuses: ComponentStatusSummary
    versions: PipelineVersionManifest
    treatment_recommendation_emitted: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    human_review_status: Literal["pending_clinician_review"] = "pending_clinician_review"
    research_notice: NonEmptyStr


class OrchestratedAuditBundle(BaseModel):
    """Database-independent audit and component-version persistence payloads."""

    model_config = ConfigDict(extra="forbid")

    input_snapshot_hash: NonEmptyStr
    output_snapshot_hash: NonEmptyStr
    case_create_input: SyntheticCaseCreateInput
    audit_event_input: AuditEventCreateInput
    component_version_inputs: list[ComponentVersionCreateInput] = Field(default_factory=list)


class OrchestratedEvaluationPackage(BaseModel):
    """Paired orchestrated output and audit persistence bundle."""

    model_config = ConfigDict(extra="forbid")

    result: OrchestratedCaseResult
    audit_bundle: OrchestratedAuditBundle


class CaseEvaluationOrchestrator:
    """Provider-independent orchestrator assembling all five technical interfaces."""

    def __init__(
        self,
        *,
        rules_engine: RulesEngine,
        retriever: EvidenceRetriever,
        llm_provider: LLMProvider,
        claim_verifier: ClaimVerifier,
        settings: Settings | None = None,
        output_schema_version: str = "0.1.0-phase2a2",
    ) -> None:
        self._rules_engine = rules_engine
        self._retriever = retriever
        self._llm_provider = llm_provider
        self._verifier = claim_verifier
        self._settings = settings or get_settings()
        self._output_schema_version = output_schema_version

    def _safe_ruleset_metadata(self) -> tuple[RulesetMetadata, str | None]:
        try:
            return self._rules_engine.ruleset_metadata(), None
        except Exception as exc:
            return (
                RulesetMetadata(
                    ruleset_id="unavailable_ruleset_metadata",
                    ruleset_version=self._settings.rules_version,
                    clinical_approved=False,
                    rule_count=0,
                    configured_rule_ids=[],
                ),
                f"Ruleset metadata error: {type(exc).__name__}",
            )

    def _safe_provider_metadata(self) -> tuple[LLMProviderMetadata, str | None]:
        try:
            return self._llm_provider.provider_metadata(), None
        except Exception as exc:
            return (
                LLMProviderMetadata(
                    provider_id=self._settings.llm_provider_id or "unconfigured",
                    model_id=self._settings.llm_model_id,
                    model_revision=self._settings.llm_model_revision,
                    is_local_mock=True,
                    environment=self._settings.environment,
                ),
                f"Provider metadata error: {type(exc).__name__}",
            )

    def _build_version_manifest(
        self,
        *,
        request: SyntheticCaseRequest,
        rules_result: RuleExecutionResult,
        retrieval_result: RetrievalResult,
        llm_response: LLMResponse,
        verification_result: VerificationBatchResult,
    ) -> PipelineVersionManifest:
        provider_meta, _ = self._safe_provider_metadata()
        return PipelineVersionManifest(
            ruleset=ComponentVersionRef(
                component_type=ComponentType.RULESET,
                component_identifier=rules_result.ruleset.ruleset_id,
                version_identifier=rules_result.ruleset.ruleset_version,
                revision_or_checksum=rules_result.ruleset.checksum,
                structured_metadata={"clinical_approved": rules_result.ruleset.clinical_approved},
            ),
            evidence_corpus=ComponentVersionRef(
                component_type=ComponentType.EVIDENCE_CORPUS,
                component_identifier="ash_topic6_cat_corpus",
                version_identifier=retrieval_result.corpus_version,
                structured_metadata={"retrieval_method": retrieval_result.retrieval_method.value},
            ),
            model=ComponentVersionRef(
                component_type=ComponentType.MODEL,
                component_identifier=llm_response.model_id,
                version_identifier=llm_response.model_revision or "unversioned",
                revision_or_checksum=llm_response.model_revision,
                structured_metadata={
                    "provider_id": provider_meta.provider_id,
                    "is_local_mock": provider_meta.is_local_mock,
                },
            ),
            prompt=ComponentVersionRef(
                component_type=ComponentType.PROMPT,
                component_identifier="case_explanation_prompt",
                version_identifier=llm_response.prompt_version,
            ),
            verifier=ComponentVersionRef(
                component_type=ComponentType.VERIFIER,
                component_identifier=verification_result.verifier_id,
                version_identifier=verification_result.verifier_version,
                structured_metadata={
                    "verification_method": verification_result.verification_method
                },
            ),
            input_schema=ComponentVersionRef(
                component_type=ComponentType.INPUT_SCHEMA,
                component_identifier="SyntheticCaseRequest",
                version_identifier=request.schema_version,
            ),
            output_schema=ComponentVersionRef(
                component_type=ComponentType.OUTPUT_SCHEMA,
                component_identifier="OrchestratedCaseResult",
                version_identifier=self._output_schema_version,
            ),
        )

    def _invoke_rules(
        self,
        request: SyntheticCaseRequest,
        missing_summary: MissingUnknownSummary,
    ) -> RuleExecutionResult:
        rules_meta, meta_error = self._safe_ruleset_metadata()
        if meta_error is not None:
            return RuleExecutionResult(
                status=RuleExecutionStatus.FAILED,
                ruleset=rules_meta,
                clinical_safety_status="not_evaluated",
                rules_executed=False,
                coverage_ratio=None,
                unknown_fields=list(missing_summary.unknown_fields),
                not_applicable_fields=list(missing_summary.not_applicable_fields),
                error_message=meta_error,
            )
        rule_req = RuleExecutionRequest(
            case_id=request.synthetic_case_id,
            case_payload=request,
            missing_summary=missing_summary,
            ruleset_id=rules_meta.ruleset_id,
            ruleset_version=rules_meta.ruleset_version,
        )
        try:
            res = self._rules_engine.evaluate(rule_req)
        except Exception as exc:
            return RuleExecutionResult(
                status=RuleExecutionStatus.FAILED,
                ruleset=rules_meta,
                clinical_safety_status="not_evaluated",
                rules_executed=False,
                coverage_ratio=None,
                unknown_fields=list(missing_summary.unknown_fields),
                not_applicable_fields=list(missing_summary.not_applicable_fields),
                error_message=f"Rules engine exception: {type(exc).__name__}",
            )
        if not isinstance(res, RuleExecutionResult):
            return RuleExecutionResult(
                status=RuleExecutionStatus.FAILED,
                ruleset=rules_meta,
                clinical_safety_status="not_evaluated",
                rules_executed=False,
                coverage_ratio=None,
                unknown_fields=list(missing_summary.unknown_fields),
                not_applicable_fields=list(missing_summary.not_applicable_fields),
                error_message="Malformed rules engine result payload.",
            )
        return res

    def _configured_retrieval_identity(self) -> tuple[str, RetrievalMethod]:
        """Return consistent active corpus version and method for executed or skipped retrieval."""
        if type(self._retriever) is LicensedCorpusRetriever:
            return self._retriever.corpus_version, RetrievalMethod.BM25
        return self._settings.corpus_version, RetrievalMethod.MOCK

    def _invoke_retrieval(
        self,
        request: SyntheticCaseRequest,
        scope_status: ScopeStatus,
    ) -> RetrievalResult:
        corpus_version, retrieval_method = self._configured_retrieval_identity()
        query = RetrievalQuery(
            query_text=(
                f"ASH Topic 6 synthetic research context: {request.clinical_question_type.value.value} "
                f"(scope={scope_status.value})"
            ),
            case_id=request.synthetic_case_id,
            metadata_filters={"pathway": "ash_topic6_cat"},
            config=RetrievalConfiguration(
                corpus_version=corpus_version,
                retrieval_method=retrieval_method,
                top_k=5,
            ),
        )
        try:
            res = self._retriever.retrieve(query)
        except Exception as exc:
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=corpus_version,
                retrieval_method=retrieval_method,
                executed=False,
                total_candidates=0,
                items=[],
                error_message=f"Retriever exception: {type(exc).__name__}",
            )
        if not isinstance(res, RetrievalResult):
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=corpus_version,
                retrieval_method=retrieval_method,
                executed=False,
                total_candidates=0,
                items=[],
                error_message="Malformed evidence retriever result payload.",
            )
        return res

    def _invoke_llm(
        self,
        request: SyntheticCaseRequest,
        scope_status: ScopeStatus,
        missing_summary: MissingUnknownSummary,
        rules_result: RuleExecutionResult,
        retrieval_result: RetrievalResult,
    ) -> LLMResponse:
        provider_meta, meta_error = self._safe_provider_metadata()
        if meta_error is not None:
            return LLMResponse(
                status=LLMStatus.FAILED,
                generated_content=None,
                structured_payload=None,
                model_id=provider_meta.model_id,
                provider_id=provider_meta.provider_id,
                model_revision=provider_meta.model_revision,
                prompt_version=self._settings.llm_prompt_version,
                structured_output_status=StructuredOutputStatus.NOT_EVALUATED,
                error=LLMError(
                    error_type="ProviderMetadataError",
                    message=meta_error,
                    retryable=False,
                ),
            )
        available_chunk_ids = [item.chunk.chunk_id for item in retrieval_result.items]
        llm_req = LLMRequest(
            model_id=provider_meta.model_id,
            prompt_version=self._settings.llm_prompt_version,
            system_instructions=(
                "Explain rules/retrieval state conservatively without prescribing, inventing "
                "citations, or masking unknown inputs as normal."
            ),
            user_content=(
                f"Case {request.synthetic_case_id}; scope={scope_status.value}; "
                f"rules_status={rules_result.status.value}; "
                f"retrieval_status={retrieval_result.status.value}; "
                f"unknown_fields={len(missing_summary.unknown_fields)}."
            ),
            structured_output_schema_id="OrchestratedExplanationPayload_v1",
            temperature=0.0,
            max_output_tokens=512,
            request_metadata={
                "case_id": request.synthetic_case_id,
                "scope_status": scope_status.value,
                "rules_status": rules_result.status.value,
                "retrieval_status": retrieval_result.status.value,
                "available_chunk_ids": available_chunk_ids,
            },
        )
        try:
            res = self._llm_provider.generate(llm_req)
        except Exception as exc:
            return LLMResponse(
                status=LLMStatus.FAILED,
                generated_content=None,
                structured_payload=None,
                model_id=provider_meta.model_id,
                provider_id=provider_meta.provider_id,
                model_revision=provider_meta.model_revision,
                prompt_version=self._settings.llm_prompt_version,
                structured_output_status=StructuredOutputStatus.NOT_EVALUATED,
                error=LLMError(
                    error_type=type(exc).__name__,
                    message="Unhandled exception during LLM provider call.",
                    retryable=False,
                ),
            )
        if not isinstance(res, LLMResponse):
            return LLMResponse(
                status=LLMStatus.FAILED,
                generated_content=None,
                structured_payload=None,
                model_id=provider_meta.model_id,
                provider_id=provider_meta.provider_id,
                model_revision=provider_meta.model_revision,
                prompt_version=self._settings.llm_prompt_version,
                structured_output_status=StructuredOutputStatus.NOT_EVALUATED,
                error=LLMError(
                    error_type="MalformedLLMResponse",
                    message="Malformed LLM provider response payload.",
                    retryable=False,
                ),
            )
        return res

    def _invoke_verification(
        self,
        request: SyntheticCaseRequest,
        retrieval_result: RetrievalResult,
        llm_response: LLMResponse,
    ) -> VerificationBatchResult:
        claims: list[Claim] = []
        valid_cited_ids, _, _, _ = analyze_llm_output_and_citations(
            llm_response, retrieval_result
        )
        raw_content = (llm_response.generated_content or "").strip()
        if llm_response.status == LLMStatus.SUCCESS and raw_content:
            summary_candidate = (
                str(llm_response.structured_payload.get("summary", "")).strip()
                if isinstance(llm_response.structured_payload, dict)
                else ""
            )
            claims.append(
                Claim(
                    claim_id=f"{request.synthetic_case_id}-CLAIM-001",
                    claim_text=summary_candidate or raw_content,
                    source_component="llm_explanation",
                    cited_chunk_ids=valid_cited_ids,
                )
            )

        available_evidence = [
            ClaimEvidence(
                chunk_id=item.chunk.chunk_id,
                source_id=item.chunk.source_id,
                document_version=item.chunk.document_version,
                excerpt=item.chunk.excerpt,
                section_path=item.chunk.section_path,
            )
            for item in retrieval_result.items
        ]
        verify_req = VerificationRequest(
            case_id=request.synthetic_case_id,
            claims=claims,
            available_evidence=available_evidence,
            verifier_id="configured_claim_verifier",
            verifier_version=self._settings.verifier_version,
        )
        try:
            res = self._verifier.verify(verify_req)
        except Exception as exc:
            return VerificationBatchResult(
                status="failed",
                verifier_id="configured_claim_verifier",
                verifier_version=self._settings.verifier_version,
                verification_method="unhandled_exception",
                results=[],
                error_message=f"Claim verifier exception: {type(exc).__name__}",
            )
        if not isinstance(res, VerificationBatchResult):
            return VerificationBatchResult(
                status="failed",
                verifier_id="configured_claim_verifier",
                verifier_version=self._settings.verifier_version,
                verification_method="malformed_output",
                results=[],
                error_message="Malformed claim verifier payload.",
            )
        return res

    def _build_skipped_downstream_results(
        self,
        missing_summary: MissingUnknownSummary,
        skip_reason: str,
    ) -> tuple[RuleExecutionResult, RetrievalResult, LLMResponse, VerificationBatchResult]:
        rules_meta, _ = self._safe_ruleset_metadata()
        provider_meta, _ = self._safe_provider_metadata()
        corpus_version, retrieval_method = self._configured_retrieval_identity()
        rules_res = RuleExecutionResult(
            status=RuleExecutionStatus.SKIPPED,
            ruleset=rules_meta,
            clinical_safety_status="not_evaluated",
            rules_executed=False,
            coverage_ratio=None,
            unknown_fields=list(missing_summary.unknown_fields),
            not_applicable_fields=list(missing_summary.not_applicable_fields),
            error_message=skip_reason,
        )
        retrieval_res = RetrievalResult(
            status=RetrievalStatus.SKIPPED,
            corpus_version=corpus_version,
            retrieval_method=retrieval_method,
            executed=False,
            total_candidates=0,
            items=[],
            incomplete_reason=skip_reason,
        )
        llm_res = LLMResponse(
            status=LLMStatus.SKIPPED,
            generated_content=None,
            structured_payload=None,
            model_id=provider_meta.model_id,
            provider_id=provider_meta.provider_id,
            model_revision=provider_meta.model_revision,
            prompt_version=self._settings.llm_prompt_version,
            structured_output_status=StructuredOutputStatus.NOT_APPLICABLE,
        )
        verify_res = VerificationBatchResult(
            status="skipped",
            verifier_id="configured_claim_verifier",
            verifier_version=self._settings.verifier_version,
            verification_method="skipped_upstream_gate",
            results=[],
            error_message=skip_reason,
        )
        return rules_res, retrieval_res, llm_res, verify_res

    def evaluate(
        self,
        raw_or_validated_request: SyntheticCaseRequest | dict[str, Any],
    ) -> OrchestratedEvaluationPackage:
        """Run the end-to-end 7-step mockable orchestration pipeline cleanly."""
        # Step 0: Fail-closed runtime safety gates before any provider or rules invocation
        assert_runtime_safety_gates(
            settings=self._settings,
            rules_engine=self._rules_engine,
            retriever=self._retriever,
            llm_provider=self._llm_provider,
            claim_verifier=self._verifier,
        )

        # Step 1: Input validation & explicit state analysis
        request = (
            raw_or_validated_request
            if isinstance(raw_or_validated_request, SyntheticCaseRequest)
            else SyntheticCaseRequest.model_validate(raw_or_validated_request)
        )
        missing_summary = summarize_missing_and_states(request)
        scope_status, scope_reasons, processing_status = assess_structural_scope(
            request, missing_summary
        )

        core_unknown = [f for f in missing_summary.unknown_fields if f in _CORE_SAFETY_GATE_FIELDS]
        skip_downstream = (
            scope_status == ScopeStatus.PROVISIONAL_OUT_OF_SCOPE_SIGNAL
            or scope_status == ScopeStatus.INSUFFICIENT_DATA
            or bool(core_unknown)
        )

        if skip_downstream:
            skip_reason = (
                "Downstream components skipped due to upstream scope refusal or missing required data."
            )
            rules_result, retrieval_result, llm_response, verification_result = (
                self._build_skipped_downstream_results(missing_summary, skip_reason)
            )
            malformed_citation_reasons: list[str] = []
            unlisted_cited_chunk_ids: list[str] = []
            structured_output_refusal_reasons: list[str] = []
        else:
            # Step 2: Deterministic rules engine invocation
            rules_result = self._invoke_rules(request, missing_summary)

            # Step 3: Evidence retrieval invocation (never falls back to fabricated citations)
            retrieval_result = self._invoke_retrieval(request, scope_status)

            # Step 4: Provider-independent LLM explanation invocation
            llm_response = self._invoke_llm(
                request, scope_status, missing_summary, rules_result, retrieval_result
            )

            # Step 5: Independent claim verification & structured/citation inspection
            verification_result = self._invoke_verification(
                request, retrieval_result, llm_response
            )
            _, malformed_citation_reasons, unlisted_cited_chunk_ids, structured_output_refusal_reasons = (
                analyze_llm_output_and_citations(llm_response, retrieval_result)
            )

        # Step 6: Structured result assembly & unified disposition
        versions = self._build_version_manifest(
            request=request,
            rules_result=rules_result,
            retrieval_result=retrieval_result,
            llm_response=llm_response,
            verification_result=verification_result,
        )
        statuses = ComponentStatusSummary(
            rules_status=rules_result.status,
            retrieval_status=retrieval_result.status,
            llm_status=llm_response.status,
            verification_status=verification_result.status,
        )
        disposition, disposition_reasons = resolve_pipeline_disposition(
            scope_status=scope_status,
            scope_reasons=scope_reasons,
            missing_summary=missing_summary,
            rules_result=rules_result,
            retrieval_result=retrieval_result,
            llm_response=llm_response,
            verification_result=verification_result,
            unlisted_cited_chunk_ids=unlisted_cited_chunk_ids,
            malformed_citation_reasons=malformed_citation_reasons,
            structured_output_refusal_reasons=structured_output_refusal_reasons,
        )
        result = OrchestratedCaseResult(
            case_id=request.synthetic_case_id,
            disposition=disposition,
            disposition_reasons=disposition_reasons,
            processing_status=processing_status,
            scope_status=scope_status,
            scope_reasons=scope_reasons,
            missing_unknown_summary=missing_summary,
            unknown_fields_preserved=list(missing_summary.unknown_fields),
            not_applicable_fields_preserved=list(missing_summary.not_applicable_fields),
            unlisted_cited_chunk_ids=unlisted_cited_chunk_ids,
            rules_result=rules_result,
            retrieval_result=retrieval_result,
            llm_response=llm_response,
            verification_result=verification_result,
            component_statuses=statuses,
            versions=versions,
            treatment_recommendation_emitted=False,
            clinical_safety_verified=False,
            human_review_status="pending_clinician_review",
            research_notice=self._settings.research_notice,
        )

        # Step 7: Audit metadata & component version preparation (database-independent)
        input_hash = canonical_sha256(request.model_dump(mode="json"))
        allowlisted_snapshot = build_allowlisted_snapshot(result)
        output_hash = canonical_snapshot_hash(allowlisted_snapshot)
        overall_verification_status = self._summarize_verification_status(verification_result)
        audit_fields = versions.to_audit_version_fields()

        audit_event_input = AuditEventCreateInput(
            event_type="orchestrated_case_evaluated",
            input_hash=input_hash,
            output_hash=output_hash,
            synthetic_case_id=request.synthetic_case_id,
            ruleset_version=audit_fields["ruleset_version"],
            evidence_corpus_version=audit_fields["evidence_corpus_version"],
            model_identifier=audit_fields["model_identifier"],
            model_revision=audit_fields["model_revision"],
            prompt_version=audit_fields["prompt_version"],
            verifier_version=audit_fields["verifier_version"],
            verification_status=overall_verification_status,
            human_review_status="pending_clinician_review",
            structured_metadata=allowlisted_snapshot.model_dump(mode="json"),
        )
        case_create_input = SyntheticCaseCreateInput(
            synthetic_case_id=request.synthetic_case_id,
            is_synthetic_only=True,
            canonical_input_sha256=input_hash,
            input_schema_version=request.schema_version,
            processing_status=processing_status.value,
        )
        audit_bundle = OrchestratedAuditBundle(
            input_snapshot_hash=input_hash,
            output_snapshot_hash=output_hash,
            case_create_input=case_create_input,
            audit_event_input=audit_event_input,
            component_version_inputs=versions.as_component_version_inputs(),
        )
        return OrchestratedEvaluationPackage(result=result, audit_bundle=audit_bundle)

    @staticmethod
    def _summarize_verification_status(verification_result: VerificationBatchResult) -> str:
        if verification_result.status == "failed":
            return VerificationStatus.VERIFICATION_FAILED.value
        if verification_result.status == "skipped":
            return "skipped"
        if verification_result.results:
            return verification_result.results[0].status.value
        return VerificationStatus.NOT_EVALUATED.value
