# Thrombosis Copilot — Prototype v0.1 Readiness Statement

**Date:** 18 December 2026  
**Baseline Commit Tested in CI:** `49aa706250ffbc453e2dd2b50b808a3030ef33ca` (GitHub Actions Run `50264287471`)  
**Current Role:** Verified non-clinical backend technical prototype ready for independent frontend integration (`M7`), with outstanding external clinical and licensing gates documented transparently.

---

## 1. Summary Status Matrix

| Milestone | Scope | Engineering Status | Verification Evidence | Pending External / Other Work |
|---|---|---|---|---|
| **M1** | PostgreSQL 16 + `pgvector 0.8.7`, Alembic migrations, CI zero-skip gate | **COMPLETE / VERIFIED** | GitHub Actions run `50264287471`: migration from zero, idempotent `alembic upgrade head`, live `/health` & `/ready` 200, 9/9 PG tests passed (0 skipped) | No local Docker/PG16 container; PG integration verified via CI |
| **M2** | End-to-end safety-gated pipeline, status taxonomy, version stamping | **COMPLETE / VERIFIED** | `test_stage_b_b1_orchestration_and_safety.py`, `test_interfaces_and_orchestration.py`; concrete mock checks, `clinical_safety_verified=False`, `treatment_recommendation_emitted=False` | Real clinical rules (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`), real LLM inference (`TC_ENABLE_EXTERNAL_LLM_CALLS=false`) |
| **M3** | Failure-injection suite & formal traceability matrix | **COMPLETE / VERIFIED** | `test_stage_b_m3_failure_injection.py` + `phase2b1_failure_injection_matrix.csv` (`FI-001`..`FI-023`) | Re-verify new `FI-022`/`FI-023` CI run after next commit/push |
| **M4** | Atomic PostgreSQL persistence, 409 conflicts, allowlist & read-only reconstruction | **COMPLETE / VERIFIED** | `test_stage_b_b2_persistence_and_reconstruction.py` + 4 B2 PG16 tests (incl. concurrency & tamper fail-closed) passing on run `50264287471` | Production least-privilege DB `REVOKE UPDATE, DELETE` & TLS configured per deployment target |
| **M5** | Env config, `/health` & `/ready` (`pgvector` >=0.8.2,<1.0.0 check), deployment contract, clean checkout | **COMPLETE (Local Pending CI Re-Run)** | `test_health.py`, `test_config.py`, `deployment_contract.md`, `.env.example`, clean-checkout verification | Live CI execution of updated `TC_REQUIRE_PGVECTOR=true` assertion in `/ready` on next push |
| **M6** | Licence-checked minimal corpus, fail-closed provenance, attribution, factory path, mini-eval | **PARTIAL** | `test_stage_b_m6_corpus_and_retrieval.py`: verified-only default corpus (`SRC-ADD-008`), CC BY 4.0 attribution + `licence_url`, historical reconstruction, 1.0 eval hit/traceability | Human verification of exact reuse licence wording for `SRC-WP6-010`, `SRC-WP1-028`, `SRC-WP1-052`; full-text retrieval/review of `SRC-WP1-028` & `SRC-WP1-052` |
| **M7** | Minimal synthetic-only reviewer UI (React + TypeScript + Vite) | **NOT STARTED** | Backend exposes stable endpoints & [frontend_api_contract.md](frontend_api_contract.md) | Separate frontend implementation by user/UI developer |
| **M8** | Documentation: README, limitations, readiness statement, API contract, demo/reviewer packet | **PARTIAL (Backend Complete)** | `README.md`, `limitations.md`, `prototype_readiness_statement.md`, `deployment_contract.md`, `frontend_api_contract.md` | `docs/demo_script.md`, `docs/reviewer_packet.md`, and master/WP6 inventory ITAC note after frontend integration |

---

## 2. Explicit Governance & Clinical Review Status

- **Clinician Approvals Executed:** `0` (`human_review_status="pending_clinician_review"` on all responses and audit records).
- **Evidence Clinical Appraisal:** Pending formal WP7/WP8 clinician review sessions.
- **Regulatory Assessment:** Pending ([regulatory_notes.md](regulatory_notes.md)).
- **Authoritative Safety Invariants Verified:**
  - `clinical_safety_verified = false` across all API routes, orchestrator results, and historical reconstructions.
  - `treatment_recommendation_emitted = false` across all endpoints.
  - `unknown` is never coerced to normal; missing required safety fields force `blocked_missing_data`.
  - Unverified or pending-licence sources (`SRC-WP6-010`, `SRC-WP1-028`, `SRC-WP1-052`) are excluded from active runtime retrieval and blocked by `assert_runtime_safety_gates`.
