"""Application-level append-only audit and version metadata persistence service.

Guarantee boundary:
    Application-level append-only checks prevent updates and deletes through normal
    service methods and SQLAlchemy ORM flushes. This is NOT equivalent to cryptographic
    immutability, tamper-proof ledger storage, or protection against privileged database
    administrators executing direct SQL statements.
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.allowlist import (
    MetadataAllowlistError,
    canonical_snapshot_hash,
    validate_allowlisted_metadata,
    validate_no_forbidden_metadata,
)
from app.audit.errors import (
    AuditAppendOnlyViolationError,
    AuditIntegrityError,
    AuditRecordNotFoundError,
    AuditServiceError,
    AuditValidationError,
    SyntheticCaseConflictError,
    VersionChecksumConflictError,
    validate_sha256_hex as _validate_sha256_hex,
)
from app.audit.metadata import canonical_sha256
from app.audit.reconstruction import (
    get_persisted_case_summary,
    reconstruct_case_audit_history,
    reconstruct_evaluation_by_id,
)
from app.db.session import managed_transaction
from app.models.audit import AuditEventRecord
from app.models.auth import AuthAuditEventRecord
from app.models.case import SyntheticCaseRecord
from app.models.version import ComponentType, ComponentVersionRecord
from app.schemas.case import CaseAuditMetadata, SyntheticCaseRequest
from app.schemas.reconstruction import (
    CaseAuditHistoryResponse,
    PersistedCaseResponse,
    ReconstructedEvaluationResponse,
)

if TYPE_CHECKING:
    from app.orchestration.orchestrator import OrchestratedAuditBundle

__all__ = [
    "AppendOnlyAuditService",
    "AuditAppendOnlyViolationError",
    "AuditEventCreateInput",
    "AuditIntegrityError",
    "AuditRecordNotFoundError",
    "AuditServiceError",
    "AuditValidationError",
    "ComponentVersionCreateInput",
    "SyntheticCaseConflictError",
    "SyntheticCaseCreateInput",
    "VersionChecksumConflictError",
]


def _validate_metadata_dict(metadata: dict[str, Any]) -> dict[str, Any]:
    try:
        validate_no_forbidden_metadata(metadata)
    except MetadataAllowlistError as exc:
        raise AuditValidationError(str(exc)) from exc
    return dict(metadata)


@event.listens_for(Session, "before_flush")
def _reject_audit_event_orm_mutations(session: Session, _flush_context: Any, _instances: Any) -> None:
    """Block ORM-level updates or deletes on persisted audit records."""
    for obj in session.dirty:
        if isinstance(obj, (AuditEventRecord, AuthAuditEventRecord)):
            raise AuditAppendOnlyViolationError(
                f"{type(obj).__name__} is append-only at the application layer; updates are rejected."
            )
    for obj in session.deleted:
        if isinstance(obj, (AuditEventRecord, AuthAuditEventRecord)):
            raise AuditAppendOnlyViolationError(
                f"{type(obj).__name__} is append-only at the application layer; deletes are rejected."
            )


class SyntheticCaseCreateInput(BaseModel):
    """Validated input DTO for persisting a non-clinical synthetic case row."""

    model_config = ConfigDict(extra="forbid")

    synthetic_case_id: str = Field(min_length=1, max_length=64)
    is_synthetic_only: Literal[True] = True
    canonical_input_sha256: str
    input_schema_version: str = Field(min_length=1, max_length=64)
    processing_status: str = Field(min_length=1, max_length=64)

    @field_validator("canonical_input_sha256")
    @classmethod
    def _check_input_hash(cls, value: str) -> str:
        return _validate_sha256_hex(value, "canonical_input_sha256")

    @classmethod
    def from_request_and_metadata(
        cls,
        request: SyntheticCaseRequest,
        metadata: CaseAuditMetadata,
    ) -> "SyntheticCaseCreateInput":
        """Build persistence DTO from an evaluated request without storing raw clinical payload."""
        computed_hash = canonical_sha256(request.model_dump(mode="json"))
        return cls(
            synthetic_case_id=request.synthetic_case_id,
            is_synthetic_only=True,
            canonical_input_sha256=metadata.input_snapshot_hash or computed_hash,
            input_schema_version=metadata.schema_version,
            processing_status=metadata.processing_status.value,
        )


class AuditEventCreateInput(BaseModel):
    """Validated input DTO for inserting an append-only audit event."""

    model_config = ConfigDict(extra="forbid")

    event_type: str = Field(min_length=1, max_length=64)
    input_hash: str
    output_hash: str | None = None
    case_record_id: uuid.UUID | None = None
    synthetic_case_id: str | None = Field(default=None, min_length=1, max_length=64)
    ruleset_version: str | None = Field(default=None, max_length=64)
    evidence_corpus_version: str | None = Field(default=None, max_length=64)
    model_identifier: str | None = Field(default=None, max_length=128)
    model_revision: str | None = Field(default=None, max_length=128)
    prompt_version: str | None = Field(default=None, max_length=64)
    verifier_version: str | None = Field(default=None, max_length=64)
    verification_status: str | None = Field(default=None, max_length=64)
    human_review_status: str = Field(
        default="pending_clinician_review", min_length=1, max_length=64
    )
    structured_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("input_hash")
    @classmethod
    def _check_input_hash(cls, value: str) -> str:
        return _validate_sha256_hex(value, "input_hash")

    @field_validator("output_hash")
    @classmethod
    def _check_output_hash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_sha256_hex(value, "output_hash")

    @classmethod
    def from_case_audit_metadata(
        cls,
        metadata: CaseAuditMetadata,
        *,
        event_type: str = "synthetic_case_evaluated",
        case_record_id: uuid.UUID | None = None,
        verification_status: str | None = "not_evaluated",
        human_review_status: str = "pending_clinician_review",
        structured_metadata: dict[str, Any] | None = None,
    ) -> "AuditEventCreateInput":
        """Build an AuditEventCreateInput from existing CaseAuditMetadata."""
        extra_meta = dict(structured_metadata or {})
        extra_meta.setdefault("raw_payload_logged", metadata.raw_payload_logged)
        extra_meta.setdefault("processing_status", metadata.processing_status.value)
        extra_meta.setdefault("app_version", metadata.app_version)
        extra_meta.setdefault("schema_version", metadata.schema_version)

        return cls(
            event_type=event_type,
            input_hash=metadata.input_snapshot_hash,
            output_hash=metadata.response_hash,
            case_record_id=case_record_id,
            synthetic_case_id=metadata.synthetic_case_id,
            ruleset_version=metadata.rules_version_placeholder,
            evidence_corpus_version=metadata.retrieval_version_placeholder,
            verification_status=verification_status,
            human_review_status=human_review_status,
            structured_metadata=extra_meta,
        )


class ComponentVersionCreateInput(BaseModel):
    """Validated input DTO for registering component version metadata."""

    model_config = ConfigDict(extra="forbid")

    component_type: ComponentType
    component_identifier: str = Field(min_length=1, max_length=128)
    version_identifier: str = Field(min_length=1, max_length=64)
    revision_or_checksum: str | None = Field(default=None, max_length=128)
    structured_metadata: dict[str, Any] = Field(default_factory=dict)


class AppendOnlyAuditService:
    """Service enforcing application-level append-only audit persistence and atomic case logging."""

    def append_event(
        self,
        session: Session,
        event_input: AuditEventCreateInput,
        *,
        flush: bool = True,
    ) -> AuditEventRecord:
        """Insert a new audit event without modifying existing records."""
        sanitized_metadata = _validate_metadata_dict(event_input.structured_metadata)
        if event_input.event_type == "orchestrated_case_evaluated":
            try:
                snapshot = validate_allowlisted_metadata(sanitized_metadata)
            except MetadataAllowlistError as exc:
                raise AuditValidationError(str(exc)) from exc
            if (
                event_input.output_hash is None
                or canonical_snapshot_hash(snapshot) != event_input.output_hash
            ):
                raise AuditValidationError(
                    "Orchestrated audit event output_hash does not match canonical allowlisted snapshot."
                )
        record = AuditEventRecord(
            case_record_id=event_input.case_record_id,
            synthetic_case_id=event_input.synthetic_case_id,
            event_type=event_input.event_type,
            input_hash=event_input.input_hash,
            output_hash=event_input.output_hash,
            ruleset_version=event_input.ruleset_version,
            evidence_corpus_version=event_input.evidence_corpus_version,
            model_identifier=event_input.model_identifier,
            model_revision=event_input.model_revision,
            prompt_version=event_input.prompt_version,
            verifier_version=event_input.verifier_version,
            verification_status=event_input.verification_status,
            human_review_status=event_input.human_review_status,
            structured_metadata=sanitized_metadata,
        )
        session.add(record)
        if flush:
            session.flush()
        return record

    def create_case_with_audit_event(
        self,
        session: Session,
        case_input: SyntheticCaseCreateInput,
        event_input: AuditEventCreateInput,
    ) -> tuple[SyntheticCaseRecord, AuditEventRecord]:
        """Persist a SyntheticCaseRecord and linked AuditEventRecord atomically."""
        if (
            event_input.synthetic_case_id is not None
            and event_input.synthetic_case_id != case_input.synthetic_case_id
        ):
            raise AuditValidationError(
                "Audit event synthetic_case_id does not match case synthetic_case_id."
            )
        if event_input.input_hash != case_input.canonical_input_sha256:
            raise AuditValidationError(
                "Audit event input_hash must match case canonical_input_sha256."
            )

        with managed_transaction(session):
            case_record = SyntheticCaseRecord(
                synthetic_case_id=case_input.synthetic_case_id,
                is_synthetic_only=case_input.is_synthetic_only,
                canonical_input_sha256=case_input.canonical_input_sha256,
                input_schema_version=case_input.input_schema_version,
                processing_status=case_input.processing_status,
            )
            session.add(case_record)
            session.flush()

            linked_event_input = event_input.model_copy(
                update={
                    "case_record_id": case_record.id,
                    "synthetic_case_id": case_input.synthetic_case_id,
                }
            )
            audit_record = self.append_event(session, linked_event_input, flush=True)
            return case_record, audit_record

    def get_event(self, session: Session, event_id: uuid.UUID) -> AuditEventRecord | None:
        """Fetch an audit event by primary UUID."""
        return session.get(AuditEventRecord, event_id)

    def list_events_for_case(
        self,
        session: Session,
        *,
        case_record_id: uuid.UUID | None = None,
        synthetic_case_id: str | None = None,
    ) -> Sequence[AuditEventRecord]:
        """List audit events ordered chronologically for a case reference."""
        stmt = select(AuditEventRecord).order_by(AuditEventRecord.event_timestamp.asc())
        if case_record_id is not None:
            stmt = stmt.where(AuditEventRecord.case_record_id == case_record_id)
        if synthetic_case_id is not None:
            stmt = stmt.where(AuditEventRecord.synthetic_case_id == synthetic_case_id)
        return session.scalars(stmt).all()

    def register_component_version(
        self,
        session: Session,
        version_input: ComponentVersionCreateInput,
        *,
        flush: bool = True,
    ) -> ComponentVersionRecord:
        """Insert a version metadata record for a schema, ruleset, corpus, model, or verifier."""
        sanitized_metadata = _validate_metadata_dict(version_input.structured_metadata)
        record = ComponentVersionRecord(
            component_type=version_input.component_type.value,
            component_identifier=version_input.component_identifier,
            version_identifier=version_input.version_identifier,
            revision_or_checksum=version_input.revision_or_checksum,
            structured_metadata=sanitized_metadata,
        )
        session.add(record)
        if flush:
            session.flush()
        return record

    def list_component_versions(
        self,
        session: Session,
        *,
        component_type: ComponentType | None = None,
    ) -> Sequence[ComponentVersionRecord]:
        """List registered component versions ordered by creation timestamp."""
        stmt = select(ComponentVersionRecord).order_by(ComponentVersionRecord.created_at.asc())
        if component_type is not None:
            stmt = stmt.where(ComponentVersionRecord.component_type == component_type.value)
        return session.scalars(stmt).all()

    def get_case_by_synthetic_id(
        self, session: Session, synthetic_case_id: str
    ) -> SyntheticCaseRecord | None:
        """Look up a synthetic case record by its unique external synthetic_case_id."""
        stmt = select(SyntheticCaseRecord).where(
            SyntheticCaseRecord.synthetic_case_id == synthetic_case_id
        )
        return session.scalars(stmt).one_or_none()

    def get_or_create_synthetic_case(
        self,
        session: Session,
        case_input: SyntheticCaseCreateInput,
    ) -> SyntheticCaseRecord:
        """Return existing matching synthetic case or insert a new one concurrency-safely."""
        if case_input.is_synthetic_only is not True:
            raise AuditValidationError("SyntheticCaseCreateInput must assert is_synthetic_only=True.")

        existing = self.get_case_by_synthetic_id(session, case_input.synthetic_case_id)
        if existing is not None:
            if existing.is_synthetic_only is not True:
                raise AuditIntegrityError(
                    "Existing case record violates synthetic-only attestation invariant."
                )
            if existing.canonical_input_sha256 != case_input.canonical_input_sha256:
                raise SyntheticCaseConflictError(
                    "Synthetic case ID already exists with a different canonical input hash."
                )
            return existing

        try:
            with managed_transaction(session):
                record = SyntheticCaseRecord(
                    synthetic_case_id=case_input.synthetic_case_id,
                    is_synthetic_only=True,
                    canonical_input_sha256=case_input.canonical_input_sha256,
                    input_schema_version=case_input.input_schema_version,
                    processing_status=case_input.processing_status,
                )
                session.add(record)
                session.flush()
                return record
        except IntegrityError as exc:
            raced = self.get_case_by_synthetic_id(session, case_input.synthetic_case_id)
            if raced is None:
                raise AuditValidationError(
                    "Synthetic case insert failed constraint validation."
                ) from exc
            if raced.canonical_input_sha256 != case_input.canonical_input_sha256:
                raise SyntheticCaseConflictError(
                    "Synthetic case ID already exists with a different canonical input hash."
                ) from exc
            return raced

    def ensure_component_versions(
        self,
        session: Session,
        version_inputs: Sequence[ComponentVersionCreateInput],
    ) -> list[ComponentVersionRecord]:
        """Register or verify component version records idempotently inside a transaction."""
        deduped: dict[tuple[str, str, str], ComponentVersionCreateInput] = {}
        for item in version_inputs:
            _validate_metadata_dict(item.structured_metadata)
            key = (item.component_type.value, item.component_identifier, item.version_identifier)
            prior = deduped.get(key)
            if prior is not None and prior.revision_or_checksum != item.revision_or_checksum:
                raise VersionChecksumConflictError(
                    "Duplicate component version within request carries conflicting checksums."
                )
            deduped[key] = item

        resolved: list[ComponentVersionRecord] = []
        for key in sorted(deduped):
            item = deduped[key]
            stmt = select(ComponentVersionRecord).where(
                ComponentVersionRecord.component_type == item.component_type.value,
                ComponentVersionRecord.component_identifier == item.component_identifier,
                ComponentVersionRecord.version_identifier == item.version_identifier,
            )
            existing = session.scalars(stmt).one_or_none()
            if existing is not None:
                if existing.revision_or_checksum != item.revision_or_checksum:
                    raise VersionChecksumConflictError(
                        "Component version identifier conflicts with an existing checksum."
                    )
                resolved.append(existing)
                continue

            try:
                with managed_transaction(session):
                    created = self.register_component_version(session, item, flush=True)
                    resolved.append(created)
            except IntegrityError as exc:
                raced = session.scalars(stmt).one_or_none()
                if raced is None:
                    raise AuditValidationError(
                        "Component version registration failed constraint validation."
                    ) from exc
                if raced.revision_or_checksum != item.revision_or_checksum:
                    raise VersionChecksumConflictError(
                        "Component version identifier conflicts with an existing checksum."
                    ) from exc
                resolved.append(raced)

        return resolved

    def persist_orchestrated_evaluation(
        self,
        session: Session,
        bundle: "OrchestratedAuditBundle",
    ) -> tuple[SyntheticCaseRecord, AuditEventRecord, list[ComponentVersionRecord]]:
        """Atomically persist synthetic case, component versions, and immutable audit event."""
        case_input = bundle.case_create_input
        event_input = bundle.audit_event_input
        if case_input.is_synthetic_only is not True:
            raise AuditValidationError("Only synthetic-only cases may be persisted.")
        if (
            event_input.synthetic_case_id is not None
            and event_input.synthetic_case_id != case_input.synthetic_case_id
        ):
            raise AuditValidationError(
                "Audit event synthetic_case_id does not match case synthetic_case_id."
            )
        if event_input.input_hash != case_input.canonical_input_sha256:
            raise AuditValidationError(
                "Audit event input_hash must match case canonical_input_sha256."
            )
        if event_input.output_hash != bundle.output_snapshot_hash:
            raise AuditValidationError(
                "Audit event output_hash must match bundle output_snapshot_hash."
            )
        try:
            snapshot = validate_allowlisted_metadata(event_input.structured_metadata)
        except MetadataAllowlistError as exc:
            raise AuditValidationError(str(exc)) from exc
        if canonical_snapshot_hash(snapshot) != bundle.output_snapshot_hash:
            raise AuditValidationError(
                "Allowlisted snapshot canonical digest disagrees with output_snapshot_hash."
            )

        with managed_transaction(session):
            case_record = self.get_or_create_synthetic_case(session, case_input)
            version_records = self.ensure_component_versions(
                session, bundle.component_version_inputs
            )
            linked_event = event_input.model_copy(
                update={
                    "case_record_id": case_record.id,
                    "synthetic_case_id": case_record.synthetic_case_id,
                }
            )
            audit_record = self.append_event(session, linked_event, flush=True)
            return case_record, audit_record, version_records

    def reconstruct_evaluation(
        self,
        session: Session,
        audit_event_id: uuid.UUID,
        *,
        research_notice: str | None = None,
    ) -> ReconstructedEvaluationResponse:
        """Reconstruct a single historical evaluation strictly from persisted DB rows."""
        kwargs = {"research_notice": research_notice} if research_notice is not None else {}
        return reconstruct_evaluation_by_id(session, audit_event_id, **kwargs)

    def get_case_summary(
        self,
        session: Session,
        synthetic_case_id: str,
        *,
        research_notice: str | None = None,
    ) -> PersistedCaseResponse:
        """Fetch persisted case metadata and linked audit summary strictly from DB rows."""
        kwargs = {"research_notice": research_notice} if research_notice is not None else {}
        return get_persisted_case_summary(session, synthetic_case_id, **kwargs)

    def reconstruct_case_audit_history(
        self,
        session: Session,
        synthetic_case_id: str,
        *,
        research_notice: str | None = None,
    ) -> CaseAuditHistoryResponse:
        """Verify and reconstruct all chronological audit events for a synthetic case."""
        kwargs = {"research_notice": research_notice} if research_notice is not None else {}
        return reconstruct_case_audit_history(session, synthetic_case_id, **kwargs)

    def update_event(self, *args: Any, **kwargs: Any) -> None:
        """Explicitly reject update attempts on audit events."""
        raise AuditAppendOnlyViolationError(
            "Audit events are append-only at the application service layer; updates are rejected."
        )

    def delete_event(self, *args: Any, **kwargs: Any) -> None:
        """Explicitly reject delete attempts on audit events."""
        raise AuditAppendOnlyViolationError(
            "Audit events are append-only at the application service layer; deletes are rejected."
        )
