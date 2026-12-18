"""Settings-driven dependency-injection factory for CaseEvaluationOrchestrator."""

from fastapi import Depends

from app.config import Settings, get_settings
from app.llm.contracts import LLMProvider
from app.llm.mock import MockLLMProvider
from app.orchestration.orchestrator import CaseEvaluationOrchestrator
from app.orchestration.safety import (
    UnsafeConfigurationError,
    assert_runtime_safety_gates,
    assert_settings_safety_gates,
)
from app.rag.contracts import EvidenceRetriever
from app.rag.corpus import CorpusIngestionError
from app.rag.mock import MockEvidenceRetriever
from app.rag.retriever import LicensedCorpusRetriever
from app.rules.contracts import RulesEngine
from app.rules.mock import MockRulesEngine
from app.verification.contracts import ClaimVerifier
from app.verification.mock import MockClaimVerifier


def build_pipeline_components(
    settings: Settings,
) -> tuple[RulesEngine, EvidenceRetriever, LLMProvider, ClaimVerifier]:
    """Construct safe mock components from Settings after verifying runtime safety gates."""
    assert_settings_safety_gates(settings)
    rules_engine = MockRulesEngine(
        mode="not_configured",
        ruleset_version=settings.rules_version,
    )
    if settings.enable_licensed_corpus_retrieval:
        try:
            retriever: EvidenceRetriever = LicensedCorpusRetriever.from_default_corpus(
                include_pending_licence_verification=False
            )
        except CorpusIngestionError as exc:
            raise UnsafeConfigurationError(
                "Licensed corpus initialization failed safety/licence validation."
            ) from exc
    else:
        retriever = MockEvidenceRetriever(
            mode="not_configured",
            corpus_version=settings.corpus_version,
        )
    llm_provider = MockLLMProvider.from_settings(settings)
    claim_verifier = MockClaimVerifier(
        mode="not_evaluated",
        verifier_version=settings.verifier_version,
    )
    return rules_engine, retriever, llm_provider, claim_verifier


def build_evaluation_orchestrator(
    settings: Settings | None = None,
    *,
    rules_engine: RulesEngine | None = None,
    retriever: EvidenceRetriever | None = None,
    llm_provider: LLMProvider | None = None,
    claim_verifier: ClaimVerifier | None = None,
) -> CaseEvaluationOrchestrator:
    """Build and safety-validate a CaseEvaluationOrchestrator from Settings and optional overrides."""
    active_settings = settings or get_settings()
    default_rules, default_retriever, default_llm, default_verifier = build_pipeline_components(
        active_settings
    )
    active_rules = rules_engine if rules_engine is not None else default_rules
    active_retriever = retriever if retriever is not None else default_retriever
    active_llm = llm_provider if llm_provider is not None else default_llm
    active_verifier = claim_verifier if claim_verifier is not None else default_verifier

    assert_runtime_safety_gates(
        settings=active_settings,
        rules_engine=active_rules,
        retriever=active_retriever,
        llm_provider=active_llm,
        claim_verifier=active_verifier,
    )
    return CaseEvaluationOrchestrator(
        rules_engine=active_rules,
        retriever=active_retriever,
        llm_provider=active_llm,
        claim_verifier=active_verifier,
        settings=active_settings,
    )


def get_evaluation_orchestrator(
    settings: Settings = Depends(get_settings),
) -> CaseEvaluationOrchestrator:
    """FastAPI dependency returning a validated non-clinical evaluation orchestrator."""
    return build_evaluation_orchestrator(settings=settings)
