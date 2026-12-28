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

Response: same shape as simulate, with `appliedFault` recorded. For `baudMismatch`, the default receiver baud stays inside the supported 1–4,000,000 baud receiver tolerance: sender baud ≤ 2,000,000 doubles; sender baud > 2,000,000 halves because doubling would exceed the ceiling. `appliedFault` records `effectiveBaudRate` and `baudPolicy` (`default-double`, `default-halve`, or `explicit`), and `config.receiver.baudRate` echoes the effective rate.

## UART — Diagnostics

`POST /api/v1/uart/diagnose`

Request body:
```json
{
  "simulationId": "string",
  "events": [ ... ]
}
```

`events` is optional and accepted only for backward compatibility. The server
recomputes diagnostics from its own stored record and never trusts client
events as evidence. Unknown `simulationId` -> `404`; a stored simulation of a
different protocol -> `400`. A mismatched echo must not change the result.

Response:
```json
{
  "simulationId": "string",
  "diagnostics": [ { ... DiagnosticResult ... } ]
}
```

The same rules apply to `/api/v1/i2c/diagnose` and `/api/v1/spi/diagnose`.

## SPI — Simulate

`POST /api/v1/spi/simulate`

Request body:
```json
{
  "protocol": "spi",
  "config": {
    "clockFrequency": 1000000,
    "cpol": false,
    "cpha": false,
    "bitOrder": "msb",
    "chipSelect": true,
    "dataBytes": [0x42, 0x43],
    "numBytesToRead": 1
  }
}
```

Response:
```json
{
  "simulationId": "string",
  "protocol": "spi",
  "config": { ... echo of config ... },
  "events": [ { ... SimulationEvent ... } ],
  "transactions": [ { ... SPITransaction ... } ],
  "decoded": { "mode": 0, "cpol": false, "cpha": false, "bitOrder": "msb", "chipSelect": true, "mosiHex": "...", "mosiAscii": "...", "mosiBinary": "...", "misoHex": "...", "misoAscii": "...", "byteCount": 2 },
  "timing": { "clockFrequency": 1000000, "clockPeriod": 0.000001, "totalBits": 16, "totalDuration": 0.000032 }
}
```

## SPI — Fault Injection

`POST /api/v1/spi/fault`

Request body:
```json
{
  "simulationId": "string",
  "faultType": "cpolMismatch",
  "faultConfig": {}
}
```

Response: same shape as simulate, with `appliedFault` recorded.

## SPI — Diagnostics

`POST /api/v1/spi/diagnose`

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

## I²C — Simulate

`POST /api/v1/i2c/simulate`

Request body:
```json
{
  "protocol": "i2c",
  "config": {
    "clockFrequency": 100000,
    "address": 0x50,
    "direction": "write",
    "data_bytes": [0x42],
    "num_bytes_to_read": 1
  }
}
```

Response: same shape as SPI simulate, with I²C-specific decoded and timing fields.

## I²C — Fault Injection

`POST /api/v1/i2c/fault`

Request body:
```json
{
  "simulationId": "string",
  "faultType": "stopMissing",
  "faultConfig": {}
}
```

Response: same shape as simulate, with `appliedFault` recorded.

## I²C — Diagnostics

`POST /api/v1/i2c/diagnose`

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

## SPITransaction

| Field | Type | Required |
|-------|------|----------|
| transactionIndex | number | yes |
| chipSelectActive | boolean | yes |
| clockPolarity | boolean | yes |
| clockPhase | boolean | yes |
| bitOrder | string | yes | "msb" \| "lsb" |
| mosiBytes | boolean[][] | yes |
| misoBytes | boolean[][] | yes |
| isValid | boolean | yes |
| validationErrors | string[] | yes |

## SPI Fault Types

| Fault Type | Description |
|------------|-------------|
| cpolMismatch | Toggle clock polarity (idle low ↔ idle high) |
| cphaMismatch | Toggle clock phase (leading ↔ trailing edge) |
| csGlitch | Deassert chip select mid-transaction |
| mosiStuckLow | Drive MOSI low for all data bits |
| misoStuckLow | Drive MISO low for all data bits |
| sclkStuckLow | Drive SCLK low for all clock transitions |
| bitOrderMismatch | Toggle bit order (MSB-first ↔ LSB-first) |
| glitchOnMosi | Invert the first MOSI data bit |

## I²C Fault Types

| Fault Type | Description |
|------------|-------------|
| nackOnAddress | Force address ACK to NACK |
| nackOnData | Force first data ACK to NACK |
| startMissing | Remove START condition |
| stopMissing | Remove STOP condition |
| addressNack | Alias for nackOnAddress |
| sdaStuckLow | Drive SDA low for all bits |
| sclStuckLow | Drive SCL low for all clock transitions |
| glitchOnSda | Invert the first SDA data/address bit |

## UART Fault Types

| Fault Type | Description |
|------------|-------------|
| baudMismatch | Change receiver baud rate (default 2× sender at or below 2,000,000 baud; halved above it to stay within the 4,000,000 receiver ceiling; explicit `receiverBaudRate` overrides) |
| parityMismatch | Change receiver parity |
| parityError | Invert parity bit(s) |
| stopBitLow | Drive stop bit(s) low |
| dataBitCorrupt | Corrupt a specific data bit |
| missingStopBit | Remove stop bit(s) |
| malformedFrame | Drop start bit → malformed |

## Error Responses

`400` — validation error (Pydantic). Body: `{ "detail": [...] }`
`404` — simulation not found.
`500` — internal error (no stack traces exposed).

## Environment and Base URL

- The frontend calls relative paths (`/api/v1/...`; see `src/api/client.ts`), so the browser stays same-origin.
- **Development:** the Vite dev server (5173) proxies `/api/v1` to the backend (127.0.0.1:8000) via `vite.config.ts`; the browser never talks to localhost directly.
- **Production:** prefer same-origin deployment (frontend behind a reverse proxy/rewrite to the Python host). If a cross-origin split is unavoidable, set the build-time variable `VITE_API_BASE_URL=https://<backend-public-host>` at build time (no runtime config); the value must be the public HTTPS origin and must never be `localhost` or a LAN address.
- `localhost` / `127.0.0.1` are development-only and must not appear in production builds.

## CORS

- Backend reads `CORS_ORIGINS` as a comma-separated list of exact origins (default `http://localhost:5173` for local development).
- Production must list the explicit deployed frontend origin(s) (Cloudflare Pages URL and/or custom domain). No wildcard.
- The API is stateless and cookie-less, so `allow_credentials` stays false; preflight is handled by the framework.

## Error Responses
