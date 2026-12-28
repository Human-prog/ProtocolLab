"""Desktop application launcher for ProtocolLab.

Starts the FastAPI backend in a background thread, waits for it to be ready,
then opens a native desktop window (via pywebview) pointing to the local
backend. Handles graceful shutdown on exit.
"""

import atexit
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import webview


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

API_HOST = "127.0.0.1"
API_PORT = 8000
API_URL = f"http://{API_HOST}:{API_PORT}"
STARTUP_TIMEOUT = 30  # seconds


def get_backend_command() -> list[str]:
    """Build the command to start the FastAPI backend.

    Prefers the bundled Python executable when running under PyInstaller,
    otherwise falls back to the current Python interpreter.
    """
    if getattr(sys, "frozen", False):
        # Running under PyInstaller: sys.executable is the bundled .exe
        return [sys.executable, "-m", "uvicorn", "app.main:app"]
    return [sys.executable, "-m", "uvicorn", "app.main:app"]


def start_backend() -> subprocess.Popen:
    """Start the FastAPI backend as a subprocess.

    Returns the Popen object so it can be terminated on shutdown.
    """
    # Determine the backend directory (where main.py lives)
    if getattr(sys, "frozen", False):
        # Running under PyInstaller: the app package is bundled inside
        backend_dir = Path(sys.executable).resolve().parent
    else:
        backend_dir = Path(__file__).resolve().parent

    env = os.environ.copy()
    env["PYTHONPATH"] = str(backend_dir)
    env["API_HOST"] = API_HOST
    env["API_PORT"] = str(API_PORT)
    env["CORS_ORIGINS"] = f"http://{API_HOST}:{API_PORT}"
    env["DEBUG"] = "false"

    cmd = get_backend_command()
    proc = subprocess.Popen(
        cmd,
        cwd=str(backend_dir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        if os.name == "nt"
        else 0,
    )
    return proc


def wait_for_backend(timeout: float = STARTUP_TIMEOUT) -> bool:
    """Poll the health endpoint until the backend is ready."""
    import urllib.request

    start = time.time()
    while time.time() - start < timeout:
        try:
            req = urllib.request.urlopen(f"{API_URL}/health", timeout=1)
            if req.status == 200:
                return True
        except Exception:
            pass
        time.sleep(0.25)
    return False


def create_window() -> webview.Window:
    """Create the native desktop window."""
    return webview.create_window(
        title="ProtocolLab — Digital Communication Simulation",
        url=API_URL,
        width=1400,
        height=900,
        min_size=(900, 600),
        resizable=True,
        text_select=True,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

_backend_proc: subprocess.Popen | None = None
_window: webview.Window | None = None


def _cleanup() -> None:
    """Shut down the backend process on exit."""
    global _backend_proc
    if _backend_proc is not None and _backend_proc.poll() is None:
        try:
            if os.name == "nt":
                _backend_proc.send_signal(signal.CTRL_BREAK_EVENT)
            else:
                _backend_proc.terminate()
            _backend_proc.wait(timeout=5)
        except Exception:
            try:
                _backend_proc.kill()
            except Exception:
                pass


def main() -> None:
    global _backend_proc, _window

    # Start the backend
    _backend_proc = start_backend()

    # Register cleanup on exit
    atexit.register(_cleanup)

    # Wait for the backend to be ready
    if not wait_for_backend():
        print("ERROR: Backend failed to start within timeout", file=sys.stderr)
        _cleanup()
        sys.exit(1)

    # Create and show the desktop window
    _window = create_window()
    webview.start()


if __name__ == "__main__":
    main()
