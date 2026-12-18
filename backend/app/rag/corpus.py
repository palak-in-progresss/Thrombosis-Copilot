"""Licence-enforced minimal evidence corpus manifest and deterministic chunk ingestion (M6)."""

from datetime import date
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from app.config import REPO_ROOT
from app.rag.contracts import EvidenceChunk, EvidenceDocument, EvidenceSource
from app.schemas.evaluation import NonEmptyStr

DEFAULT_CORPUS_PATH = REPO_ROOT / "data" / "corpus" / "minimal_cat_corpus.json"

APPROVED_REUSE_LICENCES: frozenset[str] = frozenset(
    {
        "CC BY 4.0",
        "CC0 1.0",
    }
)

_DISALLOWED_PERMISSION_MARKERS = re.compile(
    r"(?:all\s+rights\s+reserved|ash\s+copyright|nc-nd|non-?derivative|restricted|unknown|unclear|paywalled)",
    re.IGNORECASE,
)
_MODIFICATION_MARKER_RE = re.compile(
    r"(?:derived|summar|adapt|modif|paraphras)",
    re.IGNORECASE,
)
_CONTRADICTORY_VERBATIM_RE = re.compile(
    r"(?:\bunmodified\b|(?<!non[- ])\bverbatim\b)",
    re.IGNORECASE,
)

EXCLUDED_UNLICENSED_SOURCE_IDS: frozenset[str] = frozenset({"SRC-CH-001"})

SourceInspectionScope = Literal["full_text_reviewed", "abstract_only"]
ExcerptType = Literal["derived_summary", "verbatim_excerpt"]
LicenceVerificationStatus = Literal["verified_in_source_record", "pending_human_verification"]


class CorpusIngestionError(ValueError):
    """Raised fail-closed when corpus sources or passages fail licence or metadata governance."""


def normalize_licence_name(raw_licence: str) -> str:
    """Normalize whitespace/casing cleanly without relaxing exact licence whitelist matching."""
    cleaned = " ".join(raw_licence.strip().split()).upper()
    if cleaned in {"CC-BY-4.0", "CC-BY 4.0", "CC BY 4.0"}:
        return "CC BY 4.0"
    if cleaned in {"CC0", "CC0-1.0", "CC0 1.0"}:
        return "CC0 1.0"
    return " ".join(raw_licence.strip().split())


def compute_deterministic_chunk_id(
    *,
    source_id: str,
    document_id: str,
    document_version: str,
    section_path: str,
    chunk_index: int,
) -> str:
    """Compute a deterministic, reproducible chunk identifier from immutable source provenance."""
    canonical = "|".join(
        [
            source_id.strip(),
            document_id.strip(),
            document_version.strip(),
            section_path.strip(),
            str(chunk_index),
        ]
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]
    return f"M6-{source_id.strip()}-{chunk_index:02d}-{digest}"


def canonical_passage_checksum(text: str) -> str:
    """Compute SHA-256 checksum over normalized chunk text."""
    digest = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


class ExcludedSourceAuditEntry(BaseModel):
    """Explicit record documenting sources excluded due to copyright or unclear reuse rights."""

    model_config = ConfigDict(extra="forbid")

    source_id: NonEmptyStr
    reason: NonEmptyStr


class LicensedSourceRecord(BaseModel):
    """Bibliographic and licence-clearance record mandatory for every ingested M6 source."""

    model_config = ConfigDict(extra="forbid")

    source_id: NonEmptyStr
    title: NonEmptyStr
    authors: NonEmptyStr
    publication_year: int = Field(ge=1950, le=2100)
    journal: NonEmptyStr
    doi: str | None = None
    pmcid: str | None = None
    source_url: NonEmptyStr
    licence: NonEmptyStr
    licence_url: NonEmptyStr
    licence_verification_status: LicenceVerificationStatus
    licence_verification_note: NonEmptyStr
    source_inspection_scope: SourceInspectionScope
    full_text_retrieved: bool
    full_text_reviewed: bool
    full_text_access_date: date | None = None
    metadata_checked_date: date
    permitted_usage: NonEmptyStr
    limitations: NonEmptyStr
    clinical_approved: Literal[False] = False

    @field_validator("source_id")
    @classmethod
    def _reject_explicitly_excluded_sources(cls, value: str) -> str:
        if value in EXCLUDED_UNLICENSED_SOURCE_IDS:
            raise CorpusIngestionError(
                f"Source '{value}' is explicitly excluded from corpus ingestion due to copyright restrictions."
            )
        return value

    @field_validator("licence")
    @classmethod
    def _enforce_approved_reuse_licence(cls, value: str) -> str:
        if _DISALLOWED_PERMISSION_MARKERS.search(value):
            raise CorpusIngestionError(
                f"Source licence '{value}' carries restricted or unclear reuse rights; ingestion rejected."
            )
        normalized = normalize_licence_name(value)
        if normalized not in APPROVED_REUSE_LICENCES:
            raise CorpusIngestionError(
                f"Source licence '{value}' is not in APPROVED_REUSE_LICENCES "
                f"({sorted(APPROVED_REUSE_LICENCES)}); open access or PMC presence alone is insufficient."
            )
        return normalized

    @field_validator("licence_url", "source_url")
    @classmethod
    def _validate_http_url(cls, value: str) -> str:
        if not (value.startswith("https://") or value.startswith("http://")):
            raise CorpusIngestionError("Source and licence URLs must use explicit http(s):// URIs.")
        return value

    @field_validator("permitted_usage")
    @classmethod
    def _validate_permitted_usage_note(cls, value: str) -> str:
        if _DISALLOWED_PERMISSION_MARKERS.search(value):
            raise CorpusIngestionError(
                "permitted_usage indicates restricted, non-derivative, or unclear terms."
            )
        return value

    @model_validator(mode="after")
    def _require_doi_or_pmcid(self) -> "LicensedSourceRecord":
        if not (self.doi or self.pmcid):
            raise CorpusIngestionError(
                f"Source '{self.source_id}' must provide a DOI or PMCID identifier."
            )
        return self

    @model_validator(mode="after")
    def _validate_inspection_and_licence_consistency(self) -> "LicensedSourceRecord":
        if self.source_inspection_scope == "abstract_only":
            if self.full_text_retrieved or self.full_text_reviewed or self.full_text_access_date is not None:
                raise CorpusIngestionError(
                    f"Source '{self.source_id}' is marked 'abstract_only' and must not claim "
                    "full_text_retrieved, full_text_reviewed, or full_text_access_date."
                )
        elif self.source_inspection_scope == "full_text_reviewed":
            if (
                not self.full_text_retrieved
                or not self.full_text_reviewed
                or self.full_text_access_date is None
            ):
                raise CorpusIngestionError(
                    f"Source '{self.source_id}' is marked 'full_text_reviewed' without matching "
                    "full_text_retrieved=True, full_text_reviewed=True, and full_text_access_date."
                )
        if self.full_text_access_date is not None and not self.full_text_retrieved:
            raise CorpusIngestionError(
                f"Source '{self.source_id}' sets full_text_access_date while full_text_retrieved=False."
            )
        if (
            self.licence_verification_status == "verified_in_source_record"
            and "pending" in self.licence_verification_note.lower()
        ):
            raise CorpusIngestionError(
                f"Source '{self.source_id}' has conflicting licence_verification_status and note."
            )
        return self

    def format_citation(self, *, excerpt_type: ExcerptType | None = None) -> str:
        """Return compact attribution string including DOI/URL, licence URL, and adaptation status."""
        locator = f"DOI: {self.doi} ({self.source_url})" if self.doi else self.source_url
        if excerpt_type == "derived_summary":
            excerpt_note = "; derived summary (adapted)"
        elif excerpt_type == "verbatim_excerpt":
            excerpt_note = "; verbatim excerpt"
        else:
            excerpt_note = ""
        return (
            f"{self.authors} ({self.publication_year}). {self.title} "
            f"{self.journal}. {locator} "
            f"[{self.licence}: {self.licence_url}; licence_verification: {self.licence_verification_status}{excerpt_note}]"
        )

    def to_evidence_source(self) -> EvidenceSource:
        """Project into existing Phase 2A.2 EvidenceSource contract."""
        return EvidenceSource(
            source_id=self.source_id,
            title=self.title,
            source_type=f"licensed_oa ({self.licence})",
            publication_year=self.publication_year,
            url_or_doi=self.doi or self.source_url,
            currency_status="verified_bibliographic_only",
            access_status=f"licensed_{self.licence.lower().replace(' ', '_')}",
        )


class CorpusPassageRecord(BaseModel):
    """Single source-linked passage prior to deterministic EvidenceChunk projection."""

    model_config = ConfigDict(extra="forbid")

    source_id: NonEmptyStr
    document_id: NonEmptyStr
    document_version: NonEmptyStr
    section_path: NonEmptyStr
    page_label: NonEmptyStr
    chunk_index: int = Field(ge=1)
    source_inspection_scope: SourceInspectionScope
    excerpt_type: ExcerptType
    modification_notice: NonEmptyStr
    topic_tags: list[NonEmptyStr] = Field(min_length=1)
    text: NonEmptyStr

    @model_validator(mode="after")
    def _validate_modification_metadata(self) -> "CorpusPassageRecord":
        if self.excerpt_type == "derived_summary":
            if not _MODIFICATION_MARKER_RE.search(self.modification_notice):
                raise CorpusIngestionError(
                    f"Passage '{self.source_id}' chunk {self.chunk_index} is 'derived_summary' "
                    "and must include an explicit adaptation/summary modification_notice."
                )
            if _CONTRADICTORY_VERBATIM_RE.search(self.modification_notice):
                raise CorpusIngestionError(
                    f"Passage '{self.source_id}' chunk {self.chunk_index} cannot mark a "
                    "derived_summary as verbatim or unmodified."
                )
        return self

    def to_evidence_document(self) -> EvidenceDocument:
        """Project into existing Phase 2A.2 EvidenceDocument contract."""
        return EvidenceDocument(
            document_id=self.document_id,
            source_id=self.source_id,
            document_version=self.document_version,
            checksum=canonical_passage_checksum(self.text),
        )

    def to_evidence_chunk(self, source: LicensedSourceRecord) -> EvidenceChunk:
        """Build deterministic EvidenceChunk preserving full licence & citation provenance."""
        chunk_id = compute_deterministic_chunk_id(
            source_id=self.source_id,
            document_id=self.document_id,
            document_version=self.document_version,
            section_path=self.section_path,
            chunk_index=self.chunk_index,
        )
        modification_status = (
            "modified_derived_summary"
            if self.excerpt_type == "derived_summary"
            else "unmodified_verbatim_excerpt"
        )
        return EvidenceChunk(
            chunk_id=chunk_id,
            document_id=self.document_id,
            source_id=self.source_id,
            document_version=self.document_version,
            section_path=self.section_path,
            page_label=self.page_label,
            excerpt=self.text,
            content_checksum=canonical_passage_checksum(self.text),
            metadata={
                "pathway": "ash_topic6_cat",
                "topic_tags": list(self.topic_tags),
                "source_id": source.source_id,
                "title": source.title,
                "authors": source.authors,
                "publication_year": source.publication_year,
                "doi": source.doi,
                "pmcid": source.pmcid,
                "source_url": source.source_url,
                "licence": source.licence,
                "licence_url": source.licence_url,
                "licence_verification_status": source.licence_verification_status,
                "licence_verification_note": source.licence_verification_note,
                "source_inspection_scope": self.source_inspection_scope,
                "full_text_retrieved": source.full_text_retrieved,
                "full_text_reviewed": source.full_text_reviewed,
                "full_text_access_date": (
                    source.full_text_access_date.isoformat()
                    if source.full_text_access_date is not None
                    else None
                ),
                "metadata_checked_date": source.metadata_checked_date.isoformat(),
                "excerpt_type": self.excerpt_type,
                "modification_status": modification_status,
                "modification_notice": self.modification_notice,
                "permitted_usage": source.permitted_usage,
                "clinical_approved": False,
                "citation": source.format_citation(excerpt_type=self.excerpt_type),
            },
        )


class LicensedCorpusManifest(BaseModel):
    """Complete validated prototype corpus manifest enforcing licence and chunk integrity."""

    model_config = ConfigDict(extra="forbid")

    corpus_version: NonEmptyStr
    research_boundary: NonEmptyStr
    excluded_sources_audit: list[ExcludedSourceAuditEntry] = Field(default_factory=list)
    sources: list[LicensedSourceRecord] = Field(min_length=1)
    passages: list[CorpusPassageRecord] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_corpus_integrity(self) -> "LicensedCorpusManifest":
        seen_source_ids: set[str] = set()
        sources_by_id: dict[str, LicensedSourceRecord] = {}
        for src in self.sources:
            if src.source_id in seen_source_ids:
                raise CorpusIngestionError(f"Duplicate source_id '{src.source_id}' in corpus.")
            seen_source_ids.add(src.source_id)
            sources_by_id[src.source_id] = src

        seen_chunk_ids: set[str] = set()
        for passage in self.passages:
            if passage.source_id not in sources_by_id:
                raise CorpusIngestionError(
                    f"Passage references unknown or excluded source_id '{passage.source_id}'."
                )
            src = sources_by_id[passage.source_id]
            if passage.source_inspection_scope != src.source_inspection_scope:
                raise CorpusIngestionError(
                    f"Passage '{passage.source_id}' chunk {passage.chunk_index} inspection scope "
                    f"'{passage.source_inspection_scope}' disagrees with source '{src.source_inspection_scope}'."
                )
            if (
                src.source_inspection_scope == "abstract_only"
                and "abstract" not in passage.page_label.lower()
            ):
                raise CorpusIngestionError(
                    f"Passage '{passage.source_id}' chunk {passage.chunk_index} is 'abstract_only' "
                    "and must clearly reflect abstract provenance in page_label."
                )
            chunk = passage.to_evidence_chunk(src)
            if chunk.chunk_id in seen_chunk_ids:
                raise CorpusIngestionError(
                    f"Duplicate deterministic chunk_id '{chunk.chunk_id}' detected."
                )
            seen_chunk_ids.add(chunk.chunk_id)

        return self

    def build_chunks(self) -> tuple[EvidenceChunk, ...]:
        """Materialize immutable EvidenceChunk records ordered deterministically by chunk_id."""
        sources_by_id = {src.source_id: src for src in self.sources}
        chunks = [p.to_evidence_chunk(sources_by_id[p.source_id]) for p in self.passages]
        chunks.sort(key=lambda item: item.chunk_id)
        return tuple(chunks)

    def source_map(self) -> dict[str, LicensedSourceRecord]:
        """Return validated source metadata keyed by source_id."""
        return {src.source_id: src for src in self.sources}

    def corpus_checksum(self) -> str:
        """Compute deterministic SHA-256 digest over canonical manifest JSON."""
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return f"sha256:{hashlib.sha256(canonical.encode('utf-8')).hexdigest()}"

    @classmethod
    def ingest(cls, raw_data: Any) -> "LicensedCorpusManifest":
        """Validate and ingest raw manifest data, failing closed with CorpusIngestionError."""
        try:
            return cls.model_validate(raw_data)
        except CorpusIngestionError:
            raise
        except ValidationError as exc:
            raise CorpusIngestionError(
                f"Corpus manifest failed strict licence/schema validation: {exc}"
            ) from exc


def load_licensed_corpus(path: Path | None = None) -> LicensedCorpusManifest:
    """Load and strictly validate a licensed corpus JSON manifest, failing closed on any error."""
    target = path or DEFAULT_CORPUS_PATH
    try:
        raw_text = target.read_text(encoding="utf-8")
        raw_data: Any = json.loads(raw_text)
    except Exception as exc:
        raise CorpusIngestionError(
            f"Unable to read licensed corpus manifest at '{target.name}': {type(exc).__name__}"
        ) from exc

    return LicensedCorpusManifest.ingest(raw_data)
