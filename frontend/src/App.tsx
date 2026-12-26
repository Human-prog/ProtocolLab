import { SimulationProvider, useSimulationStore } from "@/store/simulationStore";
import { ConfigPanel } from "@/components/ConfigPanel";
import { WaveformViewer } from "@/components/WaveformViewer";
import { DecodingPanel } from "@/components/DecodingPanel";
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
  const { state, loading } = useSimulationStore();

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
            <a href="#" className="text-accent-400 underline underline-offset-4">
              Simulator
            </a>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: configuration & controls */}
        <section className="lg:col-span-4 grid gap-6">
          <ConfigPanel />

          {state.simulation ? (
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
              {state.simulation && (
                <span className="text-xs text-accent-400">
                  {state.simulation.frames.length} frame(s) ·
                  {state.simulation.timing.baudRate} baud
                </span>
              )}
            </div>
            <div className="flex-1 min-h-0 relative overflow-auto">
              {state.simulation ? (
                <WaveformViewer events={state.simulation.events} />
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
            {state.simulation ? (
              <DecodingPanel simulation={state.simulation} />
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
