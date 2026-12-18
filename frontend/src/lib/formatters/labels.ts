import type {
  LLMStatus,
  PipelineDisposition,
  RetrievalStatus,
  RuleEvaluationStatus,
  RuleExecutionStatus,
  ScopeStatus,
  StructuredOutputStatus,
  VerificationBatchStatus,
  VerificationStatus,
} from "../../types/api";

export type BadgeTone =
  | "neutral"
  | "teal"
  | "amber"
  | "terracotta"
  | "danger"
  | "slate";

export interface EnumPresentation {
  label: string;
  tone: BadgeTone;
  description: string;
}

// Note: `completed_mock_only` intentionally uses muted teal/slate ("neutral/teal"),
// NEVER a green "safe" or "approved" clinical badge.
export const DISPOSITION_META: Record<PipelineDisposition, EnumPresentation> = {
  completed_mock_only: {
    label: "Mock Pipeline Completed (Unverified)",
    tone: "teal",
    description:
      "Non-clinical mock pipeline completed without execution errors or missing required fields. No clinical rules or clinical safety checks were verified.",
  },
  blocked_missing_data: {
    label: "Blocked — Missing Required Data",
    tone: "amber",
    description:
      "One or more Core Safety Gate or structural scope fields are unknown or pending workup. Downstream evaluation was skipped.",
  },
  refused: {
    label: "Refused — Out of Scope / Safety Gate",
    tone: "terracotta",
    description:
      "Case exited provisional ASH Topic 6 boundaries or triggered a citation/structured-output safety refusal.",
  },
  degraded: {
    label: "Degraded — Uncertainty / Partial Outcome",
    tone: "amber",
    description:
      "Evaluation completed with optional unknown fields, detected contradictions, clinician-review overlap, or component degradation.",
  },
  failed: {
    label: "Failed — Component Execution Error",
    tone: "danger",
    description:
      "A deterministic component failed during pipeline execution. No clinical safety conclusion can be drawn.",
  },
};

export const SCOPE_STATUS_META: Record<ScopeStatus, EnumPresentation> = {
  provisional_in_scope_pending_rules: {
    label: "Provisional In-Scope (Pending Clinical Rules)",
    tone: "teal",
    description:
      "Structural inputs align with the provisional ASH Topic 6 scope; clinical rules remain disabled.",
  },
  provisional_out_of_scope_signal: {
    label: "Provisional Out-of-Scope Signal",
    tone: "terracotta",
    description:
      "Inputs indicate a presentation provisionally outside adult active-cancer VTE treatment scope.",
  },
  provisional_scope_unresolved_clinician_review: {
    label: "Unresolved — Clinician Review Required",
    tone: "amber",
    description:
      "Structural inputs hit an unresolved clinical overlap or boundary awaiting clinician criteria.",
  },
  insufficient_data: {
    label: "Insufficient Scope Data",
    tone: "amber",
    description:
      "Required scope fields are unknown or pending diagnostic workup.",
  },
};

export const RULES_STATUS_META: Record<RuleExecutionStatus, EnumPresentation> = {
  configured_executed: { label: "Configured & Executed", tone: "teal", description: "Rules executed." },
  not_configured: {
    label: "Not Configured (Mock Placeholder)",
    tone: "slate",
    description: "No clinician-approved rules are loaded (rule_count = 0).",
  },
  skipped: {
    label: "Skipped",
    tone: "neutral",
    description: "Skipped due to upstream scope refusal or missing required safety data.",
  },
  failed: {
    label: "Failed",
    tone: "danger",
    description: "Rules component execution failed.",
  },
  insufficient_data: {
    label: "Insufficient Data",
    tone: "amber",
    description: "Required fields remained unknown.",
  },
};

export const RETRIEVAL_STATUS_META: Record<RetrievalStatus, EnumPresentation> = {
  success: {
    label: "Evidence Retrieved",
    tone: "teal",
    description: "Approved runtime retrieval returned source passages.",
  },
  empty: {
    label: "No Evidence Found",
    tone: "amber",
    description: "Retrieval executed and returned zero matching passages.",
  },
  partial: {
    label: "Partial Retrieval",
    tone: "amber",
    description: "Retrieval completed partially.",
  },
  not_configured: {
    label: "Not Configured (Mock Placeholder)",
    tone: "slate",
    description: "Licensed corpus retrieval is disabled (`TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false`).",
  },
  skipped: {
    label: "Skipped",
    tone: "neutral",
    description: "Skipped because the evaluation was refused or blocked for missing data.",
  },
  failed: {
    label: "Failed",
    tone: "danger",
    description: "Retrieval backend encountered an error.",
  },
};

export const LLM_STATUS_META: Record<LLMStatus, EnumPresentation> = {
  success: {
    label: "Mock Response Generated",
    tone: "teal",
    description: "Local deterministic mock provider returned structured output without external calls.",
  },
  not_configured: {
    label: "Not Configured",
    tone: "slate",
    description: "No active LLM provider configured.",
  },
  skipped: {
    label: "Skipped",
    tone: "neutral",
    description: "Skipped due to upstream refusal or missing data.",
  },
  failed: {
    label: "Failed",
    tone: "danger",
    description: "LLM provider invocation failed.",
  },
  timeout: {
    label: "Timed Out",
    tone: "danger",
    description: "LLM provider call timed out.",
  },
};

export const VERIFICATION_BATCH_META: Record<VerificationBatchStatus, EnumPresentation> = {
  completed: {
    label: "Completed (Non-Entailment Mock)",
    tone: "slate",
    description: "Verifier completed without claiming clinical or factual entailment.",
  },
  partial: {
    label: "Partial Verification",
    tone: "amber",
    description: "Some claims could not be fully checked.",
  },
  not_configured: {
    label: "Not Configured",
    tone: "slate",
    description: "Claim verifier not configured.",
  },
  skipped: {
    label: "Skipped",
    tone: "neutral",
    description: "Skipped because upstream generation did not run.",
  },
  failed: {
    label: "Failed",
    tone: "danger",
    description: "Verification execution failed.",
  },
};

export const CLAIM_VERIFICATION_META: Record<VerificationStatus, EnumPresentation> = {
  supported: { label: "Supported (Citation + NLI)", tone: "teal", description: "Supported against evidence." },
  partially_supported: { label: "Partially Supported", tone: "amber", description: "Partial alignment only." },
  contradicted: { label: "Contradicted", tone: "danger", description: "Contradicts retrieved evidence." },
  insufficient_evidence: { label: "Insufficient Evidence", tone: "amber", description: "Evidence does not substantiate claim." },
  not_evaluated: { label: "Not Evaluated", tone: "slate", description: "No entailment model evaluated claim." },
  verification_failed: { label: "Verification Failed", tone: "danger", description: "Verification step failed." },
};

export const STRUCTURED_OUTPUT_LABELS: Record<StructuredOutputStatus, string> = {
  valid_json_schema: "Valid JSON schema",
  unstructured_text: "Unstructured text",
  invalid_json: "Invalid JSON",
  not_applicable: "Not applicable",
  not_evaluated: "Not evaluated",
};

export const RULE_RECORD_STATUS_LABELS: Record<RuleEvaluationStatus, string> = {
  evaluated_triggered: "Evaluated — Triggered",
  evaluated_not_triggered: "Evaluated — Not Triggered",
  not_evaluated_missing_data: "Not Evaluated (Missing Data)",
  not_evaluated_not_applicable: "Not Evaluated (Not Applicable)",
  not_evaluated_not_configured: "Not Evaluated (Not Configured)",
  execution_error: "Execution Error",
};

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) {
    return "Unavailable";
  }
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) {
    return iso;
  }
  return parsed.toISOString().replace("T", " ").replace(/\.\d+Z$/, " UTC");
}

export function truncateIdentifier(value: string, head = 8, tail = 6): string {
  if (value.length <= head + tail + 3) {
    return value;
  }
  return `${value.slice(0, head)}…${value.slice(-tail)}`;
}
