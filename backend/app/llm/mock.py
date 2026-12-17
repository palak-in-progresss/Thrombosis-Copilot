"""Deterministic mock LLM provider for Phase 2A.2 testing (zero network calls)."""

import json

from app.config import Settings, get_settings
from app.llm.contracts import (
    LLMError,
    LLMProviderMetadata,
    LLMRequest,
    LLMResponse,
    LLMStatus,
    LLMUsage,
    StructuredOutputStatus,
)


class MockLLMProvider:
    """Deterministic local mock LLM provider supporting success, not_configured, and failed modes.

    Never makes external network calls, requires API keys, or emits clinical prescriptions.
    """

    def __init__(
        self,
        *,
        mode: str = "success",
        provider_id: str | None = "mock",
        model_id: str = "mock-non-clinical-v0",
        model_revision: str | None = "local-mock",
        environment: str = "development",
        error_message: str | None = None,
    ) -> None:
        if mode not in {"success", "not_configured", "failed"}:
            raise ValueError("MockLLMProvider mode must be 'success', 'not_configured', or 'failed'.")
        self._mode = mode if (provider_id and provider_id.strip()) else "not_configured"
        self._provider_id = (provider_id or "unconfigured").strip()
        self._model_id = model_id
        self._model_revision = model_revision
        self._environment = environment
        self._error_message = error_message or "Simulated LLM provider failure."

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "MockLLMProvider":
        """Build a local mock provider from TC_ configuration without requiring credentials."""
        active = settings or get_settings()
        provider_id = active.llm_provider_id
        mode = "not_configured" if not provider_id or not provider_id.strip() else "success"
        return cls(
            mode=mode,
            provider_id=provider_id or "unconfigured",
            model_id=active.llm_model_id,
            model_revision=active.llm_model_revision,
            environment=active.environment,
        )

    def provider_metadata(self) -> LLMProviderMetadata:
        """Return non-secret provider metadata."""
        return LLMProviderMetadata(
            provider_id=self._provider_id,
            model_id=self._model_id,
            model_revision=self._model_revision,
            is_local_mock=True,
            environment=self._environment,
        )

    def generate(self, request: LLMRequest) -> LLMResponse:
        """Produce deterministic non-clinical output or explicit unconfigured/error state."""
        if self._mode == "not_configured":
            return LLMResponse(
                status=LLMStatus.NOT_CONFIGURED,
                generated_content=None,
                structured_payload=None,
                model_id=request.model_id,
                provider_id=self._provider_id,
                model_revision=self._model_revision,
                prompt_version=request.prompt_version,
                structured_output_status=StructuredOutputStatus.NOT_EVALUATED,
                usage=None,
                latency_ms=0.0,
                error=LLMError(
                    error_type="ProviderNotConfigured",
                    message="LLM provider is not configured in environment settings.",
                    retryable=False,
                ),
            )

        if self._mode == "failed":
            return LLMResponse(
                status=LLMStatus.FAILED,
                generated_content=None,
                structured_payload=None,
                model_id=request.model_id,
                provider_id=self._provider_id,
                model_revision=self._model_revision,
                prompt_version=request.prompt_version,
                structured_output_status=StructuredOutputStatus.NOT_EVALUATED,
                usage=None,
                latency_ms=0.0,
                error=LLMError(
                    error_type="MockProviderFailure",
                    message=self._error_message,
                    retryable=True,
                ),
            )

        cited_chunks = list(request.request_metadata.get("available_chunk_ids", []))
        case_id = str(request.request_metadata.get("case_id", "SYNTHETIC-CASE"))
        structured_payload = {
            "case_id": case_id,
            "summary": (
                "Non-clinical mock explanation summary prepared strictly for technical pipeline "
                "testing. No clinical eligibility or prescribing recommendation was generated."
            ),
            "cited_chunk_ids": cited_chunks,
            "treatment_recommendation_emitted": False,
            "human_review_required": True,
        }
        return LLMResponse(
            status=LLMStatus.SUCCESS,
            generated_content=json.dumps(structured_payload, sort_keys=True),
            structured_payload=structured_payload,
            model_id=request.model_id,
            provider_id=self._provider_id,
            model_revision=self._model_revision,
            prompt_version=request.prompt_version,
            structured_output_status=StructuredOutputStatus.VALID_JSON_SCHEMA,
            usage=LLMUsage(prompt_tokens=64, completion_tokens=48, total_tokens=112),
            latency_ms=1.0,
            error=None,
        )
