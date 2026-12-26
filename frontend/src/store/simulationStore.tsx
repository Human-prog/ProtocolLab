import {
  createContext,
  useContext,
  useReducer,
  useCallback,
  useMemo,
  ReactNode,
} from "react";
import {
  api,
  type UartSimulateRequest,
  type UartSimulateResponse,
  type UartSideConfig,
  type DiagnosticResult,
} from "@/api/client";

const defaultSide = (label: string): UartSideConfig => ({
  label,
  baudRate: 9600,
  dataBits: 8,
  parity: "none",
  stopBits: 1,
});

interface SimulationState {
  // Config
  payload: string;
  baudRate: number;
  dataBits: 8 | 7 | 6 | 5;
  parity: "none" | "even" | "odd" | "mark" | "space";
  stopBits: 1 | 1.5 | 2;

  // Results
  simulation: UartSimulateResponse | null;
  appliedFault: { faultType: string; description: string } | null;
  diagnostics: DiagnosticResult[];
  error: string | null;
  loading: boolean;

  // Waveform UI
  zoom: number;
  scrollX: number;
  selectedEventId: string | null;
  playbackPosition: number | null;
  isPlaying: boolean;
  stepIndex: number;
}

type SimulationAction =
  | { type: "setPayload"; payload: string }
  | { type: "setBaudRate"; baudRate: number }
  | { type: "setDataBits"; dataBits: 8 | 7 | 6 | 5 }
  | { type: "setParity"; parity: "none" | "even" | "odd" | "mark" | "space" }
  | { type: "setStopBits"; stopBits: 1 | 1.5 | 2 }
  | { type: "setSimulation"; simulation: UartSimulateResponse }
  | { type: "setAppliedFault"; fault: { faultType: string; description: string } | null }
  | { type: "setDiagnostics"; diagnostics: DiagnosticResult[] }
  | { type: "setError"; error: string | null }
  | { type: "setLoading"; loading: boolean }
  | { type: "setZoom"; zoom: number }
  | { type: "setScrollX"; scrollX: number }
  | { type: "selectEvent"; id: string | null }
  | { type: "setPlaybackPosition"; t: number | null }
  | { type: "setIsPlaying"; v: boolean }
  | { type: "setStepIndex"; i: number }
  | { type: "reset" };

const initialState: SimulationState = {
  payload: "Hi",
  baudRate: 9600,
  dataBits: 8,
  parity: "none",
  stopBits: 1,
  simulation: null,
  appliedFault: null,
  diagnostics: [],
  error: null,
  loading: false,
  zoom: 200,
  scrollX: 0,
  selectedEventId: null,
  playbackPosition: null,
  isPlaying: false,
  stepIndex: 0,
};

function reducer(state: SimulationState, action: SimulationAction): SimulationState {
  switch (action.type) {
    case "setPayload": return { ...state, payload: action.payload };
    case "setBaudRate": return { ...state, baudRate: action.baudRate };
    case "setDataBits": return { ...state, dataBits: action.dataBits };
    case "setParity": return { ...state, parity: action.parity };
    case "setStopBits": return { ...state, stopBits: action.stopBits };
    case "setSimulation": return { ...state, simulation: action.simulation };
    case "setAppliedFault": return { ...state, appliedFault: action.fault };
    case "setDiagnostics": return { ...state, diagnostics: action.diagnostics };
    case "setError": return { ...state, error: action.error };
    case "setLoading": return { ...state, loading: action.loading };
    case "setZoom": return { ...state, zoom: action.zoom };
    case "setScrollX": return { ...state, scrollX: action.scrollX };
    case "selectEvent": return { ...state, selectedEventId: action.id };
    case "setPlaybackPosition": return { ...state, playbackPosition: action.t };
    case "setIsPlaying": return { ...state, isPlaying: action.v };
    case "setStepIndex": return { ...state, stepIndex: action.i };
    case "reset":
      return {
        ...state,
        simulation: null,
        appliedFault: null,
        diagnostics: [],
        error: null,
        selectedEventId: null,
        playbackPosition: null,
        stepIndex: 0,
      };
    default:
      return state;
  }
}

const SimulationContext = createContext<{
  state: SimulationState;
  dispatch: React.Dispatch<SimulationAction>;
} | null>(null);

export function SimulationProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  const setPayload = useCallback((v: string) => dispatch({ type: "setPayload", payload: v }), []);
  const setBaudRate = useCallback((v: number) => dispatch({ type: "setBaudRate", baudRate: v }), []);
  const setDataBits = useCallback((v: 8 | 7 | 6 | 5) => dispatch({ type: "setDataBits", dataBits: v }), []);
  const setParity = useCallback((v: "none" | "even" | "odd" | "mark" | "space") => dispatch({ type: "setParity", parity: v }), []);
  const setStopBits = useCallback((v: 1 | 1.5 | 2) => dispatch({ type: "setStopBits", stopBits: v }), []);

  const simulate = useCallback(async () => {
    dispatch({ type: "setLoading", loading: true });
    dispatch({ type: "setError", error: null });
    try {
      const body: UartSimulateRequest = {
        protocol: "uart",
        payload: state.payload,
        payloadFormat: "text",
        sender: defaultSide("TX"),
        receiver: defaultSide("RX"),
      };
      body.sender.baudRate = state.baudRate;
      body.sender.dataBits = state.dataBits;
      body.sender.parity = state.parity;
      body.sender.stopBits = state.stopBits;
      body.receiver.baudRate = state.baudRate;
      body.receiver.dataBits = state.dataBits;
      body.receiver.parity = state.parity;
      body.receiver.stopBits = state.stopBits;

      const result = await api.simulateUart(body);
      dispatch({ type: "setSimulation", simulation: result });
      dispatch({ type: "setAppliedFault", fault: null });
      dispatch({ type: "setDiagnostics", diagnostics: [] });
      dispatch({ type: "setStepIndex", i: 0 });
    } catch (err) {
      dispatch({ type: "setError", error: err instanceof Error ? err.message : "Simulation failed" });
    } finally {
      dispatch({ type: "setLoading", loading: false });
    }
  }, [state.payload, state.baudRate, state.dataBits, state.parity, state.stopBits]);

  const injectFault = useCallback(
    async (faultType: string, faultConfig: Record<string, unknown>) => {
      const sim = state.simulation;
      if (!sim) return;
      dispatch({ type: "setLoading", loading: true });
      try {
        const result = await api.injectFault({
          simulationId: sim.simulationId,
          faultType: faultType as any,
          faultConfig,
        });
        dispatch({ type: "setSimulation", simulation: result });
        dispatch({
          type: "setAppliedFault",
          fault: result.appliedFault
            ? { faultType: result.appliedFault.faultType, description: result.appliedFault.description ?? "" }
            : null,
        });
      } catch (err) {
        dispatch({ type: "setError", error: err instanceof Error ? err.message : "Fault injection failed" });
      } finally {
        dispatch({ type: "setLoading", loading: false });
      }
    },
    [state.simulation]
  );

  const diagnose = useCallback(async () => {
    const sim = state.simulation;
    if (!sim) return;
    try {
      const result = await api.diagnoseUart({
        simulationId: sim.simulationId,
        events: sim.events,
      });
      dispatch({ type: "setDiagnostics", diagnostics: result.diagnostics });
    } catch (err) {
      dispatch({ type: "setError", error: err instanceof Error ? err.message : "Diagnostics failed" });
    }
  }, [state.simulation]);

  const reset = useCallback(() => dispatch({ type: "reset" }), []);

  const setZoom = useCallback((v: number) => dispatch({ type: "setZoom", zoom: v }), []);
  const setScrollX = useCallback((v: number) => dispatch({ type: "setScrollX", scrollX: v }), []);
  const selectEvent = useCallback((id: string | null) => dispatch({ type: "selectEvent", id }), []);
  const setPlaybackPosition = useCallback((t: number | null) => dispatch({ type: "setPlaybackPosition", t }), []);
  const setIsPlaying = useCallback((v: boolean) => dispatch({ type: "setIsPlaying", v: v }), []);
  const setStepIndex = useCallback((i: number) => dispatch({ type: "setStepIndex", i: i }), []);

  const value = useMemo(
    () => ({
      state,
      dispatch,
      setPayload,
      setBaudRate,
      setDataBits,
      setParity,
      setStopBits,
      simulate,
      injectFault,
      diagnose,
      reset,
      setZoom,
      setScrollX,
      selectEvent,
      setPlaybackPosition,
      setIsPlaying,
      setStepIndex,
    }),
    [
      state,
      setPayload,
      setBaudRate,
      setDataBits,
      setParity,
      setStopBits,
      simulate,
      injectFault,
      diagnose,
      reset,
      setZoom,
      setScrollX,
      selectEvent,
      setPlaybackPosition,
      setIsPlaying,
      setStepIndex,
    ]
  );

  return <SimulationContext.Provider value={value}>{children}</SimulationContext.Provider>;
}

export function useSimulationStore() {
  const ctx = useContext(SimulationContext);
  if (!ctx) {
    throw new Error("useSimulationStore must be used within SimulationProvider");
  }
  // Merge state and actions into a single flat object for convenient destructuring.
  return { ...ctx.state, ...ctx };
}
