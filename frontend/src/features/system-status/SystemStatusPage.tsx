import { RefreshCw } from "lucide-react";
import type { SystemStatusSnapshot } from "../../hooks/useSystemStatus";
import { formatUtcTimestamp } from "../../lib/formatters/labels";
import {
  Button,
  ErrorState,
  LoadingState,
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../../components/ui/Primitives";

export function SystemStatusPage({
  systemStatus,
}: {
  systemStatus: SystemStatusSnapshot;
}) {
  const { health, readiness, readinessHttpStatus, loading, errorMessage, lastSuccessAt } =
    systemStatus;

  return (
    <div className="space-y-5">
      <Panel>
        <SectionHeader
          title="Backend Liveness & Database Readiness"
          subtitle="Live probes from GET /health (DB-independent) and GET /ready (PostgreSQL, Alembic migration head, pgvector >=0.8.2,<1.0.0)."
          action={
            <Button
              variant="secondary"
              onClick={systemStatus.refresh}
              disabled={loading}
            >
              <RefreshCw
                className={`h-4 w-4 ${loading ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Refresh Probes
            </Button>
          }
        />

        <div className="space-y-5 p-5">
          {loading && !health ? (
            <LoadingState title="Probing backend health and readiness endpoints..." />
          ) : null}

          {errorMessage ? (
            <ErrorState
              title="Backend Endpoints Unreachable"
              message={errorMessage}
              action={
                <Button variant="secondary" onClick={systemStatus.refresh}>
                  Retry Status Check
                </Button>
              }
            />
          ) : null}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4">
              <p className="text-xs font-medium text-[#4F5F5D]">Service Liveness (/health)</p>
              <div className="mt-2">
                <StatusBadge tone={health ? "teal" : "danger"}>
                  {health ? health.status : "Unavailable"}
                </StatusBadge>
              </div>
              <p className="mt-2 text-xs text-[#4F5F5D]">
                Independent of database connectivity.
              </p>
            </div>

            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4">
              <p className="text-xs font-medium text-[#4F5F5D]">System Readiness (/ready)</p>
              <div className="mt-2">
                <StatusBadge
                  tone={
                    readiness?.status === "ready"
                      ? "teal"
                      : readiness
                        ? "amber"
                        : "danger"
                  }
                >
                  {readiness
                    ? `${readiness.status} (HTTP ${readinessHttpStatus ?? "?"})`
                    : "Unknown"}
                </StatusBadge>
              </div>
              <p className="mt-2 text-xs text-[#4F5F5D]">
                Reflects DB, migrations, safety flags, and pgvector.
              </p>
            </div>

            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4">
              <p className="text-xs font-medium text-[#4F5F5D]">Alembic Migration State</p>
              <div className="mt-2">
                <StatusBadge
                  tone={
                    readiness?.migration_status === "head"
                      ? "teal"
                      : readiness
                        ? "amber"
                        : "slate"
                  }
                >
                  {readiness?.migration_status ?? "Unknown"}
                </StatusBadge>
              </div>
              <p className="mt-2 font-mono text-xs text-[#4F5F5D]">
                Current: {readiness?.current_revision ?? "none"} · Expected:{" "}
                {readiness?.expected_head_revision ?? "unknown"}
              </p>
            </div>

            <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4">
              <p className="text-xs font-medium text-[#4F5F5D]">pgvector Readiness</p>
              <div className="mt-2">
                <StatusBadge
                  tone={
                    readiness?.pgvector_status === "ok"
                      ? "teal"
                      : readiness?.pgvector_status === "skipped"
                        ? "slate"
                        : readiness
                          ? "danger"
                          : "slate"
                  }
                >
                  {readiness?.pgvector_status ?? "Unknown"}
                </StatusBadge>
              </div>
              <p className="mt-2 font-mono text-xs text-[#4F5F5D]">
                Version: {readiness?.pgvector_version ?? "not reported"}
              </p>
            </div>
          </div>

          <div className="rounded-md border border-[#C77A60]/70 bg-[#FAF0EC] px-4 py-3 text-xs text-[#243638]">
            <strong>Technical Readiness != Clinical Readiness:</strong> HTTP 200 on{" "}
            <code className="font-mono">/ready</code> means only that software persistence,
            migrations, and non-clinical safety gates are healthy. Executable clinical
            rules and clinician sign-off remain disabled/pending.
          </div>

          <dl className="divide-y divide-[#DCE2DC]/70 rounded-md border border-[#DCE2DC] px-4">
            <MetadataRow
              label="Backend Service"
              value={health ? `${health.service} v${health.version}` : "Unavailable"}
            />
            <MetadataRow
              label="Reported Environment"
              value={health?.environment ?? readiness?.environment ?? "Unknown"}
              mono
            />
            <MetadataRow
              label="Database Status"
              value={readiness?.database_status ?? "Unknown"}
              mono
            />
            <MetadataRow
              label="Readiness Detail"
              value={readiness?.detail ?? errorMessage ?? "No detail available"}
            />
            <MetadataRow
              label="Last Successful Probe (UTC)"
              value={lastSuccessAt ? formatUtcTimestamp(lastSuccessAt) : "None yet"}
              mono
            />
          </dl>
        </div>
      </Panel>
    </div>
  );
}
