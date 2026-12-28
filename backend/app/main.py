"""FastAPI application entry point."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="ProtocolLab — digital communication simulation and debugging platform",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return HTTP 400 for validation errors (per API contract) instead of 422."""
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors()},
    )


app.include_router(router, prefix="/api/v1")


@app.get("/health", include_in_schema=False)
def root_health():
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Static file serving for the React frontend
# ---------------------------------------------------------------------------
# The built frontend (index.html + assets) is served from backend/app/dist/.
# In development, this is the pre-built Vite output.
# In production (packaged .exe), this is the same directory with the built files.
# ---------------------------------------------------------------------------

_frontend_dist = settings.frontend_dist_path

if _frontend_dist and Path(_frontend_dist).exists():
    app.mount(
        "/",
        StaticFiles(directory=_frontend_dist, html=True),
        name="frontend",
    )