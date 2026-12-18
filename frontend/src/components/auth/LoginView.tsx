import { useState, type FormEvent } from "react";
import { FlaskConical, LockKeyhole } from "lucide-react";
import { SafetyBanner } from "../layout/SafetyBanner";
import { Button, ErrorState, Panel, SectionHeader, StatusBadge } from "../ui/Primitives";

export function LoginView({
  submitting,
  errorMessage,
  researchNotice,
  onSignIn,
}: {
  submitting: boolean;
  errorMessage: string | null;
  researchNotice?: string;
  onSignIn: (username: string, password: string) => Promise<boolean>;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) {
      return;
    }
    const ok = await onSignIn(username, password);
    if (ok) {
      setPassword("");
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F3EC] px-4 py-8 text-[#243638]">
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-md border border-[#173F46]/20 bg-[#173F46] text-[#FEFEFC]">
              <FlaskConical className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-lg font-semibold text-[#173F46]">
                Thrombosis Copilot
              </h1>
              <p className="text-xs text-[#4F5F5D]">
                ASH Topic 6 — Synthetic-Data Research Prototype Workspace
              </p>
            </div>
          </div>
          <StatusBadge tone="terracotta">Authorised Demo Access Only</StatusBadge>
        </div>

        <SafetyBanner researchNotice={researchNotice} />

        <Panel>
          <SectionHeader
            title="Sign In to Research Workspace"
            subtitle="Server-validated HttpOnly session required before submitting synthetic cases or inspecting audit records."
            action={
              <StatusBadge tone="slate">
                <LockKeyhole className="h-3.5 w-3.5" aria-hidden="true" />
                Protected Access
              </StatusBadge>
            }
          />
          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 p-5">
            {errorMessage ? (
              <ErrorState title="Authentication Required" message={errorMessage} />
            ) : null}

            <div>
              <label
                htmlFor="login-username"
                className="block text-xs font-semibold text-[#173F46]"
              >
                Operator Username
              </label>
              <input
                id="login-username"
                name="username"
                type="text"
                autoComplete="username"
                required
                value={username}
                disabled={submitting}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter provisioned demo username"
                className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638]"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-semibold text-[#173F46]"
              >
                Password
              </label>
              <input
                id="login-password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                disabled={submitting}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638]"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <p className="text-xs text-[#4F5F5D]">
                Public registration is disabled. Accounts are provisioned exclusively via
                backend CLI by an administrator.
              </p>
              <Button
                type="submit"
                variant="primary"
                disabled={submitting || !username.trim() || !password}
              >
                {submitting ? "Signing In..." : "Sign In"}
              </Button>
            </div>
          </form>
        </Panel>
      </div>
    </div>
  );
}
