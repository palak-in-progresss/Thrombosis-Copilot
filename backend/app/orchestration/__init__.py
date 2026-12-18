"""Case-evaluation orchestration package combining Phase 2A.2 and Stage B components."""

from app.orchestration.factory import (
    build_evaluation_orchestrator,
    build_pipeline_components,
    get_evaluation_orchestrator,
)
from app.orchestration.orchestrator import (
    CaseEvaluationOrchestrator,
    ComponentStatusSummary,
    OrchestratedAuditBundle,
    OrchestratedCaseResult,
    OrchestratedEvaluationPackage,
    PipelineDisposition,
    resolve_pipeline_disposition,
)
from app.orchestration.safety import (
    UnsafeConfigurationError,
    assert_runtime_safety_gates,
    assert_settings_safety_gates,
)

__all__ = [
    "CaseEvaluationOrchestrator",
    "ComponentStatusSummary",
    "OrchestratedAuditBundle",
    "OrchestratedCaseResult",
    "OrchestratedEvaluationPackage",
    "PipelineDisposition",
    "UnsafeConfigurationError",
    "assert_runtime_safety_gates",
    "assert_settings_safety_gates",
    "build_evaluation_orchestrator",
    "build_pipeline_components",
    "get_evaluation_orchestrator",
    "resolve_pipeline_disposition",
]
