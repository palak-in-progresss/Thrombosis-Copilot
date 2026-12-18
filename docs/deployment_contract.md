# Thrombosis Copilot — Deployment Contract
**Document Status:** Active Deployment Handoff Specification (Docker-Independent Development + Container-Ready Runtime)
**Date:** 18 December 2026
**Project Status:** Non-clinical research prototype — **NOT** validated for patient care.

---

## 1. Purpose & Ownership Boundary

This document defines the runtime, environment, database, networking, security, and verification contract between application development and future containerization / deployment contributors.

- **Current development mode:** Docker-independent Python execution with explicit PostgreSQL + `pgvector` dependency.
- **Legacy / unverified container artifacts in repository:**
  - `docker-compose.yml` is a **legacy/unmaintained placeholder** retained for reference only; it is not supported or used by the current development team.
  - `backend/Dockerfile` is an **unverified packaging stub**, not a verified production image.
  - **Future containerization and orchestration ownership belongs to the separate deployment contributor**, who must conform to this contract.

---

## 2. Runtime, Database & Extension Requirements

| Component | Required Version / Constraint | Notes |
|---|---|---|
| **Python Runtime** | Python **`3.12`** (verified on `3.12.16`) | Exact dependency versions pinned in `backend/requirements.txt`. |
| **PostgreSQL Server** | **PostgreSQL `16` (or compatible `>= 16`)** | Required for `UUID`, `JSONB`, `TIMESTAMPTZ`, and transactional audit DDL. |
| **`pgvector` Extension** | **`>= 0.8.2`** (tested target baseline `0.8.7`; `1.0.0` excluded) | Must appear in `pg_available_extensions`; enforced when `TC_REQUIRE_PGVECTOR=true`. |

---

## 3. Prohibited Container Image Contents

Container images built for Thrombosis Copilot **MUST NEVER** embed or bake in:

1. **Secrets or credentials** (database passwords, API tokens, signing keys, TLS private keys, `.env` files).
2. **Real or suspected patient data (PHI/PII)**.
3. **Model weights** (open-source or fine-tuned checkpoints must live in external storage or a dedicated inference service).
4. **Environment-specific database URLs** or hardcoded internal hostnames (e.g., `@db:5432`).

---

## 4. Environment Variables Reference

All runtime behaviour is configured via `TC_`-prefixed environment variables (also templated in `.env.example` with non-secret defaults):

| Variable | Default | Required in Deploy | Description |
|---|---|---|---|
| `TC_APP_NAME` | `"Thrombosis Copilot"` | Optional | Application service name exposed in metadata and health endpoints. |
| `TC_APP_VERSION` | `"0.1.0"` | Optional | Application version identifier reported by `/`, `/health`, `/ready`, and audit metadata. |
| `TC_RESEARCH_NOTICE` | `"Research prototype only. Not intended for clinical use or autonomous prescribing."` | Optional | Non-clinical research disclaimer emitted by service responses. |
| `TC_ENVIRONMENT` | `"development"` | Recommended | Deployment environment label (`development`, `ci`, `staging`, etc.). |
| `TC_HOST` | `"127.0.0.1"` | Yes (`0.0.0.0` in container) | Network bind address for ASGI server (`uvicorn`). |
| `TC_PORT` | `8000` | Optional (`1–65535`) | TCP listening port for FastAPI HTTP server. |
| `TC_LOG_LEVEL` | `"INFO"` | Optional | Application stdout log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`). |
| `TC_LOG_FORMAT` | `"json"` | Optional | Stdout log format (`json` single-line structured logs or `text`). |
| `TC_DATABASE_URL` | `None` | **Yes** (for DB/readiness) | SQLAlchemy / psycopg v3 URL (`postgresql+psycopg://...` or `postgresql://...`). |
| `TC_DATABASE_ECHO` | `false` | Optional | Enables SQLAlchemy SQL echo when `true` (keep `false` in deployed envs). |
| `TC_DATABASE_POOL_PRE_PING` | `true` | Optional | Enables connection pool liveness pre-ping. |
| `TC_DATABASE_CONNECT_TIMEOUT_SECONDS` | `5` | Optional (`1–60`) | PostgreSQL connection timeout seconds. |
| `TC_REQUIRE_PGVECTOR` | `false` (`true` in CI/`.env.example`) | Yes (`true` target) | Enforces `vector` extension (`>=0.8.2`, `<1.0.0`) during both Alembic migration (`0001`) and live `GET /ready` (`pg_extension`). |
| `TC_LLM_PROVIDER_ID` | `"mock"` | Explicit | LLM gateway identifier (`mock` in current research phase). |
| `TC_LLM_MODEL_ID` | `"mock-non-clinical-v0"` | Explicit | Model identifier stamped onto audit & version manifests. |
| `TC_LLM_MODEL_REVISION` | `"local-mock"` | Explicit | Model revision/checksum identifier. |
| `TC_LLM_PROMPT_VERSION` | `"0.0.0-placeholder"` | Explicit | Prompt version stamped onto audit events. |
| `TC_LLM_API_BASE_URL` | `None` | Future external server | Base HTTP(S) URL for future containerised/networked model inference server. |
| `TC_LLM_TIMEOUT_SECONDS` | `30` | Optional (`1–300`) | Timeout for external model provider calls once implemented. |
| `TC_RULES_VERSION` | `"0.0.0-placeholder"` | Explicit | Ruleset version identifier. |
| `TC_CORPUS_VERSION` | `"0.0.0-placeholder"` | Explicit | Evidence corpus version identifier. |
| `TC_VERIFIER_VERSION` | `"0.0.0-placeholder"` | Explicit | Claim verifier version identifier. |
| `TC_ENABLE_MOCK_PIPELINE_ONLY` | `true` | Safety gate | Must remain `true` until Phase 2B+ / clinician sign-off. |
| `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL` | `false` | Optional | When `true`, wires `LicensedCorpusRetriever` (strictly excluding `pending_human_verification` sources) instead of `MockEvidenceRetriever`. |
| `TC_ENABLE_DATABASE_READINESS_CHECK` | `true` | Optional | Controls whether `GET /ready` checks live DB connectivity, Alembic head, and `pgvector`. |
| `TC_ENABLE_CLINICAL_RULES_EXECUTION` | `false` | Safety gate | Must remain `false` until clinician-approved rules exist. |
| `TC_ENABLE_EXTERNAL_LLM_CALLS` | `false` | Safety gate | Blocks external model calls until synthetic/privacy gates authorize. |
| `TC_ENABLE_API_DOCS` | `false` | Optional | Exposes `/docs`, `/redoc`, and `/openapi.json` only when `true` (keep `false` in hosted deployments). |
| `TC_EXPOSE_PUBLIC_READINESS_DETAILS` | `false` | Optional | Fully redacts `database_status`, `migration_status`, `pgvector_status`, `pgvector_version`, revisions, `environment`, and detailed errors on unauthenticated `GET /ready` when `false` (authenticated operators still receive full diagnostics). |
| `TC_AUTH_SESSION_COOKIE_NAME` | `"tc_session"` | Optional | Name of the `HttpOnly` opaque session cookie set by `/api/v1/auth/login`. |
| `TC_AUTH_SESSION_TTL_MINUTES` | `480` | Optional (`5–10080`) | Server-side absolute session lifetime in minutes from login (default 8 hours; `last_seen_at` is recorded for audit visibility). |
| `TC_AUTH_SESSION_COOKIE_SECURE` | `true` (`false` in local HTTP `.env.example`) | **Yes** (`true` in HTTPS) | Marks session cookie `Secure`; keep `true` in hosted HTTPS deployments (`Vercel/Render`), set `false` only for `http://127.0.0.1` local dev. |
| `TC_AUTH_SESSION_COOKIE_SAMESITE` | `"lax"` | Optional | Cookie `SameSite` policy (`lax`, `strict`, or `none`; `none` requires `TC_AUTH_SESSION_COOKIE_SECURE=true`). |
| `TC_AUTH_LOGIN_RATE_LIMIT_MAX_ATTEMPTS` | `5` | Optional (`1–100`) | Sliding-window max failed login attempts per client IP and `(IP, username)`. |
| `TC_AUTH_LOGIN_PER_USER_MAX_ATTEMPTS` | `10` | Optional (`1–500`) | IP-independent sliding-window max failed attempts per normalized username (mitigates proxy rotation/shared NAT egress). |
| `TC_AUTH_LOGIN_GLOBAL_MAX_ATTEMPTS` | `30` | Optional (`1–5000`) | Global sliding-window max failed login attempts across all operators in memory. |
| `TC_AUTH_LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `300` | Optional (`10–3600`) | Sliding-window duration in seconds for login throttling (`HTTP 429`). |
| `TC_AUTH_RATE_LIMIT_MAX_BUCKETS` | `10000` | Optional (`100–500000`) | Maximum in-memory login rate-limit buckets retained before pruning/eviction. |
| `TC_AUTH_TRUST_PROXY_HEADERS` | `false` | Proxy envs | Set `true` behind Render + Vercel external rewrites (`--proxy-headers`) for HTTPS scheme awareness; treats individual client IP as unavailable (`None`) so neither client-spoofable `X-Forwarded-For` nor shared Vercel egress IPs can be spoofed or cause shared lockouts. |
| `TC_AUTH_TRUSTED_ORIGINS` | `[]` | **Yes** (Vercel/Render) | Exact `http(s)://host[:port]` origins allowed on `Origin`/`Referer` checks (for example `https://<app>.vercel.app`) **without** enabling cross-origin CORS. |
| `TC_CORS_ALLOWED_ORIGINS` | `[]` | Cross-origin only | Explicit comma-separated or JSON array of allowed CORS origins **only** when UI and API are not proxied same-origin (leave empty with Vercel external rewrites; `*` is forbidden). |

---

## 5. Clean-Checkout Install, Migration, Test & Startup Commands

1. **Install pinned dependencies (inside Python `3.12` virtual environment):**
   ```bash
   python -m venv backend/.venv
   # Windows PowerShell: backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   # Linux/macOS:
   backend/.venv/bin/python -m pip install -r backend/requirements.txt
   ```
2. **Run database migrations (separate explicit step prior to traffic):**
   ```bash
   cd backend
   alembic upgrade head
   ```
   *(Never rely on automatic app-startup schema migrations.)*
3. **Provision the initial authorised demo account (Argon2id, no public signup):**
   ```bash
   cd backend
   python -m app.auth.cli provision-user --username demo_reviewer --role research_reviewer
   ```
   *(Reads password interactively via `getpass`, or pass `--password-env <VAR>` / `--password-stdin` in automated provisioning without baking credentials into code or Git.)*
4. **Start the API application (honouring `TC_HOST`, `TC_PORT`, and Render TLS proxy headers):**
   ```bash
   cd backend
   # Local development:
   uvicorn app.main:app --host "${TC_HOST:-127.0.0.1}" --port "${TC_PORT:-8000}"
   # Hosted behind Render TLS reverse proxy (paired with TC_AUTH_TRUST_PROXY_HEADERS=true):
   uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers
   ```
5. **Run test and lint verification:**
   ```bash
   pip check
   ruff check --config backend/pyproject.toml backend/app backend/tests backend/alembic
   cd backend && pytest -v
   ```

---

## 6. Health (`/health`), Readiness (`/ready`), Logging & Shutdown Semantics

- **Liveness (`GET /health`):**
  - Strictly DB-independent. Returns `HTTP 200` (`{"status": "ok", ...}`) whenever the ASGI process is alive. Must **not** fail when PostgreSQL is unreachable. Recommended target for Render's platform Health Check Path.
- **Readiness (`GET /ready`):**
  - Verifies runtime safety gates (`assert_settings_safety_gates`), queries PostgreSQL (`SELECT 1`), verifies the `alembic_version` revision matches the expected head(s) from `backend/alembic.ini`, and when `TC_REQUIRE_PGVECTOR=true`, verifies `pg_extension` has `vector` installed with version `>=0.8.2` and `<1.0.0`.
  - When `TC_EXPOSE_PUBLIC_READINESS_DETAILS=false` (default) and caller is unauthenticated, `GET /ready` emits only coarse `status` (`"ready"` / `"not_ready"`) and sets `database_status`, `migration_status`, `pgvector_status`, and `environment` to `"redacted"` (with `pgvector_version=None`, `current_revision=None`, `expected_head_revision=None`, and generic `"Service is ready."` / `"Service is not ready."`). Authenticated operators (and CI environments explicitly setting `TC_EXPOSE_PUBLIC_READINESS_DETAILS=true`) receive full diagnostics.
  - Emits `Cache-Control: no-store, max-age=0`, `Pragma: no-cache`, and `Vary: Cookie`.
  - Returns **`HTTP 200`** (`status="ready"`) when checks pass, and **`HTTP 503`** (`status="not_ready"`) cleanly without credential leakage on misconfiguration or DB outages.

---

## 6A. Implemented HTTP API Routes

| Method & Path | Auth / CSRF | DB Required | Purpose |
|---|---|---|---|
| `GET /` | Public | No | Service overview and non-clinical research notice |
| `GET /health` | Public | No | DB-independent liveness probe (`HTTP 200`) |
| `GET /ready` | Public | Configurable | Safety-gate, PostgreSQL connectivity, Alembic head, and `pgvector` readiness (`HTTP 200` / `503`) |
| `POST /api/v1/auth/login` | Public (rate-limited) | Yes | Argon2id login issuing `HttpOnly` opaque session cookie + session-bound CSRF token |
| `GET /api/v1/auth/session` | Public (returns `authenticated=false` when unauthenticated) | Conditional (only when cookie present) | Checks active server session and returns memory-only CSRF token after reload |
| `POST /api/v1/auth/logout` | Session cookie + `X-CSRF-Token` | Yes | Revokes server-side session row, clears cookie, and writes minimal auth audit event |
| `POST /api/v1/cases/evaluate` | Session cookie + `X-CSRF-Token` | Yes (session validation) | Authenticated walking-skeleton evaluation endpoint |
| `POST /api/v1/evaluations` | Session cookie + `X-CSRF-Token` | Yes | Authenticated Stage B safety-gated evaluation creating case/versions/audit records atomically |
| `GET /api/v1/evaluations/{audit_event_id}` | Session cookie | Yes | Authenticated cryptographic hash & allowlist reconstruction without re-executing live components |
| `GET /api/v1/cases/{synthetic_case_id}` | Session cookie | Yes | Authenticated persisted synthetic case metadata and ordered audit summaries |
| `GET /api/v1/cases/{synthetic_case_id}/audit` | Session cookie | Yes | Authenticated full chronological audit history reconstruction |

See [frontend_api_contract.md](frontend_api_contract.md) for complete request/response schemas and synthetic examples.
- **Logging:** Single-line structured JSON (or text via `TC_LOG_FORMAT`) written exclusively to **`stdout`**. Zero local log-file handlers; zero raw patient-like payloads or database passwords logged.
- **Graceful Shutdown:** On `SIGINT`/`SIGTERM`, FastAPI lifespan shutdown executes `reset_database_state()` cleanly disposing the SQLAlchemy connection pool.
- **Writable Directories:** None required by the runtime API process (stateless HTTP worker; database owns all persistence). Do **not** couple application state to local filesystem caches.

---

## 7. Database Persistence, Model Networking & Security Requirements

- **Database Networking & Persistence:** PostgreSQL host may be local or hosted remotely (no `localhost` assumption in application code). Use TLS (`?sslmode=require`) for non-local databases. Back up the PostgreSQL volume regularly and restrict runtime database credentials via least-privilege PostgreSQL grants (e.g., `REVOKE UPDATE, DELETE ON audit_events` for the application role; application-level append-only enforcement is not DBA tamper protection).
- **Model Endpoint Contract:** LLM calls go solely through `LLMProvider` configured via `TC_LLM_*` environment variables, enabling future swap to a containerised inference endpoint (`TC_LLM_API_BASE_URL`) without changing API routes or domain contracts.
- **Security Controls & Vercel + Render + Neon Proxy Topology:**
  - Run container processes as a non-root user, expose no database port publicly, store secrets only in deployment secret managers/env injection, enforce synthetic-data-only boundaries (`WP4-EXC-005`), keep `TC_ENABLE_API_DOCS=false` and `TC_EXPOSE_PUBLIC_READINESS_DETAILS=false` in hosted deployments, and enforce Argon2id + server-side opaque session authentication (`HttpOnly` cookie + `X-CSRF-Token`) on every evaluation/audit endpoint so direct origin calls (`*.onrender.com`) fail closed with `HTTP 401`.
  - **Vercel + Render Same-Origin Rewrite Topology:** Root [`vercel.json`](../vercel.json) rewrites `/api/:path*`, `/health`, and `/ready` to the Render backend (before the `/(.*) -> /index.html` SPA fallback) and sets `Cache-Control: no-store, max-age=0` on `/api/*` and `/ready` (keep Vercel Root Directory at `.` with build command `cd frontend && npm ci && npm run build` and output directory `frontend/dist`, or mirror `vercel.json` if building from `frontend/`). Keep `VITE_API_BASE_URL=""` so frontend requests are relative same-origin, leave `TC_CORS_ALLOWED_ORIGINS` empty (no `CORSMiddleware` needed), and set `TC_AUTH_TRUSTED_ORIGINS` to the exact Vercel origin(s).
  - **Rate-Limiting Limitation (Vercel → Render Free):** Because Vercel external rewrites collapse browser peer IPs into Vercel's shared egress pool and `X-Forwarded-For` cannot be guaranteed unspoofable without a verified proxy CIDR / shared secret boundary, setting `TC_AUTH_TRUST_PROXY_HEADERS=true` treats individual client IP as unavailable (`None`) and enforces per-normalized-username (`TC_AUTH_LOGIN_PER_USER_MAX_ATTEMPTS`) and global (`TC_AUTH_LOGIN_GLOBAL_MAX_ATTEMPTS`) sliding windows instead of `ip:` buckets. Counters live in process memory, reset whenever a Render Free instance restarts/sleeps, and are not distributed across multiple replicas.
  - Maintain qualified clinician sign-off + regulatory review before any clinical pilot (`OPS-002`, `OPS-003`).

---

## 8. Deployment Acceptance Tests

Before declaring any deployed or containerised target ready:
1. Clean install from `backend/requirements.txt` succeeds and `pip check` reports zero broken dependencies.
2. PostgreSQL `>= 16` and `pgvector >= 0.8.2` verified (`SELECT extversion FROM pg_extension WHERE extname = 'vector'`).
3. `alembic upgrade head` completes cleanly on a fresh database and `alembic current` matches head.
4. `GET /health` returns `200` regardless of DB state; `GET /ready` returns `200` with migrated DB and `503` when pointed to an unreachable/unmigrated DB.
5. `POST /api/v1/cases/evaluate` and `POST /api/v1/evaluations` preserve non-clinical flags (`treatment_recommendation_emitted=false`, `clinical_safety_verified=false`, `human_review_status="pending_clinician_review"`), and `GET /api/v1/evaluations/{audit_event_id}` returns `integrity_verified=true`.
6. Zero secrets or PHI appear in `stdout` logs or built container image layers.
