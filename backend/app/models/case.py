"""SQLAlchemy ORM model for synthetic patient-case intake records."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.audit import AuditEventRecord


class SyntheticCaseRecord(Base):
    """Persistent synthetic-only case record (stores zero PHI or trusted clinical decisions)."""

    __tablename__ = "synthetic_cases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    synthetic_case_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    is_synthetic_only: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    canonical_input_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    input_schema_version: Mapped[str] = mapped_column(String(64), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
    )

    audit_events: Mapped[list["AuditEventRecord"]] = relationship(
        back_populates="case_record",
        passive_deletes=True,
    )

    __table_args__ = (
        CheckConstraint("is_synthetic_only = true", name="synthetic_only_required"),
        CheckConstraint("length(canonical_input_sha256) = 64", name="canonical_hash_sha256_len"),
    )
