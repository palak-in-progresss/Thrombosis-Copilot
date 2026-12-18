# Thrombosis Copilot — Prototype v0.1 Readiness Statement

**Date:** 18 December 2026  
**Baseline Commit Tested in CI:** `dbc543b3e697440a0d7192837da39f8b5eae5198` (GitHub Actions Run `50274087403`: `124` non-PG + `9/9` PG16/`pgvector 0.8.7` tests, live `/health` & `/ready` 200)
**Current Role:** Complete non-clinical technical research prototype (M1–M5 backend, M7 React reviewer UI, M8 demo & reviewer documentation) ready for acceptance review and clinician review packet evaluation, with M6 partial corpus licensing, clinical review, regulatory classification, and remote frontend CI explicitly separated below.

---

## 1. Summary Status Matrix

| Milestone | Scope | Engineering Status | Verification Evidence | Pending External / Other Work |
|---|---|---|---|---|
| **M1** | PostgreSQL 16 + `pgvector 0.8.7`, Alembic migrations, CI zero-skip gate | **COMPLETE / VERIFIED** | GitHub Actions run `50274087403` (`dbc543b`): migration from zero, idempotent `alembic upgrade head`, live `/health` & `/ready` 200, 9/9 PG tests passed (0 skipped) | No local Docker/PG16 container; PG integration verified via CI |
| **M2** | End-to-end safety-gated pipeline, status taxonomy, version stamping | **COMPLETE / VERIFIED** | `test_stage_b_b1_orchestration_and_safety.py`, `test_interfaces_and_orchestration.py`; concrete mock checks, `clinical_safety_verified=False`, `treatment_recommendation_emitted=False` | Real clinical rules (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`), real LLM inference (`TC_ENABLE_EXTERNAL_LLM_CALLS=false`) |
| **M3** | Failure-injection suite & formal traceability matrix | **COMPLETE / VERIFIED** | `test_stage_b_m3_failure_injection.py` + `phase2b1_failure_injection_matrix.csv` (`FI-001`..`FI-023`) passing in CI run `50274087403` | — |
| **M4** | Atomic PostgreSQL persistence, 409 conflicts, allowlist & read-only reconstruction | **COMPLETE / VERIFIED** | `test_stage_b_b2_persistence_and_reconstruction.py` + PG16 tests (incl. concurrency & tamper fail-closed) passing on run `50274087403` | Production least-privilege DB `REVOKE UPDATE, DELETE` & TLS configured per deployment target |
| **M5** | Env config, `/health` & `/ready` (`pgvector` >=0.8.2,<1.0.0 check), deployment contract, clean checkout | **COMPLETE (CI Verified)** | `test_health.py`, `test_config.py`, `deployment_contract.md`, `.env.example`, CI run `50274087403` (`dbc543b`) live `/health` & `/ready` 200 | Maintain parity on any future configuration additions |
| **M6** | Licence-checked minimal corpus, fail-closed provenance, attribution, factory path, mini-eval | **PARTIAL** | `test_stage_b_m6_corpus_and_retrieval.py`: verified-only default corpus (`SRC-ADD-008`), CC BY 4.0 attribution + `licence_url`, historical reconstruction, 1.0 eval hit/traceability; `2026-12-18` publisher pages checked for `028`/`010`/`052` | Human verification of exact reuse licence wording for `SRC-WP6-010`, `SRC-WP1-028`, `SRC-WP1-052`; full-text retrieval/review of `SRC-WP1-028` & `SRC-WP1-052` |
| **M7** | Minimal synthetic-only reviewer UI (React + TypeScript + Vite) | **COMPLETE (Local Accepted)** | `frontend/`: 15 Vitest unit/accessibility tests, `tsc`, `eslint`, Vite build, Playwright/browser live E2E against temporary SQLite | Remote CI job for frontend + live PG16 E2E run on next push |
| **M8** | Documentation: README, limitations, readiness statement, API contract, demo/reviewer packet | **COMPLETE (Technical Docs; Review Pending)** | `README.md`, `limitations.md`, `prototype_readiness_statement.md`, `deployment_contract.md`, `frontend_api_contract.md`, `demo_script.md`, `reviewer_packet.md`, inventory reconciliations | Formal clinician sign-off on [`docs/reviewer_packet.md`](reviewer_packet.md); recovery of absent `Prototype v0.1: Two-Day Delivery Plan` |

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

---

## 3. Separated Status Dimensions

| Dimension | Current Status | Evidence & Remaining Gate |
|---|---|---|
| **Technical Prototype (Backend M1–M5)** | **Verified Complete (CI + Local)** | GitHub Actions run `50274087403` (`124` non-PG tests + `9/9` PG16/`pgvector 0.8.7` tests, live `/health` & `/ready` `200`). Local pytest skips `9` PG tests safely without host PG18 contact. |
| **Technical Prototype (Frontend M7)** | **Accepted Locally** | `frontend/`: `npm run typecheck`, `npm run lint`, `npm run test` (`15` tests), `npm run build`, and Playwright/browser E2E verified locally against a temporary SQLite backend; no remote UI CI or live PG16+UI E2E yet. |
| **Evidence Corpus & Licensing (M6)** | **PARTIAL (Fail-Closed)** | Active runtime serves only `SRC-ADD-008` (`3` CC BY 4.0 `derived_summary` passages). `2026-12-18` publisher URL checks confirmed `CC BY 4.0` wording on `SRC-WP1-028` (SpringerLink), `SRC-WP6-010` (MDPI), and `SRC-WP1-052` (MDPI), while formal human verification and full-text retrieval/review of `028`/`052` remain pending. |
| **Clinical Review & Validation** | **Pending (`0` Approved)** | [`docs/reviewer_packet.md`](reviewer_packet.md) stages `RP-TOPIC-1`..`RP-TOPIC-5` for qualified clinician review (`WP4-Q-01`, `WP4-Q-10`, `WP4-Q-12`, `WP4-Q-15`, `WP4-Q-18`, `WP6-Q-01`..`03`/`12`). Two specific reviewer drug labels (`RP-TOPIC-4A`/`4B`) await clinician naming. |
| **Regulatory Classification** | **Unresolved / Counsel Pending** | [`docs/regulatory_notes.md`](regulatory_notes.md) (`SRC-REG-001` CDSCO MDSW 2026, `SRC-REG-002` US FDA CDS 2026) requires formal regulatory/legal counsel evaluation before any clinical deployment. |
| **Production / Controlled Demo Deployment** | **Demo-Ready Locally; Prod Pending** | Reproducible synthetic demo steps documented in [`docs/demo_script.md`](demo_script.md). Production TLS, auth/RBAC, least-privilege DB `REVOKE UPDATE, DELETE`, and hosted deployment remain outside Prototype v0.1 scope. |

---

## 4. Documented Blockers & Missing Baseline Plan

- **Absent `Prototype v0.1: Two-Day Delivery Plan`:** Full search across repository files, artifacts, and conversation archives confirmed that the standalone `Prototype v0.1: Two-Day Delivery Plan` document does not exist in the workspace or attachments (only `Thrombosis_Copilot_Step-by-Step_Development_Plan.pdf` and an inline 8-bullet M1–M8 outline exist). It has **not** been reconstructed from memory and must be resupplied by the project owner if verbatim clause-by-clause audit against that document is required.
- **Two Pending Clinician Label Look-Ups (`RP-TOPIC-4`):** No existing repository file names two specific drug product labels from prior reviewer notes; placeholder verification slots (`RP-TOPIC-4A`, `RP-TOPIC-4B`) are provided in [`docs/reviewer_packet.md`](reviewer_packet.md).
