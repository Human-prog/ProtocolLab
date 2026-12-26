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
};

export type {
  HealthResponse,
  UartSimulateRequest,
  UartSimulateResponse,
  UartFaultRequest,
  UartDiagnoseRequest,
  UartDiagnoseResponse,
  SimulationEvent,
  UartFrame,
  DiagnosticResult,
  UartSideConfig,
  UartConfig,
} from "@/types/events";
