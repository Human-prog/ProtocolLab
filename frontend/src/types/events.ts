/**
 * TypeScript interfaces mirroring the Pydantic models in
 * backend/app/schemas/events.py. These define the API contract between
 * frontend and backend. Field names are camelCase to match JSON serialization.
 */

export type ParityType = "none" | "even" | "odd" | "mark" | "space";
export type StopBitsType = 1 | 2;
export type DataBitsType = 5 | 6 | 7 | 8;

export type DiagnosticSeverity =
  | "confirmed"
  | "possible"
  | "warning"
  | "informational";

export type FaultType =
  | "baudMismatch"
  | "parityMismatch"
  | "parityError"
  | "stopBitLow"
  | "dataBitCorrupt"
  | "missingStopBit"
  | "malformedFrame";

export interface SimulationEvent {
  eventId: string;
  protocol: string;
  eventType: string;
  timestamp: number; // simulated time in seconds
  signalName: string;
  signalValue: boolean;
  bitIndex?: number | null;
  dataValue?: string | null;
  expectedState?: string | null;
  actualState?: string | null;
  errorReference?: string | null;
}

export interface UartConfig {
  baudRate: number;
  dataBits: DataBitsType;
  parity: ParityType;
  stopBits: StopBitsType;
}

export interface UartSideConfig {
  label: string;
  baudRate: number;
  dataBits: DataBitsType;
  parity: ParityType;
  stopBits: StopBitsType;
}

export interface UartSimulateRequest {
  protocol: string;
  payload: string;
  payloadFormat: string;
  sender: UartSideConfig;
  receiver: UartSideConfig;
}

export interface UartFrame {
  frameIndex: number;
  startBit: boolean;
  dataBits: boolean[];
  parityBit: boolean | null;
  stopBits: boolean[];
  isValid: boolean;
  validationErrors: string[];
}

export interface UartSimulateResponse {
  simulationId: string;
  protocol: string;
  config: UartSimulateRequest;
  events: SimulationEvent[];
  frames: UartFrame[];
  decoded: {
    original: string;
    hex: string;
    ascii: string;
    binary: string;
    byteCount: number;
    payloadFormat: string;
  };
  timing: {
    bitDuration: number;
    baudRate: number;
    totalBits: number;
    totalDuration: number;
  };
  appliedFault: {
    faultType: string;
    faultConfig: Record<string, unknown>;
    description?: string;
  } | null;
}

export interface UartFaultRequest {
  simulationId: string;
  faultType: FaultType;
  faultConfig: Record<string, unknown>;
}

export interface DiagnosticResult {
  diagnosticId: string;
  severity: DiagnosticSeverity;
  protocol: string;
  affectedEventId?: string | null;
  expectedBehavior: string;
  observedBehavior: string;
  evidence: string[];
  rootCause?: string | null;
  explanation: string;
  suggestedCorrection: string;
}

export interface UartDiagnoseRequest {
  simulationId: string;
  events?: SimulationEvent[]; // accepted for compatibility, never used as evidence
}

export interface UartDiagnoseResponse {
  simulationId: string;
  diagnostics: DiagnosticResult[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

// ---------------------------------------------------------------------------
// I²C
// ---------------------------------------------------------------------------

export interface I2cConfig {
  clockFrequency: number;
  address: number;
  direction: "read" | "write";
  data_bytes: number[];
  num_bytes_to_read: number;
}

export interface I2cSimulateRequest {
  protocol: string;
  config: I2cConfig;
}

export interface I2cSimulateResponse {
  simulationId: string;
  protocol: string;
  config: I2cSimulateRequest;
  events: any[];
  transactions: any[];
  decoded: {
    direction: string;
    address: number;
    addressHex: string;
    addressBinary: string;
    readWrite: string;
    dataHex: string;
    dataAscii: string;
    dataBinary: string;
    byteCount: number;
  };
  timing: {
    clockFrequency: number;
    halfPeriod: number;
    clockPeriod: number;
    totalBits: number;
    totalDuration: number;
  };
  appliedFault: {
    faultType: string;
    faultConfig: Record<string, unknown>;
    description?: string;
  } | null;
}

export interface I2cFaultRequest {
  simulationId: string;
  faultType: string;
  faultConfig: Record<string, unknown>;
}

export interface I2cDiagnoseRequest {
  simulationId: string;
  events?: SimulationEvent[]; // accepted for compatibility, never used as evidence
}

export interface I2cDiagnoseResponse {
  simulationId: string;
  diagnostics: DiagnosticResult[];
}
