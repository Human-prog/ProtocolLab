# ProtocolLab — Technical Decisions

## Stack

- Frontend: React 18, TypeScript, Vite, Tailwind CSS, SVG waveform rendering.
- Backend: Python 3.12, FastAPI, Pydantic v2, pytest.
- Frontend testing: Vitest.
- Styling: Tailwind CSS (dark-first, engineering aesthetic).
- No Docker, Rust, C++, or microservices.

## UART Bit Order and Framing

- Bit order: LSB first (least significant bit transmitted first), consistent with common UART convention (8N1 baseline).
- Frame: idle (high) → start bit (low) → data bits (LSB first) → optional parity bit → stop bit(s) (high).
- Idle line state: high.
- Start bit: low.
- Stop bit: high.

## Baud Rate and Timing

- Bit duration = 1 / baud rate seconds.
- Simulated time advances in bit-duration increments.
- All timestamps are simulated time (not wall clock) for determinism.

## Payload Conversion

Supported conversions:
- Text ↔ ASCII bytes
- ASCII bytes ↔ binary bit arrays (LSB first per byte)
- Binary bit arrays ↔ hexadecimal
- Hexadecimal ↔ ASCII (where valid)
- Non-printable ASCII values are represented but not silently discarded.

## Event Model

Pydantic models (backend) and TypeScript interfaces (frontend) mirror each other
exactly. API contract is versioned and documented in API_CONTRACT.md.

## Fault Injection

Faults are explicit, recorded, and reproducible. The original configuration is
never mutated. A fault is applied as a transformation on a copy of the
configuration or frame, and the applied fault is stored alongside the result.

## Diagnostics

Rule-based only. No LLM-generated diagnoses. Each diagnostic rule produces:
diagnostic ID, severity, protocol, affected event, expected vs observed behavior,
evidence, root cause (when established), explanation, suggested correction.
Severity levels: confirmed, possible, warning, informational.

## Persistence

SQLite only if required for persistence. Initial version is in-memory / stateless
per simulation run.

## Deployment

- Frontend: Cloudflare Pages (static build).
- Backend: Python-compatible host (FastAPI/Uvicorn).
- Local dev: Vite dev server + Uvicorn with CORS.
