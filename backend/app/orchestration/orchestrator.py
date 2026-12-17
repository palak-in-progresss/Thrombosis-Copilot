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
    LLMRequest,
    LLMResponse,
    LLMStatus,
    StructuredOutputStatus,
)
from app.models.version import ComponentType
from app.rag.contracts import (
    EvidenceRetriever,
    RetrievalConfiguration,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
)
from app.rules.contracts import (
    RuleExecutionRequest,
    RuleExecutionResult,
    RuleExecutionStatus,
    RulesEngine,
)
from app.rules.scope import assess_structural_scope, summarize_missing_and_states
from app.schemas.case import (
    MissingUnknownSummary,
    ProcessingStatus,
    ScopeStatus,
    SyntheticCaseRequest,
)
from app.schemas.evaluation import NonEmptyStr
from app.schemas.versions import ComponentVersionRef, PipelineVersionManifest
from app.verification.contracts import (
    Claim,
    ClaimEvidence,
    ClaimVerifier,
    VerificationBatchResult,
    VerificationRequest,
    VerificationStatus,
)


class ComponentStatusSummary(BaseModel):
    """Explicit status view separating configured/executed vs empty vs not_configured vs failed."""

    model_config = ConfigDict(extra="forbid")

    rules_status: RuleExecutionStatus
    retrieval_status: RetrievalStatus
    llm_status: LLMStatus
    verification_status: Literal["completed", "partial", "not_configured", "failed"]


class OrchestratedCaseResult(BaseModel):
    """Structured result emitted by CaseEvaluationOrchestrator (never claims clinical safety)."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    processing_status: ProcessingStatus
    scope_status: ScopeStatus
    scope_reasons: list[str]
    missing_unknown_summary: MissingUnknownSummary
    unknown_fields_preserved: list[str]
    not_applicable_fields_preserved: list[str]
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

    def _build_version_manifest(
        self,
        *,
        request: SyntheticCaseRequest,
        rules_result: RuleExecutionResult,
        retrieval_result: RetrievalResult,
        llm_response: LLMResponse,
        verification_result: VerificationBatchResult,
    ) -> PipelineVersionManifest:
        provider_meta = self._llm_provider.provider_metadata()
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
        rules_meta = self._rules_engine.ruleset_metadata()
        rule_req = RuleExecutionRequest(
            case_id=request.synthetic_case_id,
            case_payload=request,
            missing_summary=missing_summary,
            ruleset_id=rules_meta.ruleset_id,
            ruleset_version=rules_meta.ruleset_version,
        )
        try:
            return self._rules_engine.evaluate(rule_req)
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

    def _invoke_retrieval(
        self,
        request: SyntheticCaseRequest,
        scope_status: ScopeStatus,
    ) -> RetrievalResult:
        query = RetrievalQuery(
            query_text=(
                f"ASH Topic 6 synthetic research context: {request.clinical_question_type.value.value} "
                f"(scope={scope_status.value})"
            ),
            case_id=request.synthetic_case_id,
            metadata_filters={"pathway": "ash_topic6_cat"},
            config=RetrievalConfiguration(
                corpus_version=self._settings.corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                top_k=5,
            ),
        )
        try:
            return self._retriever.retrieve(query)
        except Exception as exc:
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=self._settings.corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                executed=False,
                total_candidates=0,
                items=[],
                error_message=f"Retriever exception: {type(exc).__name__}",
            )

    def _invoke_llm(
        self,
        request: SyntheticCaseRequest,
        scope_status: ScopeStatus,
        missing_summary: MissingUnknownSummary,
        rules_result: RuleExecutionResult,
        retrieval_result: RetrievalResult,
    ) -> LLMResponse:
        provider_meta = self._llm_provider.provider_metadata()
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
            return self._llm_provider.generate(llm_req)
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

    def _invoke_verification(
        self,
        request: SyntheticCaseRequest,
        retrieval_result: RetrievalResult,
        llm_response: LLMResponse,
    ) -> VerificationBatchResult:
        claims: list[Claim] = []
        if llm_response.status == LLMStatus.SUCCESS and llm_response.generated_content:
            cited_ids: list[str] = []
            if isinstance(llm_response.structured_payload, dict):
                raw_cited = llm_response.structured_payload.get("cited_chunk_ids", [])
                if isinstance(raw_cited, list):
                    cited_ids = [str(cid) for cid in raw_cited]
            summary_text = (
                str(llm_response.structured_payload.get("summary", ""))
                if isinstance(llm_response.structured_payload, dict)
                else llm_response.generated_content
            )
            claims.append(
                Claim(
                    claim_id=f"{request.synthetic_case_id}-CLAIM-001",
                    claim_text=summary_text or llm_response.generated_content,
                    source_component="llm_explanation",
                    cited_chunk_ids=cited_ids,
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
            return self._verifier.verify(verify_req)
        except Exception as exc:
            return VerificationBatchResult(
                status="failed",
                verifier_id="configured_claim_verifier",
                verifier_version=self._settings.verifier_version,
                verification_method="unhandled_exception",
                results=[],
                error_message=f"Claim verifier exception: {type(exc).__name__}",
            )

    def evaluate(
        self,
        raw_or_validated_request: SyntheticCaseRequest | dict[str, Any],
    ) -> OrchestratedEvaluationPackage:
        """Run the end-to-end 7-step mockable orchestration pipeline cleanly."""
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

        # Step 2: Deterministic rules engine invocation
        rules_result = self._invoke_rules(request, missing_summary)

        # Step 3: Evidence retrieval invocation (never falls back to fabricated citations)
        retrieval_result = self._invoke_retrieval(request, scope_status)

        # Step 4: Provider-independent LLM explanation invocation
        llm_response = self._invoke_llm(
            request, scope_status, missing_summary, rules_result, retrieval_result
        )

        # Step 5: Independent claim verification
        verification_result = self._invoke_verification(
            request, retrieval_result, llm_response
        )

        # Step 6: Structured result assembly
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
        result = OrchestratedCaseResult(
            case_id=request.synthetic_case_id,
            processing_status=processing_status,
            scope_status=scope_status,
            scope_reasons=scope_reasons,
            missing_unknown_summary=missing_summary,
            unknown_fields_preserved=list(missing_summary.unknown_fields),
            not_applicable_fields_preserved=list(missing_summary.not_applicable_fields),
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
        output_hash = canonical_sha256(result.model_dump(mode="json"))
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
            structured_metadata={
                "raw_payload_logged": False,
                "scope_status": scope_status.value,
                "component_statuses": statuses.model_dump(mode="json"),
                "treatment_recommendation_emitted": False,
                "clinical_safety_verified": False,
            },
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
        if verification_result.results:
            return verification_result.results[0].status.value
        return VerificationStatus.NOT_EVALUATED.value
