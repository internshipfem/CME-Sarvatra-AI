@echo off
setlocal
cd /d "%~dp0"
if not defined SARVATRA_BIND_HOST set "SARVATRA_BIND_HOST=0.0.0.0"
if not defined SARVATRA_PORT set "SARVATRA_PORT=80"
echo ======================================================================
echo           Sarvatra AI - College of Military Engineering, Pune
echo                 Production Node Initializer (Air-Gapped)
echo ======================================================================

:: 1. Select Python (always prefer venv if present)
set "PY_CMD=python"
if exist "venv\Scripts\python.exe" (
    set "PY_CMD=venv\Scripts\python.exe"
) else if exist "wheels" (
    echo [!] Virtual environment not found. Creating venv...
    python -m venv venv
    if not errorlevel 1 (
        echo [*] Installing offline dependencies from wheels/...
        venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt
        if not errorlevel 1 set "PY_CMD=venv\Scripts\python.exe"
    )
)

:: 2. Ensure database schema is migrated
echo [*] Applying migrations...
"%PY_CMD%" manage.py migrate --noinput
if errorlevel 1 exit /b 1

:: 3. Collect static files
echo [*] Checking static assets...
"%PY_CMD%" manage.py collectstatic --noinput
if errorlevel 1 exit /b 1

:: 4. Start Server (includes duplicate-instance guard & non-admin port fallback)
"%PY_CMD%" run_desktop.py --no-browser --skip-prepare
if errorlevel 1 (
    echo [ERROR] Failed to start server on %SARVATRA_BIND_HOST%:%SARVATRA_PORT%.
    pause
    exit /b 1
)

pause
