import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { History, Search, ShieldAlert } from "lucide-react";
import { ReconstructedSnapshotView } from "../../components/audit/ReconstructedSnapshotView";
import {
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../../components/ui/Primitives";
import { apiClient, ApiClientError } from "../../lib/api/client";
import {
  DISPOSITION_META,
  formatUtcTimestamp,
  truncateIdentifier,
} from "../../lib/formatters/labels";
import { loadRecentEvaluations } from "../../lib/storage/recentEvaluations";
import type {
  CaseAuditHistoryResponse,
  PersistedCaseResponse,
  RecentEvaluationReference,
  ReconstructedEvaluationResponse,
} from "../../types/api";

export function HistoryAuditPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialAuditId = searchParams.get("auditEventId") ?? "";
  const initialCaseId = searchParams.get("caseId") ?? "";

  const [auditIdInput, setAuditIdInput] = useState(initialAuditId);
  const [caseIdInput, setCaseIdInput] = useState(initialCaseId);
  const [recentItems] = useState<RecentEvaluationReference[]>(() =>
    loadRecentEvaluations(),
  );

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<{
    isIntegrityFailure: boolean;
    message: string;
  } | null>(null);
  const [reconstructed, setReconstructed] =
    useState<ReconstructedEvaluationResponse | null>(null);
  const [caseSummary, setCaseSummary] = useState<PersistedCaseResponse | null>(null);
  const [caseHistory, setCaseHistory] = useState<CaseAuditHistoryResponse | null>(null);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  useEffect(() => {
    const paramAuditId = (searchParams.get("auditEventId") ?? "").trim();
    const paramCaseId = (searchParams.get("caseId") ?? "").trim();
    setAuditIdInput(paramAuditId);
    setCaseIdInput(paramCaseId);

    if (!paramAuditId && !paramCaseId) {
      return;
    }

    const controller = new AbortController();
    let active = true;

    async function fetchHistorical() {
      setLoading(true);
      setError(null);
      setReconstructed(null);
      setCaseSummary(null);
      setCaseHistory(null);

      try {
        if (paramCaseId && paramAuditId) {
          const [evalRes, summaryRes, histRes] = await Promise.all([
            apiClient.getReconstructedEvaluation(paramAuditId, controller.signal),
            apiClient.getPersistedCase(paramCaseId, controller.signal),
            apiClient.getCaseAuditHistory(paramCaseId, controller.signal),
          ]);
          if (!active) return;
          setReconstructed(evalRes);
          setCaseSummary(summaryRes);
          setCaseHistory(histRes);
          setSelectedEventId(evalRes.audit_event_id);
        } else if (paramAuditId) {
          const evalRes = await apiClient.getReconstructedEvaluation(
            paramAuditId,
            controller.signal,
          );
          if (!active) return;
          setReconstructed(evalRes);
          setSelectedEventId(evalRes.audit_event_id);
        } else if (paramCaseId) {
          const [summaryRes, histRes] = await Promise.all([
            apiClient.getPersistedCase(paramCaseId, controller.signal),
            apiClient.getCaseAuditHistory(paramCaseId, controller.signal),
          ]);
          if (!active) return;
          setCaseSummary(summaryRes);
          setCaseHistory(histRes);
          if (histRes.evaluations.length > 0) {
            const latest = histRes.evaluations[histRes.evaluations.length - 1];
            setReconstructed(latest);
            setSelectedEventId(latest.audit_event_id);
          }
        }
      } catch (err) {
        if (!active) return;
        if (err instanceof ApiClientError && err.code === "REQUEST_ABORTED") {
          return;
        }
        const isIntegrity =
          err instanceof ApiClientError && err.code === "INTEGRITY_ERROR";
        setError({
          isIntegrityFailure: isIntegrity,
          message:
            err instanceof ApiClientError
              ? err.userMessage
              : "Historical audit reconstruction could not be loaded.",
        });
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void fetchHistorical();
    return () => {
      active = false;
      controller.abort();
    };
  }, [searchParams]);

  const handleLookupByAuditId = (e: FormEvent) => {
    e.preventDefault();
    const id = auditIdInput.trim();
    if (!id) return;
    setSearchParams({ auditEventId: id });
  };

  const handleLookupByCaseId = (e: FormEvent) => {
    e.preventDefault();
    const cid = caseIdInput.trim();
    if (!cid) return;
    setSearchParams({ caseId: cid });
  };

  const activeReconstruction =
    (caseHistory &&
      selectedEventId &&
      caseHistory.evaluations.find((ev) => ev.audit_event_id === selectedEventId)) ||
    reconstructed;

  return (
    <div className="space-y-5">
      <Panel>
        <SectionHeader
          title="Retrieve Persisted Evaluation or Synthetic Case Audit History"
          subtitle="Read-only reconstruction from PostgreSQL audit snapshots. Results are never re-computed using live pipeline components."
        />
        <div className="space-y-4 p-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <form
              onSubmit={handleLookupByAuditId}
              className="flex flex-col gap-2 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/45 p-3.5"
            >
              <label
                htmlFor="lookup-audit-event-id"
                className="text-xs font-semibold text-[#173F46]"
              >
                Lookup by Audit Event ID (UUID)
              </label>
              <div className="flex gap-2">
                <input
                  id="lookup-audit-event-id"
                  type="text"
                  value={auditIdInput}
                  onChange={(e) => setAuditIdInput(e.target.value)}
                  placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000"
                  className="min-w-0 flex-1 rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-1.5 font-mono text-xs text-[#243638]"
                />
                <Button type="submit" variant="primary" className="shrink-0">
                  <Search className="h-3.5 w-3.5" aria-hidden="true" />
                  Load Event
                </Button>
              </div>
              <p className="text-[11px] text-[#4F5F5D]">
                Calls <code className="font-mono">GET /api/v1/evaluations/{"{audit_event_id}"}</code>
              </p>
            </form>

            <form
              onSubmit={handleLookupByCaseId}
              className="flex flex-col gap-2 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/45 p-3.5"
            >
              <label
                htmlFor="lookup-synthetic-case-id"
                className="text-xs font-semibold text-[#173F46]"
              >
                Lookup by Synthetic Case ID
              </label>
              <div className="flex gap-2">
                <input
                  id="lookup-synthetic-case-id"
                  type="text"
                  value={caseIdInput}
                  onChange={(e) => setCaseIdInput(e.target.value)}
                  placeholder="e.g. SYNTH-DEMO-COMPLETE-01"
                  className="min-w-0 flex-1 rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-1.5 font-mono text-xs text-[#243638]"
                />
                <Button type="submit" variant="secondary" className="shrink-0">
                  <History className="h-3.5 w-3.5" aria-hidden="true" />
                  Load Case History
                </Button>
              </div>
              <p className="text-[11px] text-[#4F5F5D]">
                Calls <code className="font-mono">GET /api/v1/cases/{"{id}"}</code> and{" "}
                <code className="font-mono">/audit</code>
              </p>
            </form>
          </div>

          {recentItems.length > 0 ? (
            <div className="border-t border-[#DCE2DC] pt-3">
              <p className="text-xs font-medium text-[#4F5F5D]">
                Quick reopen (browser-local references only — fetches fresh backend snapshot on click):
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {recentItems.slice(0, 6).map((item) => (
                  <button
                    key={item.audit_event_id}
                    type="button"
                    onClick={() =>
                      setSearchParams({
                        auditEventId: item.audit_event_id,
                        caseId: item.synthetic_case_id,
                      })
                    }
                    className="inline-flex items-center gap-1.5 rounded border border-[#C2CBC2] bg-[#FEFEFC] px-2.5 py-1 text-xs text-[#173F46] hover:bg-[#DDEAE4]/60 cursor-pointer"
                  >
                    <span className="font-mono font-medium">
                      {item.synthetic_case_id}
                    </span>
                    <span className="text-[#4F5F5D]">
                      ({DISPOSITION_META[item.disposition]?.label ?? item.disposition})
                    </span>
                  </button>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      </Panel>

      {loading ? (
        <LoadingState
          title="Retrieving and verifying stored audit records..."
          description="Backend is checking input SHA-256, output SHA-256, non-PHI allowlist compliance, and registered component version checksums."
        />
      ) : null}

      {error ? (
        error.isIntegrityFailure ? (
          <div
            role="alert"
            className="rounded-lg border-2 border-[#C96B6B] bg-[#FBF0F0] p-5 text-[#8E2D2D]"
          >
            <div className="flex items-start gap-3">
              <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
              <div>
                <h2 className="text-sm font-semibold">
                  Audit Integrity Verification Failure (HTTP 500)
                </h2>
                <p className="mt-1 text-sm">{error.message}</p>
                <p className="mt-2 text-xs">
                  Reconstruction failed closed because stored audit metadata, hashes, or
                  component checksums did not match expected integrity checks. Do not rely
                  on this record. (Note: application-level hash checks are not DBA-proof
                  cryptographic notarisation.)
                </p>
              </div>
            </div>
          </div>
        ) : (
          <ErrorState
            title="Unable to Retrieve Historical Audit Record"
            message={error.message}
          />
        )
      ) : null}

      {!loading && !error && !activeReconstruction && !caseSummary ? (
        <EmptyState
          title="Select or search for a persisted synthetic evaluation"
          description="Enter an audit event UUID or synthetic case ID above, or choose a browser-local reference. Note: the backend does not expose a global case-list directory."
        />
      ) : null}

      {/* Case summary & event switcher when case audit history is loaded */}
      {caseSummary && caseHistory ? (
        <Panel>
          <SectionHeader
            title={`Persisted Synthetic Case Record — ${caseSummary.synthetic_case_id}`}
            subtitle={`Total verified audit events: ${caseHistory.total_events}`}
            action={
              <StatusBadge tone="teal">
                integrity_verified_all = {String(caseHistory.integrity_verified_all)}
              </StatusBadge>
            }
          />
          <div className="space-y-4 p-5">
            <dl className="divide-y divide-[#DCE2DC]/70">
              <MetadataRow label="Case Record UUID" value={caseSummary.case_record_id} mono />
              <MetadataRow
                label="Canonical Input SHA-256"
                value={caseSummary.canonical_input_sha256}
                mono
              />
              <MetadataRow
                label="Input Schema Version"
                value={caseSummary.input_schema_version}
                mono
              />
              <MetadataRow
                label="Case Processing Status"
                value={caseSummary.processing_status}
                mono
              />
              <MetadataRow
                label="Created At (UTC)"
                value={formatUtcTimestamp(caseSummary.created_at)}
              />
            </dl>

            {caseHistory.evaluations.length > 0 ? (
              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#4F5F5D]">
                  Chronological Audit Events ({caseHistory.evaluations.length})
                </h3>
                <div className="space-y-2">
                  {caseHistory.evaluations.map((ev, index) => {
                    const isSelected = activeReconstruction?.audit_event_id === ev.audit_event_id;
                    const dispMeta = DISPOSITION_META[ev.snapshot.disposition];
                    return (
                      <button
                        key={ev.audit_event_id}
                        type="button"
                        onClick={() => setSelectedEventId(ev.audit_event_id)}
                        className={`flex w-full flex-wrap items-center justify-between gap-2 rounded-md border px-3.5 py-2.5 text-left text-xs transition-colors cursor-pointer ${
                          isSelected
                            ? "border-[#173F46] bg-[#DDEAE4]/60"
                            : "border-[#DCE2DC] bg-[#FEFEFC] hover:bg-[#F4F3EC]"
                        }`}
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-[#173F46]">
                            Event #{index + 1}
                          </span>
                          <code className="font-mono text-[#4F5F5D]">
                            {truncateIdentifier(ev.audit_event_id)}
                          </code>
                          <StatusBadge tone={dispMeta.tone}>
                            {dispMeta.label}
                          </StatusBadge>
                        </div>
                        <span className="tabular-nums text-[#4F5F5D]">
                          {formatUtcTimestamp(ev.event_timestamp)}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ) : null}
          </div>
        </Panel>
      ) : null}

      {activeReconstruction ? (
        <ReconstructedSnapshotView
          record={activeReconstruction}
          showSafetyBanner={false}
        />
      ) : null}
    </div>
  );
}
