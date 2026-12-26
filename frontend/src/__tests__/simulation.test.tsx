import { describe, it, expect, vi, beforeEach } from "vitest";
import { ReactNode } from "react";

// Mock the API client before importing the store
vi.mock("@/api/client", () => ({
  api: {
    simulateUart: vi.fn(),
    injectFault: vi.fn(),
    diagnoseUart: vi.fn(),
  },
}));

import { renderHook, act } from "@testing-library/react";
import { SimulationProvider, useSimulationStore } from "@/store/simulationStore";
import { api } from "@/api/client";

const mockedSimulateUart = vi.mocked(api.simulateUart);
const mockedInjectFault = vi.mocked(api.injectFault);
const mockedDiagnoseUart = vi.mocked(api.diagnoseUart);

const fakeResponse: any = {
  simulationId: "sim-1",
  protocol: "uart",
  config: {
    protocol: "uart",
    payload: "A",
    payloadFormat: "text",
    sender: { label: "TX", baudRate: 9600, dataBits: 8, parity: "none", stopBits: 1 },
    receiver: { label: "RX", baudRate: 9600, dataBits: 8, parity: "none", stopBits: 1 },
  },
  events: [
    { eventId: "e1", protocol: "uart", eventType: "startBit", timestamp: 0, signalName: "TX", signalValue: false, bitIndex: 0 },
    { eventId: "e2", protocol: "uart", eventType: "dataBit", timestamp: 0.0001, signalName: "TX", signalValue: true, bitIndex: 1, dataValue: "1" },
    { eventId: "e3", protocol: "uart", eventType: "stopBit", timestamp: 0.0009, signalName: "TX", signalValue: true, bitIndex: 9 },
  ],
  frames: [{ frameIndex: 0, startBit: false, dataBits: [true], parityBit: null, stopBits: [true], isValid: true, validationErrors: [] }],
  decoded: { original: "A", hex: "41", ascii: "A", binary: "01000001", byteCount: 1, payloadFormat: "text" },
  timing: { bitDuration: 0.0001, baudRate: 9600, totalBits: 10, totalDuration: 0.001 },
  appliedFault: null,
};

function wrapper({ children }: { children: ReactNode }) {
  return <SimulationProvider>{children}</SimulationProvider>;
}

describe("simulation store", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("simulates and stores results", async () => {
    mockedSimulateUart.mockResolvedValue(fakeResponse);

    const { result } = renderHook(() => useSimulationStore(), { wrapper });

    await act(async () => {
      await result.current.simulate();
    });

    expect(mockedSimulateUart).toHaveBeenCalledTimes(1);
    expect(result.current.simulation?.simulationId).toBe("sim-1");
    expect(result.current.error).toBeNull();
  });

  it("injects a fault and records it", async () => {
    const faultyResponse = { ...fakeResponse, simulationId: "sim-2", appliedFault: { faultType: "stopBitLow", description: "Stop bit(s) driven low" } };
    mockedInjectFault.mockResolvedValue(faultyResponse);
    mockedSimulateUart.mockResolvedValue(fakeResponse);

    const { result } = renderHook(() => useSimulationStore(), { wrapper });

    await act(async () => {
      await result.current.simulate();
    });
    await act(async () => {
      await result.current.injectFault("stopBitLow", {});
    });

    expect(mockedInjectFault).toHaveBeenCalledWith({
      simulationId: "sim-1",
      faultType: "stopBitLow",
      faultConfig: {},
    });
    expect(result.current.appliedFault?.faultType).toBe("stopBitLow");
    expect(result.current.simulation?.simulationId).toBe("sim-2");
  });

  it("runs diagnostics", async () => {
    mockedDiagnoseUart.mockResolvedValue({
      simulationId: "sim-1",
      diagnostics: [
        {
          diagnosticId: "UART-STOP-LOW",
          severity: "confirmed",
          protocol: "uart",
          affectedEventId: "e3",
          expectedBehavior: "Stop bit must be high",
          observedBehavior: "Stop bit is low",
          evidence: ["Event e3: stopBit signalValue=false"],
          rootCause: "Line disturbance",
          explanation: "Stop bit was low",
          suggestedCorrection: "Check transmitter",
        },
      ],
    });
    mockedSimulateUart.mockResolvedValue(fakeResponse);

    const { result } = renderHook(() => useSimulationStore(), { wrapper });

    await act(async () => {
      await result.current.simulate();
    });
    await act(async () => {
      await result.current.diagnose();
    });

    expect(mockedDiagnoseUart).toHaveBeenCalledWith({
      simulationId: "sim-1",
      // events is no longer sent: the server diagnoses from its own record.
    });
    expect(result.current.diagnostics).toHaveLength(1);
    expect(result.current.diagnostics[0].diagnosticId).toBe("UART-STOP-LOW");
  });

  it("resets state", async () => {
    mockedSimulateUart.mockResolvedValue(fakeResponse);

    const { result } = renderHook(() => useSimulationStore(), { wrapper });

    await act(async () => {
      await result.current.simulate();
    });
    expect(result.current.simulation).not.toBeNull();

    act(() => {
      result.current.reset();
    });

    expect(result.current.simulation).toBeNull();
    expect(result.current.diagnostics).toHaveLength(0);
    expect(result.current.error).toBeNull();
  });
});

describe("waveform event processing", () => {
  it("filters events by type and identifies levels", () => {
    const events: any[] = [
      { eventType: "startBit", signalValue: false, bitIndex: 0 },
      { eventType: "startBit", signalValue: false, bitIndex: 10 },
      { eventType: "dataBit", signalValue: true, bitIndex: 1 },
      { eventType: "stopBit", signalValue: true, bitIndex: 9 },
    ];

    const startBits = events.filter((e) => e.eventType === "startBit");
    expect(startBits.every((e) => e.signalValue === false)).toBe(true);

    const stopBits = events.filter((e) => e.eventType === "stopBit");
    expect(stopBits.every((e) => e.signalValue === true)).toBe(true);

    const dataBits = events.filter((e) => e.eventType === "dataBit");
    expect(dataBits).toHaveLength(1);
  });

  it("orders events by timestamp", () => {
    const events: any[] = [
      { eventId: "a", timestamp: 3 },
      { eventId: "b", timestamp: 1 },
      { eventId: "c", timestamp: 2 },
    ];
    const sorted = [...events].sort((a, b) => a.timestamp - b.timestamp);
    expect(sorted.map((e) => e.eventId)).toEqual(["b", "c", "a"]);
  });

  it("derives selected-bit inspection info", () => {
    const events: any[] = [
      { eventId: "e1", eventType: "dataBit", signalName: "TX", signalValue: true, bitIndex: 1, timestamp: 0.0001, dataValue: "1" },
    ];
    const selected = events.find((e) => e.eventId === "e1");
    expect(selected.eventType).toBe("dataBit");
    expect(selected.signalValue).toBe(true);
    expect(selected.bitIndex).toBe(1);
    expect(selected.timestamp).toBe(0.0001);
    expect(selected.dataValue).toBe("1");
  });
});
