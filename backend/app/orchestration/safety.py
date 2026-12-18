"""Fail-closed runtime safety gates preventing unsafe prototype configurations or components."""

from app.config import Settings
from app.llm.contracts import LLMProvider
from app.llm.mock import MockLLMProvider
from app.rag.contracts import EvidenceRetriever
from app.rag.mock import MockEvidenceRetriever
from app.rag.retriever import LicensedCorpusRetriever
from app.rules.contracts import RulesEngine
from app.rules.mock import MockRulesEngine
from app.verification.contracts import ClaimVerifier
from app.verification.mock import MockClaimVerifier

_APPROVED_MOCK_PROVIDER_IDS = frozenset({"mock", "unconfigured"})


class UnsafeConfigurationError(RuntimeError):
    """Raised when runtime configuration or injected components violate prototype safety boundaries."""


def assert_settings_safety_gates(settings: Settings) -> None:
    """Enforce mandatory non-clinical mock-only flags and provider IDs on configuration."""
    if settings.enable_clinical_rules_execution:
        raise UnsafeConfigurationError(
            "TC_ENABLE_CLINICAL_RULES_EXECUTION=true is rejected in the non-clinical prototype."
        )
    if settings.enable_external_llm_calls:
        raise UnsafeConfigurationError(
            "TC_ENABLE_EXTERNAL_LLM_CALLS=true is rejected in the non-clinical prototype."
        )
    if settings.llm_api_base_url is not None and settings.llm_api_base_url.strip():
        raise UnsafeConfigurationError(
            "TC_LLM_API_BASE_URL cannot be configured while external LLM calls are disabled."
        )
    if not settings.enable_mock_pipeline_only:
        raise UnsafeConfigurationError(
            "TC_ENABLE_MOCK_PIPELINE_ONLY=false is rejected in the current mock prototype stage."
        )

    if settings.llm_provider_id is None:
        raise UnsafeConfigurationError(
            "TC_LLM_PROVIDER_ID cannot be missing under mock-only prototype safety settings."
        )
    provider_id_norm = settings.llm_provider_id.strip().lower()
    if provider_id_norm not in _APPROVED_MOCK_PROVIDER_IDS:
        raise UnsafeConfigurationError(
            "TC_LLM_PROVIDER_ID must be 'mock' or 'unconfigured' in mock-only mode."
        )


def assert_runtime_safety_gates(
    *,
    settings: Settings,
    rules_engine: RulesEngine,
    retriever: EvidenceRetriever,
    llm_provider: LLMProvider,
    claim_verifier: ClaimVerifier,
) -> None:
    """Fail closed across all four pipeline components if settings or implementations violate gates."""
    assert_settings_safety_gates(settings)

    if settings.enable_mock_pipeline_only:
        if type(rules_engine) is not MockRulesEngine:
            raise UnsafeConfigurationError(
                "Incompatible or subclassed RulesEngine rejected under mock-only prototype configuration."
            )
        if type(retriever) not in {MockEvidenceRetriever, LicensedCorpusRetriever}:
            raise UnsafeConfigurationError(
                "Incompatible or subclassed EvidenceRetriever rejected under mock-only prototype configuration."
            )
        if bool(getattr(retriever, "makes_external_calls", False)):
            raise UnsafeConfigurationError(
                "EvidenceRetriever making external calls is rejected under prototype safety configuration."
            )
        if type(retriever) is LicensedCorpusRetriever and bool(
            getattr(retriever, "includes_pending_licence_verification", False)
        ):
            raise UnsafeConfigurationError(
                "LicensedCorpusRetriever with unverified pending-licence sources is rejected "
                "in runtime orchestration."
            )
        if type(llm_provider) is not MockLLMProvider:
            raise UnsafeConfigurationError(
                "Incompatible or subclassed LLMProvider rejected under mock-only prototype configuration."
            )
        if type(claim_verifier) is not MockClaimVerifier:
            raise UnsafeConfigurationError(
                "Incompatible or subclassed ClaimVerifier rejected under mock-only prototype configuration."
            )

    try:
        rules_meta = rules_engine.ruleset_metadata()
    except Exception as exc:
        raise UnsafeConfigurationError(
            "RulesEngine metadata inspection failed; failing closed."
        ) from exc

    if (
        rules_meta.clinical_approved
        or rules_meta.rule_count > 0
        or bool(rules_meta.configured_rule_ids)
        or bool(getattr(rules_engine, "is_clinical_executable", False))
    ):
        raise UnsafeConfigurationError(
            "Executable or clinical rules engine rejected under prototype safety configuration."
        )

    try:
        provider_meta = llm_provider.provider_metadata()
    except Exception as exc:
        raise UnsafeConfigurationError(
            "LLMProvider metadata inspection failed; failing closed."
        ) from exc

    provider_meta_id = (provider_meta.provider_id or "").strip().lower()
    if (
        not provider_meta.is_local_mock
        or provider_meta_id not in _APPROVED_MOCK_PROVIDER_IDS
        or bool(getattr(llm_provider, "makes_network_calls", False))
    ):
        raise UnsafeConfigurationError(
            "Non-mock or external LLM provider rejected under prototype safety configuration."
        )
