import { useSimulationStore } from "@/store/simulationStore";
import type { DiagnosticResult } from "@/api/client";

const severityClass: Record<string, string> = {
  confirmed: "border-l-4 border-red-500 bg-red-500/10",
  possible: "border-l-4 border-amber-500 bg-amber-500/10",
  warning: "border-l-4 border-blue-500 bg-blue-500/10",
  informational: "border-l-4 border-neutral-500 bg-neutral-500/10",
};

const severityBadge: Record<string, string> = {
  confirmed: "text-xs border border-red-500/30 text-red-400 bg-red-500/10",
  possible: "text-xs border border-amber-500/30 text-amber-400 bg-amber-500/10",
  warning: "text-xs border border-blue-500/30 text-blue-400 bg-blue-500/10",
  informational: "text-xs border border-neutral-500/30 text-neutral-400 bg-neutral-500/10",
};

export function DiagnosticsPanel() {
  const { diagnostics, diagnose, simulation } = useSimulationStore();

  return (
    <div className="panel flex flex-col min-h-0">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-neutral-200">Diagnostics</h2>
        <button
          onClick={diagnose}
          className="px-3 py-1 text-xs border border-neutral-600 rounded bg-neutral-800 text-neutral-300 hover:bg-neutral-700 hover:border-neutral-500 disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={!simulation}
        >
          Run diagnostics
        </button>
      </div>

      {diagnostics.length === 0 && simulation ? (
        <div className="text-xs text-neutral-500 text-center py-4">No issues detected.</div>
      ) : (
        <div className="overflow-y-auto max-h-[300px]">
          {diagnostics.map((d: DiagnosticResult, i: number) => (
            <div key={i} className={`p-3 rounded mb-3 ${severityClass[d.severity] ?? ""}`}>
              <div className="flex items-center gap-2 mb-1">
                <span className={`badge ${severityBadge[d.severity] ?? ""}`}>
                  {d.severity.toUpperCase()}
                </span>
                <span className="font-mono text-xs text-neutral-400">{d.diagnosticId}</span>
              </div>
              <p className="text-xs text-neutral-200 mb-1">{d.explanation}</p>
              <div className="grid grid-cols-2 gap-2 text-[10px]">
                <div>
                  <span className="text-neutral-500 block">Expected</span>
                  <span className="text-neutral-300">{d.expectedBehavior}</span>
                </div>
                <div>
                  <span className="text-neutral-500 block">Observed</span>
                  <span className="text-neutral-300">{d.observedBehavior}</span>
                </div>
                <div className="col-span-2">
                  <span className="text-neutral-500 block">Evidence</span>
                  <span className="text-neutral-400 break-all">{d.evidence.join("; ") || "—"}</span>
                </div>
                {d.rootCause && (
                  <div className="col-span-2">
                    <span className="text-neutral-500 block">Root cause</span>
                    <span className="text-neutral-300">{d.rootCause}</span>
                  </div>
                )}
                <div className="col-span-2">
                  <span className="text-neutral-500 block">Suggested correction</span>
                  <span className="text-accent-400">{d.suggestedCorrection}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
