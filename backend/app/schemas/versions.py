"""Shared component-version contracts integrated with `component_versions` and `audit_events`."""

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.version import ComponentType
from app.schemas.evaluation import NonEmptyStr

if TYPE_CHECKING:
    from app.audit.service import ComponentVersionCreateInput


class ComponentVersionRef(BaseModel):
    """Unified component version reference mapped cleanly to `component_versions`."""

    model_config = ConfigDict(extra="forbid")

    component_type: ComponentType
    component_identifier: NonEmptyStr
    version_identifier: NonEmptyStr
    revision_or_checksum: str | None = None
    structured_metadata: dict[str, Any] = Field(default_factory=dict)

    def to_component_version_input(self) -> "ComponentVersionCreateInput":
        """Convert descriptor into an appendable ComponentVersionCreateInput DTO."""
        from app.audit.service import ComponentVersionCreateInput

        return ComponentVersionCreateInput(
            component_type=self.component_type,
            component_identifier=self.component_identifier,
            version_identifier=self.version_identifier,
            revision_or_checksum=self.revision_or_checksum,
            structured_metadata=dict(self.structured_metadata),
        )


class PipelineVersionManifest(BaseModel):
    """Complete set of component versions captured for an orchestrated case evaluation."""

    model_config = ConfigDict(extra="forbid")

    ruleset: ComponentVersionRef
    evidence_corpus: ComponentVersionRef
    model: ComponentVersionRef
    prompt: ComponentVersionRef
    verifier: ComponentVersionRef
    input_schema: ComponentVersionRef
    output_schema: ComponentVersionRef

    def as_component_version_inputs(self) -> list["ComponentVersionCreateInput"]:
        """Return ordered ComponentVersionCreateInput DTOs covering all 7 component types."""
        return [
            self.ruleset.to_component_version_input(),
            self.evidence_corpus.to_component_version_input(),
            self.model.to_component_version_input(),
            self.prompt.to_component_version_input(),
            self.verifier.to_component_version_input(),
            self.input_schema.to_component_version_input(),
            self.output_schema.to_component_version_input(),
        ]

    def to_audit_version_fields(self) -> dict[str, str | None]:
        """Extract version columns compatible with `AuditEventRecord`."""
        return {
            "ruleset_version": self.ruleset.version_identifier,
            "evidence_corpus_version": self.evidence_corpus.version_identifier,
            "model_identifier": self.model.component_identifier,
            "model_revision": self.model.revision_or_checksum,
            "prompt_version": self.prompt.version_identifier,
            "verifier_version": self.verifier.version_identifier,
        }
