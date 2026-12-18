import { useState } from "react";
import { Plus, X } from "lucide-react";
import type {
  ClinicalFieldMeta,
  FieldEntryState,
  FormTriState,
} from "../../lib/validation/caseSchema";
import { StatusBadge } from "../ui/Primitives";

function stateButtonLabel(state: FormTriState): string {
  switch (state) {
    case "known":
      return "Known";
    case "unknown":
      return "Unknown";
    case "not_applicable":
      return "Not Applicable";
    case "omitted":
      return "Omit (Optional)";
  }
}

export function TriStateFieldControl({
  meta,
  entry,
  error,
  onChange,
  conditionallyDisallowsNotApplicable = false,
}: {
  meta: ClinicalFieldMeta;
  entry: FieldEntryState;
  error?: string;
  onChange: (next: FieldEntryState) => void;
  conditionallyDisallowsNotApplicable?: boolean;
}) {
  const [medInput, setMedInput] = useState("");
  const baseId = `field-${meta.name}`;
  const errorId = `${baseId}-error`;
  const hintId = `${baseId}-hint`;

  const availableStates: FormTriState[] = meta.requiredInSchema
    ? meta.allowNotApplicable
      ? ["known", "unknown", "not_applicable"]
      : ["known", "unknown"]
    : meta.allowNotApplicable
      ? ["omitted", "known", "unknown", "not_applicable"]
      : ["omitted", "known", "unknown"];

  const handleStateChange = (nextState: FormTriState) => {
    if (nextState === entry.state) {
      return;
    }
    if (nextState !== "known") {
      onChange({ state: nextState, rawValue: "", listValues: [] });
      return;
    }
    onChange({
      state: "known",
      rawValue: entry.rawValue,
      listValues: entry.listValues,
    });
  };

  const handleAddMedication = () => {
    const trimmed = medInput.trim();
    if (!trimmed) {
      return;
    }
    if (!entry.listValues.includes(trimmed)) {
      onChange({
        ...entry,
        state: "known",
        listValues: [...entry.listValues, trimmed],
      });
    }
    setMedInput("");
  };

  return (
    <div
      className={`rounded-md border p-4 transition-colors ${
        error
          ? "border-[#C96B6B] bg-[#FBF0F0]/35"
          : entry.state === "unknown"
            ? "border-[#D49A42]/60 bg-[#FBF5E8]/30"
            : "border-[#DCE2DC] bg-[#FEFEFC]"
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            {entry.state === "known" ? (
              <label
                htmlFor={`${baseId}-input`}
                className="text-sm font-semibold text-[#173F46]"
              >
                {meta.label}
              </label>
            ) : (
              <span
                id={`${baseId}-label`}
                className="text-sm font-semibold text-[#173F46]"
              >
                {meta.label}
              </span>
            )}
            {meta.requiredInSchema ? (
              <StatusBadge tone="slate">Required</StatusBadge>
            ) : (
              <StatusBadge tone="neutral">Optional</StatusBadge>
            )}
            {meta.isCoreSafetyGate ? (
              <StatusBadge tone="amber">Core Safety Gate</StatusBadge>
            ) : null}
          </div>
          <p id={hintId} className="mt-1 text-xs text-[#4F5F5D]">
            {meta.hint}
          </p>
        </div>

        {/* Tri-state selector */}
        <div
          role="group"
          aria-label={`${meta.label} knowledge state`}
          className="flex flex-wrap gap-1 rounded-md border border-[#DCE2DC] bg-[#F4F3EC] p-1"
        >
          {availableStates.map((st) => {
            const active = entry.state === st;
            const disabled =
              st === "not_applicable" && conditionallyDisallowsNotApplicable;
            return (
              <button
                key={st}
                type="button"
                aria-pressed={active}
                disabled={disabled}
                onClick={() => handleStateChange(st)}
                className={`rounded px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed ${
                  active
                    ? st === "unknown"
                      ? "bg-[#7A510E] text-[#FEFEFC]"
                      : st === "not_applicable"
                        ? "bg-[#527D78] text-[#FEFEFC]"
                        : st === "known"
                          ? "bg-[#173F46] text-[#FEFEFC]"
                          : "bg-[#243638] text-[#FEFEFC]"
                    : "text-[#243638] hover:bg-[#FEFEFC]"
                }`}
              >
                {stateButtonLabel(st)}
              </button>
            );
          })}
        </div>
      </div>

      {/* Conditional value editor or explicit non-known indicator */}
      <div className="mt-3">
        {entry.state === "known" ? (
          meta.kind === "enum" ? (
            <select
              id={`${baseId}-input`}
              value={entry.rawValue}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? `${hintId} ${errorId}` : hintId}
              onChange={(e) =>
                onChange({ ...entry, state: "known", rawValue: e.target.value })
              }
              className="w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638] sm:max-w-md"
            >
              <option value="">Select an explicit value...</option>
              {(meta.options ?? []).map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          ) : meta.kind === "number" || meta.kind === "integer" ? (
            <div className="flex flex-wrap items-center gap-2">
              <input
                id={`${baseId}-input`}
                type="number"
                step={meta.kind === "integer" ? "1" : "any"}
                inputMode="decimal"
                value={entry.rawValue}
                aria-invalid={Boolean(error)}
                aria-describedby={error ? `${hintId} ${errorId}` : hintId}
                onChange={(e) =>
                  onChange({ ...entry, state: "known", rawValue: e.target.value })
                }
                placeholder={`Enter ${meta.label.toLowerCase()}`}
                className="w-48 rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm tabular-nums text-[#243638]"
              />
              {meta.unit ? (
                <span className="rounded border border-[#DCE2DC] bg-[#F4F3EC] px-2.5 py-1.5 text-xs font-medium text-[#243638]">
                  {meta.unit}
                </span>
              ) : null}
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <input
                  id={`${baseId}-input`}
                  type="text"
                  value={medInput}
                  aria-describedby={error ? `${hintId} ${errorId}` : hintId}
                  onChange={(e) => setMedInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      e.preventDefault();
                      handleAddMedication();
                    }
                  }}
                  placeholder="Synthetic medication name (e.g. synth_med_a)"
                  className="min-w-56 flex-1 rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638] sm:max-w-sm"
                />
                <button
                  type="button"
                  onClick={handleAddMedication}
                  className="inline-flex items-center gap-1 rounded-md border border-[#173F46] bg-[#173F46] px-3 py-2 text-xs font-medium text-[#FEFEFC] hover:bg-[#102E33] cursor-pointer"
                >
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                  Add Item
                </button>
              </div>
              {entry.listValues.length > 0 ? (
                <ul className="flex flex-wrap gap-1.5" aria-label="Entered concurrent medications">
                  {entry.listValues.map((item) => (
                    <li
                      key={item}
                      className="inline-flex items-center gap-1.5 rounded border border-[#99BDB5] bg-[#DDEAE4] px-2.5 py-1 text-xs font-medium text-[#173F46]"
                    >
                      <span>{item}</span>
                      <button
                        type="button"
                        aria-label={`Remove ${item}`}
                        onClick={() =>
                          onChange({
                            ...entry,
                            listValues: entry.listValues.filter((v) => v !== item),
                          })
                        }
                        className="rounded hover:bg-[#173F46]/15 cursor-pointer"
                      >
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-[#7A510E]">
                  No concurrent medications added yet (sending `[]` requires Medication List Completeness = &quot;Confirmed complete&quot;).
                </p>
              )}
            </div>
          )
        ) : entry.state === "unknown" ? (
          <p className="text-xs font-medium text-[#7A510E]">
            Recorded as explicit <code className="font-mono">unknown</code> — no normal or default clinical value is assumed.
          </p>
        ) : entry.state === "not_applicable" ? (
          <p className="text-xs font-medium text-[#527D78]">
            Recorded as explicit <code className="font-mono">not_applicable</code>.
          </p>
        ) : (
          <p className="text-xs text-[#4F5F5D]">
            Optional field omitted from request payload.
          </p>
        )}
      </div>

      {conditionallyDisallowsNotApplicable ? (
        <p className="mt-2 text-xs text-[#4F5F5D]">
          <code className="font-mono">not_applicable</code> is disabled under the currently selected diagnosis status.
        </p>
      ) : null}

      {error ? (
        <p id={errorId} role="alert" className="mt-2 text-xs font-medium text-[#8E2D2D]">
          {error}
        </p>
      ) : null}
    </div>
  );
}
