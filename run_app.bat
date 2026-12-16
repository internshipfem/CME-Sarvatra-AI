@echo off
setlocal
cd /d "%~dp0"
title Sarvatra AI - College of Military Engineering
color 0B

if not defined SARVATRA_BIND_HOST set "SARVATRA_BIND_HOST=0.0.0.0"
if not defined SARVATRA_PORT set "SARVATRA_PORT=80"

echo =====================================================================
echo       Sarvatra AI - College of Military Engineering, Pune
echo =====================================================================
echo.

:: 1. Select Python (prefer venv if present, else system Python)
set "PY_CMD=python"
if exist "venv\Scripts\python.exe" (
    set "PY_CMD=venv\Scripts\python.exe"
) else if exist "wheels" (
    echo [!] Virtual environment not found. Creating venv...
    python -m venv venv
    if not errorlevel 1 (
        echo [*] Installing offline dependencies from wheels/...
        venv\Scripts\python -m pip install --no-index --find-links=wheels -r requirements.txt
        if not errorlevel 1 set "PY_CMD=venv\Scripts\python.exe"
    )
)

:: 2. Check Ollama Service
echo [*] Checking local Ollama service...
ollama list >nul 2>&1
if errorlevel 1 (
    echo [WARNING] 'ollama' command was not found or Ollama service is not responding.
    echo Please make sure Ollama is installed and running on this machine.
    echo.
) else (
    echo [OK] Ollama is available. Discovered models:
    ollama list
    echo.
)

:: 3. Run database migrations and static collection
echo [*] Applying database migrations...
"%PY_CMD%" manage.py migrate --noinput
if errorlevel 1 (
    pause
    exit /b 1
)
echo [*] Checking static assets...
"%PY_CMD%" manage.py collectstatic --noinput
echo.

:: 4. Start Server & open browser (with duplicate-instance guard & port fallback)
"%PY_CMD%" run_desktop.py --skip-prepare
if errorlevel 1 (
    echo [ERROR] Failed to launch Sarvatra AI server.
    pause
    exit /b 1
)

pause
