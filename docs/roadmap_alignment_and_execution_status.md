# Thrombosis Copilot — Master Roadmap Alignment and Execution Status

**Document Version:** `1.0`  
**Date:** `17 December 2026`  
**Master Roadmap Baseline:** *Thrombosis Copilot: Step-by-Step Development Plan — Draft v1 (17 December 2026)*  
**Core Architectural Principle:** *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*  
**Research Boundary:** **Research prototype only — not for clinical use or autonomous prescribing. Synthetic data only.**

---

## 1. Purpose of This Reconciliation

The *Step-by-Step Development Plan (Draft v1, 17 December 2026)* remains the authoritative **Master Development Roadmap** for Thrombosis Copilot. Every original phase (`Phase 0` through `Phase 10`), technology choice, clinical governance gate, and validation requirement remains preserved on the roadmap.

This document reconciles that Master Roadmap with:
1. The actual verified repository state as of `17 December 2026`.
2. Granular engineering sub-phases (`Phase 2A.1`, `Phase 2A.2`, `Phase 2B.1 Stage A`, `Phase 2B.1 Stage B`) introduced ahead of the original Phase 3 walking skeleton.
3. The approved **Docker-independent development strategy** and deployment handoff contract.

---

## 2. Original Master Roadmap Summary (Draft v1 — Preserved Intact)

Original estimated horizon: `~20 weeks` for `1–3` people (schedule risk governed primarily by clinician availability rather than coding).

| Original Phase | Name | Original Timeline | Original Exit Gate | Core Intended Scope |
|---|---|---|---|---|
| **0** | Alignment and scope lock | Week 1 | First use case agreed in writing | Confirm ASH pathway (Topic 6 CAT), appoint clinician reviewer, intended-use notice, read FDA/CDSCO guidance. |
| **1** | Clinical specification | Weeks 1–3 | Decision pathway & SRS approved by clinician | Pathway diagram, clinical coverage matrix, score applicability sheet, input spec (`known`/`unknown`/`not_applicable`), source registry, eval criteria, SRS. |
| **2** | Foundation and repository | Weeks 2–3 | CI green, empty system runs in Docker | Repo structure, FastAPI, Pydantic v2 (`PatientInput`, `FieldValue`, `RuleResult`, `EvidenceChunk`, `Report`), PG16 + `pgvector >= 0.8.2`, audit record, CI, synthetic-only lock. |
| **3** | Walking skeleton | Weeks 3–6 | 5 clinician-approved golden cases pass; clinician demo | Cockcroft–Gault + 1st applicable risk score, 1 clinician-approved dose-eligibility rule end-to-end, ~10 ingested docs, plain vector search, LLM structured JSON, minimal **Streamlit** UI. |
| **4** | Rules engine deepening | Weeks 6–9 | 100% of 30–50 golden cases pass; every rule has reviewer signature | Python calculators + versioned **YAML** rules (`pint` units), hepatic/platelet checks, mechanical-valve/APS hard exclusions, P-gp/CYP3A4 DDI table + **DDInter 2.0** cross-check, duration/reassessment, **Hypothesis** property tests. |
| **5** | Knowledge base and RAG | Weeks 6–10 | Retrieval eval meets target; complete metadata | Recommendation-level evidence matrix, structured KB tables, **PyMuPDF** (and **Docling** if tables demand) section chunking, hybrid PG `tsvector` + vector RRF search, **2–3 embedding benchmarks (`recall@k`)**, conditional **cross-encoder reranker**, conflict tagging, freshness metadata. |
| **6** | LLM layer and verification | Weeks 9–12 | Verifier blocks all seeded bad outputs; 0 unsafe doses | Thin provider interface, strict structured JSON (`options`, `rationale`, `duration`, `risk`, `alerts`, `uncertainties`), 6-part verifier incl. **claim-support entailment / NLI evaluation**, unsupported refusal, fixed uncertainty section, **30+ red-team cases**. |
| **7** | Interface | Weeks 8–13 | Clinician completes 3 cases unaided & understands refusals | **Streamlit** form (`unknown` on every field), pre-submit missingness summary, safety-first report viewer, claim-to-evidence click-through, version footer, PDF/Markdown export, usability sessions; upgrade path to **Next.js + TypeScript** if Streamlit limits UX. |
| **8** | Evaluation and clinical validation | Weeks 13–17 | Signed clinical validation report | Frozen versions, blind fresh clinician cases, golden/applicability/missing-data/retrieval/groundedness/red-team/reproducibility evaluation, severity-classified discrepancy log. |
| **9** | Hardening and documentation | Weeks 17–19 | New team member can rebuild & run from docs alone | Access control & secrets, full audit reconstruction, privacy review, vulnerability scan (`pgvector` patching), architecture/API/update runbooks, explicit limitations doc. |
| **10** | Expansion | Week 19+ | Second pathway only after Phase 8 passes for Topic 6 | Candidates: AF stroke, non-cancer VTE, PCI/ACS, mechanical valves, pregnancy, Topic 1–5 pathways, **FHIR R4 / EHR integration**, guideline update monitoring, multilingual explanations. |

**Original Tooling & Data Decisions Preserved:** Python `3.12`, FastAPI, Pydantic v2, PostgreSQL `16+` + `pgvector >= 0.8.2`, plain Python + YAML rules, `pint`, PyMuPDF & conditional Docling, embedding benchmarking (`recall@k`), conditional cross-encoder reranker, provider-independent LLM, custom claim-to-evidence + NLI evaluation, **RxNorm** drug normalization (noting NLM interaction API discontinued Jan 2024) + **FHIR R4**-inspired field names, `pytest` + `hypothesis` + golden/red-team suites, Docker packaging + GitHub Actions + structured logging (`structlog` / stdout JSON), `Langfuse` or audit log tables later, and **Streamlit** first -> **Next.js + TypeScript** only when justified.

---

## 3. Revised Execution Sequence (Reconciled Build Path)

Because no clinician reviewer has been appointed yet and local development runs on a constrained Windows 11 laptop (`8 GB` RAM) without Docker Desktop, technical foundation work has been cleanly sequenced ahead of clinician-dependent clinical logic without altering the Master Roadmap's target architecture:

1. **Phase 0 (Alignment & Scope Lock)** — Draft baseline complete; reviewer agreement & regulatory sign-off remain open.
2. **Phase 1 (`WP1`–`WP9`)** — Comprehensive clinical, evidence, workflow, exclusion, input, DDI, review-protocol, synthetic-skeleton, and SRS/RTM draft baseline complete; clinical appraisal & approvals remain open.
3. **Phase 2A.1 (Foundation: DB, Audit Persistence & CI Prep)** — SQLAlchemy 2.x ORM, Alembic migrations, append-only audit service, version registry (`component_versions`), `.env.example`, Ruff, CI scaffold (**locally tested with SQLite**).
4. **Phase 2A.2 (Core Technical Interfaces & Mock Orchestration)** — `Protocol` contracts & deterministic mocks for Rules, Retrieval, LLM, Verification, Evaluation (`EvaluationContract` reusing Phase 1 eval suite), `PipelineVersionManifest`, and `CaseEvaluationOrchestrator` (**locally tested**).
5. **Phase 2B.1 Stage A (Infrastructure, Docker-Independent Runtime & Readiness Verification)** — Environment-only `TC_*` config, `stdout` structured logging, `/health` vs. `/ready` separation, `docs/deployment_contract.md`, `docs/phase2/docker_readiness_checklist.md`, PostgreSQL 16 + `pgvector >= 0.8.2` runtime verification & PostgreSQL-backed CI (**preparations done; live PostgreSQL execution & remote CI currently BLOCKED**).
6. **Phase 2B.1 Stage B (Mock Persistence Integration & Reliability)** — Connect orchestrator to DB persistence, audit reconstruction from persisted DB rows, status state machine (`completed`, `refused`, `blocked_missing_data`, `degraded`, `failed`), mandatory failure-injection matrix, fail-closed semantics, version mismatch detection, determinism tests, and prominent README/API non-clinical mock disclaimers (**NOT STARTED**).
   > **Critical Scope Clarification:** Completing **Phase 2B.1 Stage B** delivers a *persistence-backed mock pipeline*, **NOT** Original Phase 3. Original Phase 3 requires real clinician-approved rules, ingested guideline documents, real `pgvector` search, constrained LLM generation, a minimal UI, and 5 clinician-approved golden cases.
7. **Phase 1 Clinical Exit Gate (Runs in Parallel Before Original Phase 3)** — Appoint clinician reviewer, procure paywalled guidelines (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`, `TacDOAC`, India CDSCO inserts), run `WP7` review sessions locking clinical rules & `GOLD-001`–`015` answers, and obtain regulatory review.
8. **Original Phase 3 (Real Walking Skeleton)** — First real clinician-approved rule + Cockcroft–Gault (`pint`), ~10 ingested docs (`PyMuPDF`), real PG16 + `pgvector` retrieval, constrained LLM JSON output, minimal Streamlit UI, 5 clinician-approved golden cases.
9. **Original Phases 4–10** — Deepened YAML/DDI/Hypothesis rules, Hybrid RAG (`tsvector` + RRF + embedding benchmarks + reranker eval), NLI claim verifier + 30+ red-team cases, Clinician UI (Streamlit -> optional Next.js), Clinical Validation, Hardening, and Expansion.

---

## 4. Phase-by-Phase Current Status (Verified Repository State as of `2026-12-17`)

| Phase / Sub-phase | Current Status Label | Verified Evidence & Limitations |
|---|---|---|
| **Phase 0** (`intended_use.md`, `scope_decision.md`, `regulatory_notes.md`) | **Documentation draft baseline; reviewer agreement & regulatory review pending** | Pathway locked provisionally to ASH Topic 6 CAT; no named clinician reviewer appointed; legal/CDSCO/FDA review pending. |
| **Phase 1 (`WP1`–`WP9`)** + SRS/RTM + Model Eval Foundation | **Documentation drafts & offline eval code prepared; clinical review & evidence appraisal pending** | `67` master + `14` WP6 sources inventoried (`0/67` master appraised; `0` clinician approvals); `57`-field WP5 intake & non-clinical walking skeleton (`POST /api/v1/cases/evaluate`); `36`-requirement SRS/RTM; `15` `GOLD-*` skeletons (`expected_clinical_output: null`). |
| **Phase 2A.1** (`db/`, `models/`, `audit/service.py`, `alembic/`) | **Locally implemented & SQLite-tested; live PostgreSQL unverified** | ORM models (`synthetic_cases`, `audit_events`, `component_versions`), append-only audit guard, savepoint rollback, Alembic revision `20261217_0001`. Tested against isolated SQLite & PG DDL compiler only. |
| **Phase 2A.2** (`contracts`, mocks, `orchestration/`, `versions.py`) | **Locally implemented & tested (mocks only)** | 5 decoupled component interfaces + deterministic mocks + `CaseEvaluationOrchestrator` + `PipelineVersionManifest`. Zero clinical rules, RAG vectors, NLI models, or external LLM calls. |
| **Phase 2B.1 Stage A** (Infrastructure, `/ready`, logging, contracts) | **Preparations complete; PostgreSQL runtime & remote CI BLOCKED** | `52` local pytest tests pass, `pip check` clean, `ruff check` clean, `26/26` `TC_*` settings documented in `docs/deployment_contract.md`, `/health` DB-independent (`200`), `/ready` handles multi-head revisions (`503` unconfigured/unreachable/mismatch), `stdout` redacted JSON logs. **Blocked:** No live PostgreSQL 16 + `pgvector >= 0.8.2` run executed; remote GitHub Actions unexecuted; CI tests currently execute SQLite fixtures rather than PostgreSQL runtime checks (`ON DELETE RESTRICT`, live `/ready 200`, `extversion >= 0.8.2` missing in pytest). |
| **Phase 2B.1 Stage B** | **Not Started** | Blocked behind Stage A sign-off; covers DB-backed mock orchestrator, state taxonomy, audit reconstruction, failure injection, and README status update. |
| **Original Phase 3 (Walking Skeleton)** | **Not Started** | Awaits Stage B + WP7 clinician approvals for real rules/golden cases, real document ingestion, vector retrieval, and minimal UI. |
| **Original Phases 4–10** | **Not Started** | Preserved intact on Master Roadmap; deferred until preceding exit gates pass. |

*(Note on local test baseline: `52` pytest tests pass locally, plus `pip check` and `ruff check`, with `1` pre-existing FastAPI `StarletteDeprecationWarning` on `httpx`. SQLite tests NEVER prove live PostgreSQL 16 or `pgvector` behaviour.)*

---

## 5. Explicit Deviations from the Draft v1 Plan & Rationale

| Area | Original Draft v1 Spec | Approved Deviation / Current Decision | Rationale |
|---|---|---|---|
| **A. Docker & Local PostgreSQL** | Phase 2 exit gate required `docker compose up` running FastAPI + PG16 + `pgvector` locally. | Adopted **Docker-independent development** with **Docker-ready handoff**. Clean-checkout setup (`requirements.txt`, `.env`, `alembic upgrade head`, `uvicorn`) + real PG 16 (`>= 0.8.2`) verification + PG-backed CI supersedes local Docker Compose. Existing `docker-compose.yml` is a legacy/unmaintained placeholder; `backend/Dockerfile` is an unverified packaging stub owned later by the deployment contributor (`docs/deployment_contract.md`). Existing host Windows PostgreSQL `18` (`postgresql-x64-18`) must never be modified or stopped. | Avoids Docker Desktop dependency on 8 GB Windows laptop and prevents interference with host PG 18 while keeping app stateless, env-configured, and container-compatible (`docs/phase2/docker_readiness_checklist.md`). |
| **B. Clinical Governance Sequencing** | Phase 0 secured a clinician reviewer in Week 1 before Phase 1/2 work. | Phase 1 `WP1`–`WP9` and Phase 2A/2B.1 non-clinical engineering contracts proceeded cleanly using explicit placeholders and `null` ground-truth keys while locking a hard **no-clinical-rules-before-WP7-approval** gate. | Keeps engineering momentum on non-clinical plumbing without inventing or baking unverified medical thresholds into code. |
| **C. Phase 2 / Pre-Phase-3 Sub-Phases** | Jumped directly from Phase 2 Foundation to Phase 3 Walking Skeleton. | Inserted **Phase 2A.1**, **Phase 2A.2**, **Phase 2B.1 Stage A**, and **Phase 2B.1 Stage B** before Original Phase 3. | Separates DB/audit durability, interface contracts, failure injection, and fail-closed verification cleanly before real rules, RAG, or LLM adapters are attached. **Stage B != Original Phase 3.** |
| **D. Frontend & Heavy Tooling Deferral** | Phase 3 built Streamlit; Phases 2–6 listed `pint`, PyMuPDF, Docling, `hypothesis`, NLI, RxNorm early in stack tables. | `frontend/` stays empty until backend persistence & mock reliability finish (`Phase 2B.1 Stage B`). Heavy/clinical packages (`pint`, PyMuPDF, Docling, NLI models, `hypothesis`) remain deferred to Original Phases 3–6 rather than unused early installs. Logging uses standard-library structured JSON (`app/logging_config.py`) pending later `structlog`/`Langfuse` adoption if needed. | Prevents premature UI coupling and unnecessary dependencies on constrained local hardware during mock/infrastructure stages. |

---

## 6. Deferred Deliverables Preserved on Roadmap *(Must Not Be Forgotten)*

Every deferred item below remains an **active planned deliverable**, **not** a rejected requirement:

- **Clinical & Terminology:** Clinician-reviewed ASH Topic 6 pathway & YAML ruleset (`reviewed_by` + git history), Cockcroft–Gault & applicability-guarded calculators using **`pint`**, **RxNorm** drug identity + **DDInter 2.0** interaction cross-check, deferred **ASH Topics 1–5** (`Phase 10`).
- **RAG & Ingestion:** Copyright/licence clearance & procurement of paywalled guidelines (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`, `TacDOAC`, India CDSCO PIs), **PyMuPDF** + conditional **Docling** section/recommendation chunking, hybrid PG `tsvector` + vector RRF, **2–3 embedding benchmarks (`recall@k`)**, conditional **cross-encoder reranker**, conflict-preserving retrieval, freshness metadata.
- **LLM & Verification:** Provider-independent live LLM integration (`TC_LLM_API_BASE_URL` / hosted synthetic APIs), dedicated **NLI / claim-support entailment evaluator** (plus offline QLoRA experiment benchmarks `A`–`F` only if justified against baseline), `Langfuse` / tracing expansion.
- **Testing & Quality:** **`hypothesis`** property-based invariant tests, **30–50** clinician-approved golden cases (`Phase 4`), **30+** red-team adversarial cases (`Phase 6`), blind clinician validation report (`Phase 8`).
- **Interface & Deployment:** Minimal **Streamlit** form + evidence viewer + usability sessions (`Phase 3`/`7`), optional **Next.js + TypeScript** upgrade path (`Phase 7`), production Docker packaging by deployment contributor (`docs/deployment_contract.md`), authenticated RBAC + secrets/vulnerability hardening + regulatory `CDSCO`/`FDA`/HAI-DEF legal review (`Phase 9`).

---

## 7. Clinical Approval & Regulatory Gates (Strictly Enforced)

1. **Clinician Reviewer Appointment & Evidence Appraisal (`WP7` Gate):** Zero items (`0/67` master sources appraised; `0` approvals across `19` `WP4-Q-*`, `12` `WP6-Q-*`, `36` DDI claims, `49` clinical WP5 fields, and `15` `GOLD-*` skeletons) are clinician-approved. **No executable clinical decision logic or golden ground truth may be implemented until `WP7` transitions items to `clinician-approved` -> `frozen for validation`.**
2. **Regulatory & Licence Gate:** Formal applicability review (`CDSCO/MD/GD/MDSW/01/2026`, U.S. FDA Jan 2026 CDS Guidance, Google HAI-DEF terms, guideline copyright permissions) required prior to RAG ingestion of restricted sources or clinician-facing evaluation (`Phase 8`/`9`).

---

## 8. Current Blockers

| Blocker | Category | Exact Impact |
|---|---|---|
| **No live PostgreSQL 16 + `pgvector >= 0.8.2` test DB run** | Technical (`Stage A`) | Prevents verifying real PG16 `UUID`/`JSONB`/`CHECK`/`ON DELETE RESTRICT`, `CREATE EXTENSION vector`, live `alembic upgrade head`, and live `/ready` `200` behaviour. Host Windows PG18 lacks `pgvector` and must not be modified. |
| **CI `pytest` fixtures use SQLite only** | Technical (`Stage A`) | Even though `.github/workflows/ci.yml` starts `pgvector/pgvector:0.8.7-pg16`, existing tests never exercise PostgreSQL runtime constraints (`ON DELETE RESTRICT`), `pgvector >= 0.8.2` version assertions, or live `/ready 200`. |
| **GitHub Actions CI unexecuted** | Technical (`Stage A`) | Repo commits/pushes are restricted; CI workflow has not yet executed remotely. |
| **No appointed Clinician Reviewer & unretrieved restricted guidelines** | Clinical (`WP7`) | Blocks Original Phase 3–8 clinical rules, golden case answers, and validation sign-off. |

---

## 9. Next Five Milestones & Definitions of Completion

| Order | Milestone | Target Outcome & Exit Gate (Definition of Completion) |
|---|---|---|
| **1** | **Phase 2B.1 Stage A — PostgreSQL Runtime & CI Closure** | (a) Opt-in PostgreSQL `pytest` integration tests added (verifying live `UUID`, `JSONB`, `ON DELETE RESTRICT`, append-only guard, rollback, `extversion >= 0.8.2`, and live `/health` `200` + `/ready` `200`/`503`); (b) verified end-to-end against a clean isolated PostgreSQL 16 + `pgvector >= 0.8.2` instance; (c) GitHub Actions workflow executed and green. **Existing 52+ local checks continue passing without touching PG 18.** |
| **2** | **Phase 2B.1 Stage B — Mock Persistence Pipeline & Reliability** | (a) Orchestrator connected to PostgreSQL audit persistence & full DB-only execution reconstruction service; (b) explicit status state machine (`completed`, `refused`, `blocked_missing_data`, `degraded`, `failed`) with tested transitions; (c) executed failure-injection matrix (`docs/phase2/phase2b1_failure_injection_matrix.csv`); (d) fail-closed metadata, version mismatch detection, canonical determinism tests, and updated `README.md` / API non-clinical mock labels; (e) Phase 2B.1 completion report passing all 13 revised acceptance criteria. |
| **3** | **Phase 1 Clinical & Regulatory Exit Gate *(Parallel Governance)*** | Clinical reviewer appointed under `docs/review_protocol.md`; restricted full texts procured & appraised; `WP7` Sessions 1–5 lock Topic 6 rules, DDI classifications, and `GOLD-001`–`015` expected outputs; regulatory & HAI-DEF licence review documented. |
| **4** | **Original Phase 3 — First Real Walking Skeleton** | First clinician-approved dose-eligibility rule (`YAML` + Cockcroft–Gault with `pint`), ~10 curated open/cleared documents ingested (`PyMuPDF`), live PostgreSQL + `pgvector` search, constrained LLM JSON summary, minimal **Streamlit** demo UI, and 5 clinician-approved golden cases passing end-to-end. |
| **5** | **Original Phases 4 & 5 — Deepened Rules Engine & Hybrid RAG** | Complete Topic 6 YAML rules (`hypothesis` property tests + `RxNorm`/`DDInter 2.0` + 30–50 golden cases passing 100%) and benchmarked hybrid RAG (`tsvector` + vector RRF, 2–3 embedding models compared by `recall@k`, conditional reranker, conflict-tagged outputs). |

---

## 10. Status Integrity Summary

- **Implemented & Verified Locally (`52 passed`, Ruff clean, `pip check` clean):** Phase 0 drafts, Phase 1 `WP1`–`WP9` specification drafts, Phase 2A.1 SQLAlchemy/Alembic/audit foundation (SQLite-tested), Phase 2A.2 component contracts & mocks, Stage A runtime hardening (`/ready`, stdout logging, `TC_*` config, deployment contract, readiness checklist).
- **Blocked / Pending Verification:** Live **PostgreSQL 16 + `pgvector >= 0.8.2`** runtime tests, PostgreSQL CI integration tests, and **GitHub Actions CI** execution.
- **Not Started:** Phase 2B.1 Stage B, Original Phases 3–10, clinician review approvals, and any clinical validation.
