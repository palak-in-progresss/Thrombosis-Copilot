"""SQLAlchemy ORM model for application-level append-only audit events."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSON_METADATA_TYPE, Base

if TYPE_CHECKING:
    from app.models.case import SyntheticCaseRecord


class AuditEventRecord(Base):
    """Append-only audit event record linked to hashes, versions, and review status.

    Note: Application-level append-only semantics prevent service/ORM mutation in normal
    app execution but do not guarantee cryptographic immutability or DBA tamper resistance.
    """

    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("synthetic_cases.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    synthetic_case_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        index=True,
    )
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    output_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ruleset_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence_corpus_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model_identifier: Mapped[str | None] = mapped_column(String(128), nullable=True)
    model_revision: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verifier_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verification_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    human_review_status: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="pending_clinician_review",
        server_default="pending_clinician_review",
    )
    structured_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON_METADATA_TYPE,
        nullable=False,
        default=dict,
    )

    case_record: Mapped["SyntheticCaseRecord | None"] = relationship(
        back_populates="audit_events",
    )

    __table_args__ = (
        CheckConstraint("length(input_hash) = 64", name="input_hash_sha256_len"),
        CheckConstraint(
            "output_hash IS NULL OR length(output_hash) = 64",
            name="output_hash_sha256_len",
        ),
        Index("ix_audit_events_case_record_id_event_ts", "case_record_id", "event_timestamp"),
    )
