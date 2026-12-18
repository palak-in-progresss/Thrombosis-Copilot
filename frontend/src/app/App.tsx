import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { LoginView } from "../components/auth/LoginView";
import { AppShell } from "../components/layout/AppShell";
import { LoadingState } from "../components/ui/Primitives";
import { ResearchScopePage } from "../features/about/ResearchScopePage";
import { HistoryAuditPage } from "../features/audit/HistoryAuditPage";
import { EvaluateCasePage } from "../features/synthetic-case/EvaluateCasePage";
import { SystemStatusPage } from "../features/system-status/SystemStatusPage";
import { WorkspacePage } from "../features/workspace/WorkspacePage";
import { useAuthSession } from "../hooks/useAuthSession";
import { useSystemStatus } from "../hooks/useSystemStatus";

export function AppRoutes() {
  const auth = useAuthSession();
  const systemStatus = useSystemStatus(auth.authenticated);

  if (auth.loading) {
    return (
      <div className="min-h-screen bg-[#F4F3EC] px-4 py-12">
        <div className="mx-auto max-w-lg">
          <LoadingState
            title="Checking authorised session status..."
            description="Verifying server-side HttpOnly session cookie with FastAPI backend."
          />
        </div>
      </div>
    );
  }

  if (!auth.authenticated) {
    return (
      <LoginView
        submitting={auth.submitting}
        errorMessage={auth.errorMessage}
        researchNotice={auth.researchNotice}
        onSignIn={auth.signIn}
      />
    );
  }

  return (
    <AppShell
      systemStatus={systemStatus}
      authenticatedUser={auth.user}
      onSignOut={auth.signOut}
    >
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
