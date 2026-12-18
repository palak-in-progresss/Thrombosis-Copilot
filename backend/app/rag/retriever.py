"""Lightweight deterministic lexical retriever over licence-verified M6 corpus chunks."""

from collections import Counter
import math
from pathlib import Path
import re
from typing import Any, ClassVar

from app.rag.contracts import (
    EvidenceChunk,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
    RetrievedEvidence,
)
from app.rag.corpus import (
    APPROVED_REUSE_LICENCES,
    DEFAULT_CORPUS_PATH,
    EXCLUDED_UNLICENSED_SOURCE_IDS,
    CorpusIngestionError,
    LicensedCorpusManifest,
    load_licensed_corpus,
    normalize_licence_name,
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "into",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "vs",
        "versus",
        "with",
    }
)


def _stem_token(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _tokenize(text: str) -> list[str]:
    tokens = []
    for raw in _TOKEN_RE.findall(text.lower()):
        if raw in _STOPWORDS or len(raw) < 2:
            continue
        tokens.append(_stem_token(raw))
    return tokens


def _matches_metadata_filters(
    chunk: EvidenceChunk,
    filters: dict[str, str | list[str]],
) -> bool:
    for key, expected in filters.items():
        if key == "source_id":
            actual_val: Any = chunk.source_id
        else:
            actual_val = chunk.metadata.get(key)
        if actual_val is None:
            return False
        expected_set = {expected} if isinstance(expected, str) else set(expected)
        if isinstance(actual_val, list):
            if not expected_set.intersection(str(item) for item in actual_val):
                return False
        elif str(actual_val) not in expected_set:
            return False
    return True


class LicensedCorpusRetriever:
    """Deterministic local BM25-style retriever over licence-cleared M6 corpus chunks.

    Enforces source licence validation at construction and before returning results,
    never uses external network services, and never fabricates citations.
    """

    makes_external_calls: ClassVar[bool] = False

    def __init__(
        self,
        manifest: LicensedCorpusManifest,
        *,
        include_pending_licence_verification: bool = False,
    ) -> None:
        if not isinstance(manifest, LicensedCorpusManifest):
            raise CorpusIngestionError("LicensedCorpusRetriever requires a valid LicensedCorpusManifest.")
        # Re-validate manifest fail-closed in case a caller passed an altered instance
        validated = LicensedCorpusManifest.model_validate(manifest.model_dump(mode="python"))
        self._manifest = validated
        self._include_pending_licence_verification = bool(include_pending_licence_verification)
        self._sources = validated.source_map()
        self._excluded_pending_source_ids = tuple(
            sorted(
                src.source_id
                for src in validated.sources
                if src.licence_verification_status != "verified_in_source_record"
            )
        )

        all_chunks = validated.build_chunks()
        if self._include_pending_licence_verification:
            self._chunks = all_chunks
        else:
            self._chunks = tuple(
                ch
                for ch in all_chunks
                if ch.metadata.get("licence_verification_status") == "verified_in_source_record"
            )
            if not self._chunks:
                raise CorpusIngestionError(
                    "No sources with verified licence status ('verified_in_source_record') "
                    "are available for active corpus retrieval."
                )

        self._checksum = validated.corpus_checksum()

        self._doc_tokens: dict[str, Counter[str]] = {}
        self._doc_lengths: dict[str, int] = {}
        df: Counter[str] = Counter()
        for chunk in self._chunks:
            tags_str = " ".join(str(t) for t in chunk.metadata.get("topic_tags", []))
            searchable = f"{chunk.source_id} {chunk.section_path or ''} {tags_str} {chunk.excerpt}"
            tokens = _tokenize(searchable)
            counts = Counter(tokens)
            self._doc_tokens[chunk.chunk_id] = counts
            self._doc_lengths[chunk.chunk_id] = len(tokens)
            for term in counts:
                df[term] += 1

        total_docs = len(self._chunks)
        self._avg_dl = (
            sum(self._doc_lengths.values()) / total_docs if total_docs > 0 else 1.0
        )
        self._idf = {
            term: math.log(1.0 + (total_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    @classmethod
    def from_json_file(
        cls,
        path: Path,
        *,
        include_pending_licence_verification: bool = False,
    ) -> "LicensedCorpusRetriever":
        """Load and validate manifest directly from disk."""
        return cls(
            load_licensed_corpus(path),
            include_pending_licence_verification=include_pending_licence_verification,
        )

    @classmethod
    def from_default_corpus(
        cls,
        *,
        include_pending_licence_verification: bool = False,
    ) -> "LicensedCorpusRetriever":
        """Load default M6 CC BY 4.0 corpus (excluding pending-licence sources by default)."""
        return cls.from_json_file(
            DEFAULT_CORPUS_PATH,
            include_pending_licence_verification=include_pending_licence_verification,
        )

    @property
    def includes_pending_licence_verification(self) -> bool:
        """Return whether pending-licence candidate sources were explicitly included (eval-only)."""
        return self._include_pending_licence_verification

    @property
    def excluded_pending_source_ids(self) -> tuple[str, ...]:
        """Return source IDs excluded due to pending human licence verification."""
        return self._excluded_pending_source_ids

    @property
    def corpus_version(self) -> str:
        """Return manifest corpus version string."""
        return self._manifest.corpus_version

    @property
    def corpus_checksum(self) -> str:
        """Return deterministic SHA-256 digest of the active corpus."""
        return self._checksum

    @property
    def chunks(self) -> tuple[EvidenceChunk, ...]:
        """Return immutable validated corpus chunks."""
        return self._chunks

    def _assert_chunk_licence_valid(self, chunk: EvidenceChunk) -> None:
        if chunk.source_id in EXCLUDED_UNLICENSED_SOURCE_IDS or chunk.source_id not in self._sources:
            raise CorpusIngestionError(f"Unapproved or unknown source_id '{chunk.source_id}'.")
        source = self._sources[chunk.source_id]
        meta = chunk.metadata

        raw_licence = str(meta.get("licence", ""))
        if normalize_licence_name(raw_licence) not in APPROVED_REUSE_LICENCES:
            raise CorpusIngestionError(f"Chunk '{chunk.chunk_id}' lacks approved reuse licence.")

        licence_url = meta.get("licence_url")
        if not isinstance(licence_url, str) or not (
            licence_url.startswith("https://") or licence_url.startswith("http://")
        ):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks valid http(s) licence_url attribution."
            )
        if not meta.get("permitted_usage"):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks mandatory permitted_usage attribution."
            )
        licence_ver_status = meta.get("licence_verification_status")
        if licence_ver_status not in {
            "verified_in_source_record",
            "pending_human_verification",
        }:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks explicit licence_verification_status."
            )
        if (
            not self._include_pending_licence_verification
            and licence_ver_status != "verified_in_source_record"
        ):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' belongs to source '{chunk.source_id}' whose "
                "licence verification is still pending and excluded from active retrieval."
            )
        if meta.get("source_inspection_scope") != source.source_inspection_scope:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' source_inspection_scope disagrees with parent source."
            )
        if (
            meta.get("full_text_retrieved") is not source.full_text_retrieved
            or meta.get("full_text_reviewed") is not source.full_text_reviewed
        ):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' full_text retrieval/review flags disagree with source."
            )
        if not source.full_text_retrieved and meta.get("full_text_access_date") is not None:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' claims full_text_access_date while unretrieved."
            )
        if not meta.get("metadata_checked_date"):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks metadata_checked_date provenance."
            )

        excerpt_type = meta.get("excerpt_type")
        if excerpt_type not in {"derived_summary", "verbatim_excerpt"}:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks validated excerpt_type provenance."
            )
        mod_notice = meta.get("modification_notice")
        if not isinstance(mod_notice, str) or not mod_notice.strip():
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' lacks non-empty modification_notice metadata."
            )
        if excerpt_type == "derived_summary" and (
            meta.get("modification_status") != "modified_derived_summary"
        ):
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' derived_summary lacks 'modified_derived_summary' status."
            )

        citation = meta.get("citation")
        if not isinstance(citation, str) or licence_url not in citation:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' citation omits required CC licence URL '{licence_url}'."
            )
        if meta.get("clinical_approved") is not False:
            raise CorpusIngestionError(
                f"Chunk '{chunk.chunk_id}' failed non-clinical approval boundary invariant."
            )

    def _score_chunk(self, query_terms: list[str], chunk: EvidenceChunk) -> float:
        counts = self._doc_tokens.get(chunk.chunk_id)
        if not counts or not query_terms:
            return 0.0

        dl = max(self._doc_lengths.get(chunk.chunk_id, 1), 1)
        k1 = 1.2
        b = 0.75
        raw_score = 0.0
        matched_terms = 0
        for term in set(query_terms):
            tf = counts.get(term, 0)
            if tf <= 0:
                continue
            matched_terms += 1
            idf = self._idf.get(term, 0.5)
            denom = tf + k1 * (1.0 - b + b * (dl / self._avg_dl))
            raw_score += idf * ((tf * (k1 + 1.0)) / denom)

        if matched_terms == 0:
            return 0.0

        # Normalize softly while rewarding higher query term coverage
        coverage = matched_terms / len(set(query_terms))
        return round(raw_score * (0.5 + 0.5 * coverage), 6)

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        """Retrieve ranked, licence-verified chunks matching query text and metadata filters."""
        if not isinstance(query, RetrievalQuery):
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=self._manifest.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                executed=False,
                total_candidates=0,
                items=[],
                error_message="Malformed RetrievalQuery supplied to LicensedCorpusRetriever.",
            )

        query_terms = _tokenize(query.query_text)
        if not query_terms:
            return RetrievalResult(
                status=RetrievalStatus.EMPTY,
                corpus_version=self._manifest.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                executed=True,
                total_candidates=0,
                items=[],
            )

        scored: list[tuple[float, EvidenceChunk]] = []
        try:
            for chunk in self._chunks:
                self._assert_chunk_licence_valid(chunk)
                if query.metadata_filters and not _matches_metadata_filters(
                    chunk, query.metadata_filters
                ):
                    continue
                score = self._score_chunk(query_terms, chunk)
                if score <= 0.0:
                    continue
                if query.config.min_score is not None and score < query.config.min_score:
                    continue
                scored.append((score, chunk))
        except CorpusIngestionError as exc:
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=self._manifest.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                executed=False,
                total_candidates=0,
                items=[],
                error_message=f"Corpus licence enforcement error: {exc}",
            )

        if not scored:
            return RetrievalResult(
                status=RetrievalStatus.EMPTY,
                corpus_version=self._manifest.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                executed=True,
                total_candidates=0,
                items=[],
            )

        scored.sort(key=lambda pair: (-pair[0], pair[1].chunk_id))
        top_items = scored[: query.config.top_k]
        results = [
            RetrievedEvidence(
                chunk=chunk,
                score=score,
                rank=idx,
                retrieval_method=RetrievalMethod.BM25,
                supports_claim_verified=False,
            )
            for idx, (score, chunk) in enumerate(top_items, start=1)
        ]
        return RetrievalResult(
            status=RetrievalStatus.SUCCESS,
            corpus_version=self._manifest.corpus_version,
            retrieval_method=RetrievalMethod.BM25,
            executed=True,
            total_candidates=len(scored),
            items=results,
        )
