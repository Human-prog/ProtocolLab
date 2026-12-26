# ProtocolLab — Deployment

## Frontend

- Platform: Cloudflare Pages (static site).
- Build: `npm run build` (Vite).
- Output: `frontend/dist`.
- Environment variables: `VITE_API_BASE_URL` (defaults to `/api` in production, `http://localhost:8000` in dev).

## Backend

- Platform: Python-compatible host (FastAPI / Uvicorn).
- Runtime: Python 3.11+.
- Start: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- Environment variables: `API_HOST`, `API_PORT`, `CORS_ORIGINS`.

## Local Development

1. Backend: `cd backend && .venv\Scripts\activate && uvicorn app.main:app --reload`
2. Frontend: `cd frontend && npm run dev`
3. Frontend proxies `/api` to `http://localhost:8000`.

## Compatibility

- Verified: Windows (PowerShell), Node 26, Python 3.12.
- No Docker required.

## Authorization

- Do not publish production deployments, configure domains, expose secrets, or incur costs without explicit authorization.
