# ProtocolLab — Security Review

## Input Validation

- All user input validated via Pydantic models (backend) and TypeScript types (frontend).
- Baud rate: positive integer, bounded (e.g., 300–4000000).
- Data bits: 5, 6, 7, or 8 only.
- Parity: none/even/odd/mark/space only.
- Stop bits: 1, 1.5, or 2 only.
- Payload: bounded length, no arbitrary code execution.

## Safe Serialization

- JSON only. No pickle, no eval, no exec.
- Pydantic v2 with strict mode where appropriate.

## CORS

- Development: allow frontend origin (localhost:5173).
- Production: restrict to configured frontend domain.
- Credentials: not required; disabled unless explicitly needed.

## Error Handling

- No internal stack traces exposed to the client.
- Validation errors return structured Pydantic error details only.
- Generic 500 message without internals.

## Secrets

- No API keys, tokens, or secrets in source code.
- Environment variables loaded via python-dotenv or OS env; kept out of code.
- `.env` files in `.gitignore`.

## File Operations

- No arbitrary file read/write from user input.
- No file upload in initial version.

## Dependencies

- Minimal dependency set: FastAPI, Pydantic, Uvicorn, pytest (backend); React, TypeScript, Vite, Tailwind (frontend).
- Dependency risks reviewed before adding new packages.

## Permissions

- Backend binds to localhost in development; configurable host/port via env.
- No unnecessary permissions.

## Severity Triage

- Critical and high findings must be resolved before release.
- Tests and security checks are not disabled to achieve passing results.
