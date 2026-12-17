"""SQLAlchemy ORM model for component version metadata tracking."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
import uuid

from sqlalchemy import CheckConstraint, DateTime, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import JSON_METADATA_TYPE, Base


class ComponentType(str, Enum):
    """Supported versioned technical and governance component types."""

    RULESET = "ruleset"
    EVIDENCE_CORPUS = "evidence_corpus"
    MODEL = "model"
    PROMPT = "prompt"
    VERIFIER = "verifier"
    INPUT_SCHEMA = "input_schema"
    OUTPUT_SCHEMA = "output_schema"


class ComponentVersionRecord(Base):
    """Version registry record for rulesets, corpora, models, prompts, verifiers, and schemas."""

    __tablename__ = "component_versions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    component_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    component_identifier: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    version_identifier: Mapped[str] = mapped_column(String(64), nullable=False)
    revision_or_checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    structured_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON_METADATA_TYPE,
        nullable=False,
        default=dict,
    )

    __table_args__ = (
        UniqueConstraint(
            "component_type",
            "component_identifier",
            "version_identifier",
            name="type_identifier_version",
        ),
        CheckConstraint(
            "component_type IN ('ruleset', 'evidence_corpus', 'model', 'prompt', "
            "'verifier', 'input_schema', 'output_schema')",
            name="valid_component_type",
        ),
    )
