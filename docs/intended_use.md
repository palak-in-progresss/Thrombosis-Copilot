# Thrombosis Copilot — Intended-Use Statement

**Document status:** Phase 0 (Scope Lock) — Research prototype documentation.  
**Last updated:** 17 December 2026  

---

## 1. Project Name and Research Purpose

**Project Name:** Thrombosis Copilot  

**Research Purpose:** Thrombosis Copilot is an experimental software research prototype investigating whether a structured clinical decision-support architecture can retrieve peer-reviewed guideline and trial evidence, apply deterministic clinical safety checks, explicitly detect missing or inapplicable inputs, refuse unsupported requests, and generate traceable, evidence-grounded explanations of antithrombotic considerations.

**Provisional Research Question:**  
*Can a structured clinical decision-support system retrieve relevant evidence, apply deterministic safety checks, identify missing information, recognize unsupported scenarios, and explain anticoagulant considerations with traceable evidence?*

**Core Architectural Principle:**  
> *The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely.*

---

## 2. Intended Users

- **Primary research users:** Authenticated clinical researchers, clinicians acting as domain reviewers (e.g., physicians or clinical pharmacists), and software/ML researchers evaluating system behavior on **synthetic** scenarios.
- **Public access (planned later):** Read-only static gallery of pre-generated, non-interactive synthetic benchmark cases with no live model inference.
- **Explicitly excluded users:** Patients, caregivers, medical students seeking care guidance, and clinicians seeking real-time patient-care recommendations.

---

## 3. Intended Population (Provisional Research Scope)

- **Scope:** Synthetic test profiles representing **adults with active cancer presenting with acute venous thromboembolism (VTE)** (ASH Topic 6 — DOACs in cancer-associated thrombosis).
- **Synthetic-only restriction:** All patient scenarios processed by the prototype are fabricated, non-identifiable synthetic profiles. No real patient population is served.

---

## 4. Clinical Problem Being Studied

Managing acute VTE in adults with active malignancy involves balancing recurrent thrombosis risk against bleeding risk while accounting for renal function, platelet count, tumour site (such as gastrointestinal and genitourinary malignancies), hepatic status, body weight, and pharmacokinetic drug-drug interactions (including P-glycoprotein and CYP3A4 pathways). This research prototype studies how deterministic logic and traceable evidence retrieval can surface those factors transparently—and withhold output when required information is absent or outside scope—without relying on unverified generative model memory.

---

## 5. Intended Functionality vs. Current System Capabilities

| Dimension | Intended Research Functionality (Target Prototype) | Current Implemented Capability (As of Phase 0) |
| :--- | :--- | :--- |
| **Input representation** | Structured synthetic inputs with explicit `known`, `unknown`, and `not_applicable` states. | Evaluation schemas (`InputFieldValue`, `FieldState`) implemented in `backend/app/schemas/evaluation.py`; clinical patient input/report schemas not yet built. |
| **Clinical logic** | Versioned, clinician-reviewed deterministic Python/YAML rules for eligibility, applicability guards, calculations, and contraindications. | **Not implemented** (`backend/app/rules/` is an empty scaffold). |
| **Evidence retrieval** | Hybrid RAG (PostgreSQL + `pgvector` + full-text) returning passages with source, version, date, and conflict tags. | **Not implemented** (`backend/app/rag/` is an empty scaffold; Compose DB definition not yet exercised). |
| **Explanation & verification** | Provider-independent LLM gateway generating structured explanations, gated by an independent verifier (including NLI entailment research) and audit logger. | **Not implemented** (`backend/app/llm/` and `backend/app/audit/` are empty scaffolds). Offline deterministic evaluation heuristics exist for synthetic runs. |
| **API & UI** | Minimal walking-skeleton endpoint and research-reviewer interface with audit trail. | Only FastAPI `GET /` and `GET /health` liveness endpoints exist. |

---

## 6. Explicitly Excluded Functionality

Thrombosis Copilot is **not** designed or authorized to perform any of the following:

- Autonomous prescribing, medication ordering, or e-prescribing integration.
- Real-time clinical diagnosis, triage, emergency/acute bedside decision-making, or inpatient order sets.
- Unsupervised patient-facing or caregiver-facing advice.
- Processing or analysis of raw medical images, radiology scans, ECG waveforms, or physiological signals.
- Clinical care across deferred pathways (e.g., cryptogenic stroke, coronary/peripheral artery disease, primary thromboprophylaxis, haematologic malignancy specifics, or pregnancy/mechanical heart valves unless explicitly scoped and validated in a future phase).
- Ingestion, storage, or transmission of real patient records or Protected Health Information (PHI/PII).

---

## 7. Data Limitations

- **Synthetic data only:** All inputs, golden cases, red-team cases, and evaluation runs must use synthetic data.
- **No real patient data:** Real patient identifiers, clinical notes, or hospital records must never be entered into the system or sent to external/hosted model endpoints.
- **Explicit missingness:** Input fields must remain explicitly typed as `known`, `unknown`, or `not_applicable`; missing inputs must never be silently assumed `"normal"`.
- **Source copyright boundaries:** Full copyrighted guideline/textbook PDFs (e.g., ASH Education Book chapters) are excluded from version control and require licence verification prior to any internal RAG ingestion.

---

## 8. Human Oversight Requirements

- Every clinical pathway specification, coverage matrix, score applicability guard, deterministic rule, and golden test case requires review and explicit sign-off by a qualified clinician reviewer before use in validation experiments.
- System outputs are intended solely for human inspection and research evaluation. Any downstream interpretation requires independent clinical judgment against primary authoritative guidelines and official prescribing information.

---

## 9. Clinical Validation Status

- **Current status:** **Not clinically validated.**
- No clinical validation studies, prospective evaluations, or clinician-blinded safety reviews have been performed.
- No claims of clinical safety, efficacy, diagnostic accuracy, or therapeutic suitability are made. Benchmark scores or automated evaluation heuristics must never be cited as proof of clinical safety.

---

## 10. Non-Clinical-Use Disclaimer & Regulatory Boundary Notice

> **RESEARCH PROTOTYPE ONLY — NOT FOR CLINICAL USE.**  
> Thrombosis Copilot is an unvalidated research prototype for academic/engineering exploration of evidence-grounded decision-support architectures using synthetic data only. It is **not** intended for clinical use, patient management, diagnosis, treatment, or autonomous prescribing.

*Regulatory caution:* Stating that software is a research prototype or "not for clinical use" does **not** by itself establish a legal exemption from medical-device regulations in India, the United States, or other jurisdictions. Regulatory classification depends on actual functionality, intended purpose, target users, and how outputs influence clinical decisions (see [docs/regulatory_notes.md](regulatory_notes.md)). No claim is made here that the prototype is exempt from applicable medical-device laws if ever moved beyond synthetic-only research.
