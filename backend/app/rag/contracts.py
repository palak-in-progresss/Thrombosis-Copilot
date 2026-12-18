"""Provider-independent evidence retrieval (RAG) contracts.

Establishes source traceability, document versioning, and explicit distinction between
empty results, unconfigured retrieval, and failed retrieval without performing chunk
ingestion or vector search in Phase 2A.2.
"""

from datetime import date
from enum import Enum
from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.evaluation import EvidenceReference, NonEmptyStr


class RetrievalStatus(str, Enum):
    """Execution outcome of an evidence retrieval call."""

    SUCCESS = "success"
    EMPTY = "empty"
    PARTIAL = "partial"
    NOT_CONFIGURED = "not_configured"
    SKIPPED = "skipped"
    FAILED = "failed"


class RetrievalMethod(str, Enum):
    """Retrieval strategy identifier."""

    MOCK = "mock"
    HYBRID = "hybrid"
    BM25 = "bm25"
    DENSE_VECTOR = "dense_vector"
    METADATA_ONLY = "metadata_only"


class EvidenceSource(BaseModel):
    """Bibliographic source metadata aligned with the evidence inventory."""

    model_config = ConfigDict(extra="forbid")

    source_id: NonEmptyStr
    title: NonEmptyStr
    source_type: NonEmptyStr
    publication_year: int | None = None
    url_or_doi: str | None = None
    currency_status: str = "unverified"
    access_status: str = "not_retrieved"


class EvidenceDocument(BaseModel):
    """Specific versioned document instance belonging to an EvidenceSource."""

    model_config = ConfigDict(extra="forbid")

    document_id: NonEmptyStr
    source_id: NonEmptyStr
    document_version: NonEmptyStr
    published_date: date | None = None
    section_count: int | None = Field(default=None, ge=0)
    checksum: str | None = None


class EvidenceChunk(BaseModel):
    """Indexed passage preserving exact provenance back to EvidenceDocument & Source."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: NonEmptyStr
    document_id: NonEmptyStr
    source_id: NonEmptyStr
    document_version: NonEmptyStr
    section_path: str | None = None
    page_label: str | None = None
    excerpt: NonEmptyStr
    content_checksum: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_evidence_reference(self, *, published_date: date | None = None) -> EvidenceReference:
        """Convert to existing evaluation EvidenceReference schema without duplication."""
        return EvidenceReference(
            chunk_id=self.chunk_id,
            source_id=self.source_id,
            source_version=self.document_version,
            section=self.section_path,
            published_date=published_date,
            metadata={"document_id": self.document_id, **self.metadata},
        )


class RetrievalConfiguration(BaseModel):
    """Retrieval execution configuration preserving reproducibility identifiers."""

    model_config = ConfigDict(extra="forbid")

    corpus_version: NonEmptyStr
    corpus_checksum: str | None = None
    retrieval_method: RetrievalMethod = RetrievalMethod.MOCK
    top_k: int = Field(default=5, gt=0)
    min_score: float | None = Field(default=None, ge=0.0)
    embedding_model_id: str | None = None
    metadata_filters: dict[str, str | list[str]] = Field(default_factory=dict)


class RetrievalQuery(BaseModel):
    """Provider-independent retrieval query passed to an EvidenceRetriever."""

    model_config = ConfigDict(extra="forbid")

    query_text: NonEmptyStr
    case_id: NonEmptyStr | None = None
    metadata_filters: dict[str, str | list[str]] = Field(default_factory=dict)
    config: RetrievalConfiguration


class RetrievedEvidence(BaseModel):
    """Ranked retrieved evidence chunk (never equates retrieval with claim entailment)."""

    model_config = ConfigDict(extra="forbid")

    chunk: EvidenceChunk
    score: float = Field(ge=0.0)
    rank: int = Field(ge=1)
    retrieval_method: RetrievalMethod
    supports_claim_verified: Literal[False] = False


class RetrievalResult(BaseModel):
    """Structured retrieval outcome separating success, empty, not_configured, and failure."""

    model_config = ConfigDict(extra="forbid")

    status: RetrievalStatus
    corpus_version: NonEmptyStr
    retrieval_method: RetrievalMethod
    executed: bool
    total_candidates: int = Field(default=0, ge=0)
    items: list[RetrievedEvidence] = Field(default_factory=list)
    incomplete_reason: str | None = None
    error_message: str | None = None

    @model_validator(mode="after")
    def _validate_result_consistency(self) -> "RetrievalResult":
        if self.status == RetrievalStatus.EMPTY and (not self.executed or self.items):
            raise ValueError("status='empty' requires executed=True and items=[].")
        if self.status in {RetrievalStatus.NOT_CONFIGURED, RetrievalStatus.SKIPPED} and (
            self.executed or self.items
        ):
            raise ValueError(f"status='{self.status.value}' requires executed=False and items=[].")
        if self.status == RetrievalStatus.FAILED:
            if not self.error_message:
                raise ValueError("status='failed' requires an explicit error_message.")
        if self.status == RetrievalStatus.PARTIAL and not self.incomplete_reason:
            raise ValueError("status='partial' requires an explicit incomplete_reason.")
        return self


@runtime_checkable
class EvidenceRetriever(Protocol):
    """Protocol implemented by RAG retrieval backends and deterministic mocks."""

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        """Retrieve ranked evidence chunks without fabricating citations on empty/failure."""
        ...
