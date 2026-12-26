# ProtocolLab — API Contract

## Base

All API endpoints are under `/api/v1`.

## Health

`GET /health`
- Response: `{ "status": "ok", "service": "protocollab", "version": "0.1.0" }`

## UART — Simulate

`POST /api/v1/uart/simulate`

Request body:
```json
{
  "protocol": "uart",
  "baudRate": 9600,
  "dataBits": 8,
  "parity": "none",
  "stopBits": 1,
  "payload": "Hi",
  "payloadFormat": "text",
  "sender": { "label": "TX" },
  "receiver": { "label": "RX" }
}
```

Response:
```json
{
  "simulationId": "string",
  "protocol": "uart",
  "config": { ... echo of config ... },
  "events": [ { ... SimulationEvent ... } ],
  "frames": [ { ... UARTFrame ... } ],
  "decoded": { "original": "...", "hex": "...", "ascii": "...", "binary": "..." },
  "timing": { "bitDuration": 0.000104167, "totalDuration": 0.00104167 }
}
```

## UART — Fault Injection

`POST /api/v1/uart/fault`

Request body:
```json
{
  "simulationId": "string",
  "faultType": "baudMismatch",
  "faultConfig": { "receiverBaudRate": 19200 }
}
```

Response: same shape as simulate, with `appliedFault` recorded.

## UART — Diagnostics

`POST /api/v1/uart/diagnose`

Request body:
```json
{
  "simulationId": "string",
  "events": [ ... ]
}
```

Response:
```json
{
  "simulationId": "string",
  "diagnostics": [ { ... DiagnosticResult ... } ]
}
```

## SimulationEvent (shared Pydantic / TypeScript)

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| eventId | string | yes | |
| protocol | string | yes | "uart" |
| eventType | string | yes | e.g. "frameStart", "bit", "frameEnd", "parity", "stopBit" |
| timestamp | number | yes | simulated time in seconds |
| signalName | string | yes | e.g. "TX", "RX" |
| signalValue | boolean | yes | high/low |
| bitIndex | number | no | bit position within frame |
| dataValue | string | no | decoded value where applicable |
| expectedState | string | no | for diagnostics |
| actualState | string | no | for diagnostics |
| errorReference | string | no | links to a diagnostic |

## UARTFrame

| Field | Type | Required |
|-------|------|----------|
| frameIndex | number | yes |
| startBit | boolean | yes |
| dataBits | boolean[] | yes |
| parityBit | boolean \| null | yes |
| stopBits | boolean[] | yes |
| isValid | boolean | yes |
| validationErrors | string[] | yes |

## DiagnosticResult

| Field | Type | Required |
|-------|------|----------|
| diagnosticId | string | yes |
| severity | string | yes | "confirmed" \| "possible" \| "warning" \| "informational" |
| protocol | string | yes |
| affectedEventId | string | no |
| expectedBehavior | string | yes |
| observedBehavior | string | yes |
| evidence | string[] | yes |
| rootCause | string | no |
| explanation | string | yes |
| suggestedCorrection | string | yes |

## Error Responses

`400` — validation error (Pydantic). Body: `{ "detail": [...] }`
`404` — simulation not found.
`500` — internal error (no stack traces exposed).

## CORS

Configured to allow frontend origin in development; restrictive in production.
