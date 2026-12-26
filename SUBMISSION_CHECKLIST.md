# ProtocolLab — Submission Checklist

SyntaxHacks 2026 submission deadline: January 17, 2027 at 5:00 PM ET.

## Before Submission

- [x] UART simulation engine complete and deterministic (61 backend tests pass)
- [x] UART backend tests pass
- [x] UART frontend tests pass
- [x] I²C simulation engine complete and deterministic (41 backend tests pass)
- [x] I²C backend tests pass
- [x] I²C frontend (config, waveform, decoding) integrated
- [x] SPI simulation engine complete and deterministic (33 backend tests pass)
- [x] SPI backend tests pass
- [x] SPI frontend (config, waveform, decoding) integrated
- [x] Waveform viewer renders real simulation events (UART + I²C + SPI)
- [x] Decoding panel shows original payload, bits, hex, ASCII (UART + I²C + SPI)
- [x] Diagnostic engine detects UART/I²C/SPI faults with evidence
- [x] Fault injection is explicit, reproducible, and resettable (UART + I²C + SPI)
- [x] Health endpoint returns 200
- [x] Frontend/backend communication works (UART + I²C + SPI)
- [x] Local development commands documented and working
- [x] Build process works (frontend + backend) — verified (`vite build`, `pytest`)
- [x] Test process works (pytest + frontend tests) — verified (147 backend + 12 frontend)
- [x] Deployment options documented (Cloudflare Pages + Python host)
- [x] All required project files present (see REQUIRED PROJECT FILES)
- [x] AI_DISCLOSURE.md accurate and complete
- [x] No hardcoded API keys or secrets
- [x] Security review: critical and high findings resolved — Security Check complete
- [x] Application is independently understandable, runnable, and demonstrable
- [x] Known limitations documented in CHANGELOG.md

## All Required Files

- [x] README.md
- [x] PROJECT_PLAN.md
- [x] TASKS.md
- [x] PRODUCT_SPEC.md
- [x] ARCHITECTURE.md
- [x] TECHNICAL_DECISIONS.md
- [x] API_CONTRACT.md
- [x] SIMULATION_ENGINE.md
- [x] PROTOCOL_SPECIFICATIONS.md
- [x] DIAGNOSTICS_DESIGN.md
- [x] TEST_STRATEGY.md
- [x] SECURITY_REVIEW.md
- [x] DEPLOYMENT.md
- [x] AI_DISCLOSURE.md
- [x] SUBMISSION_CHECKLIST.md
- [x] CHANGELOG.md

## Acceptance Gates

- [x] GATE-0: UART milestone accepted
- [x] GATE-1: I²C milestone accepted
- [x] GATE-2: SPI milestone — optional, complete
- [x] GATE-3: Submission ready (SyntaxHacks 2026 window, Jan 17 2027 5:00 PM ET)
