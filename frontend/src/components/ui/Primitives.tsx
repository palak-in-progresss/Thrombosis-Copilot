import type { ButtonHTMLAttributes, ReactNode } from "react";
import { AlertCircle, ChevronDown, ChevronRight, Info, Loader2 } from "lucide-react";
import type { BadgeTone } from "../../lib/formatters/labels";

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: "border-[#C8D0CD] bg-[#F2F4F2] text-[#354647]",
  teal: "border-[#99BDB5] bg-[#DDEAE4] text-[#173F46]",
  amber: "border-[#D49A42] bg-[#FBF5E8] text-[#7A510E]",
  terracotta: "border-[#C77A60] bg-[#FAF0EC] text-[#8B3F28]",
  danger: "border-[#C96B6B] bg-[#FBF0F0] text-[#8E2D2D]",
  slate: "border-[#B8C4C2] bg-[#EEF2F1] text-[#243638]",
};

export function StatusBadge({
  tone = "neutral",
  children,
  mono,
}: {
  tone?: BadgeTone;
  children: ReactNode;
  mono?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]}`}
    >
      <span>{children}</span>
      {mono ? (
        <code className="font-mono text-[11px] opacity-80">{mono}</code>
      ) : null}
    </span>
  );
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "accent";

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-[#173F46] text-[#FEFEFC] border border-[#173F46] hover:bg-[#102E33] disabled:opacity-50",
  secondary:
    "bg-[#FEFEFC] text-[#243638] border border-[#C2CBC2] hover:bg-[#F4F3EC] disabled:opacity-50",
  ghost:
    "bg-transparent text-[#173F46] border border-transparent hover:bg-[#DDEAE4]/60 disabled:opacity-50",
  accent:
    "bg-[#B66449] text-[#FEFEFC] border border-[#B66449] hover:bg-[#9B4E34] disabled:opacity-50",
};

export function Button({
  variant = "secondary",
  className = "",
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
}) {
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-3.5 py-2 text-sm font-medium transition-colors cursor-pointer disabled:cursor-not-allowed ${BUTTON_VARIANTS[variant]} ${className}`}
    >
      {children}
    </button>
  );
}

export function Panel({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-lg border border-[#DCE2DC] bg-[#FEFEFC] shadow-[0_1px_2px_rgba(23,63,70,0.04)] ${className}`}
    >
      {children}
    </section>
  );
}

export function SectionHeader({
  title,
  subtitle,
  action,
  as = "h2",
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  as?: "h1" | "h2" | "h3";
}) {
  const Heading = as;
  const headingSize =
    as === "h1"
      ? "text-xl font-semibold tracking-tight text-[#173F46]"
      : as === "h2"
        ? "text-base font-semibold text-[#173F46]"
        : "text-sm font-semibold text-[#243638]";

  return (
    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#DCE2DC] px-5 py-3.5">
      <div className="min-w-0">
        <Heading className={headingSize}>{title}</Heading>
        {subtitle ? (
          <p className="mt-0.5 text-sm text-[#4F5F5D]">{subtitle}</p>
        ) : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}

export function MetadataRow({
  label,
  value,
  mono = false,
}: {
  label: string;
  value: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="grid grid-cols-1 gap-1 border-b border-[#DCE2DC]/70 py-2 last:border-b-0 sm:grid-cols-3 sm:gap-4">
      <dt className="text-xs font-medium text-[#4F5F5D]">{label}</dt>
      <dd
        className={`sm:col-span-2 text-sm text-[#243638] break-all ${
          mono ? "font-mono text-xs tabular-nums" : ""
        }`}
      >
        {value}
      </dd>
    </div>
  );
}

export function LoadingState({
  title,
  description,
}: {
  title: string;
  description?: string;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex items-start gap-3 rounded-lg border border-[#DCE2DC] bg-[#FEFEFC] p-5"
    >
      <Loader2 className="mt-0.5 h-5 w-5 shrink-0 animate-spin text-[#173F46]" aria-hidden="true" />
      <div>
        <p className="text-sm font-medium text-[#173F46]">{title}</p>
        {description ? (
          <p className="mt-1 text-sm text-[#4F5F5D]">{description}</p>
        ) : null}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-start gap-2 rounded-lg border border-dashed border-[#C2CBC2] bg-[#F4F3EC]/60 p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-[#243638]">
        <Info className="h-4 w-4 text-[#527D78]" aria-hidden="true" />
        <span>{title}</span>
      </div>
      <p className="text-sm text-[#4F5F5D]">{description}</p>
      {action ? <div className="mt-1">{action}</div> : null}
    </div>
  );
}

export function ErrorState({
  title,
  message,
  details,
  action,
}: {
  title: string;
  message: string;
  details?: string[];
  action?: ReactNode;
}) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-[#C96B6B] bg-[#FBF0F0] p-4 text-[#8E2D2D]"
    >
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-semibold">{title}</h3>
          <p className="mt-1 text-sm">{message}</p>
          {details && details.length > 0 ? (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">
              {details.map((item, idx) => (
                <li key={`${idx}-${item}`}>{item}</li>
              ))}
            </ul>
          ) : null}
          {action ? <div className="mt-3">{action}</div> : null}
        </div>
      </div>
    </div>
  );
}

export function ExpandableDetails({
  summary,
  defaultOpen = false,
  children,
}: {
  summary: string;
  defaultOpen?: boolean;
  children: ReactNode;
}) {
  return (
    <details
      open={defaultOpen}
      className="group rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50"
    >
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3.5 py-2.5 text-sm font-medium text-[#173F46] hover:bg-[#DDEAE4]/40">
        <ChevronRight
          className="h-4 w-4 shrink-0 transition-transform group-open:hidden"
          aria-hidden="true"
        />
        <ChevronDown
          className="hidden h-4 w-4 shrink-0 group-open:block"
          aria-hidden="true"
        />
        <span>{summary}</span>
      </summary>
      <div className="border-t border-[#DCE2DC] px-4 py-3">{children}</div>
    </details>
  );
}
