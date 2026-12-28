"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Runtime configuration.

    All values come from environment variables so secrets never live in source.
    """

    def __init__(self) -> None:
        self.app_name = os.getenv("APP_NAME", "ProtocolLab")
        self.app_version = os.getenv("APP_VERSION", "0.1.0")
        self.api_host = os.getenv("API_HOST", "127.0.0.1")
        self.api_port = int(os.getenv("API_PORT", "8000"))
        # Allow localhost dev and file:// protocol (null origin)
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,null").split(",")
            if origin.strip()
        ]
        self.debug = os.getenv("DEBUG", "false").lower() == "true"

        # Path to the built frontend served by FastAPI.
        # During development, prefer the source repo's Vite output so the
        # backend never silently serves an older checked-in/package bundle.
        # Packaged builds keep the fallback under backend/app/dist/.
        here = Path(__file__).resolve()
        project_root = here.parents[3]
        source_dist = project_root / "frontend" / "dist"
        packaged_dist = here.parent.parent / "dist"
        self.frontend_dist_path = os.path.normpath(
            str(source_dist if source_dist.exists() else packaged_dist)
        )

    @property
    def frontend_exists(self) -> bool:
        """Check if the frontend dist directory exists."""
        return os.path.isdir(self.frontend_dist_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
