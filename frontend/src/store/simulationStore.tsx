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
  type I2cSimulateRequest,
  type I2cSimulateResponse,
} from "@/api/client";

const defaultSide = (label: string): UartSideConfig => ({
  label,
  baudRate: 9600,
  dataBits: 8,
  parity: "none",
  stopBits: 1,
});

interface SimulationState {
  // Protocol selection
  protocol: "uart" | "i2c";

  // UART config
  payload: string;
  payloadFormat: "text" | "ascii" | "binary" | "hex";

  // Sender config
  baudRate: number;
  dataBits: 8 | 7 | 6 | 5;
  parity: "none" | "even" | "odd" | "mark" | "space";
  stopBits: 1 | 2;

  // Receiver config (independent when configured separately)
  configureReceiverSeparately: boolean;
  receiverBaudRate: number;
  receiverDataBits: 8 | 7 | 6 | 5;
  receiverParity: "none" | "even" | "odd" | "mark" | "space";
  receiverStopBits: 1 | 2;

  // I²C config
  i2cClockFrequency: number;
  i2cAddress: number;
  i2cDirection: "read" | "write";
  i2cDataBytes: number[];
  i2cNumBytesToRead: number;

  // Results
  simulation: UartSimulateResponse | I2cSimulateResponse | null;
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
  | { type: "setProtocol"; protocol: "uart" | "i2c" }
  | { type: "setPayload"; payload: string }
  | { type: "setPayloadFormat"; payloadFormat: "text" | "ascii" | "binary" | "hex" }
  | { type: "setBaudRate"; baudRate: number }
  | { type: "setDataBits"; dataBits: 8 | 7 | 6 | 5 }
  | { type: "setParity"; parity: "none" | "even" | "odd" | "mark" | "space" }
  | { type: "setStopBits"; stopBits: 1 | 2 }
  | { type: "setConfigureReceiverSeparately"; configure: boolean }
  | { type: "setReceiverBaudRate"; baudRate: number }
  | { type: "setReceiverDataBits"; dataBits: 8 | 7 | 6 | 5 }
  | { type: "setReceiverParity"; parity: "none" | "even" | "odd" | "mark" | "space" }
  | { type: "setReceiverStopBits"; stopBits: 1 | 2 }
  | { type: "setI2cClockFrequency"; clockFrequency: number }
  | { type: "setI2cAddress"; address: number }
  | { type: "setI2cDirection"; direction: "read" | "write" }
  | { type: "setI2cDataBytes"; dataBytes: number[] }
  | { type: "setI2cNumBytesToRead"; numBytesToRead: number }
  | { type: "setSimulation"; simulation: UartSimulateResponse | I2cSimulateResponse }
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
  protocol: "uart",
  payload: "Hi",
  payloadFormat: "text",
  baudRate: 9600,
  dataBits: 8,
  parity: "none",
  stopBits: 1,
  configureReceiverSeparately: false,
  receiverBaudRate: 9600,
  receiverDataBits: 8,
  receiverParity: "none",
  receiverStopBits: 1,
  i2cClockFrequency: 100_000,
  i2cAddress: 0x50,
  i2cDirection: "write",
  i2cDataBytes: [0x42],
  i2cNumBytesToRead: 1,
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
    case "setProtocol": return { ...state, protocol: action.protocol };
    case "setPayload": return { ...state, payload: action.payload };
    case "setPayloadFormat": return { ...state, payloadFormat: action.payloadFormat };
    case "setBaudRate": return { ...state, baudRate: action.baudRate };
    case "setDataBits": return { ...state, dataBits: action.dataBits };
    case "setParity": return { ...state, parity: action.parity };
    case "setStopBits": return { ...state, stopBits: action.stopBits };
    case "setI2cClockFrequency": return { ...state, i2cClockFrequency: action.clockFrequency };
    case "setI2cAddress": return { ...state, i2cAddress: action.address };
    case "setI2cDirection": return { ...state, i2cDirection: action.direction };
    case "setI2cDataBytes": return { ...state, i2cDataBytes: action.dataBytes };
    case "setI2cNumBytesToRead": return { ...state, i2cNumBytesToRead: action.numBytesToRead };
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

type StoreValue = SimulationState & {
  dispatch: React.Dispatch<SimulationAction>;
  setProtocol: (v: "uart" | "i2c") => void;
  setPayload: (v: string) => void;
  setPayloadFormat: (v: "text" | "ascii" | "binary" | "hex") => void;
  setBaudRate: (v: number) => void;
  setDataBits: (v: 8 | 7 | 6 | 5) => void;
  setParity: (v: "none" | "even" | "odd" | "mark" | "space") => void;
  setStopBits: (v: 1 | 2) => void;
  setConfigureReceiverSeparately: (v: boolean) => void;
  setReceiverBaudRate: (v: number) => void;
  setReceiverDataBits: (v: 8 | 7 | 6 | 5) => void;
  setReceiverParity: (v: "none" | "even" | "odd" | "mark" | "space") => void;
  setReceiverStopBits: (v: 1 | 2) => void;
  setI2cClockFrequency: (v: number) => void;
  setI2cAddress: (v: number) => void;
  setI2cDirection: (v: "read" | "write") => void;
  setI2cDataBytes: (v: number[]) => void;
  setI2cNumBytesToRead: (v: number) => void;
  simulate: () => Promise<void>;
  simulateI2c: () => Promise<void>;
  injectFault: (faultType: string, faultConfig: Record<string, unknown>) => Promise<void>;
  diagnose: () => Promise<void>;
  reset: () => void;
  setZoom: (v: number) => void;
  setScrollX: (v: number) => void;
  selectEvent: (id: string | null) => void;
  setPlaybackPosition: (t: number | null) => void;
  setIsPlaying: (v: boolean) => void;
  setStepIndex: (i: number) => void;
};

const SimulationContext = createContext<StoreValue | null>(null);

export function SimulationProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  const setProtocol = useCallback((v: "uart" | "i2c") => dispatch({ type: "setProtocol", protocol: v }), []);
  const setPayload = useCallback((v: string) => dispatch({ type: "setPayload", payload: v }), []);
  const setPayloadFormat = useCallback((v: "text" | "ascii" | "binary" | "hex") => dispatch({ type: "setPayloadFormat", payloadFormat: v }), []);
  const setBaudRate = useCallback((v: number) => dispatch({ type: "setBaudRate", baudRate: v }), []);
  const setDataBits = useCallback((v: 8 | 7 | 6 | 5) => dispatch({ type: "setDataBits", dataBits: v }), []);
  const setParity = useCallback((v: "none" | "even" | "odd" | "mark" | "space") => dispatch({ type: "setParity", parity: v }), []);
  const setStopBits = useCallback((v: 1 | 2) => dispatch({ type: "setStopBits", stopBits: v }), []);
  const setConfigureReceiverSeparately = useCallback((v: boolean) => dispatch({ type: "setConfigureReceiverSeparately", configure: v }), []);
  const setReceiverBaudRate = useCallback((v: number) => dispatch({ type: "setReceiverBaudRate", baudRate: v }), []);
  const setReceiverDataBits = useCallback((v: 8 | 7 | 6 | 5) => dispatch({ type: "setReceiverDataBits", dataBits: v }), []);
  const setReceiverParity = useCallback((v: "none" | "even" | "odd" | "mark" | "space") => dispatch({ type: "setReceiverParity", parity: v }), []);
  const setReceiverStopBits = useCallback((v: 1 | 2) => dispatch({ type: "setReceiverStopBits", stopBits: v }), []);
  const setI2cClockFrequency = useCallback((v: number) => dispatch({ type: "setI2cClockFrequency", clockFrequency: v }), []);
  const setI2cAddress = useCallback((v: number) => dispatch({ type: "setI2cAddress", address: v }), []);
  const setI2cDirection = useCallback((v: "read" | "write") => dispatch({ type: "setI2cDirection", direction: v }), []);
  const setI2cDataBytes = useCallback((v: number[]) => dispatch({ type: "setI2cDataBytes", dataBytes: v }), []);
  const setI2cNumBytesToRead = useCallback((v: number) => dispatch({ type: "setI2cNumBytesToRead", numBytesToRead: v }), []);

  const simulate = useCallback(async () => {
    dispatch({ type: "setLoading", loading: true });
    dispatch({ type: "setError", error: null });
    try {
      const body: UartSimulateRequest = {
        protocol: "uart",
        payload: state.payload,
        payloadFormat: state.payloadFormat,
        sender: defaultSide("TX"),
        receiver: defaultSide("RX"),
      };
      body.sender.baudRate = state.baudRate;
      body.sender.dataBits = state.dataBits;
      body.sender.parity = state.parity;
      body.sender.stopBits = state.stopBits;
      if (state.configureReceiverSeparately) {
        body.receiver.baudRate = state.receiverBaudRate;
        body.receiver.dataBits = state.receiverDataBits;
        body.receiver.parity = state.receiverParity;
        body.receiver.stopBits = state.receiverStopBits;
      } else {
        body.receiver.baudRate = state.baudRate;
        body.receiver.dataBits = state.dataBits;
        body.receiver.parity = state.parity;
        body.receiver.stopBits = state.stopBits;
      }

      const result = await api.simulateUart(body);
      dispatch({ type: "setSimulation", simulation: result });
      dispatch({ type: "setAppliedFault", fault: null });
      dispatch({ type: "setDiagnostics", diagnostics: [] });
      dispatch({ type: "setStepIndex", i: 0 });

      // Auto-run diagnostics after every simulation so the user immediately
      // sees evidence-backed findings (baud mismatch, parity mismatch, etc.).
      try {
        const diag = await api.diagnoseUart({
          simulationId: result.simulationId,
          events: result.events,
        });
        dispatch({ type: "setDiagnostics", diagnostics: diag.diagnostics });
      } catch {
        // Diagnostics are a best-effort enhancement; don't block the UI.
      }
    } catch (err) {
      dispatch({ type: "setError", error: err instanceof Error ? err.message : "Simulation failed" });
    } finally {
      dispatch({ type: "setLoading", loading: false });
    }
  }, [state.payload, state.payloadFormat, state.baudRate, state.dataBits, state.parity, state.stopBits, state.configureReceiverSeparately, state.receiverBaudRate, state.receiverDataBits, state.receiverParity, state.receiverStopBits]);

  const simulateI2c = useCallback(async () => {
    dispatch({ type: "setLoading", loading: true });
    dispatch({ type: "setError", error: null });
    try {
      const body: I2cSimulateRequest = {
        protocol: "i2c",
        config: {
          clockFrequency: state.i2cClockFrequency,
          address: state.i2cAddress,
          direction: state.i2cDirection,
          data_bytes: state.i2cDataBytes,
          num_bytes_to_read: state.i2cNumBytesToRead,
        },
      };
      const result = await api.simulateI2c(body);
      dispatch({ type: "setSimulation", simulation: result });
      dispatch({ type: "setAppliedFault", fault: null });
      dispatch({ type: "setDiagnostics", diagnostics: [] });
      dispatch({ type: "setStepIndex", i: 0 });

      // Auto-run diagnostics after every simulation
      try {
        const diag = await api.diagnoseI2c({
          simulationId: result.simulationId,
          events: result.events,
        });
        dispatch({ type: "setDiagnostics", diagnostics: diag.diagnostics });
      } catch {
        // Diagnostics are a best-effort enhancement; don't block the UI.
      }
    } catch (err) {
      dispatch({ type: "setError", error: err instanceof Error ? err.message : "Simulation failed" });
    } finally {
      dispatch({ type: "setLoading", loading: false });
    }
  }, [
    state.i2cClockFrequency,
    state.i2cAddress,
    state.i2cDirection,
    state.i2cDataBytes,
    state.i2cNumBytesToRead,
  ]);

  const injectFault = useCallback(
    async (faultType: string, faultConfig: Record<string, unknown>) => {
      const sim = state.simulation;
      if (!sim) return;
      dispatch({ type: "setLoading", loading: true });
      try {
        let result;
        if (sim.protocol === "i2c") {
          result = await api.injectFaultI2c({
            simulationId: sim.simulationId,
            faultType: faultType as any,
            faultConfig,
          });
        } else {
          result = await api.injectFault({
            simulationId: sim.simulationId,
            faultType: faultType as any,
            faultConfig,
          });
        }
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
      if (sim.protocol === "i2c") {
        const result = await api.diagnoseI2c({
          simulationId: sim.simulationId,
          events: sim.events,
        });
        dispatch({ type: "setDiagnostics", diagnostics: result.diagnostics });
      } else {
        const result = await api.diagnoseUart({
          simulationId: sim.simulationId,
          events: sim.events,
        });
        dispatch({ type: "setDiagnostics", diagnostics: result.diagnostics });
      }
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

  const value = useMemo<StoreValue>(
    () => ({
      ...state,
      dispatch,
      setProtocol,
      setPayload,
      setPayloadFormat,
      setBaudRate,
      setDataBits,
      setParity,
      setStopBits,
      setConfigureReceiverSeparately,
      setReceiverBaudRate,
      setReceiverDataBits,
      setReceiverParity,
      setReceiverStopBits,
      setI2cClockFrequency,
      setI2cAddress,
      setI2cDirection,
      setI2cDataBytes,
      setI2cNumBytesToRead,
      simulate,
      simulateI2c,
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
      dispatch,
      setProtocol,
      setPayload,
      setPayloadFormat,
      setBaudRate,
      setDataBits,
      setParity,
      setStopBits,
      setConfigureReceiverSeparately,
      setReceiverBaudRate,
      setReceiverDataBits,
      setReceiverParity,
      setReceiverStopBits,
      setI2cClockFrequency,
      setI2cAddress,
      setI2cDirection,
      setI2cDataBytes,
      setI2cNumBytesToRead,
      simulate,
      simulateI2c,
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
  return ctx;
}
