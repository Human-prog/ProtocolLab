# ProtocolLab — Changelog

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
- `src/main.tsx`, `src/App.tsx` — app shell with UART config form + waveform viewer + decoding panel
- `src/__tests__/events.test.ts` — 5 frontend tests (event filtering, start/stop bit levels, timestamp ordering, frame validation)

### Tests — ALL PASSING
- Backend: 46/46 tests pass (`pytest -q`) covering decoding, frames, engine (determinism, baud/data/parity/stop configs, binary/hex payloads, mismatches), fault injection (original preserved, stop-bit-low, parity-error, reproducibility), diagnostics (stop-low, baud mismatch, parity mismatch, invalid config, required fields, no spurious diagnostics), and API integration (health, simulate valid/invalid, diagnose, fault preserves original)
- Frontend: 5/5 tests pass (`vitest run`)
- `tsc --noEmit` clean; `vite build` produces `frontend/dist/`

### Known Limitations
- UART stop bits: MVP acceptance = 1 and 2 stop bits; 1.5 parsed but excluded from acceptance criteria
- Diagnostics run server-side as single source of truth
- Engine stateless per request; SQLite only if persistence proves necessary
- Backend host (Python-compatible) not yet deployed; no production deploy without authorization
- Repository topology: ProtocolLab is not yet its own git repo (decision needed before first commit)

