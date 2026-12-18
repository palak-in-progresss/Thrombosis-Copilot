# Thrombosis Copilot

**Research prototype only — not intended for clinical use, patient care, diagnosis, or autonomous prescribing.**

Thrombosis Copilot is a technical research prototype exploring evidence-attributed, fail-closed, and cryptographically reconstructable clinical decision-support architectures around **ASH Topic 6 — DOACs in cancer-associated thrombosis (CAT)**.

> **Core design principle:** *The rules engine decides, the LLM explains, and the system refuses when it cannot do either safely.*

In Prototype v0.1, clinical rules execution, external LLM inference, and clinician approvals remain **disabled or pending**. All pipeline responses explicitly emit `clinical_safety_verified=false`, `treatment_recommendation_emitted=false`, and `human_review_status="pending_clinician_review"`.

---

## Architecture & Component Boundaries

```text
Synthetic Intake (known / unknown / not_applicable)
   │
   ▼
[Safety Gates] ── unsafe flags / subclassed adapters / pending-licence corpus ──▶ HTTP 503 (Fail Closed)
   │
   ▼
[Scope & Missing-Data Guard] ── out-of-scope / bad citations ──▶ refused (downstream skipped)
   │                         └── core unknown / insufficient  ──▶ blocked_missing_data (downstream skipped)
   ▼
[MockRulesEngine] ──▶ [EvidenceRetriever (Mock | Verified CC BY 4.0 BM25)] ──▶ [MockLLMProvider] ──▶ [MockClaimVerifier]
   │
   ▼
[Deterministic Disposition: failed > refused > blocked_missing_data > degraded > completed_mock_only]
   │
   ▼
[Atomic PostgreSQL Audit Persistence] (synthetic_cases + component_versions + append-only audit_events)
   │
   ▼
[Read-Only Historical Reconstruction] (GET /api/v1/evaluations/{audit_event_id} verifies hashes & versions without re-running)
```

- **Strict concrete-type safety gates (`backend/app/orchestration/safety.py`):** Rejects `TC_ENABLE_CLINICAL_RULES_EXECUTION=true`, `TC_ENABLE_EXTERNAL_LLM_CALLS=true`, non-mock providers, subclasses, duck-typed fakes, and pending-licence corpus retrievers.
- **Tri-state intake (`backend/app/schemas/case.py`):** Explicitly preserves `known`, `unknown`, and `not_applicable`; missing data is never silently coerced to normal.
- **Deterministic BM25 corpus retrieval (`backend/app/rag/`):** Disabled by default (`TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false` uses `MockEvidenceRetriever`). When enabled, serves only licence-verified derived-summary chunks (`SRC-ADD-008`) while excluding pending-licence sources (`SRC-WP6-010`, `SRC-WP1-028`, `SRC-WP1-052`) and copyright-restricted sources (`SRC-CH-001`, `SRC-ADD-001`, `SRC-ADD-003`, `SRC-ADD-004`).
- **Allowlisted non-PHI audit ledger (`backend/app/audit/`):** Enforces SHA-256 `input_hash` and `output_hash` verification, 64 KB cap, recursive forbidden-key/PHI/URI checks, and append-only ORM protection.

---

## Repository Structure

```text
.
├── .github/workflows/ci.yml              # GitHub Actions CI (non-PG checks + PG16/pgvector 0.8.7 suite)
├── .env.example                          # Non-secret environment template (TC_* variables)
├── backend/
│   ├── alembic/                          # Alembic database migrations (head: 20261218_0002)
│   ├── app/
│   │   ├── api/                          # FastAPI routes: /, /health, /ready, /cases/*, /evaluations/*
│   │   ├── audit/                        # Allowlist snapshot, append-only service, read-only reconstruction
│   │   ├── db/                           # SQLAlchemy 2.x engine, session, readiness & pgvector checks
│   │   ├── evaluation/                   # Evaluation schemas & metrics
│   │   ├── llm/                          # Provider-independent LLM contracts & MockLLMProvider
│   │   ├── models/                       # synthetic_cases, audit_events, component_versions ORM tables
│   │   ├── orchestration/                # CaseEvaluationOrchestrator, DI factory, runtime safety gates
│   │   ├── rag/                          # Corpus manifest, CC BY 4.0 governance, BM25 retriever, mini-eval
│   │   ├── rules/                        # Structural scope & tri-state checker + MockRulesEngine
│   │   ├── schemas/                      # Pydantic v2 API request/response/version contracts
│   │   ├── verification/                 # ClaimVerifier contracts & MockClaimVerifier
│   │   ├── config.py                     # TC_-prefixed Pydantic Settings
│   │   └── main.py                       # FastAPI app, lifespan safety checks, sanitized error handlers
│   ├── tests/                            # Unit, failure-injection (M3), M6 corpus, & PG16 integration suites
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── pytest.ini
│   └── requirements.txt                  # Pinned Python 3.12 dependencies
├── data/
│   ├── corpus/                           # minimal_cat_corpus.json & m6_retrieval_eval_set.json
│   └── evidence_inventory.csv            # Master WP2 bibliographic & licence-status ledger
├── docs/
│   ├── frontend_api_contract.md          # Complete React + TypeScript + Vite integration contract
│   ├── deployment_contract.md            # Runtime, env var, DB, readiness & CI contract
│   ├── demo_script.md                    # Reproducible synthetic end-to-end demo script (M8)
│   ├── reviewer_packet.md                # Structured 5-topic clinician review packet & sign-off (M8)
│   ├── limitations.md                    # Deliberate Prototype v0.1 limitations statement
│   ├── prototype_readiness_statement.md  # Verified vs partial vs pending milestone ledger
│   ├── intended_use.md                   # Phase 0 intended-use & research boundary
│   ├── scope_decision.md                 # ASH Topic 6 scope lock
│   ├── regulatory_notes.md               # CDSCO / FDA regulatory framing
│   ├── review_protocol.md                # WP7 clinician review protocol
│   ├── phase1/                           # WP1–WP9 clinical & workflow specifications
│   └── phase2/                           # Phase 2 architecture, audits, & failure-injection matrix CSV
├── frontend/                             # React + TypeScript + Vite + Tailwind reviewer workspace (M7)
├── docker-compose.yml                    # Legacy reference placeholder (unused in Docker-independent workflow)
└── README.md
```

---

## Backend Setup (Docker-Independent, Python 3.12)

### 1. Create Virtual Environment & Install Dependencies
From the repository root:

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m pip check
```

*(Linux/macOS: `python3.12 -m venv backend/.venv && backend/.venv/bin/python -m pip install -r backend/requirements.txt`.)*

### 2. Environment Configuration
Copy `.env.example` to `.env` (never commit `.env` or real credentials) or export `TC_*` environment variables directly. See [deployment_contract.md](docs/deployment_contract.md) for all **41** `Settings` variables and defaults, including:
- `TC_DATABASE_URL` (`postgresql+psycopg://...`)
- `TC_REQUIRE_PGVECTOR=true` (enforces `vector >= 0.8.2, < 1.0.0` during migration and `GET /ready`)
- `TC_AUTH_SESSION_COOKIE_SECURE=false` in `.env.example` for local HTTP (`http://127.0.0.1:5173`), defaulting to `true` in code for hosted HTTPS deployments (`Vercel` + `Render`)
- `TC_AUTH_TRUSTED_ORIGINS` (exact allowed frontend origins, e.g., `http://127.0.0.1:5173` locally or `https://<app>.vercel.app` behind [vercel.json](vercel.json) rewrites without enabling CORS)
- `TC_CORS_ALLOWED_ORIGINS=` (empty for same-origin Vercel/Vite rewrites)
- `TC_ENABLE_API_DOCS=false` and `TC_EXPOSE_PUBLIC_READINESS_DETAILS=false` (restrict unauthenticated schema/revision discovery in hosted deployments)
- `TC_ENABLE_MOCK_PIPELINE_ONLY=true`
- `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false` (set `true` to enable verified-only `SRC-ADD-008` BM25 retrieval)
- `TC_ENABLE_CLINICAL_RULES_EXECUTION=false`
- `TC_ENABLE_EXTERNAL_LLM_CALLS=false`

### 3. Database, Migrations & Initial Authorised User Provisioning (PostgreSQL 16 + `pgvector >= 0.8.2`)
Point `TC_DATABASE_URL` to an isolated PostgreSQL 16 instance with `pgvector` (`0.8.7` tested target), apply migrations (`20261218_0002` head), and provision an authorised demo operator account (no public registration endpoint exists):

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m app.auth.cli provision-user --username demo_reviewer
```

### 4. Start the API Server
From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs (`/docs`, `/redoc`, `/openapi.json`) are disabled by default (`TC_ENABLE_API_DOCS=false`); set `TC_ENABLE_API_DOCS=true` only when local interactive schema exploration is needed.

### 5. Running Tests & Static Checks
From the repository root or `backend/`:

```powershell
.\backend\.venv\Scripts\python.exe -m ruff check backend
.\backend\.venv\Scripts\python.exe -m pip check
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v -rs
```

- When `TC_TEST_DATABASE_URL` is unset locally, the **10** PostgreSQL integration tests in [test_postgres_integration.py](backend/tests/test_postgres_integration.py) **skip cleanly** without falling back to SQLite or touching any host PostgreSQL 18 instance.
- To execute PostgreSQL integration tests directly, set `TC_TEST_DATABASE_URL` to an isolated test/CI database and `TC_REQUIRE_POSTGRES_INTEGRATION=true` (prior baseline commit `dbc543b3e697440a0d7192837da39f8b5eae5198` passed `9/9` PG16/`pgvector 0.8.7` tests in CI run `50274087403`; the new auth & remediation changes require CI execution against `10/10` PG integration tests). Never equate local SQLite runs with PostgreSQL 16 verification.
- **Rate limiting across Vercel → Render Free:** When `TC_AUTH_TRUST_PROXY_HEADERS=true`, individual client IP is treated as unavailable (`None`) to prevent both client-spoofed `X-Forwarded-For` bypasses and shared Vercel egress IP lockouts; login throttling relies on IP-independent per-normalized-username and global sliding windows in process memory (which reset upon Render Free instance spin-down/restart and are not distributed across multiple replicas).

---

## Frontend Setup (React + TypeScript + Vite, M7)

From `frontend/` (see [frontend/README.md](frontend/README.md) for workspace details):

```powershell
cd frontend
npm ci
npm run typecheck
npm run lint
npm run test
npm run build
npm run dev
```

With the backend running on `http://127.0.0.1:8000`, Vite serves the reviewer workspace at `http://127.0.0.1:5173` and proxies `/api`, `/health`, and `/ready` to the FastAPI backend.

---

## API Overview & Synthetic Demo Data

- **Health & Readiness:** `GET /`, `GET /health`, `GET /ready`
- **Authentication (Server-Side Opaque Cookies + `X-CSRF-Token`):** `POST /api/v1/auth/login`, `GET /api/v1/auth/session`, `POST /api/v1/auth/logout` (no public registration; initial user provisioned via `python -m app.auth.cli provision-user`)
- **Pipeline & Audit (Authenticated):** `POST /api/v1/cases/evaluate` (stateless walking skeleton), `POST /api/v1/evaluations` (persisted), `GET /api/v1/evaluations/{audit_event_id}` (reconstructed), `GET /api/v1/cases/{synthetic_case_id}`, `GET /api/v1/cases/{synthetic_case_id}/audit`
- **Frontend Contract & Synthetic Demo Payloads:** Complete React + TypeScript integration rules and validated JSON request/response examples covering `completed_mock_only`, `blocked_missing_data`, `refused`, and `degraded` are documented in [frontend_api_contract.md](docs/frontend_api_contract.md) and walked through step-by-step in [demo_script.md](docs/demo_script.md). Synthetic research corpus & mini-eval fixtures live in [minimal_cat_corpus.json](data/corpus/minimal_cat_corpus.json) and [m6_retrieval_eval_set.json](data/corpus/m6_retrieval_eval_set.json).

---

## Key Documentation & Governance References

- **Reproducible Synthetic Demo Script (M8):** [demo_script.md](docs/demo_script.md)
- **Clinician Reviewer Packet (M8):** [reviewer_packet.md](docs/reviewer_packet.md)
- **Limitations & Non-Clinical Boundaries:** [limitations.md](docs/limitations.md)
- **Milestone Readiness Statement:** [prototype_readiness_statement.md](docs/prototype_readiness_statement.md)
- **Frontend Integration Contract (M7):** [frontend_api_contract.md](docs/frontend_api_contract.md) and [frontend/README.md](frontend/README.md)
- **Deployment & Ops Contract (M5):** [deployment_contract.md](docs/deployment_contract.md)
- **Failure-Injection Traceability Matrix (M3):** [phase2b1_failure_injection_matrix.csv](docs/phase2/phase2b1_failure_injection_matrix.csv)
- **Clinical & Evidence Governance (Phase 0 / 1):** [intended_use.md](docs/intended_use.md), [scope_decision.md](docs/scope_decision.md), [regulatory_notes.md](docs/regulatory_notes.md), [review_protocol.md](docs/review_protocol.md)
