import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "../components/layout/AppShell";
import { ResearchScopePage } from "../features/about/ResearchScopePage";
import { HistoryAuditPage } from "../features/audit/HistoryAuditPage";
import { EvaluateCasePage } from "../features/synthetic-case/EvaluateCasePage";
import { SystemStatusPage } from "../features/system-status/SystemStatusPage";
import { WorkspacePage } from "../features/workspace/WorkspacePage";
import { useSystemStatus } from "../hooks/useSystemStatus";

export function AppRoutes() {
  const systemStatus = useSystemStatus();

  return (
    <AppShell systemStatus={systemStatus}>
      <Routes>
        <Route path="/" element={<WorkspacePage systemStatus={systemStatus} />} />
        <Route path="/evaluate" element={<EvaluateCasePage />} />
        <Route path="/history" element={<HistoryAuditPage />} />
        <Route
          path="/status"
          element={<SystemStatusPage systemStatus={systemStatus} />}
        />
        <Route path="/about" element={<ResearchScopePage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
