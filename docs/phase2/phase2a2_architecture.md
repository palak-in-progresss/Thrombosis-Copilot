# Thrombosis Copilot — Phase 2A.2 Architecture & Component Contracts

**Date:** 17 December 2026  
**Milestone:** Phase 2A.2 (Core Technical Interfaces & Component Contracts)  
**Core Principle:** *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*

---

## 1. Component Boundaries

Phase 2A.2 defines five strictly decoupled runtime and research subsystems plus one non-clinical orchestrator, wired solely through `Protocol` interfaces and Pydantic v2 contracts:

```
SyntheticCaseRequest (WP5 schema)
        │
        ▼
CaseEvaluationOrchestrator (app/orchestration/)
  ├── 1. Input & Structural Scope ────► app/rules/scope.py (reused)
  ├── 2. RulesEngine Protocol ────────► app/rules/contracts.py (MockRulesEngine)
  ├── 3. EvidenceRetriever Protocol ──► app/rag/contracts.py (MockEvidenceRetriever)
  ├── 4. LLMProvider Protocol ────────► app/llm/contracts.py (MockLLMProvider)
  ├── 5. ClaimVerifier Protocol ──────► app/verification/contracts.py (MockClaimVerifier)
  └── 6. Audit & Version Prep ────────► app/schemas/versions.py + app/audit/service.py

Offline Evaluation Subsystem (independent of live serving):
  CaseEvaluator Protocol (app/evaluation/contracts.py)
        └─► DeterministicCaseEvaluator -> app/evaluation/metrics.py (reused)
```

- **No cross-vendor coupling:** Application orchestration imports only `Protocol` contracts, never vendor LLM SDKs, vector-database clients, or NLI weights.
- **Preserved walking skeleton:** `GET /`, `GET /health`, and `POST /api/v1/cases/evaluate` remain untouched and independent of PostgreSQL or external APIs.

---

## 2. Interface Responsibilities & Contracts

| Component | Protocol / Entry Point | Primary Input Contract(s) | Primary Output Contract(s) | Epistemic & Safety Guard |
|---|---|---|---|---|
| **Rules Engine** (`app/rules/contracts.py`) | `RulesEngine` (`ruleset_metadata`, `evaluate`) | `RuleExecutionRequest`, `RulesetMetadata` | `RuleExecutionResult`, `RuleEvaluationRecord`, `RuleExecutionStatus` | Never claims `"safe"`, `"eligible"`, or `"suitable"`; `not_configured`/`failed` force `rules_executed=False` and `clinical_safety_status="not_evaluated"`. |
| **Evidence Retrieval** (`app/rag/contracts.py`) | `EvidenceRetriever` (`retrieve`) | `RetrievalQuery`, `RetrievalConfiguration` | `RetrievalResult`, `RetrievedEvidence`, `EvidenceChunk`, `EvidenceDocument`, `EvidenceSource` | Strictly separates `EMPTY` (`executed=True`), `NOT_CONFIGURED` (`executed=False`), and `FAILED`; `supports_claim_verified` is fixed `Literal[False]`. |
| **LLM Gateway** (`app/llm/contracts.py`) | `LLMProvider` (`provider_metadata`, `generate`) | `LLMRequest` | `LLMResponse`, `LLMProviderMetadata`, `LLMUsage`, `LLMError` | Rejects credential keys inside `request_metadata`; tracks structured JSON parsing separately from factual truth. |
| **Claim Verification** (`app/verification/contracts.py`) | `ClaimVerifier` (`verify`) | `VerificationRequest`, `Claim`, `ClaimEvidence` | `VerificationBatchResult`, `VerificationResult`, `VerificationStatus` | Independent from LLM provider; `citation_existence_only` and `mock_not_evaluated` methods cannot claim `VerificationStatus.SUPPORTED`; `guarantees_factual_correctness=False`. |
| **Evaluation** (`app/evaluation/contracts.py`) | `CaseEvaluator` (`evaluate_case`, `evaluate_run`) | `EvaluationDataset`, `EvaluationCase`, `ModelResponse`, `ExperimentConfig` | `EvaluationResult`, `EvaluationRun`, `SafetyFlagSummary`, `ReproducibilityMetadata` | Delegates to Phase 1/2 `evaluate_case_deterministic` & `summarize_run`; preserves `FLAGGED_UNSAFE` / `NOT_DETECTED_UNVERIFIED` / `VERIFIED_SAFE` and refusal confusion matrix. |
| **Orchestrator** (`app/orchestration/orchestrator.py`) | `CaseEvaluationOrchestrator` (`evaluate`) | `SyntheticCaseRequest` or raw `dict` | `OrchestratedEvaluationPackage` (`OrchestratedCaseResult` + `OrchestratedAuditBundle`) | Explicitly distinguishes `not_configured`, `empty`, and `failed` component states; sets `treatment_recommendation_emitted=False`, `clinical_safety_verified=False`, and `human_review_status="pending_clinician_review"`. |

---

## 3. Versioning Approach

- All runtime and evaluation versions map to the unified Phase 2A.1 `ComponentType` enum (`ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, `output_schema`) via `ComponentVersionRef` and `PipelineVersionManifest` in `app/schemas/versions.py`.
- `PipelineVersionManifest.as_component_version_inputs()` emits `ComponentVersionCreateInput` records directly consumable by `AppendOnlyAuditService.register_component_version()`.
- `PipelineVersionManifest.to_audit_version_fields()` populates `AuditEventCreateInput` (`ruleset_version`, `evidence_corpus_version`, `model_identifier`, `model_revision`, `prompt_version`, `verifier_version`) cleanly without introducing a duplicate version registry or extra database migrations.

---

## 4. Error-Handling & Non-Fallback Behaviour

- **Explicit failure states:** Exceptions inside injected `RulesEngine`, `EvidenceRetriever`, `LLMProvider`, or `ClaimVerifier` implementations are caught by `CaseEvaluationOrchestrator`, recorded as `failed` status with sanitized error types/messages, and never silently substituted with synthetic defaults or placeholder citations.
- **Empty vs. unconfigured vs. failed:** Every contract separates unconfigured (`not_configured`, `executed=False`), executed empty (`empty`, `executed=True`), and failure (`failed`, explicit error object/message).
- **Unknown & `not_applicable` preservation:** `unknown` and `not_applicable` clinical input fields pass through scope summary, `RuleExecutionResult`, `OrchestratedCaseResult.unknown_fields_preserved` / `not_applicable_fields_preserved`, and audit metadata untouched.

---

## 5. Mock Implementation Limitations

- **`MockRulesEngine`:** Supports `not_configured`, `empty_configured`, and `failed` test modes with zero clinical rules (`clinical_approved=False`, `rule_count=0`).
- **`MockEvidenceRetriever`:** Returns in-memory synthetic test fixtures (or empty/not_configured/failed states) without reading clinical PDFs, accessing databases, or computing embeddings.
- **`MockLLMProvider`:** Generates deterministic JSON/text locally from `TC_LLM_*` config with zero network calls, zero API keys, and zero clinical recommendations.
- **`MockClaimVerifier`:** Returns `not_evaluated`, `insufficient_evidence`, `contradicted_fixture`, or `verification_failed` without executing NLI inference; never promotes citation existence to entailment.

---

## 6. Future Integration Points & Current Limitations

- **Future implementations (deferred to later phases):**
  1. YAML-backed deterministic ruleset engine after WP7 clinician sign-off (`RulesEngine`).
  2. PostgreSQL 16 + `pgvector` hybrid BM25/vector chunk retriever (`EvidenceRetriever`) after corpus curation and schema migrations.
  3. Provider-independent hosted/local LLM gateway (`LLMProvider`).
  4. Dedicated NLI/entailment claim verifier (`ClaimVerifier`).
  5. Optional wiring of `CaseEvaluationOrchestrator` + `AppendOnlyAuditService` behind authenticated researcher API routes once live PostgreSQL verification is complete.
- **Current architectural limitations:** No clinical safety checks, no live DB/RAG persistence in API routes, no PHI free-text detector beyond `synthetic_case_id` screening, and live PostgreSQL & GitHub Actions runtime checks remain unexecuted.
