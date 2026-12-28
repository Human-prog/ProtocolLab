# ProtocolLab — Windows Desktop Build & Deployment

## Overview

ProtocolLab is a browser-based digital communication simulation and debugging platform. This document describes how to build, package, and run ProtocolLab as a Windows desktop application.

## Project Structure

```
ProtocolLab/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── main.py          # FastAPI application entry point
│   │   ├── api/routes.py    # API route handlers
│   │   ├── core/config.py   # Application configuration
│   │   ├── schemas/events.py # Pydantic models for simulation events
│   │   ├── simulation/      # Protocol simulation engines
│   │   │   ├── uart/        # UART simulation engine
│   │   │   ├── i2c/         # I²C simulation engine
│   │   │   └── spi/         # SPI simulation engine
│   │   └── faults/injector.py # Fault injection logic
│   ├── frontend/dist/       # Built React frontend (served by backend)
│   ├── requirements.txt     # Python dependencies
│   ├── start_protocol_lab.bat # Windows startup script
│   └── protocol_lab.spec    # PyInstaller specification (optional)
├── frontend/                # React + Vite frontend source
│   ├── src/
│   ├── package.json
│   ├── vite.config.ts
│   └── ...
├── *.md                     # Project documentation
└── TASKS.md                 # Task board (Atlas-owned)
```

## Technology Stack

- **Backend:** Python 3.12+, FastAPI, Pydantic v2, Uvicorn
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS
- **Packaging:** PyInstaller (for standalone .exe) or batch file launcher
- **Communication:** HTTP/JSON between frontend and backend (localhost)

## Backend Build (Python → .exe)

### Prerequisites

- Python 3.11+
- pip packages listed in `backend/requirements.txt`

### Build Commands

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Build with PyInstaller (one directory mode)
python -m PyInstaller --noconfirm --onedir --name ProtocolLab app/main.py

# Output: backend/dist/ProtocolLab_Server/ProtocolLab_Server.exe
```

### Build Output

```
backend/dist/ProtocolLab_Server/
├── ProtocolLab_Server.exe   # Main executable
├── _internal/               # Bundled Python runtime and dependencies
└── ...                      # Additional DLLs and support files
```

### Running the Built Application

1. Run `backend/dist/ProtocolLab_Server/ProtocolLab_Server.exe`
2. The backend starts automatically
3. Open `http://127.0.0.1:8000` in your browser
4. Open `frontend/src/App.tsx` or use the provided frontend HTML

## Alternative: Batch File Launcher (Recommended for Development)

The `backend/start_protocol_lab.bat` script provides a simpler way to run the application without PyInstaller:

```bash
cd backend
start_protocol_lab.bat
```

This script:
1. Starts the FastAPI backend using the existing Python virtual environment
2. Waits for the backend to be ready
3. Opens the browser to `http://localhost:8000`
4. Cleans up when you press any key

## Frontend Build

```bash
cd frontend
npm install
npm run build
```

Output: `frontend/dist/` (served by the FastAPI backend)

## Deployment Options

### Option 1: Local Development (Recommended for Demo)

1. Clone the repository
2. Backend: `cd backend && .venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
3. Frontend: Open `ProtocolLab-Enhanced.html` in browser or use `start_protocol_lab.bat`

### Option 2: Standalone Executable (PyInstaller)

1. Build: `cd backend && python -m PyInstaller --noconfirm --onedir --name ProtocolLab app/main.py`
2. Run: `backend/dist/ProtocolLab_Server/ProtocolLab_Server.exe`
3. Open `http://localhost:8000` in browser

### Option 3: Cloud Deployment

- Frontend: Cloudflare Pages (static site)
- Backend: Python-compatible host (Railway, Render, Fly.io, etc.)

## Data Storage

- **Backend:** In-memory storage (stateless per request)
- **Frontend:** Browser localStorage (if implemented)
- **Persistence:** No persistent database by default; simulation results are in-memory only

## Security

- CORS: Restricted to configured origins (localhost:5173 in dev, production domain in production)
- No hardcoded API keys or secrets
- Error handling: Validation errors return structured Pydantic error details (HTTP 400)
- No internal stack traces exposed to client

## Known Limitations

- PyInstaller build may have issues with pydantic v2 on some systems
- Frontend is a static HTML file (not built with Vite in the current build)
- No user authentication (single-user local application)
- No persistent database (simulation results are in-memory only)

## Troubleshooting

### Backend fails to start

1. Check Python version: `python --version` (requires 3.11+)
2. Check dependencies: `pip install -r backend/requirements.txt`
3. Check port 8000 is available: `netstat -ano | findstr :8000`

### Frontend doesn't load

1. Verify backend is running: `curl http://127.0.0.1:8000/health`
2. Check browser console for errors
3. Verify CORS configuration allows `http://localhost:8000`

### EXE fails to start

1. Check if PyInstaller built correctly
2. Verify all dependencies are installed: `pip install -r backend/requirements.txt`
3. Check Windows Defender antivirus (may block unsigned EXE)

## Directory Structure After Build

```
ProtocolLab/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── schemas/
│   │   ├── simulation/
│   │   └── faults/
│   ├── frontend/dist/          # Built frontend (served by backend)
│   ├── dist/                   # PyInstaller output
│   │   ├── ProtocolLab.exe     # Standalone executable
│   │   └── ProtocolLab_Server/ # One-dir build output
│   ├── start_protocol_lab.bat  # Batch file launcher
│   ├── requirements.txt
│   └── protocol_lab.spec       # PyInstaller specification
├── frontend/
│   ├── src/
│   ├── dist/
│   └── package.json
├── *.md                        # Project documentation
└── TASKS.md                    # Task board