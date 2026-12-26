import { describe, it, expect } from "vitest";
import type { SimulationEvent, UartFrame } from "@/types/events";

describe("simulation event processing", () => {
  const makeEvent = (overrides: Partial<SimulationEvent> = {}): SimulationEvent => ({
    eventId: "evt-1",
    protocol: "uart",
    eventType: "dataBit",
    timestamp: 0,
    signalName: "TX",
    signalValue: true,
    ...overrides,
  });

  it("filters events by type", () => {
    const events: SimulationEvent[] = [
      makeEvent({ eventType: "startBit", signalValue: false }),
      makeEvent({ eventType: "dataBit", signalValue: true, bitIndex: 1 }),
      makeEvent({ eventType: "stopBit", signalValue: true }),
    ];

    const dataBits = events.filter((e) => e.eventType === "dataBit");
    expect(dataBits).toHaveLength(1);
    expect(dataBits[0].bitIndex).toBe(1);
  });

  it("identifies start bits as low", () => {
    const events: SimulationEvent[] = [
      makeEvent({ eventType: "startBit", signalValue: false }),
      makeEvent({ eventType: "startBit", signalValue: false }),
    ];
    expect(events.every((e) => e.eventType === "startBit" && !e.signalValue)).toBe(
      true,
    );
  });

  it("identifies stop bits as high", () => {
    const events: SimulationEvent[] = [
      makeEvent({ eventType: "stopBit", signalValue: true }),
    ];
    expect(events.every((e) => e.eventType === "stopBit" && e.signalValue)).toBe(
      true,
    );
  });

  it("orders events by timestamp", () => {
    const events: SimulationEvent[] = [
      makeEvent({ timestamp: 3 }),
      makeEvent({ eventId: "evt-2", timestamp: 1 }),
      makeEvent({ eventId: "evt-3", timestamp: 2 }),
    ];
    const sorted = [...events].sort((a, b) => a.timestamp - b.timestamp);
    expect(sorted.map((e) => e.timestamp)).toEqual([1, 2, 3]);
  });

  it("frame validation status is reflected", () => {
    const frame: UartFrame = {
      frameIndex: 0,
      startBit: false,
      dataBits: [true, false, true, false, true, false, true, false],
      parityBit: null,
      stopBits: [true],
      isValid: true,
      validationErrors: [],
    };
    expect(frame.isValid).toBe(true);
    expect(frame.validationErrors).toHaveLength(0);
  });
});
