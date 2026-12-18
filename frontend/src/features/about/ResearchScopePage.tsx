import {
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../../components/ui/Primitives";

export function ResearchScopePage() {
  return (
    <div className="space-y-5">
      <Panel>
        <SectionHeader
          title="ASH Topic 6 Research Scope & Architectural Separation"
          subtitle="Provisional pathway focus: DOACs in cancer-associated thrombosis (adults with active cancer and acute VTE)."
          action={<StatusBadge tone="terracotta">Non-Clinical Research Prototype</StatusBadge>}
        />
        <div className="space-y-4 p-5 text-sm leading-relaxed text-[#243638]">
          <p>
            Thrombosis Copilot investigates fail-closed orchestration, explicit
            tri-state clinical data capture (<code className="font-mono">known</code>,{" "}
            <code className="font-mono">unknown</code>,{" "}
            <code className="font-mono">not_applicable</code>), licence-attributed
            evidence retrieval, and allowlisted audit reconstruction.
          </p>
          <p className="rounded-md border border-[#DCE2DC] bg-[#DDEAE4]/45 px-4 py-3 font-medium text-[#173F46]">
            Core principle: The rules engine decides, the LLM explains, and the system
            refuses when it cannot do either safely.
          </p>
          <dl className="divide-y divide-[#DCE2DC]/70 rounded-md border border-[#DCE2DC] px-4">
            <MetadataRow label="Frontend Role" value="Synthetic intake, pre-submission review, backend outcome inspection, and read-only audit display." />
            <MetadataRow label="Backend Role" value="Validation, structural scope routing, orchestration, evidence retrieval, verification, and audit hashing." />
            <MetadataRow label="Human Reviewer Role" value="Clinical judgement, evidence appraisal, and formal sign-off (currently 0 clinician approvals executed)." />
          </dl>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Panel>
          <SectionHeader
            title="Deliberately Unsupported Capabilities"
            subtitle="Aligned with docs/limitations.md"
          />
          <ul className="list-disc space-y-2 px-8 py-4 text-xs leading-relaxed text-[#243638]">
            <li>
              <strong>No executable clinical rules:</strong>{" "}
              <code className="font-mono">MockRulesEngine</code> runs 0 clinical rules (
              <code className="font-mono">clinical_safety_verified=false</code>).
            </li>
            <li>
              <strong>No dosing calculators or DDI alerts:</strong> No Cockcroft-Gault,
              renal threshold, platelet cutoff, or drug-interaction prescribing outputs exist.
            </li>
            <li>
              <strong>No external LLM inference or NLI entailment:</strong>{" "}
              <code className="font-mono">TC_ENABLE_EXTERNAL_LLM_CALLS=false</code>; verifier does
              not validate factual or clinical correctness.
            </li>
            <li>
              <strong>No real patient data (PHI/PII):</strong> Synthetic cases only; PHI
              markers trigger HTTP 422 rejection.
            </li>
            <li>
              <strong>No global case directory or public registration:</strong> Server-validated
              operator authentication is required; recent evaluation links in the Workspace are
              browser-local ID references only.
            </li>
          </ul>
        </Panel>

        <Panel>
          <SectionHeader
            title="Evidence Corpus & Licensing Status (Milestone M6)"
            subtitle="Aligned with docs/prototype_readiness_statement.md"
          />
          <ul className="list-disc space-y-2 px-8 py-4 text-xs leading-relaxed text-[#243638]">
            <li>
              <strong>Default mock retrieval vs BM25 corpus:</strong> When{" "}
              <code className="font-mono">TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false</code>,
              mock retrieval stays unconfigured. When enabled, local deterministic BM25
              search runs against verified sources only.
            </li>
            <li>
              <strong>Single licence-verified active source:</strong> Only{" "}
              <code className="font-mono">SRC-ADD-008</code> (CC BY 4.0, derived summary
              passages) carries{" "}
              <code className="font-mono">verified_in_source_record</code>.
            </li>
            <li>
              <strong>Pending-licence sources excluded:</strong>{" "}
              <code className="font-mono">SRC-WP6-010</code>,{" "}
              <code className="font-mono">SRC-WP1-028</code>, and{" "}
              <code className="font-mono">SRC-WP1-052</code> remain blocked from active
              runtime retrieval until human reuse-licence verification completes.
            </li>
            <li>
              <strong>Copyrighted chapters excluded:</strong> ASH Topic 6 chapter and
              restricted guidelines are excluded from runtime corpus ingestion.
            </li>
          </ul>
        </Panel>
      </div>
    </div>
  );
}
