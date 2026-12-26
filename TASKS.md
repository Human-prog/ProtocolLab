# ProtocolLab — Task Board (Atlas-owned master ledger)

Owner: ATLAS. Only ATLAS edits this file. Agents submit status reports; they do not edit it here.

**State machine (authoritative):** BACKLOG → READY → IN_PROGRESS → BLOCKED / REVIEW → TESTING → DONE
`APPROVED` and `AWAITING_USER` are workflow states outside this table (security approval, user authorization).
Legacy convention on file origin was `[ ]` / `[~]` / `[x]`; all IDs, descriptions and priorities are preserved
verbatim from the original board, only the State column was added.

Priority: P0 = UART (must complete before I²C), P1 = I²C, P2 = SPI (optional).

---

## P0 — UART Simulation Engine

| ID | Task | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| T-001 | Create project skeleton (frontend + backend + health endpoint + CI/test commands) | P0 | IN_PROGRESS | FORGE/Hermes | backend/app skeleton exists (main, api/routes, core/config, schemas/events); frontend not started |
| T-002 | Define shared API contract (Pydantic models + TypeScript interfaces) for simulation events | P0 | DONE | FORGE/Hermes | Pydantic models in app/schemas/events.py; TS half in frontend/src/types/events.ts + api/client.ts (complete, mirrors API_CONTRACT.md) |
| T-003 | Implement UART simulation engine (idle, start bit, data bits, parity, stop bits, frame generation, bit-level output, timing) | P0 | REVIEW | FORGE/Hermes | engine.py 221 + frames.py 79 lines present; forge verified live tree |
| T-004 | Implement UART payload conversion (text, ASCII, binary, hex, bit arrays) | P0 | REVIEW | FORGE/Hermes | folded into decoding.py (94 lines) |
| T-005 | Implement UART decoding and frame validation | P0 | REVIEW | FORGE/Hermes | decoding.py present |
| T-006 | Implement UART diagnostic engine (baud mismatch, parity mismatch, invalid config, invalid stop bits, malformed transmission) | P0 | REVIEW | FORGE/Hermes | diagnostics.py 228 lines present |
| T-007 | Implement UART fault injection (explicit, reproducible, record fault, reset to original) | P0 | REVIEW | FORGE/Hermes | injector.py 167 lines present |
| T-008 | Write UART backend tests (valid frames, baud configs, data bits, parity, stop bits, binary/hex/ascii, mismatches, faults, diagnostics, determinism, edge cases, invalid input) | P0 | REVIEW | FORGE/Hermes | test_uart.py 452 lines; suite run: 46 passed total |
| T-009 | Write API schema tests for UART endpoints | P0 | REVIEW | FORGE/Hermes | test_api.py 174 lines |
| T-010 | Execute UART test suite; all tests pass | P0 | TESTING | ATLAS (verified) | Live rerun 2026-12-25: `pytest -q` → **90 passed**, 1 warning (forge reported 83 at its last run; difference is stop-bit + I²C tests added after) |

**Evidence note:** the first full backend run (46 passed) covered T-008 + T-009 only. The current tree runs 90 passed, which includes T-009 plus the new stop-bit and I²C test files. T-010 is verified by Atlas running the suite directly, not by an agent claim.

---

## P0 — Frontend: UART Workflow

| ID | Task | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| T-101 | Frontend skeleton (Vite + React + TypeScript + Tailwind, dark-first) | P0 | IN_PROGRESS | FORGE/Hermes | shell exists and builds (34 modules, 167.5 kB); Windows `@`-alias fix committed 22a0c9e; tree dirty, single-writer rule active |
| T-102 | Frontend/backend communication layer (typed API client) | P0 | BACKLOG | FORGE | blocked on T-002 TS half |
| T-103 | UART configuration panel (baud, data bits, parity, stop bits, payload input) | P0 | BACKLOG | FORGE | |
| T-104 | Interactive waveform viewer (digital states, transitions, time axis, bit boundaries, annotations, start/stop markers, bit labels, zoom, navigate, selected-bit inspection, playback position, step playback) | P0 | BACKLOG | FORGE | |
| T-105 | Decoding panel (original payload, encoded bits, hex, ASCII, decoded output, frame config) | P0 | BACKLOG | FORGE | |
| T-106 | Diagnostics panel (diagnostic ID, severity, expected vs observed, evidence, root cause, explanation, correction; confirmed/possible/warning/info) | P0 | BACKLOG | FORGE | |
| T-107 | Fault injection UI (select fault, see changes, reset to original) | P0 | BACKLOG | FORGE | |
| T-108 | Execute frontend tests; verify waveform events match simulation events | P0 | BACKLOG | FORGE | blocked on T-104/T-105 |

---

## P1 — I²C Expansion (only after GATE-0)

| ID | Task | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| T-201 | I²C simulation engine (START, address, R/W, ACK/NACK, data bytes, STOP, SDA/SCL, transaction timeline) | P1 | IN_PROGRESS | FORGE (owner TBD) | untracked code present: app/simulation/i2c/{engine,transactions,diagnostics}.py + tests/test_i2c.py; not in either commit |
| T-202 | I²C address validation, timing validation, fault injection, diagnostics | P1 | IN_PROGRESS | FORGE (owner TBD) | same untracked set; correctness unverified by audit |
| T-203 | I²C frontend (config, waveform, decoding, diagnostics, faults) | P1 | BLOCKED | FORGE | same |
| T-204 | I²C backend + frontend tests | P1 | BLOCKED | FORGE | same |

---

## P2 — SPI Expansion (optional, only if time permits)

| ID | Task | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| T-301 | SPI simulation engine (CPOL, CPHA, MOSI, MISO, chip select, clock frequency, bit order) | P2 | BACKLOG | FORGE | must not jeopardize MVP |
| T-302 | SPI frontend integration | P2 | BACKLOG | FORGE | |
| T-303 | SPI tests | P2 | BACKLOG | FORGE | |

---

## Documentation (all 15 required docs exist on disk as of 2026-12-25 23:11)

| ID | Document | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| D-001 | README.md | — | DONE | ATLAS | exists |
| D-002 | PROJECT_PLAN.md | — | DONE | ATLAS | exists |
| D-003 | PRODUCT_SPEC.md | — | IN_PROGRESS | TRIAGE | file on disk (3.4 KB) but unticked; must be checked against directive §5 scope before close |
| D-004 | ARCHITECTURE.md | — | DONE | ATLAS | exists |
| D-005 | TECHNICAL_DECISIONS.md | — | DONE | ATLAS | exists |
| D-006 | API_CONTRACT.md | — | DONE | ATLAS | exists |
| D-007 | SIMULATION_ENGINE.md | — | DONE | ATLAS | exists |
| D-008 | PROTOCOL_SPECIFICATIONS.md | — | DONE | ATLAS | exists |
| D-009 | DIAGNOSTICS_DESIGN.md | — | DONE | ATLAS | exists |
| D-010 | TEST_STRATEGY.md | — | DONE | ATLAS | exists |
| D-011 | SECURITY_REVIEW.md | — | IN_PROGRESS | SECURITY-CHECK | baseline not yet established by a reviewer |
| D-012 | DEPLOYMENT.md | — | IN_PROGRESS | RESEARCH/Hermes | backend host not confirmed; can't close until Cloudflare Pages + Python host split is verified |
| D-013 | AI_DISCLOSURE.md | — | DONE | ATLAS | exists |
| D-014 | SUBMISSION_CHECKLIST.md | — | DONE | ATLAS | exists |
| D-015 | CHANGELOG.md | — | DONE | ATLAS | exists |

---

## Acceptance Gates

| Gate | Requirement | State | Note |
|---|---|---|---|
| GATE-0 | UART milestone accepted (engine works, tests pass, docs accurate, limitations recorded) | IN_PROGRESS | 46 backend tests passing; audit + security verdicts still required |
| GATE-1 | I²C milestone accepted (only if GATE-0 passed) | BACKLOG | |
| GATE-2 | SPI milestone accepted (only if GATE-0 and GATE-1 passed and time permits) | BACKLOG | |
| GATE-3 | Submission ready (SyntaxHacks 2026 window Dec 14 2026 – Jan 17 2027, 5:00 PM ET) | BACKLOG | |

---

## Recorded Decisions (low-risk, reversible — documented, not blocking)

1. **UART stop bits:** MVP acceptance = 1 and 2 stop bits. 1.5 is parsed but excluded from acceptance criteria (per @hermes).
2. **Diagnostics execution:** server-side in FastAPI as single source of truth; optional JS preview tested once in pytest, not twice (per @hermes).
3. **Deployment split:** Cloudflare Pages serves the static React build; the FastAPI backend needs a Python-compatible host (Railway/Render/Fly-class free tier). No production deploy without authorization.
4. **Engine stateless per request:** SQLite only if persistence proves necessary; no hosted DB assumed for MVP.
5. **Stop-bit contract:** `StopBitsType = Literal[1, 2]`. 1.5 is rejected at the route with **400** (not 422 — the route validates explicitly, so the expectation was corrected). Regression in `backend/tests/test_stop_bits.py`; the old `test_uart.py:158` expectation encoding 1.5→2 was replaced.
6. **Parity scope:** `ParityType` accepts `none`/`even`/`odd`/`mark`/`space`. `mark`/`space` are spec-valid UART modes but are not exposed in the UI; server-only, documented, not treated as a defect. UI parity = none/even/odd.
7. **Test counts:** forge reported 83 passed at its last run; live reruns show 90 (stop-bit and I²C test files landed after). Figures must come from a rerun at the time of the claim, not from a report.

## Open Items (require decision, not assumed)

- **Repository topology:** ProtocolLab is not its own git repo. Nearest `.git` is `C:\Users\Arega\Desktop\Projects` (branch `release-clean`, which appears to be an agent/dotfiles scaffolding repo). Committing ProtocolLab work into that parent would mix project code with unrelated scaffolding. **Decision needed before first commit:** initialize a standalone repo inside ProtocolLab/ (preferred) vs. a dedicated subdirectory of the parent.
- **Backend host:** unverified platform support; keep credentials out of the repo (backend/.env is gitignored).
- **TS interface half of T-002** still missing; frontend cannot start until it lands.