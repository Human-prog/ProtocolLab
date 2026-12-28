@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found at .venv
    pause
    exit /b 1
)
echo Starting ProtocolLab backend server...
start "ProtocolLab Backend" ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
echo Waiting for backend to start...
set /a count=0
:wait_loop
if %count% equ 30 (
    echo ERROR: Backend failed to start within 30 seconds
    pause
    exit /b 1
)
timeout /t 1 >nul
set /a count=%count%+1
curl -s http://127.0.0.1:8000/health >nul 2>&1
if errorlevel 1 goto wait_loop
echo Backend is ready!
echo Opening ProtocolLab in your browser...
start "ProtocolLab" "http://127.0.0.1:8000"
echo.
echo ProtocolLab is running!
echo - Backend: http://127.0.0.1:8000
echo - Frontend: http://127.0.0.1:8000
echo.
echo Press any key to stop the backend and exit.
pause >nul
taskkill /F /IM uvicorn.exe >nul 2>&1
taskkill /F /IM python.exe >nul 2>&1