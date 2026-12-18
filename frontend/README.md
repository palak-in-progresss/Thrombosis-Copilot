# Thrombosis Copilot — Frontend (`frontend/`)

React + TypeScript + Vite + Tailwind CSS research workspace integrating with the Thrombosis Copilot Prototype v0.1 FastAPI backend via [docs/frontend_api_contract.md](../docs/frontend_api_contract.md).

> **Research prototype only.** Synthetic data only. Never use for clinical decision-making, diagnosis, or autonomous prescribing. All backend outputs enforce `clinical_safety_verified = false`, `treatment_recommendation_emitted = false`, and `human_review_status = "pending_clinician_review"`.

## Prerequisites

- Node.js 22+ and npm 10+ (verified on Node `v22.21.0`, npm `10.9.4`)
- Running FastAPI backend (see root [README.md](../README.md)) on `http://127.0.0.1:8000` (or configured via `VITE_API_BASE_URL` / `VITE_DEV_PROXY_TARGET`)

## Setup & Local Development

1. Install dependencies:
   ```powershell
   cd frontend
   npm install
   ```
2. Configure environment variables (optional for local Vite proxy and Vercel same-origin rewrites):
   Copy `.env.example` to `.env` if you want to customize settings:
   - **`VITE_API_BASE_URL`**: Leave empty (`""`) during both local Vite development and hosted Vercel deployments using root [`vercel.json`](../vercel.json) external rewrites so `/api`, `/health`, and `/ready` remain same-origin and preserve first-party `HttpOnly` cookies. Only set `VITE_API_BASE_URL` to an explicit backend origin if hosting without a same-origin rewrite proxy.
   - **`VITE_DEV_PROXY_TARGET`**: Defaults to `http://127.0.0.1:8000` inside `vite.config.ts`.
3. Start the FastAPI backend from `backend/`:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
4. Start the Vite dev server from `frontend/`:
   ```powershell
   npm run dev
   ```

## Scripts

- `npm run dev` — Start Vite dev server with `/api`, `/health`, and `/ready` proxied to FastAPI
- `npm run typecheck` — Strict TypeScript check (`tsc -b --noEmit`)
- `npm run lint` — ESLint check (`@typescript-eslint/no-explicit-any: error`)
- `npm run test` — Run Vitest + React Testing Library unit/UI tests against controlled mock fixtures
- `npm run build` — Type-check and build production bundle to `frontend/dist/`

## Browser-Local vs Backend-Persisted State

- **Backend-persisted (PostgreSQL):** Synthetic case records (`POST /api/v1/evaluations`), immutable append-only audit events, registered component versions, and historical reconstruction (`GET /api/v1/evaluations/{audit_event_id}`, `GET /api/v1/cases/{synthetic_case_id}`, `GET /api/v1/cases/{synthetic_case_id}/audit`).
- **Browser-local (`localStorage`):** Only a lightweight list of recently submitted evaluation identifiers (`audit_event_id`, `synthetic_case_id`, `disposition`, timestamps) stored under `tc_browser_local_recent_evaluations_v1` so a reviewer can reopen recent cases quickly. Opening any entry fetches the live backend reconstruction snapshot rather than reading cached results.

## Current Backend Limitations Reflected in the UI

- **No global case directory or public registration:** Operator sign-in via `HttpOnly` server-validated session cookies (`POST /api/v1/auth/login` + memory-only `X-CSRF-Token` header) is required; zero passwords or session tokens are stored in `localStorage` or `VITE_*` variables.
- **Role boundary:** Authorised sessions access the synthetic-data research UI only; `human_review_status` always remains `pending_clinician_review`.
- Clinical rules execution and external LLM inference remain disabled (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`, `TC_ENABLE_EXTERNAL_LLM_CALLS=false`).
- Historical reconstruction snapshots follow the backend non-PHI allowlist (`raw_text_omitted: true`, raw evidence excerpts omitted).
