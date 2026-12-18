import { useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Activity,
  BookOpen,
  ClipboardPlus,
  FlaskConical,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import type { SystemStatusSnapshot } from "../../hooks/useSystemStatus";
import type { AuthenticatedUserInfo } from "../../types/api";
import { SafetyBanner } from "./SafetyBanner";
import { Button, StatusBadge } from "../ui/Primitives";

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

const NAV_ITEMS: readonly NavItem[] = [
  { to: "/", label: "Workspace", icon: LayoutDashboard },
  { to: "/evaluate", label: "New Evaluation", icon: ClipboardPlus },
  { to: "/history", label: "Recent Evaluations", icon: History },
  { to: "/status", label: "System Status", icon: Activity },
  { to: "/about", label: "About / Research Scope", icon: BookOpen },
];

const ROUTE_TITLES: Record<string, { title: string; breadcrumb: string }> = {
  "/": { title: "Research Workspace", breadcrumb: "Workspace" },
  "/evaluate": {
    title: "Synthetic Case Evaluation",
    breadcrumb: "Workspace / New Evaluation",
  },
  "/history": {
    title: "Historical Evaluation & Audit",
    breadcrumb: "Workspace / Historical Audit",
  },
  "/status": { title: "System & Readiness Status", breadcrumb: "Workspace / System Status" },
  "/about": { title: "Research Scope & Limitations", breadcrumb: "Workspace / Research Scope" },
};

function renderReadinessIndicator(status: SystemStatusSnapshot) {
  if (status.loading) {
    return <StatusBadge tone="slate">Checking Backend</StatusBadge>;
  }
  if (status.errorMessage || !status.health) {
    return <StatusBadge tone="danger">Backend Unreachable</StatusBadge>;
  }
  if (status.readiness?.status === "ready") {
    return <StatusBadge tone="teal">API Live · DB Ready</StatusBadge>;
  }
  return <StatusBadge tone="amber">API Live · Persistence Not Ready</StatusBadge>;
}

export function AppShell({
  systemStatus,
  authenticatedUser,
  onSignOut,
  children,
}: {
  systemStatus: SystemStatusSnapshot;
  authenticatedUser?: AuthenticatedUserInfo | null;
  onSignOut?: () => void | Promise<void>;
  children: ReactNode;
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const location = useLocation();
  const routeInfo = ROUTE_TITLES[location.pathname] ?? {
    title: "Thrombosis Copilot",
    breadcrumb: "Workspace",
  };

  return (
    <div className="min-h-screen bg-[#F4F3EC] text-[#243638] lg:flex">
      {/* Desktop sidebar */}
      <aside
        aria-label="Primary navigation"
        className="hidden w-64 shrink-0 flex-col justify-between bg-[#173F46] text-[#FEFEFC] lg:flex"
      >
        <div>
          <div className="border-b border-[#FEFEFC]/15 px-5 py-5">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#FEFEFC]/10 border border-[#FEFEFC]/20">
                <FlaskConical className="h-4 w-4 text-[#DDEAE4]" aria-hidden="true" />
              </div>
              <div>
                <p className="text-sm font-semibold tracking-tight text-[#FEFEFC]">
                  Thrombosis Copilot
                </p>
                <p className="text-[11px] text-[#DDEAE4]/85">
                  ASH Topic 6 Research UI
                </p>
              </div>
            </div>
          </div>

          <nav className="space-y-1 px-3 py-4">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-[#FEFEFC]/15 text-[#FEFEFC] border-l-2 border-[#C77A60]"
                        : "text-[#DDEAE4] hover:bg-[#FEFEFC]/10 hover:text-[#FEFEFC]"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="space-y-3 border-t border-[#FEFEFC]/15 px-4 py-4 text-xs text-[#DDEAE4]">
          <div className="rounded-md border border-[#FEFEFC]/15 bg-[#102E33] px-3 py-2.5">
            <p className="font-semibold text-[#FEFEFC]">Backend Connection</p>
            <p className="mt-1 text-[11px] text-[#DDEAE4]/90">
              {systemStatus.loading
                ? "Probing /health and /ready..."
                : systemStatus.errorMessage
                  ? "Unavailable"
                  : systemStatus.readiness?.status === "ready"
                    ? `Connected (${systemStatus.health?.environment ?? "api"})`
                    : "Liveness ok; DB /ready degraded"}
            </p>
          </div>
          <p className="text-[11px] leading-relaxed text-[#DDEAE4]/85">
            Research prototype only. Synthetic cases only. Not for clinical care or autonomous prescribing.
          </p>
        </div>
      </aside>

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-20 border-b border-[#DCE2DC] bg-[#FEFEFC]">
          <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 lg:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
                aria-expanded={mobileMenuOpen}
                onClick={() => setMobileMenuOpen((prev) => !prev)}
                className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-[#C2CBC2] bg-[#FEFEFC] text-[#173F46] lg:hidden"
              >
                {mobileMenuOpen ? (
                  <X className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <Menu className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
              <div className="min-w-0">
                <p className="text-[11px] font-medium uppercase tracking-wider text-[#4F5F5D]">
                  {routeInfo.breadcrumb}
                </p>
                <h1 className="text-base font-semibold text-[#173F46] sm:truncate sm:text-lg">
                  {routeInfo.title}
                </h1>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {renderReadinessIndicator(systemStatus)}
              <StatusBadge tone="terracotta">Research Prototype Only</StatusBadge>
              {authenticatedUser ? (
                <StatusBadge tone="slate">
                  {authenticatedUser.username} ({authenticatedUser.role})
                </StatusBadge>
              ) : null}
              {onSignOut ? (
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => void onSignOut()}
                  className="px-2.5 py-1 text-xs"
                >
                  <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                  Sign Out
                </Button>
              ) : null}
            </div>
          </div>

          {/* Mobile navigation drawer */}
          {mobileMenuOpen ? (
            <nav
              aria-label="Mobile navigation"
              className="border-t border-[#DCE2DC] bg-[#173F46] px-3 py-3 lg:hidden"
            >
              <div className="space-y-1">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === "/"}
                      onClick={() => setMobileMenuOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium ${
                          isActive
                            ? "bg-[#FEFEFC]/15 text-[#FEFEFC]"
                            : "text-[#DDEAE4] hover:bg-[#FEFEFC]/10"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </div>
            </nav>
          ) : null}
        </header>

        {/* Main Workspace Container */}
        <main className="mx-auto w-full max-w-6xl flex-1 space-y-5 px-4 py-5 lg:px-6">
          <SafetyBanner compact />
          {children}
        </main>
      </div>
    </div>
  );
}
