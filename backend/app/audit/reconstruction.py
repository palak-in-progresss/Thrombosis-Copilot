"""Read-only database audit reconstruction and cryptographic integrity verification (Step B2).

Strictly reconstructs historical evaluations from persisted PostgreSQL records (`audit_events`,
`synthetic_cases`, `component_versions`) without invoking rules engines, retrievers, LLMs,
verifiers, or live configuration settings. Fails closed on any hash, allowlist, or version drift.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.allowlist import (
    MetadataAllowlistError,
    canonical_snapshot_hash,
    validate_allowlisted_metadata,
)
from app.audit.errors import (
    AuditIntegrityError,
    AuditRecordNotFoundError,
    validate_sha256_hex,
)
from app.models.audit import AuditEventRecord
from app.models.case import SyntheticCaseRecord
from app.models.version import ComponentType, ComponentVersionRecord
from app.schemas.reconstruction import (
    CaseAuditEventSummary,
    CaseAuditHistoryResponse,
    PersistedCaseResponse,
    ReconstructedEvaluationResponse,
    RegisteredComponentVersionSummary,
)

_DEFAULT_RESEARCH_NOTICE = (
    "Research prototype only; not for clinical use, not validated for patient care, "
    "and never authorizes autonomous prescribing or clinical treatment decisions."
)


def verify_and_reconstruct_audit_event(
    session: Session,
    audit_record: AuditEventRecord,
    *,
    case_record: SyntheticCaseRecord | None = None,
    research_notice: str = _DEFAULT_RESEARCH_NOTICE,
) -> ReconstructedEvaluationResponse:
    """Verify hash, allowlist, case link, and registered component versions, failing closed on error."""
    if audit_record.case_record_id is None:
        raise AuditIntegrityError(
            "Audit event lacks a linked synthetic case foreign key and cannot be verified."
        )

    linked_case = case_record or session.get(SyntheticCaseRecord, audit_record.case_record_id)
    if linked_case is None:
        raise AuditIntegrityError("Linked synthetic case record is missing from persistence.")
    if linked_case.id != audit_record.case_record_id:
        raise AuditIntegrityError("Audit event case_record_id does not match linked synthetic case.")
    if linked_case.is_synthetic_only is not True:
        raise AuditIntegrityError("Persisted case record failed synthetic-only attestation invariant.")
    if audit_record.synthetic_case_id != linked_case.synthetic_case_id:
        raise AuditIntegrityError(
            "Audit event synthetic_case_id disagrees with linked synthetic case record."
        )

    try:
        normalized_event_input_hash = validate_sha256_hex(
            audit_record.input_hash, "audit_events.input_hash"
        )
        normalized_case_input_hash = validate_sha256_hex(
            linked_case.canonical_input_sha256, "synthetic_cases.canonical_input_sha256"
        )
    except ValueError as exc:
        raise AuditIntegrityError("Stored input hash failed SHA-256 format verification.") from exc

    if normalized_event_input_hash != normalized_case_input_hash:
        raise AuditIntegrityError(
            "Audit event input_hash does not match synthetic case canonical_input_sha256."
        )

    if not audit_record.output_hash:
        raise AuditIntegrityError("Audit event lacks an output_hash for snapshot verification.")
    try:
        normalized_output_hash = validate_sha256_hex(
            audit_record.output_hash, "audit_events.output_hash"
        )
    except ValueError as exc:
        raise AuditIntegrityError("Stored output_hash failed SHA-256 format verification.") from exc

    try:
        snapshot = validate_allowlisted_metadata(audit_record.structured_metadata)
    except MetadataAllowlistError as exc:
        raise AuditIntegrityError(
            "Persisted structured_metadata failed allowlist validation during reconstruction."
        ) from exc

    if snapshot.case_id != linked_case.synthetic_case_id:
        raise AuditIntegrityError(
            "Snapshot case_id disagrees with persisted synthetic_case_id."
        )

    recomputed_output_hash = canonical_snapshot_hash(snapshot)
    if recomputed_output_hash != normalized_output_hash:
        raise AuditIntegrityError(
            "Recomputed canonical snapshot hash does not match stored audit output_hash."
        )

    expected_audit_fields = snapshot.versions.to_audit_version_fields()
    if (
        audit_record.ruleset_version != expected_audit_fields["ruleset_version"]
        or audit_record.evidence_corpus_version != expected_audit_fields["evidence_corpus_version"]
        or audit_record.model_identifier != expected_audit_fields["model_identifier"]
        or audit_record.model_revision != expected_audit_fields["model_revision"]
        or audit_record.prompt_version != expected_audit_fields["prompt_version"]
        or audit_record.verifier_version != expected_audit_fields["verifier_version"]
    ):
        raise AuditIntegrityError(
            "Audit event version columns disagree with snapshot component version manifest."
        )

    registered_summaries: list[RegisteredComponentVersionSummary] = []
    for version_ref in snapshot.versions.as_component_version_inputs():
        stmt = select(ComponentVersionRecord).where(
            ComponentVersionRecord.component_type == version_ref.component_type.value,
            ComponentVersionRecord.component_identifier == version_ref.component_identifier,
            ComponentVersionRecord.version_identifier == version_ref.version_identifier,
        )
        version_row = session.scalars(stmt).one_or_none()
        if version_row is None:
            raise AuditIntegrityError(
                "Referenced component version record is missing from component_versions."
            )
        if version_row.revision_or_checksum != version_ref.revision_or_checksum:
            raise AuditIntegrityError(
                "Registered component version checksum differs from historical evaluation manifest."
            )
        registered_summaries.append(
            RegisteredComponentVersionSummary(
                version_record_id=version_row.id,
                component_type=ComponentType(version_row.component_type),
                component_identifier=version_row.component_identifier,
                version_identifier=version_row.version_identifier,
                revision_or_checksum=version_row.revision_or_checksum,
            )
        )

    return ReconstructedEvaluationResponse(
        audit_event_id=audit_record.id,
        case_record_id=linked_case.id,
        synthetic_case_id=linked_case.synthetic_case_id,
        event_type=audit_record.event_type,
        event_timestamp=audit_record.event_timestamp,
        input_hash=normalized_event_input_hash,
        output_hash=normalized_output_hash,
        verification_status=audit_record.verification_status,
        human_review_status=audit_record.human_review_status,
        integrity_verified=True,
        reconstructed_from="persisted_audit_snapshot",
        reconstructed_without_reexecution=True,
        snapshot=snapshot,
        registered_component_versions=registered_summaries,
        treatment_recommendation_emitted=False,
        clinical_safety_verified=False,
        research_notice=research_notice,
    )


def reconstruct_evaluation_by_id(
    session: Session,
    audit_event_id: uuid.UUID,
    *,
    research_notice: str = _DEFAULT_RESEARCH_NOTICE,
) -> ReconstructedEvaluationResponse:
    """Load an audit event by UUID and reconstruct it strictly from persisted DB rows."""
    audit_record = session.get(AuditEventRecord, audit_event_id)
    if audit_record is None:
        raise AuditRecordNotFoundError(
            f"Audit event '{audit_event_id}' was not found in persisted audit records."
        )
    return verify_and_reconstruct_audit_event(
        session,
        audit_record,
        research_notice=research_notice,
    )


def _fetch_case_and_ordered_events(
    session: Session,
    synthetic_case_id: str,
) -> tuple[SyntheticCaseRecord, list[AuditEventRecord]]:
    case_stmt = select(SyntheticCaseRecord).where(
        SyntheticCaseRecord.synthetic_case_id == synthetic_case_id
    )
    case_record = session.scalars(case_stmt).one_or_none()
    if case_record is None:
        raise AuditRecordNotFoundError(
            f"Synthetic case '{synthetic_case_id}' was not found in persisted records."
        )
    if case_record.is_synthetic_only is not True:
        raise AuditIntegrityError("Persisted case record failed synthetic-only attestation invariant.")

    events_stmt = (
        select(AuditEventRecord)
        .where(AuditEventRecord.case_record_id == case_record.id)
        .order_by(AuditEventRecord.event_timestamp.asc(), AuditEventRecord.id.asc())
    )
    events = list(session.scalars(events_stmt).all())
    return case_record, events


def get_persisted_case_summary(
    session: Session,
    synthetic_case_id: str,
    *,
    research_notice: str = _DEFAULT_RESEARCH_NOTICE,
) -> PersistedCaseResponse:
    """Fetch persisted case metadata and audit-event summary without mutating or re-executing."""
    case_record, events = _fetch_case_and_ordered_events(session, synthetic_case_id)
    summaries: list[CaseAuditEventSummary] = []
    for event_record in events:
        if not event_record.output_hash:
            raise AuditIntegrityError("Linked audit event lacks output_hash.")
        if event_record.input_hash != case_record.canonical_input_sha256:
            raise AuditIntegrityError(
                "Linked audit event input_hash disagrees with case canonical_input_sha256."
            )
        summaries.append(
            CaseAuditEventSummary(
                audit_event_id=event_record.id,
                event_type=event_record.event_type,
                event_timestamp=event_record.event_timestamp,
                input_hash=event_record.input_hash,
                output_hash=event_record.output_hash,
                verification_status=event_record.verification_status,
                human_review_status=event_record.human_review_status,
            )
        )

    return PersistedCaseResponse(
        case_record_id=case_record.id,
        synthetic_case_id=case_record.synthetic_case_id,
        is_synthetic_only=True,
        canonical_input_sha256=case_record.canonical_input_sha256,
        input_schema_version=case_record.input_schema_version,
        processing_status=case_record.processing_status,
        created_at=case_record.created_at,
        audit_event_count=len(summaries),
        latest_audit_event_id=summaries[-1].audit_event_id if summaries else None,
        audit_events=summaries,
        treatment_recommendation_emitted=False,
        clinical_safety_verified=False,
        research_notice=research_notice,
    )


def reconstruct_case_audit_history(
    session: Session,
    synthetic_case_id: str,
    *,
    research_notice: str = _DEFAULT_RESEARCH_NOTICE,
) -> CaseAuditHistoryResponse:
    """Verify and reconstruct all persisted audit events chronologically for a synthetic case."""
    case_record, events = _fetch_case_and_ordered_events(session, synthetic_case_id)
    if not events:
        raise AuditIntegrityError(
            "Synthetic case exists without any linked persisted audit events."
        )

    reconstructed = [
        verify_and_reconstruct_audit_event(
            session,
            event_record,
            case_record=case_record,
            research_notice=research_notice,
        )
        for event_record in events
    ]
    return CaseAuditHistoryResponse(
        case_record_id=case_record.id,
        synthetic_case_id=case_record.synthetic_case_id,
        is_synthetic_only=True,
        canonical_input_sha256=case_record.canonical_input_sha256,
        input_schema_version=case_record.input_schema_version,
        processing_status=case_record.processing_status,
        created_at=case_record.created_at,
        total_events=len(reconstructed),
        integrity_verified_all=True,
        reconstructed_without_reexecution=True,
        evaluations=reconstructed,
        treatment_recommendation_emitted=False,
        clinical_safety_verified=False,
        research_notice=research_notice,
    )
