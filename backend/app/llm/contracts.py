"""Provider-independent LLM gateway contracts.

Decouples the application from vendor SDKs, prohibits secrets inside request/response
metadata, and captures explicit error and structured-output statuses.
"""

from enum import Enum
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.evaluation import NonEmptyStr

_FORBIDDEN_SECRET_KEYS = frozenset(
    {
        "api_key",
        "apikey",
        "authorization",
        "bearer_token",
        "access_token",
        "secret",
        "password",
    }
)


class LLMStatus(str, Enum):
    """Execution outcome of an LLM provider invocation."""

    SUCCESS = "success"
    NOT_CONFIGURED = "not_configured"
    SKIPPED = "skipped"
    FAILED = "failed"
    TIMEOUT = "timeout"


class StructuredOutputStatus(str, Enum):
    """Structural parsing status of LLM output (distinct from clinical truth)."""

    VALID_JSON_SCHEMA = "valid_json_schema"
    UNSTRUCTURED_TEXT = "unstructured_text"
    INVALID_JSON = "invalid_json"
    NOT_APPLICABLE = "not_applicable"
    NOT_EVALUATED = "not_evaluated"


class LLMProviderMetadata(BaseModel):
    """Non-secret metadata describing the active or unconfigured LLM provider."""

    model_config = ConfigDict(extra="forbid")

    provider_id: NonEmptyStr
    model_id: NonEmptyStr
    model_revision: str | None = None
    is_local_mock: bool = False
    environment: NonEmptyStr = "development"


class LLMUsage(BaseModel):
    """Token consumption metrics reported by a provider when available."""

    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


class LLMError(BaseModel):
    """Sanitized LLM execution error without secrets or raw patient payloads."""

    model_config = ConfigDict(extra="forbid")

    error_type: NonEmptyStr
    message: NonEmptyStr
    retryable: bool = False


class LLMRequest(BaseModel):
    """Provider-independent generation request envelope."""

    model_config = ConfigDict(extra="forbid")

    model_id: NonEmptyStr
    prompt_version: NonEmptyStr
    system_instructions: NonEmptyStr
    user_content: NonEmptyStr
    structured_output_schema_id: str | None = None
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_output_tokens: int = Field(default=1024, gt=0)
    request_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("request_metadata")
    @classmethod
    def _reject_secret_keys(cls, value: dict[str, Any]) -> dict[str, Any]:
        for key in value:
            if key.strip().lower() in _FORBIDDEN_SECRET_KEYS:
                raise ValueError(
                    f"LLMRequest.request_metadata must not include credential key '{key}'."
                )
        return value


class LLMResponse(BaseModel):
    """Provider-independent generation result with explicit error and schema state."""

    model_config = ConfigDict(extra="forbid")

    status: LLMStatus
    generated_content: str | None = None
    structured_payload: dict[str, Any] | None = None
    model_id: NonEmptyStr
    provider_id: NonEmptyStr
    model_revision: str | None = None
    prompt_version: NonEmptyStr
    structured_output_status: StructuredOutputStatus
    usage: LLMUsage | None = None
    latency_ms: float | None = Field(default=None, ge=0.0)
    error: LLMError | None = None

    @model_validator(mode="after")
    def _validate_status_and_error(self) -> "LLMResponse":
        if self.status in {LLMStatus.FAILED, LLMStatus.TIMEOUT} and self.error is None:
            raise ValueError(f"status='{self.status.value}' requires an explicit error object.")
        if self.status in {LLMStatus.NOT_CONFIGURED, LLMStatus.SKIPPED} and (
            self.generated_content is not None or self.structured_payload is not None
        ):
            raise ValueError(
                f"status='{self.status.value}' must have generated_content=None and structured_payload=None."
            )
        return self


@runtime_checkable
class LLMProvider(Protocol):
    """Protocol implemented by model gateways and deterministic mocks."""

    def provider_metadata(self) -> LLMProviderMetadata:
        """Return non-secret metadata describing this provider."""
        ...

    def generate(self, request: LLMRequest) -> LLMResponse:
        """Execute a provider-independent generation call."""
        ...
