import { useSimulationStore } from "@/store/simulationStore";

const FAULTS = [
  { id: "stopBitLow", label: "Stop bit low", desc: "Drive stop bit(s) low", config: {} },
  { id: "parityError", label: "Parity error", desc: "Invert parity bit(s)", config: {} },
  { id: "dataBitCorrupt", label: "Data bit corrupt", desc: "Corrupt a specific data bit", config: { bitIndex: 0, frameIndex: 0 } },
  { id: "missingStopBit", label: "Missing stop bit", desc: "Remove stop bit(s)", config: {} },
  { id: "malformedFrame", label: "Malformed frame", desc: "Drop start bit → malformed", config: {} },
  { id: "baudMismatch", label: "Baud mismatch", desc: "Receiver baud ≠ sender baud", config: { receiverBaudRate: 19200 } },
  { id: "parityMismatch", label: "Parity mismatch", desc: "Receiver parity ≠ sender parity", config: { receiverParity: "even" } },
];

export function FaultInjectionPanel() {
  const {
    simulation,
    injectFault,
    appliedFault,
    reset,
    simulate,
    diagnose,
  } = useSimulationStore();

  if (!simulation) {
    return (
      <div className="panel text-xs text-neutral-500 text-center py-4">
        Run a simulation first to inject faults.
      </div>
    );
  }

  return (
    <div className="panel flex flex-col min-h-0">
      <h2 className="text-sm font-semibold text-neutral-200 mb-3">Fault Injection</h2>
      <p className="text-[10px] text-neutral-500 mb-4">
        Select a fault to see how the simulated transmission changes. The
        original experiment is preserved.
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 mb-4">
        {FAULTS.map((f) => (
          <button
            key={f.id}
            onClick={() => injectFault(f.id, f.config)}
            className="text-xs px-3 py-2 rounded border bg-neutral-800 border-neutral-700 text-neutral-400 text-left hover:bg-neutral-700 hover:text-neutral-200 transition-colors"
          >
            <div className="font-mono">{f.id}</div>
            <div className="font-semibold">{f.label}</div>
            <div className="text-neutral-500">{f.desc}</div>
          </button>
        ))}
      </div>

      {appliedFault && (
        <div className="mt-4 p-3 rounded border border-amber-500/30 bg-amber-500/10">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs border border-amber-500/30 text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded">
              FAULT APPLIED
            </span>
            <span className="font-mono text-xs text-neutral-400">{appliedFault.faultType}</span>
          </div>
          <p className="text-xs text-amber-300 mb-2">{appliedFault.description}</p>
          <div className="flex gap-2">
            <button
              onClick={() => {
                reset();
                simulate();
              }}
              className="text-xs text-accent-400 underline hover:text-accent-300"
            >
              Reset to original
            </button>
            <button
              onClick={diagnose}
              className="text-xs text-neutral-400 underline hover:text-neutral-300"
            >
              Run diagnostics
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
