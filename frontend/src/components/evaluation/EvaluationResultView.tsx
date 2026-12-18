import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, MinusCircle, XCircle, AlertTriangle } from "lucide-react";
import type { OrchestratedEvaluationResponse } from "../../types/api";
import {
  CLAIM_VERIFICATION_META,
  DISPOSITION_META,
  formatUtcTimestamp,
  LLM_STATUS_META,
  RETRIEVAL_STATUS_META,
  RULES_STATUS_META,
  RULE_RECORD_STATUS_LABELS,
  SCOPE_STATUS_META,
  STRUCTURED_OUTPUT_LABELS,
  VERIFICATION_BATCH_META,
} from "../../lib/formatters/labels";
import { EvidenceList } from "../evidence/EvidenceList";
import { SafetyBanner } from "../layout/SafetyBanner";
import {
  Button,
  EmptyState,
  ExpandableDetails,
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../ui/Primitives";

function componentIcon(status: string) {
  if (status === "failed" || status === "timeout") {
    return <XCircle className="h-4 w-4 shrink-0 text-[#8E2D2D]" aria-hidden="true" />;
  }
  if (status === "skipped" || status === "not_configured") {
    return <MinusCircle className="h-4 w-4 shrink-0 text-[#4F5F5D]" aria-hidden="true" />;
  }
  if (
    status === "partial" ||
    status === "empty" ||
    status === "insufficient_data"
  ) {
    return <AlertTriangle className="h-4 w-4 shrink-0 text-[#7A510E]" aria-hidden="true" />;
  }
  return <CheckCircle2 className="h-4 w-4 shrink-0 text-[#173F46]" aria-hidden="true" />;
}

export function EvaluationResultView({
  result,
  onStartNew,
  onEditClone,
  showSafetyBanner = true,
}: {
  result: OrchestratedEvaluationResponse;
  onStartNew?: () => void;
  onEditClone?: () => void;
  showSafetyBanner?: boolean;
}) {
  const dispMeta = DISPOSITION_META[result.disposition];
  const scopeMeta = SCOPE_STATUS_META[result.scope_status];
  const rulesMeta = RULES_STATUS_META[result.component_statuses.rules_status];
  const retrievalMeta = RETRIEVAL_STATUS_META[result.component_statuses.retrieval_status];
  const llmMeta = LLM_STATUS_META[result.component_statuses.llm_status];
  const verifyMeta = VERIFICATION_BATCH_META[result.component_statuses.verification_status];

  const versionEntries = Object.entries(result.versions);

  return (
    <div className="space-y-5">
      {/* Research safety boundary */}
      {showSafetyBanner ? (
        <SafetyBanner
          researchNotice={result.research_notice}
          humanReviewStatus={result.human_review_status}
          clinicalSafetyVerified={result.clinical_safety_verified}
          treatmentRecommendationEmitted={result.treatment_recommendation_emitted}
        />
      ) : null}

      {/* A. Evaluation Summary */}
      <Panel>
        <SectionHeader
          as="h2"
          title={`Evaluation Outcome — ${result.case_id}`}
          subtitle={dispMeta.description}
          action={
            <StatusBadge tone={dispMeta.tone} mono={result.disposition}>
              {dispMeta.label}
            </StatusBadge>
          }
        />
        <div className="space-y-4 p-5">
          <div className="grid grid-cols-1 gap-4 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Disposition</p>
              <p className="mt-1 text-sm font-semibold text-[#173F46]">
                {dispMeta.label}
              </p>
              <p className="mt-0.5 font-mono text-[11px] text-[#4F5F5D]">
                {result.disposition}
              </p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Scope Assessment</p>
              <p className="mt-1 text-sm font-medium text-[#243638]">
                {scopeMeta.label}
              </p>
              <p className="mt-0.5 font-mono text-[11px] text-[#4F5F5D]">
                {result.scope_status}
              </p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Persisted Timestamp</p>
              <p className="mt-1 text-sm tabular-nums text-[#243638]">
                {formatUtcTimestamp(result.event_timestamp)}
              </p>
              <p className="mt-0.5 text-[11px] text-[#4F5F5D]">
                Persistence: <code className="font-mono">{result.persistence_status}</code>
              </p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Review &amp; Safety Invariants</p>
              <p className="mt-1 text-sm font-medium text-[#8B3F28]">
                Pending clinician review
              </p>
              <p className="mt-0.5 font-mono text-[11px] text-[#4F5F5D]">
                human_review_status = {result.human_review_status}
              </p>
              <p className="mt-0.5 font-mono text-[11px] text-[#8B3F28]">
                clinical_safety_verified = {String(result.clinical_safety_verified)} · treatment_recommendation_emitted = {String(result.treatment_recommendation_emitted)}
              </p>
            </div>
          </div>

          <p className="text-xs text-[#4F5F5D]">{result.mock_pipeline_notice}</p>

          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <Link
              to={`/history?auditEventId=${encodeURIComponent(result.audit_event_id)}&caseId=${encodeURIComponent(result.case_id)}`}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#173F46] bg-[#173F46] px-3.5 py-2 text-sm font-medium text-[#FEFEFC] hover:bg-[#102E33]"
            >
              <span>Inspect Historical Audit Reconstruction</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            {onEditClone ? (
              <Button variant="secondary" onClick={onEditClone}>
                Duplicate Case with New ID
              </Button>
            ) : null}
            {onStartNew ? (
              <Button variant="ghost" onClick={onStartNew}>
                Clear &amp; Start Blank Case
              </Button>
            ) : null}
          </div>
        </div>
      </Panel>

      {/* B. Pipeline Component Overview */}
      <Panel>
        <SectionHeader
          title="Pipeline Component Overview"
          subtitle="Actual component execution states returned by the backend orchestrator. Skipped components did not execute."
        />
        <div className="divide-y divide-[#DCE2DC] px-5">
          {[
            {
              name: "Rules Engine",
              status: result.component_statuses.rules_status,
              meta: rulesMeta,
              executed: result.rules_result.rules_executed ? "Executed" : "Not executed",
              detail:
                result.rules_result.error_message ??
                `${result.rules_result.ruleset.ruleset_id} (${result.rules_result.ruleset.rule_count} rules loaded, clinical_approved=${String(result.rules_result.ruleset.clinical_approved)}, clinical_safety_status=${result.rules_result.clinical_safety_status})`,
            },
            {
              name: "Evidence Retrieval",
              status: result.component_statuses.retrieval_status,
              meta: retrievalMeta,
              executed: result.retrieval_result.executed ? "Executed" : "Not executed",
              detail:
                result.retrieval_result.error_message ??
                result.retrieval_result.incomplete_reason ??
                `Method: ${result.retrieval_result.retrieval_method} · Candidates: ${result.retrieval_result.total_candidates} · Returned: ${result.retrieval_result.items.length}`,
            },
            {
              name: "LLM Gateway",
              status: result.component_statuses.llm_status,
              meta: llmMeta,
              executed:
                result.component_statuses.llm_status === "skipped" ||
                result.component_statuses.llm_status === "not_configured"
                  ? "Not executed"
                  : "Invoked",
              detail:
                result.llm_response.error?.message ??
                `Provider: ${result.llm_response.provider_id} · Model: ${result.llm_response.model_id} · Structured output: ${STRUCTURED_OUTPUT_LABELS[result.llm_response.structured_output_status]}`,
            },
            {
              name: "Claim Verification",
              status: result.component_statuses.verification_status,
              meta: verifyMeta,
              executed:
                result.component_statuses.verification_status === "skipped" ||
                result.component_statuses.verification_status === "not_configured"
                  ? "Not executed"
                  : "Invoked",
              detail:
                result.verification_result.error_message ??
                `Method: ${result.verification_result.verification_method} · Claim records: ${result.verification_result.results.length}`,
            },
            {
              name: "Audit Persistence",
              status: result.persistence_status,
              meta: { label: "Persisted", tone: "teal" as const },
              executed: "Committed atomically",
              detail: `Audit event ${result.audit_event_id} recorded for synthetic case record ${result.case_record_id}.`,
            },
          ].map((row) => (
            <div
              key={row.name}
              className="flex flex-wrap items-start justify-between gap-3 py-3.5"
            >
              <div className="flex min-w-0 items-start gap-2.5">
                <div className="mt-0.5">{componentIcon(row.status)}</div>
                <div>
                  <p className="text-sm font-semibold text-[#173F46]">{row.name}</p>
                  <p className="mt-0.5 text-xs text-[#4F5F5D]">{row.detail}</p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs text-[#4F5F5D]">{row.executed}</span>
                <StatusBadge tone={row.meta.tone} mono={row.status}>
                  {row.meta.label}
                </StatusBadge>
              </div>
            </div>
          ))}
        </div>
      </Panel>

      {/* C. Reasons, Scope & Data Completeness */}
      <Panel>
        <SectionHeader
          title="Disposition Reasons, Scope & Missing Data"
          subtitle="All applicable reasons and preserved tri-state field classifications."
        />
        <div className="space-y-4 p-5">
          <div>
            <h3 className="text-sm font-semibold text-[#173F46]">
              Disposition Reasons
            </h3>
            {result.disposition_reasons.length > 0 ? (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#243638]">
                {result.disposition_reasons.map((reason, idx) => (
                  <li key={`${idx}-${reason}`}>{reason}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-1 text-sm text-[#4F5F5D]">No reasons recorded.</p>
            )}
          </div>

          <div>
            <h3 className="text-sm font-semibold text-[#173F46]">
              Structural Scope Reasons
            </h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#243638]">
              {result.scope_reasons.map((reason, idx) => (
                <li key={`${idx}-${reason}`}>{reason}</li>
              ))}
            </ul>
          </div>

          {result.missing_unknown_summary.contradictions_detected.length > 0 ? (
            <div className="rounded-md border border-[#D49A42] bg-[#FBF5E8] p-3.5 text-sm text-[#7A510E]">
              <p className="font-semibold">Contradictions Detected</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {result.missing_unknown_summary.contradictions_detected.map((c, idx) => (
                  <li key={`${idx}-${c}`}>{c}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {result.missing_unknown_summary.non_applicable_scores_flagged.length > 0 ? (
            <div className="rounded-md border border-[#C77A60]/70 bg-[#FAF0EC] p-3.5 text-sm text-[#8B3F28]">
              <p className="font-semibold">Non-Applicable External Scores Flagged</p>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {result.missing_unknown_summary.non_applicable_scores_flagged.map(
                  (flag, idx) => (
                    <li key={`${idx}-${flag}`}>{flag}</li>
                  ),
                )}
              </ul>
            </div>
          ) : null}

          {result.unlisted_cited_chunk_ids.length > 0 ? (
            <div className="rounded-md border border-[#C96B6B] bg-[#FBF0F0] p-3.5 text-sm text-[#8E2D2D]">
              <p className="font-semibold">Unlisted Cited Chunk IDs Refused</p>
              <p className="mt-1 font-mono text-xs">
                {result.unlisted_cited_chunk_ids.join(", ")}
              </p>
            </div>
          ) : null}

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-3.5">
              <p className="text-xs font-semibold text-[#7A510E]">
                Preserved Unknown Fields ({result.unknown_fields_preserved.length})
              </p>
              <p className="mt-1 font-mono text-xs text-[#243638]">
                {result.unknown_fields_preserved.length > 0
                  ? result.unknown_fields_preserved.join(", ")
                  : "None"}
              </p>
            </div>

            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-3.5">
              <p className="text-xs font-semibold text-[#527D78]">
                Preserved Not-Applicable ({result.not_applicable_fields_preserved.length})
              </p>
              <p className="mt-1 font-mono text-xs text-[#243638]">
                {result.not_applicable_fields_preserved.length > 0
                  ? result.not_applicable_fields_preserved.join(", ")
                  : "None"}
              </p>
            </div>

            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-3.5">
              <p className="text-xs font-semibold text-[#4F5F5D]">
                Lab Staleness &amp; Omitted Optional
              </p>
              <p className="mt-1 text-xs text-[#243638]">
                Lab staleness:{" "}
                <code className="font-mono">
                  {result.missing_unknown_summary.lab_staleness_status}
                </code>
              </p>
              <p className="mt-1 text-xs text-[#4F5F5D]">
                Omitted optional fields:{" "}
                <strong className="text-[#243638]">
                  {result.missing_unknown_summary.omitted_optional_fields.length}
                </strong>
              </p>
            </div>
          </div>

          {result.rules_result.rule_records.length > 0 ? (
            <ExpandableDetails summary="Rule evaluation records">
              <div className="space-y-2">
                {result.rules_result.rule_records.map((rec) => (
                  <div
                    key={rec.rule_id}
                    className="rounded border border-[#DCE2DC] bg-[#FEFEFC] p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <code className="font-mono font-semibold text-[#173F46]">
                        {rec.rule_id}
                      </code>
                      <StatusBadge tone="slate">
                        {RULE_RECORD_STATUS_LABELS[rec.status]}
                      </StatusBadge>
                    </div>
                    <p className="mt-1 text-[#243638]">{rec.reason}</p>
                    {rec.error_detail ? (
                      <p className="mt-1 text-[#8E2D2D]">{rec.error_detail}</p>
                    ) : null}
                  </div>
                ))}
              </div>
            </ExpandableDetails>
          ) : null}
        </div>
      </Panel>

      {/* D. Evidence Review */}
      <EvidenceList retrieval={result.retrieval_result} />

      {/* E. Verification & Structured LLM Output */}
      <Panel>
        <SectionHeader
          title="Verification & Mock Explanation Details"
          subtitle="Technical output verification never substitutes for human clinician appraisal."
          action={
            <StatusBadge tone={verifyMeta.tone} mono={result.verification_result.status}>
              {verifyMeta.label}
            </StatusBadge>
          }
        />
        <div className="space-y-4 p-5">
          {result.verification_result.results.length > 0 ? (
            <div className="space-y-3">
              <h3 className="text-sm font-semibold text-[#173F46]">
                Claim Verification Records ({result.verification_result.results.length})
              </h3>
              {result.verification_result.results.map((claim) => {
                const cMeta = CLAIM_VERIFICATION_META[claim.status];
                return (
                  <div
                    key={claim.claim_id}
                    className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/45 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <code className="font-mono text-xs font-semibold text-[#173F46]">
                          {claim.claim_id}
                        </code>
                        <StatusBadge tone={cMeta.tone} mono={claim.status}>
                          {cMeta.label}
                        </StatusBadge>
                      </div>
                      <StatusBadge tone="amber">
                        guarantees_factual_correctness ={" "}
                        {String(claim.guarantees_factual_correctness)}
                      </StatusBadge>
                    </div>
                    <p className="mt-2 text-sm text-[#243638]">{claim.reason}</p>
                    {claim.evidence_ids.length > 0 ? (
                      <p className="mt-1 font-mono text-xs text-[#4F5F5D]">
                        Referenced evidence IDs: {claim.evidence_ids.join(", ")}
                      </p>
                    ) : null}
                    {claim.limitations.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-0.5 pl-5 text-xs text-[#4F5F5D]">
                        {claim.limitations.map((lim, idx) => (
                          <li key={`${idx}-${lim}`}>{lim}</li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                );
              })}
            </div>
          ) : (
            <EmptyState
              title="No claim verification records generated"
              description={
                result.verification_result.error_message ??
                `Claim verification status is '${result.verification_result.status}'.`
              }
            />
          )}

          <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/35 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-[#173F46]">
                LLM Response Status
              </h3>
              <StatusBadge tone={llmMeta.tone} mono={result.llm_response.status}>
                {llmMeta.label}
              </StatusBadge>
            </div>
            {result.llm_response.status === "success" &&
            result.llm_response.structured_payload ? (
              <div className="mt-3 space-y-2">
                {typeof result.llm_response.structured_payload.summary === "string" ? (
                  <p className="text-sm text-[#243638]">
                    {result.llm_response.structured_payload.summary}
                  </p>
                ) : null}
                <ExpandableDetails summary="Inspect raw structured LLM payload">
                  <pre className="overflow-x-auto text-xs font-mono text-[#243638]">
                    {JSON.stringify(result.llm_response.structured_payload, null, 2)}
                  </pre>
                </ExpandableDetails>
              </div>
            ) : (
              <p className="mt-2 text-sm text-[#4F5F5D]">
                {result.llm_response.error?.message ??
                  `No generated narrative output (status: ${result.llm_response.status}).`}
              </p>
            )}
          </div>
        </div>
      </Panel>

      {/* F. Version & Provenance Details */}
      <Panel>
        <div className="p-5">
          <ExpandableDetails summary="Version manifest, hashes & audit provenance">
            <div className="space-y-4">
              <dl className="divide-y divide-[#DCE2DC]/70">
                <MetadataRow label="Audit Event ID" value={result.audit_event_id} mono />
                <MetadataRow label="Case Record ID" value={result.case_record_id} mono />
                <MetadataRow label="Event Type" value={result.event_type} mono />
                <MetadataRow label="Input SHA-256" value={result.input_hash} mono />
                <MetadataRow label="Output SHA-256" value={result.output_hash} mono />
                <MetadataRow
                  label="Safety Flags"
                  value={`clinical_safety_verified=${String(result.clinical_safety_verified)}, treatment_recommendation_emitted=${String(result.treatment_recommendation_emitted)}`}
                  mono
                />
              </dl>

              <div>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#4F5F5D]">
                  Registered Component Versions (7)
                </h4>
                <div className="overflow-x-auto">
                  <table className="min-w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#DCE2DC] text-[#4F5F5D]">
                        <th className="py-2 pr-4 font-semibold">Component</th>
                        <th className="py-2 pr-4 font-semibold">Identifier</th>
                        <th className="py-2 pr-4 font-semibold">Version</th>
                        <th className="py-2 font-semibold">Revision / Checksum</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#DCE2DC]/60 font-mono">
                      {versionEntries.map(([key, ref]) => (
                        <tr key={key}>
                          <td className="py-2 pr-4 font-sans font-medium text-[#173F46]">
                            {ref.component_type}
                          </td>
                          <td className="py-2 pr-4 text-[#243638]">
                            {ref.component_identifier}
                          </td>
                          <td className="py-2 pr-4 tabular-nums text-[#243638]">
                            {ref.version_identifier}
                          </td>
                          <td className="py-2 text-[#4F5F5D] break-all">
                            {ref.revision_or_checksum ?? "None"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </ExpandableDetails>
        </div>
      </Panel>
    </div>
  );
}
