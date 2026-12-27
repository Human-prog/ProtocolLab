# ProtocolLab — Deployment

## Frontend

- Platform: Cloudflare Pages (static site).
- Build: `npm run build` (Vite).
- Output: `frontend/dist`.
- Environment variables: `VITE_API_BASE_URL` (defaults to `/api` in production, `http://localhost:8000` in dev).

## Backend

- Platform: separate Python-compatible host (FastAPI / Uvicorn) — **not** Cloudflare Pages, which is static-only and cannot run Python.
- Runtime: Python 3.11+.
- Start: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- Environment variables: `API_HOST`, `API_PORT`, `CORS_ORIGINS` (explicit allowlist; no wildcard in production, no hardcoded localhost in production builds).

## Backend host decision (D-012)

Prices and trial terms are date-stamped — they change and must not harden into stale lore. Verified against vendor docs as of 2026-12-26.

### Recommended: Railway (free tier, hackathon demo window)

- One-time ~$5 trial credit (~30 days), then $0/mo + $1 usage credit; credit card required after the trial for paid use.
- Persistent volumes on all tiers (SQLite survives restarts).
- No idle spin-down while credited.
- Linux x86_64, compatible with Python 3.12 + FastAPI + Uvicorn.

**Timing risk:** the ~30-day trial has not been started yet; once it starts — same session as the deploy, per T-402 — it runs ~30 days from the actual start date. If it starts after mid-January the credit lapses before the 2027-01-17 submission and you're on the $5/mo path or Render.

### Fallback: Render Free ($0, with caveats)

- 750 free instance hours/month; spins down after 15 min idle (~1 min cold start).
- **No persistent disk** on free tier — SQLite vanishes on redeploy/restart.
- Acceptable for demo if documented: "data resets on idle; run locally for persistence."

### Not recommended: Fly.io

- No permanent free tier for new accounts — 2 hr / 7-day trial only, then pay-per-second (~$2/mo) + credit card required.

### Deployment split

Frontend on Cloudflare Pages; backend on Railway/Render. Frontend calls backend via `VITE_API_BASE_URL`; backend allowlists origins via `CORS_ORIGINS`. Engine is stateless per-request; SQLite persistence is optional (experiment storage only).

## Local Development

1. Backend: `cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload`
2. Frontend: `cd frontend && npm run dev`
3. Frontend proxies `/api` to `http://localhost:8000`.

## Deployment record (T-402)

Directive §11: a local build is not a deployment. An entry here counts only when it records all of the following:

- Frontend commit hash and backend commit hash
- Contract version/date each build was made against (e.g. `StopBitsType` tightened to `Literal[1, 2]` on 2026-12-26)
- Build commands for each host
- Separate deploy hash per host (Pages deploy and Railway deploy are separate builds)
- Timestamp of deploy
- `/health` response (200) from each host's production URL
- Pages-origin CORS preflight: Origin header tested, `Access-Control-Allow-Origin` value returned (literal vs reflected vs wildcard), positive case (allowed origin) and negative case (disallowed origin rejected), and which origin was tested — preview URLs are unpredictable and are **not** the demo target
- One end-to-end smoke from the built frontend against the production URL: known payload plus known fault, asserting a named diagnostic ID (e.g. `UART-BAUD-MISMATCH`, severity `confirmed`), plus a negative control (valid pair → `diagnostics: []`)
- Rerunnable smoke script: `backend/scripts/smoke_uart.py`, run against the production URL, output fields written straight into this record

Anything not captured stays **UNVERIFIED**.

## Demo-prep checklist

- Final smoke runs in an incognito window against the production URL (never localhost), including the Pages-origin CORS preflight; the result is written into the deployment record above.
- Pre-warm the backend before the demo, or accept the cold start; the Render free tier spins down after 15 min idle.
- Pages preview URLs are not the demo target — allowlist the production origin so a preview can't pass in testing and fail in front of judges.
- Record the Railway account/trial start date so Jan 17 coverage is checkable rather than assumed.

## Compatibility

- Verified: Windows (PowerShell), Node 26, Python 3.12.
- No Docker required.

## Authorization

- Do not publish production deployments, configure domains, expose secrets, or incur costs without explicit authorization.
