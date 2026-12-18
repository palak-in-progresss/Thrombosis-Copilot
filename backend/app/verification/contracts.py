"""Independent claim-to-evidence verification contracts.

Claim verification is strictly separated from LLM generation and retrieval.
Citation existence never proves claim entailment or clinical correctness.
"""

from enum import Enum
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.evaluation import NonEmptyStr


class VerificationStatus(str, Enum):
    """Granular entailment outcome for an individual claim."""

    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NOT_EVALUATED = "not_evaluated"
    VERIFICATION_FAILED = "verification_failed"


class Claim(BaseModel):
    """Atomic statement extracted from an explanation or rules output."""

    model_config = ConfigDict(extra="forbid")

    claim_id: NonEmptyStr
    claim_text: NonEmptyStr
    source_component: Literal["llm_explanation", "rules_summary", "unknown"] = "llm_explanation"
    cited_chunk_ids: list[str] = Field(default_factory=list)


class ClaimEvidence(BaseModel):
    """Traceable retrieved passage supplied to the verifier."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: NonEmptyStr
    source_id: NonEmptyStr
    document_version: NonEmptyStr
    excerpt: NonEmptyStr
    section_path: str | None = None


class VerificationRequest(BaseModel):
    """Input envelope submitted to an independent ClaimVerifier."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    claims: list[Claim] = Field(default_factory=list)
    available_evidence: list[ClaimEvidence] = Field(default_factory=list)
    verifier_id: NonEmptyStr
    verifier_version: NonEmptyStr


class VerificationResult(BaseModel):
    """Per-claim verification outcome preserving method, limitations, and epistemic bounds."""

    model_config = ConfigDict(extra="forbid")

    claim_id: NonEmptyStr
    evidence_ids: list[str] = Field(default_factory=list)
    verification_method: NonEmptyStr
    verifier_version: NonEmptyStr
    status: VerificationStatus
    reason: NonEmptyStr
    limitations: list[str] = Field(default_factory=list)
    guarantees_factual_correctness: Literal[False] = False

    @model_validator(mode="after")
    def _enforce_epistemic_guards(self) -> "VerificationResult":
        method_lower = self.verification_method.strip().lower()
        if (
            method_lower in {"mock_not_evaluated", "citation_existence_only"}
            and self.status == VerificationStatus.SUPPORTED
        ):
            raise ValueError(
                f"verification_method='{self.verification_method}' cannot claim status='supported'; "
                "citation existence does not prove entailment."
            )
        if self.status == VerificationStatus.SUPPORTED and not self.evidence_ids:
            raise ValueError("status='supported' requires non-empty supporting evidence_ids.")
        return self


class VerificationBatchResult(BaseModel):
    """Aggregate result returned by ClaimVerifier across all claims in a request."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["completed", "partial", "not_configured", "skipped", "failed"]
    verifier_id: NonEmptyStr
    verifier_version: NonEmptyStr
    verification_method: NonEmptyStr
    results: list[VerificationResult] = Field(default_factory=list)
    error_message: str | None = None

    @model_validator(mode="after")
    def _validate_batch_status(self) -> "VerificationBatchResult":
        if self.status == "failed" and not self.error_message:
            raise ValueError("status='failed' requires an explicit error_message.")
        return self


@runtime_checkable
class ClaimVerifier(Protocol):
    """Protocol implemented by NLI/entailment verifiers and non-evaluating mocks."""

    def verify(self, request: VerificationRequest) -> VerificationBatchResult:
        """Assess claim-to-evidence alignment without conflating citations with support."""
        ...
