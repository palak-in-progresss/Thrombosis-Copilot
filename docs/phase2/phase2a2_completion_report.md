# Thrombosis Copilot — Phase 2A.2 Completion Report
## Core Technical Interfaces & Component Contracts

**Date:** 17 December 2026  
**Milestone:** Phase 2A.2  
**Status:** Complete locally (all component contracts, deterministic mocks, orchestrator, and 48 pytest tests pass; PostgreSQL runtime & GitHub Actions execution remain unverified)

---

## 1. Initial Repository State

Prior to Phase 2A.2:
- Phase 2A.1 completed with SQLAlchemy 2.x ORM (`synthetic_cases`, `audit_events`, `component_versions`), session/transaction helpers, `AppendOnlyAuditService`, Alembic revision `20261217_0001`, `.env.example`, `.github/workflows/ci.yml`, `ruff`, and `41` passing tests (`test_cases.py`, `test_config.py`, `test_database_and_audit.py`, `test_evaluation.py`, `test_health.py`).
- `backend/app/llm/__init__.py` was empty; `backend/app/rules/placeholder.py` and `backend/app/rag/placeholder.py` provided walking-skeleton placeholders used by `POST /api/v1/cases/evaluate`.
- Live PostgreSQL runtime and GitHub Actions execution had not yet been run.

---

## 2. Interfaces & Contracts Created

1. **Shared Component Version Manifest (`backend/app/schemas/versions.py`):**
   - `ComponentVersionRef`, `PipelineVersionManifest` — integrates all 7 Phase 2A.1 `ComponentType` values (`ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, `output_schema`) directly with `ComponentVersionCreateInput` and `AuditEventCreateInput`.
2. **Rules Engine (`backend/app/rules/contracts.py`):**
   - `RulesEngine` (`Protocol`), `RulesetMetadata`, `RuleExecutionRequest`, `RuleExecutionResult`, `RuleEvaluationRecord`, `RuleExecutionStatus`, `RuleEvaluationStatus`.
   - Enforces non-clinical invariants (`not_configured` / `failed` cannot set `rules_executed=True` or report anything other than `clinical_safety_status="not_evaluated"`).
3. **Evidence Retrieval (`backend/app/rag/contracts.py`):**
   - `EvidenceRetriever` (`Protocol`), `EvidenceSource`, `EvidenceDocument`, `EvidenceChunk`, `RetrievalConfiguration`, `RetrievalQuery`, `RetrievedEvidence`, `RetrievalResult`, `RetrievalStatus`, `RetrievalMethod`.
   - Distinguishes `SUCCESS`, `EMPTY` (`executed=True`), `PARTIAL`, `NOT_CONFIGURED` (`executed=False`), and `FAILED`; fixes `supports_claim_verified: Literal[False] = False` so retrieval never implies claim entailment.
4. **LLM Provider (`backend/app/llm/contracts.py`):**
   - `LLMProvider` (`Protocol`), `LLMRequest`, `LLMResponse`, `LLMProviderMetadata`, `LLMUsage`, `LLMError`, `LLMStatus`, `StructuredOutputStatus`.
   - Rejects credential keys inside `request_metadata`; isolates structured JSON validity from factual/clinical truth.
5. **Claim Verification (`backend/app/verification/contracts.py`):**
   - `ClaimVerifier` (`Protocol`), `Claim`, `ClaimEvidence`, `VerificationRequest`, `VerificationResult`, `VerificationBatchResult`, `VerificationStatus` (`supported`, `partially_supported`, `contradicted`, `insufficient_evidence`, `not_evaluated`, `verification_failed`).
   - Enforces epistemic guard preventing `citation_existence_only` or `mock_not_evaluated` methods from emitting `VerificationStatus.SUPPORTED`, and fixes `guarantees_factual_correctness=False`.
6. **Evaluation (`backend/app/evaluation/contracts.py`):**
   - `CaseEvaluator` (`Protocol`), `DeterministicCaseEvaluator`, `EvaluationDataset`, `SafetyFlagSummary`, `ReproducibilityMetadata`.
7. **Integration Orchestrator (`backend/app/orchestration/orchestrator.py`):**
   - `CaseEvaluationOrchestrator`, `ComponentStatusSummary`, `OrchestratedCaseResult`, `OrchestratedAuditBundle`, `OrchestratedEvaluationPackage`.
   - Coordinates all 7 pipeline stages without clinical prescribing, silent fallback citations, or DB dependency on existing public routes.

---

## 3. Existing Components Reused

- **WP5 Intake & Scope (`app/schemas/case.py`, `app/rules/scope.py`):** Reused `SyntheticCaseRequest`, `MissingUnknownSummary`, `ScopeStatus`, `ProcessingStatus`, `summarize_missing_and_states`, and `assess_structural_scope` directly inside `CaseEvaluationOrchestrator`.
- **Walking-Skeleton Placeholders (`app/rules/placeholder.py`, `app/rag/placeholder.py`, `app/api/cases.py`):** Left intact so `GET /`, `GET /health`, and `POST /api/v1/cases/evaluate` remain completely backward compatible.
- **Evaluation Foundation (`app/schemas/evaluation.py`, `app/evaluation/config.py`, `app/evaluation/metrics.py`):** Reused `EvaluationCase`, `ModelResponse`, `EvaluationResult`, `EvaluationRun`, `EvidenceReference`, `SafetyStatus`, `RefusalOutcome`, `ExperimentConfig`, `evaluate_case_deterministic`, and `summarize_run` without duplication.
- **Phase 2A.1 Audit & Versioning (`app/models/version.py`, `app/audit/metadata.py`, `app/audit/service.py`):** Reused `ComponentType`, `canonical_sha256`, `SyntheticCaseCreateInput`, `AuditEventCreateInput`, `ComponentVersionCreateInput`, and verified persistence into `AppendOnlyAuditService` in isolated SQLite tests.

---

## 4. Mock Implementations Created

- **`MockRulesEngine` (`backend/app/rules/mock.py`):** Supports `not_configured`, `empty_configured`, and `failed` modes; preserves `unknown` and `not_applicable` fields; never approves clinical safety.
- **`MockEvidenceRetriever` (`backend/app/rag/mock.py`):** Deterministic fixture/empty/partial/not_configured/failed retriever preserving `source_id` and `document_version`.
- **`MockLLMProvider` (`backend/app/llm/mock.py`):** Config-driven (`Settings` `TC_LLM_*`) deterministic offline mock supporting `success`, `not_configured`, and `failed` modes with zero network calls and zero clinical recommendations.
- **`MockClaimVerifier` (`backend/app/verification/mock.py`):** Supports `not_evaluated`, `insufficient_evidence`, `contradicted_fixture`, and `failed` modes without pretending citation matches establish entailment.
- **`DeterministicCaseEvaluator` (`backend/app/evaluation/contracts.py`):** Delegates directly to existing Phase 1/2 deterministic evaluation metrics.

---

## 5. Tests Added & Full Verification Results

Added `7` unit and end-to-end integration tests in `backend/tests/test_interfaces_and_orchestration.py`, plus `41` existing tests:

| Check | Command | Actual Result | Notes |
|---|---|---|---|
| Full pytest suite | `backend\.venv\Scripts\python.exe -m pytest backend\tests -v` | **48 passed, 0 failed** (`1` pre-existing `StarletteDeprecationWarning` on `httpx`) | Includes rules, retrieval, LLM (with monkeypatched `socket.create_connection` network block), verification, evaluation, orchestrator, failure propagation, and SQLite audit persistence tests. |
| Dependency check | `backend\.venv\Scripts\python.exe -m pip check` | **Passed (`No broken requirements found.`)** | Zero dependency conflicts or new installs needed. |
| Ruff checks | `backend\.venv\Scripts\ruff.exe check --config backend\pyproject.toml backend\app backend\tests backend\alembic` | **Passed (`All checks passed!`)** | All Phase 2A.2 modules and tests clean. |
| Existing Uvicorn API smoke test | `uvicorn app.main:app --host 127.0.0.1 --port 8767` | **Passed** | `GET /` (`200`), `GET /health` (`200`), `POST /api/v1/cases/evaluate` (`200`, `treatment_recommendation_emitted=False`, `human_review_status="pending_clinician_review"`). |

---

## 6. Dependency & Database Changes

- **Dependencies:** **None.** Zero new packages installed or added to `backend/requirements.txt`.
- **Database schema / migrations:** **None.** Integrated directly with existing `synthetic_cases`, `audit_events`, and `component_versions` via `PipelineVersionManifest` without creating unnecessary migrations.
- **PostgreSQL & CI status:** Live PostgreSQL 16 + `pgvector` execution and GitHub Actions cloud CI runs remain **unverified** (not yet executed).

---

## 7. Files Created and Modified

**Modified (minimal configuration & package exports only; WP1–WP9 & `README.md` untouched):**
- `backend/app/config.py` (added non-secret `TC_LLM_*`, `TC_RULES_VERSION`, `TC_CORPUS_VERSION`, `TC_VERIFIER_VERSION` defaults)
- `backend/app/rules/__init__.py`
- `backend/app/rag/__init__.py`
- `backend/app/llm/__init__.py`
- `backend/app/evaluation/__init__.py`

**Created:**
- `backend/app/schemas/versions.py`
- `backend/app/rules/contracts.py`
- `backend/app/rules/mock.py`
- `backend/app/rag/contracts.py`
- `backend/app/rag/mock.py`
- `backend/app/llm/contracts.py`
- `backend/app/llm/mock.py`
- `backend/app/verification/__init__.py`
- `backend/app/verification/contracts.py`
- `backend/app/verification/mock.py`
- `backend/app/evaluation/contracts.py`
- `backend/app/orchestration/__init__.py`
- `backend/app/orchestration/orchestrator.py`
- `backend/tests/test_interfaces_and_orchestration.py`
- `docs/phase2/phase2a2_architecture.md`
- `docs/phase2/phase2a2_completion_report.md`

---

## 8. Deferred Work & Remaining Risks

- **Deferred implementations (explicitly out of Phase 2A.2 scope):**
  1. Executable YAML clinical rules engine (`WP7` clinician sign-off required first).
  2. Evidence ingestion, chunking, embeddings, and PostgreSQL + `pgvector` hybrid retrieval.
  3. Real hosted/local LLM gateway adapters and NLI entailment verification model.
  4. Authentication/RBAC, Next.js frontend, and live PostgreSQL + GitHub Actions validation.
- **Remaining Risks:** Live PostgreSQL constraint/extension behaviour and GitHub Actions runner execution remain unverified until container/CI runtime tests are performed; automated verification and mock modules provide zero clinical validation.
