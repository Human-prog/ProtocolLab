import { SimulationProvider, useSimulationStore } from "@/store/simulationStore";
import { ConfigPanel } from "@/components/ConfigPanel";
import { I2cConfigPanel } from "@/components/I2cConfigPanel";
import { WaveformViewer } from "@/components/WaveformViewer";
import { I2cWaveformViewer } from "@/components/I2cWaveformViewer";
import { DecodingPanel } from "@/components/DecodingPanel";
import { I2cDecodingPanel } from "@/components/I2cDecodingPanel";
import { DiagnosticsPanel } from "@/components/DiagnosticsPanel";
import { FaultInjectionPanel } from "@/components/FaultInjectionPanel";

export default function App() {
  return (
    <SimulationProvider>
      <InnerApp />
    </SimulationProvider>
  );
}

function InnerApp() {
  const { protocol, setProtocol, simulation, loading } = useSimulationStore();

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-neutral-700 bg-neutral-800/50 backdrop-blur sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-12 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-accent-500"></div>
            <span className="font-semibold tracking-wide uppercase text-xs letter-spacing-wide">
              ProtocolLab
            </span>
          </div>
          <nav className="flex gap-4 text-xs text-neutral-400">
            <button
              onClick={() => setProtocol("uart")}
              className={`px-2 py-1 text-xs rounded border transition-colors ${
                protocol === "uart"
                  ? "bg-accent-600 text-white border-transparent"
                  : "bg-neutral-800 text-neutral-400 border-neutral-700 hover:bg-neutral-700"
              }`}
            >
              UART
            </button>
            <button
              onClick={() => setProtocol("i2c")}
              className={`px-2 py-1 text-xs rounded border transition-colors ${
                protocol === "i2c"
                  ? "bg-accent-600 text-white border-transparent"
                  : "bg-neutral-800 text-neutral-400 border-neutral-700 hover:bg-neutral-700"
              }`}
            >
              I²C
            </button>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: configuration & controls */}
        <section className="lg:col-span-4 grid gap-6">
          {protocol === "uart" ? <ConfigPanel /> : <I2cConfigPanel />}

          {simulation ? (
            <div className="grid gap-3">
              <FaultInjectionPanel />
              <DiagnosticsPanel />
            </div>
          ) : null}
        </section>

        {/* Right: waveform + decoding */}
        <section className="lg:col-span-8 grid grid-rows-1 lg:grid-rows-2 gap-6 min-h-[500px]">
          <div className="panel flex flex-col min-h-0">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-neutral-200">Waveform</h2>
              {simulation && (
                <span className="text-xs text-accent-400">
                  {protocol === "uart"
                    ? `${(simulation as any).frames.length} frame(s) · ${(simulation as any).timing.baudRate} baud`
                    : `${(simulation as any).transactions.length} transaction(s) · ${(simulation as any).timing.clockFrequency} Hz`}
                </span>
              )}
            </div>
            <div className="flex-1 min-h-0 relative overflow-auto">
              {simulation ? (
                protocol === "uart" ? (
                  <WaveformViewer events={simulation.events as any[]} />
                ) : (
                  <I2cWaveformViewer events={simulation.events as any[]} />
                )
              ) : (
                <div className="flex h-full flex-col items-center justify-center text-neutral-600">
                  <p>No simulation yet</p>
                  <p className="text-[10px]">
                    Configure and run a simulation to view the waveform.
                  </p>
                </div>
              )}
            </div>
          </div>

          <div className="lg:col-span-2 panel grid gap-4">
            <h2 className="text-sm font-semibold text-neutral-200">Decoding</h2>
            {simulation ? (
              protocol === "uart" ? (
                <DecodingPanel simulation={simulation as any} />
              ) : (
                <I2cDecodingPanel simulation={simulation as any} />
              )
            ) : (
              <p className="text-xs text-neutral-600">No decoded data.</p>
            )}
          </div>
        </section>
      </main>

      {loading && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
          <div className="flex flex-col items-center gap-3">
            <div className="w-8 h-8 border-4 border-accent-500 border-t-transparent rounded-full animate-spin"></div>
            <span className="text-sm text-neutral-300">Simulating…</span>
          </div>
        </div>
      )}
    </div>
  );
}
