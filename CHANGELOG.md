# ProtocolLab — Changelog

## [0.1.1] — 2026-12-26

### Fixed
- **Critical**: `/api/v1/uart/diagnose` now calls `diagnose_with_config()` so baud mismatch, parity mismatch, and invalid-config diagnostics fire via the API (previously only event-level rules ran). Added `test_diagnose_detects_baud_mismatch_via_api()` regression test.
- **Critical (superseded)**: Frontend diagnose API calls (`diagnoseUart`, `diagnoseI2c`) originally omitted the required `events` field, so Pydantic rejected every diagnose request with HTTP 400. They now omit it deliberately: the server diagnoses from its own stored record and ignores client `events` (contract 71-74). Regression: `test_diagnose_ignores_mismatched_client_events`.
- **Critical**: `diagnoseI2c` in API client was typed as `UartDiagnoseRequest` instead of `I2cDiagnoseRequest`. Added missing `I2cDiagnoseRequest`/`I2cDiagnoseResponse` types to `types/events.ts` and wired them through `client.ts`.
- **Superseded**: Frontend `StopBitsType` was widened to `1 | 1.5 | 2` to match the backend Pydantic model; reverted to `1 | 2` — the backend rejects 1.5 with 400 and the UI does not support it.
- `simulation.test.tsx` temporarily asserted `events` in diagnose call arguments; it now pins `{ simulationId }` only, so a re-added echo fails CI.
- **Decision 10**: unknown simulation id returns 404, wrong protocol 400; the diagnose path derives from the server's stored record and never trusts client-supplied `events` (`6476525`).

### Added
- Frontend: `payloadFormat` selector (text/ASCII/binary/hex) in ConfigPanel, wired through store to API request
- Frontend: auto-run diagnostics after every UART and I²C simulation (best-effort, non-blocking)
- Frontend: sender/receiver independent configuration — toggle "Configure receiver separately" in ConfigPanel with independent receiver baud/data-bits/parity/stop-bits
- Frontend: per-bit labels (D0, D1, …, P, S) on waveform time axis, derived from simulation events
- `TASKS.md`: T-002 marked DONE (TS interfaces complete)

### Tests
- Backend: 150/150 tests pass (`pytest -q`)
- Frontend: 12/12 tests pass (`vitest run`)
- `tsc --noEmit` clean; `vite build` succeeds

## [0.1.0] — 2026-12-25

### Added
- Project structure (backend + frontend + docs)
- All 15 required project documentation files (README, PROJECT_PLAN, TASKS, PRODUCT_SPEC, ARCHITECTURE, TECHNICAL_DECISIONS, API_CONTRACT, SIMULATION_ENGINE, PROTOCOL_SPECIFICATIONS, DIAGNOSTICS_DESIGN, TEST_STRATEGY, SECURITY_REVIEW, DEPLOYMENT, AI_DISCLOSURE, SUBMISSION_CHECKLIST, CHANGELOG)
- TASKS.md with P0/P1/P2 prioritization (Atlas-owned master ledger)

### Backend (Python / FastAPI / Pydantic / pytest) — IMPLEMENTED
- `app/main.py` — FastAPI app, CORS, health endpoint (`/health`, `/api/v1/health`), 400 validation-error handler
- `app/core/config.py` — env-driven settings (APP_NAME, APP_VERSION, API_HOST, API_PORT, CORS_ORIGINS, DEBUG)
- `app/schemas/events.py` — Pydantic v2 models with camelCase aliases matching the API contract: `SimulationEvent`, `UartConfig`, `UartSideConfig`, `UartSimulateRequest/Response`, `UartFrame`, `UartFaultRequest`, `DiagnosticResult`, `UartDiagnoseRequest/Response`, `HealthResponse`
- `app/api/routes.py` — `/api/v1/uart/simulate`, `/api/v1/uart/fault`, `/api/v1/uart/diagnose`; in-memory simulation store (original preserved on fault)
- `app/simulation/engine.py` — abstract `SimulationEngine` base interface
- `app/simulation/uart/engine.py` — deterministic UART engine: idle/start/data(LSB first)/parity/stop bits, per-bit timing, frame generation, decoded output (text/ascii/binary/hex), payload conversion
- `app/simulation/uart/decoding.py` — text↔bytes↔bits↔hex↔ascii conversion, parity compute/check, printable-ascii handling (non-printable → '.', never discarded)
- `app/simulation/uart/frames.py` — frame construction + validation (start low, stop high, parity, data-bit count)
- `app/faults/injector.py` — explicit, reproducible fault injection (baudMismatch, parityMismatch, parityError, stopBitLow, dataBitCorrupt, missingStopBit, malformedFrame); original never mutated
- `app/simulation/uart/diagnostics.py` — rule-based diagnostics (UART-BAUD-MISMATCH, UART-PARITY-MISMATCH, UART-INVALID-CONFIG, UART-STOP-LOW, UART-PARITY-ERROR, UART-MALFORMED) with severity, evidence, root cause, explanation, correction
- `backend/.env`, `requirements.txt` (fastapi, uvicorn, pydantic, pytest, python-dotenv, httpx)

### Frontend (React / TypeScript / Vite / Tailwind) — IMPLEMENTED
- `vite.config.ts`, `vitest.config.ts`, `tailwind.config.js`, `postcss.config.js`, `tsconfig.json`, `index.html`
- `src/index.css` — dark-first Tailwind base + component layer (panels, inputs, buttons, badges)
- `src/types/events.ts` — TypeScript interfaces mirroring Pydantic models (camelCase), completing the TS half of T-002
- `src/api/client.ts` — typed fetch-based API client (health, simulateUart, injectFault, diagnoseUart)
- `src/store/simulationStore.tsx` — React Context + useReducer store (no external state lib): config, simulate, injectFault, diagnose, reset, waveform UI (zoom/scroll/selection/playback)
- `src/main.tsx`, `src/App.tsx` — app shell with SimulationProvider
- `src/components/ConfigPanel.tsx` — UART config form (baud, data bits, parity, stop bits, payload)
- `src/components/WaveformViewer.tsx` — interactive SVG waveform: digital states, transitions, time axis, bit boundaries, zoom, pan, play/pause/step, selected-bit inspection
- `src/components/DecodingPanel.tsx` — original payload, hex, ASCII, binary, timing, per-frame validity
- `src/components/DiagnosticsPanel.tsx` — rule-based diagnostics with severity, evidence, root cause, correction
- `src/components/FaultInjectionPanel.tsx` — explicit fault scenarios, applied-fault display, reset to original
- `src/__tests__/events.test.ts` — 5 frontend tests (event filtering, start/stop bit levels, timestamp ordering, frame validation)
- `src/__tests__/simulation.test.tsx` — 7 store tests (simulate, fault injection, diagnostics, reset) + waveform event processing

### Tests — ALL PASSING
- Backend: 46/46 tests pass (`pytest -q`) covering decoding, frames, engine (determinism, baud/data/parity/stop configs, binary/hex payloads, mismatches), fault injection (original preserved, stop-bit-low, parity-error, reproducibility), diagnostics (stop-low, baud mismatch, parity mismatch, invalid config, required fields, no spurious diagnostics), and API integration (health, simulate valid/invalid, diagnose, fault preserves original)
- Frontend: 12/12 tests pass (`vitest run`)
- `tsc --noEmit` clean; `vite build` produces `frontend/dist/`

### I²C (P1) — IMPLEMENTED
- `backend/app/simulation/i2c/engine.py` — deterministic I²C engine: START/STOP conditions, 7-bit address + R/W, ACK/NACK, data bytes (MSB first), SDA/SCL dual-signal output, per-clock timing, transaction validation
- `backend/app/simulation/i2c/transactions.py` — transaction bit construction + validation (START/STOP present, address 7 bits, data byte counts)
- `backend/app/simulation/i2c/diagnostics.py` — rule-based I²C diagnostics (START-missing, STOP-missing, ADDR-NACK, DATA-NACK, invalid address, invalid frequency, transaction-invalid, SDA-stuck-low) with severity, evidence, root cause, correction
- `backend/app/api/routes.py` — `/api/v1/i2c/simulate`, `/api/v1/i2c/fault`, `/api/v1/i2c/diagnose` endpoints; unified simulation store keyed by protocol
- `backend/app/faults/injector.py` — extended to handle I²C faults (nackOnAddress, nackOnData, startMissing, stopMissing, addressNack, sdaStuckLow, sclStuckLow, glitchOnSda); original never mutated
- `backend/tests/test_i2c.py` — 31 tests (timing, transactions, engine, fault injection, diagnostics); all pass
- `backend/tests/test_api.py` — 7 new I²C API integration tests; all pass

### Frontend (I²C) — IMPLEMENTED
- `src/store/simulationStore.tsx` — extended with protocol selection (UART/I²C), I²C config fields, simulateI2c, diagnose branching by protocol
- `src/components/I2cConfigPanel.tsx` — I²C config form (clock frequency, slave address, direction, data bytes, bytes to read)
- `src/components/I2cWaveformViewer.tsx` — dual-trace SVG waveform (SCL + SDA), START/STOP, time axis, zoom, pan, play/pause/step, selected-bit inspection
- `src/components/I2cDecodingPanel.tsx` — direction, address (hex/binary), data (hex/ASCII/binary), timing, per-transaction validity
- `src/App.tsx` — protocol toggle (UART/I²C), conditional rendering of config/waveform/decoding panels
- `src/types/events.ts` — I²C TypeScript interfaces (camelCase) completing the API contract
- `src/api/client.ts` — simulateI2c, injectFaultI2c, diagnoseI2c methods

### Tests — ALL PASSING
- Backend: 107/107 tests pass (`pytest -q`) — UART (61 incl. edge cases), I²C (41 incl. edge cases), API (13), stop bits (5)
- Frontend: 12/12 tests pass (`vitest run`)
- `tsc --noEmit` clean; `vite build` produces `frontend/dist/`

### SPI (P2) — IMPLEMENTED
- `backend/app/simulation/spi/engine.py` — deterministic SPI engine: CPOL/CPHA modes (0-3), MSB/LSB bit order, MOSI/MISO full-duplex, chip select (active low), SCLK clock generation, per-clock timing, transaction validation
- `backend/app/simulation/spi/transactions.py` — transaction bit construction + validation (chip select asserted, MOSI bytes 8 bits each, MISO byte count)
- `backend/app/simulation/spi/diagnostics.py` — rule-based SPI diagnostics (CPOL mismatch, CPHA mismatch, bit order mismatch, CS glitch, MOSI/MISO/SCLK stuck-low, transaction-invalid) with severity, evidence, root cause, correction
- `backend/app/api/routes.py` — `/api/v1/spi/simulate`, `/api/v1/spi/fault`, `/api/v1/spi/diagnose` endpoints; unified simulation store keyed by protocol
- `backend/app/faults/injector.py` — extended to handle SPI faults (cpolMismatch, cphaMismatch, csGlitch, mosiStuckLow, misoStuckLow, sclkStuckLow, bitOrderMismatch, glitchOnMosi); original never mutated
- `backend/tests/test_spi.py` — 33 tests (timing, transactions, engine, all 4 SPI modes, fault injection, diagnostics); all pass
- `backend/tests/test_api.py` — 7 new SPI API integration tests; all pass

### Frontend (SPI) — IMPLEMENTED
- `src/store/simulationStore.tsx` — extended with protocol selection (UART/I²C/SPI), SPI config fields, simulateSPI, diagnose branching by protocol
- `src/components/SpiConfigPanel.tsx` — SPI config form (clock frequency, CPOL, CPHA, bit order, chip select, data bytes)
- `src/components/SpiWaveformViewer.tsx` — quad-trace SVG waveform (SCLK + MOSI + MISO + CS), time axis, zoom, pan, play/pause/step, selected-bit inspection
- `src/components/SpiDecodingPanel.tsx` — mode (0-3), CPOL/CPHA, bit order, MOSI/MISO (hex/ASCII/binary), timing, per-transaction validity
- `src/App.tsx` — protocol toggle (UART/I²C/SPI), conditional rendering of config/waveform/decoding panels
- `src/types/events.ts` — SPI TypeScript interfaces (camelCase) completing the API contract
- `src/api/client.ts` — simulateSpi, injectFaultSpi, diagnoseSpi methods

### Tests — ALL PASSING
- Backend: 147/147 tests pass (`pytest -q`) — UART (61), I²C (41), SPI (33), API (12), stop bits (5)
- Frontend: 12/12 tests pass (`vitest run`)
- `tsc --noEmit` clean; `vite build` produces `frontend/dist/`

### Known Limitations
- UART stop bits: MVP acceptance = 1 and 2 stop bits; 1.5 is rejected at the API boundary and is not supported
- Diagnostics run server-side as single source of truth
- Engine stateless per request; SQLite only if persistence proves necessary
- Backend host (Python-compatible) not yet deployed; no production deploy without authorization
- Repository topology: ProtocolLab is not yet its own git repo (decision needed before first commit)
- I²C clock stretching and multi-master arbitration not modeled (single-master, no clock stretching)
- SPI clock stretching, multi-master, and slave response modeling not implemented (single-master, simulated MISO echo)

