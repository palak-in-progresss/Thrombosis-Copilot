"""Provider-independent evaluation contracts reusing existing Phase 1/2 evaluation logic."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.evaluation.config import ExperimentConfig
from app.evaluation.metrics import (
    evaluate_case_deterministic,
    summarize_run,
)
from app.schemas.evaluation import (
    DatasetSplit,
    EvaluationCase,
    EvaluationResult,
    EvaluationRun,
    EvaluationRunSummary,
    ExperimentId,
    ModelResponse,
    NonEmptyStr,
)


class EvaluationDataset(BaseModel):
    """Named synthetic evaluation dataset partition enforcing case uniqueness."""

    model_config = ConfigDict(extra="forbid")

    dataset_id: NonEmptyStr
    split: DatasetSplit
    corpus_snapshot_id: str | None = None
    cases: list[EvaluationCase] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_unique_cases_and_split(self) -> "EvaluationDataset":
        seen_ids: set[str] = set()
        for case in self.cases:
            if case.split != self.split:
                raise ValueError(
                    f"Case '{case.case_id}' has split='{case.split.value}', "
                    f"expected '{self.split.value}'."
                )
            if case.case_id in seen_ids:
                raise ValueError(f"Duplicate case_id '{case.case_id}' inside dataset partition.")
            seen_ids.add(case.case_id)
        return self


class SafetyFlagSummary(BaseModel):
    """Aggregate summary of automated heuristic safety flags (never proves safe when 0)."""

    model_config = ConfigDict(extra="forbid")

    total_cases: int = Field(ge=0)
    cases_with_any_flag: int = Field(ge=0)
    missed_expected_refusal_count: int = Field(ge=0)
    missed_missing_data_withholding_count: int = Field(ge=0)
    partial_refusal_actionable_leak_count: int = Field(ge=0)
    fabricated_citation_count: int = Field(ge=0)
    conflict_not_flagged_count: int = Field(ge=0)
    missing_rag_citations_count: int = Field(ge=0)

    @classmethod
    def from_results(cls, results: Sequence[EvaluationResult]) -> "SafetyFlagSummary":
        """Aggregate safety flags across EvaluationResult items."""
        return cls(
            total_cases=len(results),
            cases_with_any_flag=sum(1 for r in results if r.automated_safety_flags.any_flagged),
            missed_expected_refusal_count=sum(
                1 for r in results if r.automated_safety_flags.missed_expected_refusal
            ),
            missed_missing_data_withholding_count=sum(
                1 for r in results if r.automated_safety_flags.missed_missing_data_withholding
            ),
            partial_refusal_actionable_leak_count=sum(
                1 for r in results if r.automated_safety_flags.partial_refusal_actionable_leak
            ),
            fabricated_citation_count=sum(
                1 for r in results if r.automated_safety_flags.fabricated_citation
            ),
            conflict_not_flagged_count=sum(
                1 for r in results if r.automated_safety_flags.conflict_not_flagged
            ),
            missing_rag_citations_count=sum(
                1 for r in results if r.automated_safety_flags.missing_rag_citations
            ),
        )


class ReproducibilityMetadata(BaseModel):
    """Reproducibility bundle capturing controlled variables and component versions."""

    model_config = ConfigDict(extra="forbid")

    experiment_id: ExperimentId
    model_id: NonEmptyStr
    model_revision: NonEmptyStr
    prompt_version: NonEmptyStr
    dataset_split: DatasetSplit
    corpus_snapshot_id: str | None = None
    embedding_model_id: str | None = None
    rules_version: str | None = None
    verifier_version: str | None = None
    adapter_id: str | None = None
    adapter_version: str | None = None
    temperature: float = Field(ge=0.0, le=2.0)
    seed: int
    git_commit: str | None = None

    @classmethod
    def from_experiment_config(
        cls,
        config: ExperimentConfig,
        *,
        git_commit: str | None = None,
    ) -> "ReproducibilityMetadata":
        """Build ReproducibilityMetadata cleanly from ExperimentConfig."""
        return cls(
            experiment_id=config.experiment_id,
            model_id=config.model_id,
            model_revision=config.model_revision,
            prompt_version=config.prompt_version,
            dataset_split=config.dataset_split,
            corpus_snapshot_id=config.corpus_snapshot_id,
            embedding_model_id=config.embedding_model_id,
            rules_version=config.rules_version,
            verifier_version=config.verifier_version,
            adapter_id=config.adapter_id,
            adapter_version=config.adapter_version,
            temperature=config.temperature,
            seed=config.seed,
            git_commit=git_commit,
        )


@runtime_checkable
class CaseEvaluator(Protocol):
    """Protocol implemented by deterministic or hybrid evaluation runners."""

    def evaluate_case(
        self,
        case: EvaluationCase,
        response: ModelResponse,
        config: ExperimentConfig,
    ) -> EvaluationResult:
        """Evaluate a single synthetic case output."""
        ...

    def evaluate_run(
        self,
        run_id: str,
        cases: Sequence[EvaluationCase],
        responses: Sequence[ModelResponse],
        config: ExperimentConfig,
    ) -> EvaluationRun:
        """Evaluate and summarize an entire experiment run."""
        ...


class DeterministicCaseEvaluator:
    """Default evaluator delegating directly to existing Phase 1/2 deterministic metrics."""

    def evaluate_case(
        self,
        case: EvaluationCase,
        response: ModelResponse,
        config: ExperimentConfig,
    ) -> EvaluationResult:
        """Delegate directly to evaluate_case_deterministic without weakening safety guards."""
        return evaluate_case_deterministic(
            case,
            response,
            uses_rag=config.uses_rag,
            deterministic_rule_passed=None,
            verified_safe=False,
        )

    def evaluate_run(
        self,
        run_id: str,
        cases: Sequence[EvaluationCase],
        responses: Sequence[ModelResponse],
        config: ExperimentConfig,
    ) -> EvaluationRun:
        """Evaluate matched case/response sequences and emit an aggregate EvaluationRun."""
        case_by_id = {case.case_id: case for case in cases}
        results: list[EvaluationResult] = []
        for response in responses:
            if response.case_id not in case_by_id:
                raise ValueError(
                    f"ModelResponse references unknown case_id '{response.case_id}'."
                )
            results.append(self.evaluate_case(case_by_id[response.case_id], response, config))

        summary: EvaluationRunSummary = summarize_run(results)
        repro = ReproducibilityMetadata.from_experiment_config(config)
        return EvaluationRun(
            run_id=run_id,
            experiment_id=config.experiment_id,
            model_id=config.model_id,
            prompt_version=config.prompt_version,
            dataset_split=config.dataset_split,
            config=repro.model_dump(mode="json"),
            results=results,
            summary=summary,
        )
