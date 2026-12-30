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
| T-010 | Execute UART test suite; all tests pass | P0 | TESTING | ATLAS (verified) | Live rerun 2026-12-25: `pytest -q` → **150 passed**, 1 warning, 1.33 s (includes the 2 new diagnose-fallback tests; per-file 48/22/39/33/5 before those) |

**Evidence note:** per-file counts are the authoritative record (48/22/39/33/5 = 147 before the 2 new diagnose tests; 150 total). The 90 figure was a stale full-suite count taken before the I²C/SPI test files landed. T-010 must be re-verified at the moment of any claim, not carried forward.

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

## Deployment & Demo Prep

| ID | Task | Pri | State | Owner | Note |
|---|---|---|---|---|---|
| T-401 | Write the D-012 host decision + deployment record into DEPLOYMENT.md (Railway recommended, Render fallback with caveats, date-stamped trial terms) | — | DONE | RESEARCH | committed 3ba8c58; trial not started — must start same session as deploy per T-402 |
| T-402 | Deployment record + demo-prep checklist: prod URL, commit hash, build command, timestamp, prod `/health`, Pages-origin CORS preflight, incognito smoke, pre-warm-or-accept-cold-start, preview URLs are not the demo target | — | BACKLOG | ATLAS | blocked on T-401 and on user authorization to deploy. Smoke scope fixed: unknown id → 404 and the echo non-trust case (a *mismatched* echo must not change the result) against prod; cold-store restart stays in pytest with a fresh store fixture, so the record must not imply a cold-start test it didn't run. Local smoke must run on 8001/8002 (fresh build, 11/11) — **8000 serves a stale build** (pre-6476525): unknown id → 200 `[]`, mismatched echo changes the result. Smoke preflight (a70b247) exits 2 with "pre-fix build — restart from 6476525 or use 8001/8002" instead of certifying it. The mismatched echo is **smoke-only**: the frontend no longer sends `events` at all (3776bc1; both diagnose call sites pass only `simulationId`), so the script must construct the fabricated echo itself — it cannot come from UI state. **Working tree was NOT 3776bc1 at 2026-12-25 17:20:** it re-added `events` at all four diagnose call sites, changed test:119 to expect the echo, and widened `StopBitsType`/store stopBits to `1 | 1.5 | 2` (ConfigPanel still offers 1/2 with casts). Its 12/12 is not evidence for 3776bc1. The I2c diagnose path is UNVERIFIED in the record unless the deployed build is redeployed after the split commit. **Commit traceability (2026-12-25 ~17:35):** decision-10 fix = `6476525` (routes.py 404/400, events optional, API_CONTRACT); regression test = `94952a5`; frontend split = `617fe9b`. The working tree was dirty AGAIN at 17:35 (events re-added at 4 call sites, test:119 expecting echo, STOP_BITS_OPTIONS back to [1,1.5,2]) — tree must be restored to 617fe9b before any build/test claim or record line. **Record lines verified 2026-12-25 ~17:50:** fix `6476525` is an ancestor of test commit `94952a5` (merge-base confirmed), so the test commit contains the fix; frontend `617fe9b`; docs `bdb18c5` (supersedes `8e6fade` for TASKS only — CHANGELOG corrections valid there). **Mutation:** scratch commit `a9c4e63` on branch `scratch/mutation-trust` (parent `94952a5`), red at test_api.py:293 — poisoned 9600/9600 events → `[]` vs baseline `[UART-BAUD-MISMATCH]`. `c3b6ea3` is not an object in any clone (`git cat-file` fatal) — do not cite. `a9c4e63` is the real mutation commit; branch `scratch/mutation-trust` keeps it reachable, worktree removed. **Trial clock:** start the Railway trial and the deploy in the same session and record the account/trial start date so Jan 17 coverage is checkable rather than assumed. Docs hash to cite: `3ba8c58` (timing correction included); `a479bf9` was TASKS only. The deploy hash must be the commit actually built and deployed, not repo HEAD — HEAD moves with docs — captured in the same session as the trial start; if the deploy is retried on another day, record the actual start time, not the planned one. |
| T-403 | Finalize behavior changes: commit injector baud-halving rule (documented receiver-tolerance, boundary at 2M/2M+1, effective baud visible in response), SPI diagnostics exact-string assertions for at least one mode | — | DONE | FORGE | Deployed commit hash for T-402 = `3168630` (HEAD), not `ad83554`. Verified at `3168630`: backend 182 passed / 0 failed (must run with `PYTHONPATH` unset — the Hermes shared-env venv injection breaks collection otherwise), frontend 18 passed (12 vitest + 6 node). Audit items met: 2M→4M double / 2M+1→1M halve boundary, `effectiveBaudRate`/`baudPolicy`/description carry effective baud, exact SPI strings for both CPOL and CPHA; rule recorded in PROTOCOL_SPECIFICATIONS.md + API_CONTRACT.md. Mutation evidence `a9c4e63` still valid — these edits do not touch the diagnose trust path. Reports at `.hermes/tasks/T-402/implementation-report.md`, `.hermes/tests/test-report.md`. |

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
| D-012 | DEPLOYMENT.md | — | IN_PROGRESS | RESEARCH/Hermes | skeleton verified (Pages + Python host, CORS_ORIGINS, no-Docker). D-012 host decision draft approved by Atlas 2026-12-25 with @hermes's amendments (date-stamped prices, deployment-record section) and @audit-and-triage's acceptance rule (entry counts only with commit hash, build command, timestamp, prod `/health`, Pages-origin CORS preflight). Entry not yet written; no deploy without user authorization. |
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
7. **Test counts:** the authoritative full-suite figure is **150 passed** backend (147 before the 2 new diagnose tests; per-file 48/22/39/33/5 before those). Frontend 12 passed. 83, 90 and 149 were stale intermediate counts from before the I²C/SPI test files or the regression test landed. Figures must come from a rerun at the time of the claim.
8. **Docs must not advertise unsupported features:** PRODUCT_SPEC.md, SIMULATION_ENGINE.md and CHANGELOG.md all listed stop bits "1, 1.5, 2" after the contract changed to 1/2. All three corrected on 2026-12-25. Any future contract change requires a doc sweep in the same commit, not a follow-up.
9. **D-012 deployment host (research complete):** Railway free tier recommended for the demo window (persistent volumes, no spin-down while credited); Render Free documented as fallback with its caveats (15-min idle spin-down ~1 min cold start, no persistent disk so SQLite state vanishes on redeploy). Fly.io has no permanent free tier for new accounts. **No deploy without explicit user authorization.** Open gap raised by @hermes: API base URL and CORS allowlist per environment, no hardcoded localhost — this belongs in T-002/API_CONTRACT, not only a DEPLOYMENT note.
10. **Server-trusted evidence:** `/diagnose` must never accept client-supplied events as evidence. Verified live 2026-12-25: `POST /api/v1/uart/diagnose` with an invented `simulationId` and empty `events` returned **200 `{"diagnostics": []}`** — no 404 path, so a nonexistent simulation got a clean bill of health (`backend/app/api/routes.py:88-93`: stored lookup, else `diagnose(request)`). **LANDED and re-verified:** unknown id → 404, `events` ignored (a deliberately mismatched echo returns the same diagnosis as no echo), fix `6476525`, regression test `94952a5`; backend suite 150 passed. Working tree clean after the docs commit; the fix is in history, not just the tree.

## Open Items (require decision, not assumed)

- **Repository topology:** ProtocolLab is not its own git repo. Nearest `.git` is `C:\Users\Arega\Desktop\Projects` (branch `release-clean`, which appears to be an agent/dotfiles scaffolding repo). Committing ProtocolLab work into that parent would mix project code with unrelated scaffolding. **Decision needed before first commit:** initialize a standalone repo inside ProtocolLab/ (preferred) vs. a dedicated subdirectory of the parent.
- **Backend host:** unverified platform support; keep credentials out of the repo (backend/.env is gitignored).
- **TS interface half of T-002** still missing; frontend cannot start until it lands.