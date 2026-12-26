/**
 * Typed API client for ProtocolLab.
 * Proxies /api to the backend during development (see vite.config.ts).
 */

import type {
  HealthResponse,
  UartSimulateRequest,
  UartSimulateResponse,
  UartFaultRequest,
  UartDiagnoseRequest,
  UartDiagnoseResponse,
  I2cSimulateRequest,
  I2cSimulateResponse,
  I2cFaultRequest,
  I2cDiagnoseRequest,
  I2cDiagnoseResponse,
} from "@/types/events";

const API_BASE = "/api/v1";

async function request<T>(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(input, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API error ${res.status}: ${text}`);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  simulateUart: (body: UartSimulateRequest) =>
    request<UartSimulateResponse>(`${API_BASE}/uart/simulate`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  injectFault: (body: UartFaultRequest) =>
    request<UartSimulateResponse>(`${API_BASE}/uart/fault`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  diagnoseUart: (body: UartDiagnoseRequest) =>
    request<UartDiagnoseResponse>(`${API_BASE}/uart/diagnose`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  simulateI2c: (body: I2cSimulateRequest) =>
    request<I2cSimulateResponse>(`${API_BASE}/i2c/simulate`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  injectFaultI2c: (body: I2cFaultRequest) =>
    request<I2cSimulateResponse>(`${API_BASE}/i2c/fault`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  diagnoseI2c: (body: I2cDiagnoseRequest) =>
    request<I2cDiagnoseResponse>(`${API_BASE}/i2c/diagnose`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
};

export type {
  HealthResponse,
  UartSimulateRequest,
  UartSimulateResponse,
  UartFaultRequest,
  UartDiagnoseRequest,
  UartDiagnoseResponse,
  I2cSimulateRequest,
  I2cSimulateResponse,
  I2cConfig,
  I2cFaultRequest,
  I2cDiagnoseRequest,
  I2cDiagnoseResponse,
  SimulationEvent,
  UartFrame,
  DiagnosticResult,
  UartSideConfig,
  UartConfig,
} from "@/types/events";
