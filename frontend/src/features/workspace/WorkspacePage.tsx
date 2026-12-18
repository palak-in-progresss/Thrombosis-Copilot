import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, ClipboardPlus, History, RefreshCw, Trash2 } from "lucide-react";
import type { SystemStatusSnapshot } from "../../hooks/useSystemStatus";
import {
  DISPOSITION_META,
  formatUtcTimestamp,
  truncateIdentifier,
} from "../../lib/formatters/labels";
import {
  clearRecentEvaluations,
  loadRecentEvaluations,
} from "../../lib/storage/recentEvaluations";
import type { RecentEvaluationReference } from "../../types/api";
import {
  Button,
  EmptyState,
  ErrorState,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../../components/ui/Primitives";

export function WorkspacePage({
  systemStatus,
}: {
  systemStatus: SystemStatusSnapshot;
}) {
  const [recentItems, setRecentItems] = useState<RecentEvaluationReference[]>(() =>
    loadRecentEvaluations(),
  );
  const [lookupValue, setLookupValue] = useState("");
  const navigate = useNavigate();

  const handleClearRecent = () => {
    clearRecentEvaluations();
    setRecentItems([]);
  };

  const handleQuickLookup = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = lookupValue.trim();
    if (!trimmed) {
      return;
    }
    const isUuid =
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
        trimmed,
      );
    if (isUuid) {
      navigate(`/history?auditEventId=${encodeURIComponent(trimmed)}`);
    } else {
      navigate(`/history?caseId=${encodeURIComponent(trimmed)}`);
    }
  };

  return (
    <div className="space-y-5">
      {/* Top welcome & primary action */}
      <Panel>
        <div className="p-5 sm:p-6">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div className="max-w-2xl space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge tone="teal">ASH Topic 6 Scope Lock</StatusBadge>
                <StatusBadge tone="slate">Synthetic Data Only</StatusBadge>
              </div>
              <h2 className="text-lg font-semibold text-[#173F46] sm:text-xl">
                Structured Antithrombotic Research Evaluation Workspace
              </h2>
              <p className="text-sm leading-relaxed text-[#4F5F5D]">
                Inspect synthetic case intake, deterministic missing-data safety
                gates, licence-verified evidence retrieval, claim-verification
                boundaries, and hash-verified audit reconstruction against the
                FastAPI backend. Clinical rules execution, external LLM calls, and
                clinician sign-off remain disabled or pending.
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap items-center gap-3">
              <Link
                to="/evaluate"
                className="inline-flex items-center gap-2 rounded-md border border-[#173F46] bg-[#173F46] px-4 py-2.5 text-sm font-medium text-[#FEFEFC] hover:bg-[#102E33]"
              >
                <ClipboardPlus className="h-4 w-4" aria-hidden="true" />
                <span>New Synthetic Evaluation</span>
              </Link>
              <Link
                to="/history"
                className="inline-flex items-center gap-2 rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-4 py-2.5 text-sm font-medium text-[#243638] hover:bg-[#F4F3EC]"
              >
                <History className="h-4 w-4" aria-hidden="true" />
                <span>Open Historical Audit</span>
              </Link>
            </div>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        {/* Browser-local recent evaluations (2 columns on desktop) */}
        <Panel className="lg:col-span-2">
          <SectionHeader
            title="Recent Evaluations (Browser-Local References)"
            subtitle="Stored only in this browser's local storage — not a server-wide case directory. Opening an entry retrieves its live audit record from the backend."
            action={
              recentItems.length > 0 ? (
                <Button variant="ghost" onClick={handleClearRecent} className="text-xs">
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Clear Local List
                </Button>
              ) : null
            }
          />
          <div className="p-5 space-y-4">
            <form
              onSubmit={handleQuickLookup}
              className="flex flex-wrap items-end gap-2 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-3"
            >
              <div className="min-w-56 flex-1">
                <label
                  htmlFor="workspace-quick-lookup"
                  className="block text-xs font-medium text-[#243638]"
                >
                  Open persisted record directly by Synthetic Case ID or Audit Event UUID
                </label>
                <input
                  id="workspace-quick-lookup"
                  type="text"
                  value={lookupValue}
                  onChange={(e) => setLookupValue(e.target.value)}
                  placeholder="e.g. SYNTH-DEMO-COMPLETE-01 or UUID"
                  className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-1.5 text-sm text-[#243638]"
                />
              </div>
              <Button type="submit" variant="secondary">
                Retrieve Record
              </Button>
            </form>

            {recentItems.length === 0 ? (
              <EmptyState
                title="No browser-local evaluation references yet"
                description="Evaluations submitted from this browser will appear here as lightweight ID links for quick audit reopening. You can also enter any known synthetic case ID or audit event UUID above."
                action={
                  <Link
                    to="/evaluate"
                    className="inline-flex items-center gap-1.5 text-sm font-medium text-[#173F46] underline"
                  >
                    <span>Create your first synthetic evaluation</span>
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                }
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#DCE2DC] text-xs text-[#4F5F5D]">
                      <th className="py-2 pr-4 font-semibold">Synthetic Case ID</th>
                      <th className="py-2 pr-4 font-semibold">Disposition</th>
                      <th className="py-2 pr-4 font-semibold">Audit Event ID</th>
                      <th className="py-2 pr-4 font-semibold">Recorded (UTC)</th>
                      <th className="py-2 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DCE2DC]/70">
                    {recentItems.map((item) => {
                      const dMeta = DISPOSITION_META[item.disposition] ?? {
                        label: item.disposition,
                        tone: "slate" as const,
                      };
                      return (
                        <tr key={item.audit_event_id} className="hover:bg-[#F4F3EC]/50">
                          <td className="py-2.5 pr-4 font-mono text-xs font-medium text-[#173F46]">
                            {item.synthetic_case_id}
                          </td>
                          <td className="py-2.5 pr-4">
                            <StatusBadge tone={dMeta.tone} mono={item.disposition}>
                              {dMeta.label}
                            </StatusBadge>
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-xs text-[#4F5F5D] tabular-nums">
                            {truncateIdentifier(item.audit_event_id)}
                          </td>
                          <td className="py-2.5 pr-4 text-xs tabular-nums text-[#4F5F5D]">
                            {formatUtcTimestamp(item.event_timestamp)}
                          </td>
                          <td className="py-2.5 text-right">
                            <Link
                              to={`/history?auditEventId=${encodeURIComponent(item.audit_event_id)}&caseId=${encodeURIComponent(item.synthetic_case_id)}`}
                              className="inline-flex items-center gap-1 rounded border border-[#C2CBC2] bg-[#FEFEFC] px-2.5 py-1 text-xs font-medium text-[#173F46] hover:bg-[#DDEAE4]/60"
                            >
                              <span>Reopen</span>
                              <ArrowRight className="h-3 w-3" aria-hidden="true" />
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </Panel>

        {/* Backend status + Prototype Boundaries (1 column) */}
        <div className="space-y-5">
          <Panel>
            <SectionHeader
              title="Backend Status"
              subtitle="Live /health and /ready probes (technical status only)."
              action={
                <Button
                  variant="ghost"
                  onClick={systemStatus.refresh}
                  aria-label="Refresh backend status"
                  className="px-2 py-1 text-xs"
                >
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  Refresh
                </Button>
              }
            />
            <div className="space-y-3 p-5 text-sm">
              {systemStatus.errorMessage ? (
                <ErrorState
                  title="Backend unavailable"
                  message={systemStatus.errorMessage}
                />
              ) : (
                <>
                  <div className="flex items-center justify-between">
                    <span className="text-[#4F5F5D]">Liveness (/health)</span>
                    <StatusBadge tone={systemStatus.health ? "teal" : "slate"}>
                      {systemStatus.health ? systemStatus.health.status : "Checking"}
                    </StatusBadge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-[#4F5F5D]">Readiness (/ready)</span>
                    <StatusBadge
                      tone={
                        systemStatus.readiness?.status === "ready"
                          ? "teal"
                          : systemStatus.readiness
                            ? "amber"
                            : "slate"
                      }
                    >
                      {systemStatus.readiness?.status ?? "Checking"}
                    </StatusBadge>
                  </div>
                  {systemStatus.readiness ? (
                    <div className="rounded border border-[#DCE2DC] bg-[#F4F3EC]/60 p-3 text-xs space-y-1">
                      <p>
                        Database:{" "}
                        <code className="font-mono">
                          {systemStatus.readiness.database_status}
                        </code>
                      </p>
                      <p>
                        Migrations:{" "}
                        <code className="font-mono">
                          {systemStatus.readiness.migration_status}
                        </code>
                      </p>
                      <p>
                        pgvector:{" "}
                        <code className="font-mono">
                          {systemStatus.readiness.pgvector_status}
                          {systemStatus.readiness.pgvector_version
                            ? ` (${systemStatus.readiness.pgvector_version})`
                            : ""}
                        </code>
                      </p>
                    </div>
                  ) : null}
                </>
              )}
              <p className="text-xs text-[#4F5F5D]">
                Technical service readiness never indicates clinical validation or safety.
              </p>
              <Link
                to="/status"
                className="inline-flex items-center gap-1 text-xs font-medium text-[#173F46] underline"
              >
                <span>Open full System Status details</span>
                <ArrowRight className="h-3 w-3" aria-hidden="true" />
              </Link>
            </div>
          </Panel>

          <Panel>
            <SectionHeader title="Prototype Boundaries" />
            <ul className="list-disc space-y-2 px-9 py-4 text-xs leading-relaxed text-[#243638]">
              <li>
                <strong>Research prototype only:</strong> Not approved for clinical care, diagnosis, or autonomous prescribing.
              </li>
              <li>
                <strong>Zero executable clinical rules:</strong> No dosing, creatinine clearance formulas, platelet cutoffs, or drug-selection decisions run.
              </li>
              <li>
                <strong>Tri-state fidelity:</strong> Unknown fields remain distinct from normal or absent values.
              </li>
              <li>
                <strong>Human review pending:</strong> Every evaluation emits{" "}
                <code className="font-mono">pending_clinician_review</code>.
              </li>
            </ul>
          </Panel>
        </div>
      </div>
    </div>
  );
}
