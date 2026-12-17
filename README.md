# Thrombosis Copilot

**Research prototype only — not intended for clinical use or autonomous prescribing.**

Thrombosis Copilot is a research prototype of an antithrombotic clinical decision-support application. Its purpose is to explore safe, traceable, clinician-reviewed decision support using deterministic clinical rules paired with grounded evidence retrieval and structured reporting.

## Research-Prototype Limitations

- **Not a medical device or clinical tool:** This software is strictly a research prototype. It must **not** be used for real-world clinical care, patient management, diagnosis, or autonomous prescribing.
- **Synthetic data only:** No real patient data (PHI/PII) may be entered into, stored in, or transmitted by this prototype.
- **Current stage (Foundation):** Only the repository layout, backend health endpoints, test harness, and Docker Compose skeleton are implemented. No clinical rules, risk calculators, drug-interaction tables, or medication recommendations exist yet.

## Architecture Intentions

The system is designed around one core separation of responsibilities:

> **The rules engine decides, the LLM explains, and the system refuses when it cannot do either safely.**

- **Deterministic Rules Engine (`backend/app/rules/`):** Encodes clinician-reviewed eligibility checks, applicability guards, calculations, and contraindications as versioned YAML rules + Python calculators. Missing required inputs must result in refusal/withholding rather than assumed normal values.
- **Traceable RAG (`backend/app/rag/`):** Retrieves guideline and clinical trial passages from PostgreSQL + `pgvector` (`0.8.7` with hybrid full-text and vector search) with full source, section, version, and date metadata intact.
- **Constrained LLM & Verifier (`backend/app/llm/`):** Converts deterministic rule outputs and retrieved evidence chunks into structured explanations without introducing independent dosing rules, numbers, or recommendations, verified against cited sources.
- **Audit Logging (`backend/app/audit/`):** Records input hashes, rule versions, evidence IDs/versions, model/prompt versions, and output hashes for full reproducibility.
- **Typed Schemas & API (`backend/app/schemas/`, `backend/app/api/`):** FastAPI + Pydantic v2 boundaries with explicit field states (`known`, `unknown`, `not_applicable`).
- **Frontend (`frontend/`):** Directory reserved for the future Next.js + React + TypeScript interface.

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route modules
│   │   ├── audit/        # Audit log writer (planned)
│   │   ├── llm/          # Provider interface, prompts, verifier (planned)
│   │   ├── rag/          # Ingestion, chunking, retrieval (planned)
│   │   ├── rules/        # Calculators, YAML rulesets, engine (planned)
│   │   ├── schemas/      # Pydantic v2 models
│   │   ├── config.py     # Settings via pydantic-settings
│   │   └── main.py       # FastAPI app entry point
│   ├── tests/            # pytest suite
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── data/                 # Source registry & evidence matrix (no raw PDFs or patient data)
├── docs/                 # Clinical specification, SRS, architecture decisions
├── frontend/             # Reserved for future Next.js + TypeScript UI
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Setup & Running Locally

### Prerequisites

- Python 3.12
- Git
- Docker & Docker Compose (optional, for containerized PostgreSQL + `pgvector` and backend)

### 1. Backend Virtual Environment

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(On Linux/macOS: `source .venv/bin/activate`)*

### 2. Run the Backend Server

From `backend/` (with `.venv` activated, or invoking `.\.venv\Scripts\uvicorn.exe` directly):

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

Available endpoints:
- `GET /` — Service overview and research-prototype notice
- `GET /health` — Service liveness check
- `GET /docs` — Interactive OpenAPI documentation

### 3. Run Tests

From `backend/`:

```powershell
.\.venv\Scripts\pytest.exe -v
```

### 4. Docker Compose (PostgreSQL 16 + pgvector 0.8.7 & Backend)

From the repository root:

```powershell
docker compose up --build
```
