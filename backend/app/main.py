"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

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
