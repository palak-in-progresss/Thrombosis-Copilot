"""Shared orchestration status and disposition contracts used across orchestration, audit, and API."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.llm.contracts import LLMStatus
from app.rag.contracts import RetrievalStatus
from app.rules.contracts import RuleExecutionStatus


class PipelineDisposition(str, Enum):
    """Unified Stage B technical pipeline disposition (never equates to clinical validation)."""

    COMPLETED_MOCK_ONLY = "completed_mock_only"
    BLOCKED_MISSING_DATA = "blocked_missing_data"
    REFUSED = "refused"
    DEGRADED = "degraded"
    FAILED = "failed"


class ComponentStatusSummary(BaseModel):
    """Explicit status view separating configured/executed vs empty/skipped/not_configured/failed."""

    model_config = ConfigDict(extra="forbid")

    rules_status: RuleExecutionStatus
    retrieval_status: RetrievalStatus
    llm_status: LLMStatus
    verification_status: Literal["completed", "partial", "not_configured", "skipped", "failed"]
