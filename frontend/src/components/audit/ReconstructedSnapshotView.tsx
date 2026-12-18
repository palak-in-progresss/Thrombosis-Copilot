import { ShieldCheck } from "lucide-react";
import type { ReconstructedEvaluationResponse } from "../../types/api";
import {
  CLAIM_VERIFICATION_META,
  DISPOSITION_META,
  formatUtcTimestamp,
  LLM_STATUS_META,
  RULES_STATUS_META,
  SCOPE_STATUS_META,
  VERIFICATION_BATCH_META,
} from "../../lib/formatters/labels";
import { EvidenceList } from "../evidence/EvidenceList";
import { SafetyBanner } from "../layout/SafetyBanner";
import {
  ExpandableDetails,
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../ui/Primitives";

export function ReconstructedSnapshotView({
  record,
  titlePrefix = "Reconstructed Evaluation",
  showSafetyBanner = true,
}: {
  record: ReconstructedEvaluationResponse;
  titlePrefix?: string;
  showSafetyBanner?: boolean;
}) {
  const { snapshot } = record;
  const dispMeta = DISPOSITION_META[snapshot.disposition];
  const scopeMeta = SCOPE_STATUS_META[snapshot.scope_status];
  const rulesMeta = RULES_STATUS_META[snapshot.component_statuses.rules_status];
  const llmMeta = LLM_STATUS_META[snapshot.llm_outcome.status];
  const verifyMeta = VERIFICATION_BATCH_META[snapshot.verification_summary.status];

  return (
    <div className="space-y-4">
      {showSafetyBanner ? (
        <SafetyBanner
          compact
          researchNotice={record.research_notice}
          humanReviewStatus={record.human_review_status}
          clinicalSafetyVerified={record.clinical_safety_verified}
          treatmentRecommendationEmitted={record.treatment_recommendation_emitted}
        />
      ) : null}

      <Panel>
        <SectionHeader
          title={`${titlePrefix} — ${record.synthetic_case_id}`}
          subtitle={`Reconstructed strictly from stored audit snapshot (${snapshot.snapshot_schema_version}) without re-executing pipeline components.`}
          action={
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge tone={dispMeta.tone} mono={snapshot.disposition}>
                {dispMeta.label}
              </StatusBadge>
              <StatusBadge tone="teal">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                integrity_verified = {String(record.integrity_verified)}
              </StatusBadge>
            </div>
          }
        />

        <div className="space-y-4 p-5">
          <div className="grid grid-cols-1 gap-4 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Event Timestamp</p>
              <p className="mt-1 text-sm tabular-nums text-[#243638]">
                {formatUtcTimestamp(record.event_timestamp)}
              </p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Scope Status</p>
              <p className="mt-1 text-sm text-[#243638]">{scopeMeta.label}</p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Reconstruction Mode</p>
              <p className="mt-1 font-mono text-xs text-[#243638]">
                {record.reconstructed_from} (no re-execution:{" "}
                {String(record.reconstructed_without_reexecution)})
              </p>
            </div>
            <div>
              <p className="text-xs font-medium text-[#4F5F5D]">Allowlist Notice</p>
              <p className="mt-1 text-xs text-[#4F5F5D]">
                Raw payload logged:{" "}
                <code className="font-mono">{String(snapshot.raw_payload_logged)}</code> ·
                LLM text omitted:{" "}
                <code className="font-mono">{String(snapshot.llm_outcome.raw_text_omitted)}</code>
              </p>
            </div>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-[#173F46]">
              Historical Disposition &amp; Scope Reasons
            </h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#243638]">
              {snapshot.disposition_reasons.map((r, i) => (
                <li key={`disp-${i}`}>{r}</li>
              ))}
              {snapshot.scope_reasons.map((r, i) => (
                <li key={`scope-${i}`} className="text-[#4F5F5D]">
                  Scope: {r}
                </li>
              ))}
            </ul>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded border border-[#DCE2DC] p-3">
              <p className="text-xs text-[#4F5F5D]">Rules Component</p>
              <div className="mt-1">
                <StatusBadge tone={rulesMeta.tone} mono={snapshot.rules_summary.status}>
                  {rulesMeta.label}
                </StatusBadge>
              </div>
            </div>
            <div className="rounded border border-[#DCE2DC] p-3">
              <p className="text-xs text-[#4F5F5D]">LLM Outcome</p>
              <div className="mt-1">
                <StatusBadge tone={llmMeta.tone} mono={snapshot.llm_outcome.status}>
                  {llmMeta.label}
                </StatusBadge>
              </div>
              <p className="mt-1 font-mono text-[11px] text-[#4F5F5D]">
                cited chunks: {snapshot.llm_outcome.cited_chunk_ids.length}
              </p>
            </div>
            <div className="rounded border border-[#DCE2DC] p-3">
              <p className="text-xs text-[#4F5F5D]">Verification Summary</p>
              <div className="mt-1">
                <StatusBadge tone={verifyMeta.tone} mono={snapshot.verification_summary.status}>
                  {verifyMeta.label}
                </StatusBadge>
              </div>
              {snapshot.verification_summary.results.length > 0 ? (
                <p className="mt-1 text-[11px] text-[#4F5F5D]">
                  {snapshot.verification_summary.results
                    .map((r) => `${r.claim_id}: ${CLAIM_VERIFICATION_META[r.status].label}`)
                    .join("; ")}
                </p>
              ) : null}
            </div>
            <div className="rounded border border-[#DCE2DC] p-3">
              <p className="text-xs text-[#4F5F5D]">Preserved Unknown Fields</p>
              <p className="mt-1 font-mono text-xs text-[#243638]">
                {snapshot.unknown_fields_preserved.length > 0
                  ? snapshot.unknown_fields_preserved.join(", ")
                  : "None"}
              </p>
            </div>
          </div>

          <ExpandableDetails summary="Historical component versions, hashes & audit identifiers">
            <div className="space-y-4">
              <dl className="divide-y divide-[#DCE2DC]/70">
                <MetadataRow label="Audit Event ID" value={record.audit_event_id} mono />
                <MetadataRow label="Case Record ID" value={record.case_record_id} mono />
                <MetadataRow label="Input Hash (SHA-256)" value={record.input_hash} mono />
                <MetadataRow label="Output Hash (SHA-256)" value={record.output_hash} mono />
                <MetadataRow label="Human Review Status" value={record.human_review_status} mono />
              </dl>

              {record.registered_component_versions.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="min-w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#DCE2DC] text-[#4F5F5D]">
                        <th className="py-2 pr-4 font-semibold">Component Type</th>
                        <th className="py-2 pr-4 font-semibold">Identifier</th>
                        <th className="py-2 pr-4 font-semibold">Version</th>
                        <th className="py-2 font-semibold">Revision / Checksum</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#DCE2DC]/60 font-mono">
                      {record.registered_component_versions.map((ver) => (
                        <tr key={ver.version_record_id}>
                          <td className="py-2 pr-4 font-sans font-medium text-[#173F46]">
                            {ver.component_type}
                          </td>
                          <td className="py-2 pr-4 text-[#243638]">
                            {ver.component_identifier}
                          </td>
                          <td className="py-2 pr-4 tabular-nums text-[#243638]">
                            {ver.version_identifier}
                          </td>
                          <td className="py-2 text-[#4F5F5D] break-all">
                            {ver.revision_or_checksum ?? "None"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </div>
          </ExpandableDetails>
        </div>
      </Panel>

      <EvidenceList retrieval={snapshot.retrieval_provenance} isHistoricalSnapshot />
    </div>
  );
}
