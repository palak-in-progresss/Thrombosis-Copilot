# Thrombosis Copilot — Model Strategy

**Status:** Approved evaluation foundation (no model weights downloaded, no training started).  
**Scope:** Research prototype only. Not intended for clinical use or autonomous prescribing.

## 1. Approved Model Choices

| Role | Model Identifier | License | Notes |
| :--- | :--- | :--- | :--- |
| **Primary model** | `Qwen/Qwen3-8B` | Apache 2.0 | Pretrained dense causal LM (~8.2B total params). Permissive open-source license; used as the primary open-weight baseline and potential QLoRA target. |
| **Comparison model** | `google/medgemma-2-E4B-it` | HAI-DEF Terms of Use | Pretrained multimodal medical model (Gemma 4 E4B). Included strictly for comparative evaluation **pending formal review and acceptance of Google HAI-DEF terms**. |
| **Potential fine-tuning** | QLoRA on `Qwen/Qwen3-8B` | Apache 2.0 | 4-bit QLoRA parameter-efficient fine-tuning on the existing `Qwen/Qwen3-8B` checkpoint only. **We are NOT training a language model from scratch.** |

## 2. Distinction Between Pretrained Inference, RAG, and Fine-Tuning

Thrombosis Copilot separates responsibilities across three distinct techniques:

1. **Pretrained Inference (No RAG, No Fine-Tuning):**
   - Runs a frozen pretrained checkpoint (`Qwen/Qwen3-8B` or `google/medgemma-2-E4B-it`) directly on prompt inputs.
   - Used solely as an experimental baseline to measure parametric behavior, hallucination tendency, and refusal/missing-data failure modes.
2. **Retrieval-Augmented Generation (RAG):**
   - Retrieves versioned guideline and clinical trial passages from PostgreSQL + `pgvector` (`0.8.7`) with explicit `chunk_id`, source, section, version, and date metadata.
   - Grounds explanations in retrieved evidence rather than parametric memory, enabling traceability and conflict surfacing.
3. **Fine-Tuning (QLoRA on `Qwen/Qwen3-8B`):**
   - Adapts a small set of low-rank adapter weights (4-bit base weights + LoRA adapters) for **behavioral and structural discipline**:
     - Strict JSON schema adherence.
     - Grounding every claim in retrieved `chunk_id` citations.
     - Explicitly surfacing uncertainty and refusing/withholding when required inputs are `unknown` or unsupported.
   - **Never used to memorize clinical thresholds or dosing rules.** Under the core architectural principle—*the rules engine decides, the LLM explains, and the system refuses when it cannot do either safely*—clinical logic resides exclusively in versioned deterministic rules, not model weights.

## 3. Licensing & Data Provenance Rules

- **`Qwen/Qwen3-8B` (Apache 2.0):** Permits research, modification, QLoRA fine-tuning, and downstream distribution without HAI-DEF clinical pass-through restrictions.
- **`google/medgemma-2-E4B-it` (HAI-DEF Terms of Use):**
  - **Terms review required before use:** Weights must not be downloaded, hosted, or evaluated until the Google Health AI Developer Foundations (HAI-DEF) Terms of Use and Prohibited Use Policy are formally reviewed and accepted.
  - HAI-DEF imposes specific restrictions on clinical use, medical device manufacturer liability, and downstream distribution pass-through terms.
- **No cross-model data distillation:**
  - **Do not use MedGemma-generated outputs as training data for `Qwen/Qwen3-8B`** (or any Qwen fine-tuning dataset). This avoids licensing contamination under HAI-DEF terms and prevents propagating one model's errors into another.
- **Synthetic data only:** All experiments, prompts, evaluation sets, and potential fine-tuning examples must use synthetic data only. No real patient information (PHI/PII) is permitted.

## 4. Compute & Cost Constraints

- **Local Development Hardware:** Windows 11 laptop (Intel i5-8265U, 8 GB RAM, Intel UHD 620 integrated graphics). Local hardware runs the FastAPI backend, deterministic rules/verifier, PostgreSQL + `pgvector`, and unit tests, but cannot perform local GPU fine-tuning or practical 4B–8B model inference.
- **Compute Budget:** **₹0** (zero monetary spend).
- **Allowed Infrastructure:** Free-tier **Kaggle** (GPU quota) and **Hugging Face** accounts only.
- **Prohibited Infrastructure:** No paid APIs, no paid GPU rentals, and no paid cloud services.
