# Thrombosis Copilot — Deliberate Limitations & Unsupported Scope

**Document Status:** Prototype v0.1 Complete Limitations Statement
**Date:** 18 December 2026  
**Pathway Scope:** ASH Topic 6 — DOACs in cancer-associated thrombosis (CAT) *(provisional, awaiting clinician approval)*

---

## 1. Clinical & Regulatory Boundaries (Unsupported)

This prototype MUST NOT be used for clinical care, diagnosis, triage, patient counseling, or autonomous prescribing. The following remain deliberately **unimplemented** pending qualified clinician review, primary-source appraisal, and regulatory assessment:

1. **No executable clinical rules or eligibility logic:** `MockRulesEngine` executes `0` clinical rules (`clinical_approved=false`, `TC_ENABLE_CLINICAL_RULES_EXECUTION=false`). No patient-specific anticoagulation recommendations, contraindications, bleeding-risk scores, or drug selections are computed.
2. **No renal/hepatic/thrombocytopenia dosing or calculators:** `Cockcroft-Gault` creatinine clearance calculators, dose-reduction thresholds, platelet cutoffs, and weight/obesity dosing adjustments are not implemented.
3. **No automated drug-interaction alerting:** WP6 interaction evidence mapping documents conflicts across FDA labels, EMA SmPCs, EHRA, AHA, and Janusmed; executable DDI rules remain unapproved and disabled.
4. **No clinician-validated golden case answers:** `docs/phase1/golden_case_design_matrix.csv` and `golden_case_skeletons.yaml` contain synthetic skeletons awaiting clinician-authored reference outputs (`WP7`/`WP8`).
5. **No clinician approval or regulatory clearance:** `clinical_safety_verified=false`, `treatment_recommendation_emitted=false`, `human_review_status="pending_clinician_review"`. CDSCO / FDA CDS regulatory applicability remains unresolved ([regulatory_notes.md](regulatory_notes.md)).
6. **Synthetic demo results do not establish clinical validity:** Reproducible end-to-end execution using synthetic test cases demonstrates technical architecture, fail-closed checks, and audit traceability only; it provides zero evidence of clinical accuracy, safety, or therapeutic effectiveness.
7. **India and US/EU product labels are not interchangeable:** Material wording divergences exist across US FDA and EU EMA DOAC labels (`WP6-Q-01`, `WP6-Q-03`), while official India CDSCO DOAC prescribing inserts remain unprocured (`SRC-WP6-009`, `DDI-036`). Two specific reviewer product-label look-ups remain unnamed pending clinician specification in [reviewer_packet.md](reviewer_packet.md).
8. **Missing baseline planning document:** The standalone `Prototype v0.1: Two-Day Delivery Plan` document is not present anywhere in this repository and has not been reconstructed from memory.

---

## 2. AI Model & Verification Boundaries (Unsupported)

1. **No external LLM API calls or hosted model inference:** `TC_ENABLE_EXTERNAL_LLM_CALLS=false` and `TC_ENABLE_MOCK_PIPELINE_ONLY=true` reject any external network provider or subclassed component (`UnsafeConfigurationError` / `HTTP 503`). Only deterministic `MockLLMProvider` runs locally.
2. **No semantic NLI/entailment verification:** `MockClaimVerifier` does not perform clinical fact-checking (`guarantees_factual_correctness=false`, retrieved items carry `supports_claim_verified=false`).
3. **No fine-tuning or GPU training:** Model weights have not been downloaded or fine-tuned.
4. **No real patient data (PHI/PII):** Strictly synthetic cases only (`synthetic_data_attestation: true`, regex/allowlist PHI guards enforced).

---

## 3. Evidence Corpus & Licensing Limitations (Milestone M6 Partial Status)

1. **Lexical BM25-style retrieval only (no dense embeddings yet):** `pgvector` (`>=0.8.2`, `<1.0.0`) is provisioned and verified in PostgreSQL 16 migrations and `/ready` readiness probes, but runtime chunk search in Prototype v0.1 intentionally uses deterministic local BM25-style matching (`LicensedCorpusRetriever`) with `0` vector columns in schema `20261217_0001`.
2. **Single licence-verified active corpus source:** Inside [minimal_cat_corpus.json](../data/corpus/minimal_cat_corpus.json), only `SRC-ADD-008` (3 derived-summary passages) carries `licence_verification_status="verified_in_source_record"` from reviewed CC BY 4.0 full text.
3. **Pending human licence verification (3 sources excluded from active runtime):** Authoritative publisher pages checked on `2026-12-18` state Creative Commons Attribution (`CC BY 4.0`) wording for `SRC-WP1-028` (SpringerLink), `SRC-WP6-010` (MDPI), and `SRC-WP1-052` (MDPI), yet `SRC-WP6-010` (`full_text_reviewed`), `SRC-WP1-028` (`abstract_only`, full text unretrieved), and `SRC-WP1-052` (`abstract_only`, full text unretrieved) retain `pending_human_verification` until human sign-off (and full-text retrieval/review for `028`/`052`) completes. Default runtime `LicensedCorpusRetriever` strictly excludes pending sources from active search results.
4. **Derived summaries rather than verbatim guideline quotations:** All 12 passages are marked `excerpt_type="derived_summary"`. Copyrighted or restricted guidelines (`SRC-CH-001` ASH chapter, `SRC-ADD-001` ASH 2021, `SRC-ADD-003` ESMO 2023, `SRC-ADD-004` ITAC 2022) are explicitly excluded.

---

## 4. Infrastructure & Frontend Limitations

1. **Frontend (M7) verified locally without PostgreSQL UI CI job yet:** The React + TypeScript + Vite + Tailwind reviewer workspace in `frontend/` passes TypeScript checking, ESLint, Vite production build, 15 Vitest unit/accessibility tests, and local browser end-to-end verification against a temporary local SQLite server (`SYNTH-*` payloads only). Live browser testing against PostgreSQL 16 + `pgvector` and remote CI automation for `frontend/` remain pending.
2. **Legacy Docker artifacts unverified:** `docker-compose.yml` and `backend/Dockerfile` are retained legacy stubs; active development and CI verification are Docker-independent (host PostgreSQL 18 on Windows remains untouched; PG16 verification runs in GitHub Actions).
3. **Application-level append-only enforcement:** SQLAlchemy ORM hooks reject `audit_events` updates/deletes cleanly, while production DBA `REVOKE UPDATE, DELETE` grants and TLS/RBAC remain deployment responsibilities ([deployment_contract.md](deployment_contract.md)).
