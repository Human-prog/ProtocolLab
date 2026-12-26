# ProtocolLab — Project Plan

## Mission

Build a browser-based digital communication simulation and debugging platform
with deterministic, evidence-backed debugging as its primary differentiator.

## Development Window

SyntaxHacks 2026: December 14, 2026 through January 17, 2027.
Submission deadline: January 17, 2027 at 5:00 PM ET.

## Implementation Priorities (strict order)

- **P0 — UART**: fully working before any I²C work begins.
- **P1 — I²C**: stable before SPI begins.
- **P2 — SPI**: optional; only if UART and I²C are complete and time permits.

If the deadline becomes tight, preserve a complete UART debugging experience
rather than delivering three incomplete protocol implementations.

## Milestones

| Milestone | Description | Gate |
|-----------|-------------|------|
| M1 | Project skeleton, health endpoint, frontend/backend communication | GATE-0 |
| M2 | UART simulation engine (config, frame gen, decode, validate) | GATE-0 |
| M3 | UART diagnostics + fault injection | GATE-0 |
| M4 | UART frontend (config, waveform, decoding, diagnostics, faults) | GATE-0 |
| M5 | UART test suite complete and passing | GATE-0 |
| M6 | I²C engine + frontend + tests (only after UART accepted) | GATE-1 |
| M7 | SPI engine + frontend + tests (optional) | GATE-2 |

## Deliverables

- Working UART simulation application (local, demonstrable)
- Structured simulation events (Pydantic + TypeScript)
- Interactive waveform viewer driven by real simulation events
- Rule-based diagnostic engine (no LLM-generated diagnoses)
- Controlled, reproducible fault injection
- Test suite (backend pytest + frontend)
- Deployment documentation (Cloudflare Pages frontend, Python-compatible backend host)

## Constraints

- Do not build a generic AI chatbot.
- Do not build a generic dashboard with protocol names attached.
- Do not introduce Docker, Rust, C++, or microservices without documented reason and approval.
- Do not hardcode API keys or expose secrets.
- All code, designs, and content created during the permitted event window.
