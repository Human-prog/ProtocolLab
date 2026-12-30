# ProtocolLab

A browser-based digital communication simulation and debugging platform.

ProtocolLab allows users to configure communication protocols, simulate digital
transmissions, inspect bit-level signals, view decoded data, examine timing,
introduce controlled faults, detect communication failures, understand why
failures occurred, correct configurations, run simulations again, and compare
results.

Its primary differentiator is deterministic, evidence-backed debugging.

## Status

- **UART, I²C, and SPI**: implemented in the standalone HTML workbench,
  with backend simulations, interactive waveforms, decoding, and fault controls.
- **Local demonstration**: run the backend and open `/workbench.html`.
- **Public demonstration**: deployment and anonymous access verification remain pending.
- Latest recorded backend verification in this development session: **181 tests passed**.
  Rerun the test commands below before the final submission.

## Who It Helps

ProtocolLab is designed for students learning embedded communication and people
practicing protocol debugging without physical hardware. It connects configuration,
timed signal events, decoded bytes, and diagnostic evidence in one workbench.

## Quick Demonstration

1. Open `/workbench.html` with the backend running.
2. Keep UART at 9600 baud, 8 data bits, no parity, and 1 stop bit.
3. Transmit `Hi`; inspect hexadecimal `48 69` and the waveform intervals.
4. Apply **Stop bit held low** and examine the diagnostic evidence.
5. Choose **Restore original** to return to the preserved capture.
6. Switch to I²C or SPI to explore their signal lanes and fault scenarios.

## Simulation Limits

This is a digital teaching simulator, not a physical logic analyzer. It does not
model analog voltage, electrical noise, or real connected devices. I²C reads and
SPI MISO use simulated zero-byte responses. Run IDs vary; signal behavior and
simulated timing repeat for the same inputs. Captures are stored in server memory
and disappear when the backend restarts. The React interface at `/` supports a
different feature set; use `/workbench.html` for the three-protocol demonstration.

## Technology Stack

Workbench: HTML, CSS, JavaScript, SVG, and the Web Animations API.
Additional frontend: React, TypeScript, Vite, and Tailwind CSS.
Backend: Python, FastAPI, Pydantic, pytest.
Storage: SQLite only if required for persistence.

## Project Structure

```
ProtocolLab/
  backend/        # Python FastAPI simulation engine and API
  frontend/       # React + TypeScript + Vite application
  *.md            # Project documentation (see REQUIRED PROJECT FILES)
```

## Getting Started

### Prerequisites

- Node.js (v18+) and npm
- Python 3.11+ and pip

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# or: source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Health endpoint: `GET /health`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend proxies API calls to `http://localhost:8000` during development.

### Standalone HTML workbench

The UART, I²C, and SPI workbench is authored in
`frontend/public/workbench.html`. With the backend running and the frontend
built, open `http://127.0.0.1:8000/workbench.html`. It includes time-scaled
multi-signal waveforms, keyboard event inspection, decoded output, and
protocol-specific fault injection with restoration of the original capture.

Run `npm run build` in `frontend/` after changes. Vite includes the HTML in
`frontend/dist/`, and the build synchronizes it to the backend's packaged
HTML entry point. The existing React app remains available at `/` in a
source checkout. The standalone file can also be opened directly while the
backend runs on port 8000.

The frontend test command includes standalone-workbench regression tests for
protocol routing, edited payloads, event timing, faults, reset, and validation.

### Tests

Backend:
```bash
cd backend
pytest
```

Frontend:
```bash
cd frontend
npm test
```

## SyntaxHacks 2026

Development window: December 14, 2026 through January 17, 2027.
Submission deadline: January 17, 2027 at 5:00 PM ET.

All newly written code, designs, and content created during the permitted event
window. External libraries and AI tools are disclosed in `AI_DISCLOSURE.md`.

## Required Project Files

README.md, PROJECT_PLAN.md, TASKS.md, PRODUCT_SPEC.md, ARCHITECTURE.md,
TECHNICAL_DECISIONS.md, API_CONTRACT.md, SIMULATION_ENGINE.md,
PROTOCOL_SPECIFICATIONS.md, DIAGNOSTICS_DESIGN.md, TEST_STRATEGY.md,
SECURITY_REVIEW.md, DEPLOYMENT.md, AI_DISCLOSURE.md, SUBMISSION_CHECKLIST.md,
CHANGELOG.md
