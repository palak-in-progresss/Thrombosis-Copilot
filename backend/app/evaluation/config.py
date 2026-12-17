"""Experiment reproducibility configurations and comparability validation."""

from collections.abc import Mapping, Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.evaluation import DatasetSplit, EvaluationRun, ExperimentId, NonEmptyStr


class ExperimentConfig(BaseModel):
    """Declarative configuration tracking controlled and experimental variables."""

    model_config = ConfigDict(extra="forbid")

    experiment_id: ExperimentId
    name: NonEmptyStr
    model_id: NonEmptyStr
    model_revision: NonEmptyStr = "main"
    prompt_version: NonEmptyStr
    dataset_split: DatasetSplit = DatasetSplit.TEST
    uses_rag: bool
    uses_fine_tuned_adapter: bool
    uses_deterministic_rules: bool
    uses_output_verifier: bool
    requires_terms_review: bool = False
    quantization: Literal["none", "bf16", "fp16", "4bit-nf4"] = "4bit-nf4"
    thinking_mode: Literal["disabled", "enabled", "not_applicable"] = "disabled"
    corpus_snapshot_id: str | None = None
    embedding_model_id: str | None = None
    retrieval_top_k: int | None = Field(default=None, gt=0)
    adapter_id: str | None = None
    adapter_version: str | None = None
    rules_version: str | None = None
    verifier_version: str | None = None
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_new_tokens: int = Field(default=1024, gt=0)
    seed: int = 42

    @model_validator(mode="after")
    def validate_component_reproducibility(self) -> "ExperimentConfig":
        """Require explicit version/snapshot identifiers for every enabled subsystem."""
        if self.uses_rag and (
            not self.corpus_snapshot_id
            or not self.embedding_model_id
            or self.retrieval_top_k is None
        ):
            raise ValueError(
                "Experiments with uses_rag=True must specify corpus_snapshot_id, "
                "embedding_model_id, and retrieval_top_k."
            )
        if self.uses_fine_tuned_adapter and (not self.adapter_id or not self.adapter_version):
            raise ValueError(
                "Experiments with uses_fine_tuned_adapter=True must specify "
                "adapter_id and adapter_version."
            )
        if self.uses_deterministic_rules and not self.rules_version:
            raise ValueError(
                "Experiments with uses_deterministic_rules=True must specify rules_version."
            )
        if self.uses_output_verifier and not self.verifier_version:
            raise ValueError(
                "Experiments with uses_output_verifier=True must specify verifier_version."
            )
        return self


DEFAULT_EXPERIMENTS: dict[ExperimentId, ExperimentConfig] = {
    ExperimentId.A: ExperimentConfig(
        experiment_id=ExperimentId.A,
        name="Qwen3-8B without RAG",
        model_id="Qwen/Qwen3-8B",
        model_revision="main",
        prompt_version="no_rag_v1",
        uses_rag=False,
        uses_fine_tuned_adapter=False,
        uses_deterministic_rules=False,
        uses_output_verifier=False,
        quantization="4bit-nf4",
        thinking_mode="disabled",
    ),
    ExperimentId.B: ExperimentConfig(
        experiment_id=ExperimentId.B,
        name="Qwen3-8B with RAG",
        model_id="Qwen/Qwen3-8B",
        model_revision="main",
        prompt_version="rag_v1",
        uses_rag=True,
        uses_fine_tuned_adapter=False,
        uses_deterministic_rules=False,
        uses_output_verifier=False,
        quantization="4bit-nf4",
        thinking_mode="disabled",
        corpus_snapshot_id="placeholder_corpus_v1",
        embedding_model_id="placeholder_embedder_v1",
        retrieval_top_k=5,
    ),
    ExperimentId.C: ExperimentConfig(
        experiment_id=ExperimentId.C,
        name="MedGemma 2 E4B without RAG",
        model_id="google/medgemma-2-E4B-it",
        model_revision="main",
        prompt_version="no_rag_v1",
        uses_rag=False,
        uses_fine_tuned_adapter=False,
        uses_deterministic_rules=False,
        uses_output_verifier=False,
        requires_terms_review=True,
        quantization="4bit-nf4",
        thinking_mode="not_applicable",
    ),
    ExperimentId.D: ExperimentConfig(
        experiment_id=ExperimentId.D,
        name="MedGemma 2 E4B with RAG",
        model_id="google/medgemma-2-E4B-it",
        model_revision="main",
        prompt_version="rag_v1",
        uses_rag=True,
        uses_fine_tuned_adapter=False,
        uses_deterministic_rules=False,
        uses_output_verifier=False,
        requires_terms_review=True,
        quantization="4bit-nf4",
        thinking_mode="not_applicable",
        corpus_snapshot_id="placeholder_corpus_v1",
        embedding_model_id="placeholder_embedder_v1",
        retrieval_top_k=5,
    ),
    ExperimentId.E: ExperimentConfig(
        experiment_id=ExperimentId.E,
        name="QLoRA-fine-tuned Qwen3-8B with RAG",
        model_id="Qwen/Qwen3-8B",
        model_revision="main",
        prompt_version="rag_v1",
        uses_rag=True,
        uses_fine_tuned_adapter=True,
        uses_deterministic_rules=False,
        uses_output_verifier=False,
        quantization="4bit-nf4",
        thinking_mode="disabled",
        corpus_snapshot_id="placeholder_corpus_v1",
        embedding_model_id="placeholder_embedder_v1",
        retrieval_top_k=5,
        adapter_id="qwen3-8b-tc-qlora",
        adapter_version="v1",
    ),
    ExperimentId.F: ExperimentConfig(
        experiment_id=ExperimentId.F,
        name="Fine-tuned Qwen3-8B with RAG, deterministic rules, and verification",
        model_id="Qwen/Qwen3-8B",
        model_revision="main",
        prompt_version="rules_rag_v1",
        uses_rag=True,
        uses_fine_tuned_adapter=True,
        uses_deterministic_rules=True,
        uses_output_verifier=True,
        quantization="4bit-nf4",
        thinking_mode="disabled",
        corpus_snapshot_id="placeholder_corpus_v1",
        embedding_model_id="placeholder_embedder_v1",
        retrieval_top_k=5,
        adapter_id="qwen3-8b-tc-qlora",
        adapter_version="v1",
        rules_version="v1",
        verifier_version="v1",
    ),
}


def get_experiment_config(experiment_id: ExperimentId) -> ExperimentConfig:
    """Return the standardized configuration for the given experiment ID."""
    return DEFAULT_EXPERIMENTS[experiment_id]


def validate_comparable_runs(
    runs: Sequence[EvaluationRun],
    configs: Mapping[ExperimentId, ExperimentConfig] | None = None,
) -> dict[str, set[str]]:
    """Verify fair comparison controls across runs and report varied experimental axes.

    Raises ValueError if dataset splits, case IDs, decoding settings, or shared RAG
    parameters differ across runs being compared.
    """
    if len(runs) < 2:
        raise ValueError("At least two EvaluationRun objects are required for comparison.")

    splits = {run.dataset_split for run in runs}
    if len(splits) != 1:
        raise ValueError(f"All compared runs must use the same dataset_split, got: {splits}")

    baseline_cases = {r.case_id for r in runs[0].results}
    for run in runs[1:]:
        run_cases = {r.case_id for r in run.results}
        if run_cases != baseline_cases:
            raise ValueError(
                f"Run '{run.run_id}' ({run.experiment_id.value}) case set does not match "
                f"'{runs[0].run_id}' ({runs[0].experiment_id.value})."
            )

    if configs is None:
        return {
            "models": {run.model_id for run in runs},
            "prompt_versions": {run.prompt_version for run in runs},
        }

    run_configs: list[ExperimentConfig] = []
    for run in runs:
        if run.experiment_id not in configs:
            raise ValueError(f"Missing ExperimentConfig for '{run.experiment_id.value}'.")
        cfg = configs[run.experiment_id]
        if cfg.model_id != run.model_id or cfg.prompt_version != run.prompt_version:
            raise ValueError(
                f"Run '{run.run_id}' metadata does not match config '{run.experiment_id.value}'."
            )
        run_configs.append(cfg)

    if len({c.temperature for c in run_configs}) != 1:
        raise ValueError("Compared runs must share the same decoding temperature.")
    if len({c.max_new_tokens for c in run_configs}) != 1:
        raise ValueError("Compared runs must share the same max_new_tokens.")
    if len({c.seed for c in run_configs}) != 1:
        raise ValueError("Compared runs must share the same random seed.")

    rag_configs = [c for c in run_configs if c.uses_rag]
    if len(rag_configs) > 1:
        if len({c.corpus_snapshot_id for c in rag_configs}) != 1:
            raise ValueError("All RAG-enabled runs must use the same corpus_snapshot_id.")
        if len({c.embedding_model_id for c in rag_configs}) != 1:
            raise ValueError("All RAG-enabled runs must use the same embedding_model_id.")
        if len({c.retrieval_top_k for c in rag_configs}) != 1:
            raise ValueError("All RAG-enabled runs must use the same retrieval_top_k.")

    return {
        "models": {c.model_id for c in run_configs},
        "rag_enabled": {str(c.uses_rag) for c in run_configs},
        "fine_tuned": {str(c.uses_fine_tuned_adapter) for c in run_configs},
        "deterministic_rules": {str(c.uses_deterministic_rules) for c in run_configs},
        "output_verifier": {str(c.uses_output_verifier) for c in run_configs},
    }
