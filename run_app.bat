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

:: 4. Launch web browser automatically
set "URL_SUFFIX="
if not "%SARVATRA_PORT%"=="80" set "URL_SUFFIX=:%SARVATRA_PORT%"
echo [*] Opening browser to http://127.0.0.1%URL_SUFFIX% ...
start "" "http://127.0.0.1%URL_SUFFIX%"

:: 5. Display Network URLs & Start Server
echo =====================================================================
echo [*] Starting server on %SARVATRA_BIND_HOST%:%SARVATRA_PORT% (Press Ctrl+C to stop)
"%PY_CMD%" -c "import os, socket; port=os.environ['SARVATRA_PORT']; suffix='' if port=='80' else f':{port}'; print(f'[*] Local Access:   http://127.0.0.1{suffix}'); ips=sorted({i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not i[4][0].startswith('127.')}); [print(f'[*] Network Access: http://{ip}{suffix}') for ip in ips]"
echo     (If port 80 is blocked or in use, run as Administrator or set SARVATRA_PORT=8080)
echo =====================================================================
echo.
"%PY_CMD%" -c "import waitress" >nul 2>&1
if not errorlevel 1 (
    "%PY_CMD%" -c "import os; from waitress import serve; from ollama_web.wsgi import application; serve(application, host=os.environ['SARVATRA_BIND_HOST'], port=int(os.environ['SARVATRA_PORT']), threads=16)"
) else (
    "%PY_CMD%" manage.py runserver %SARVATRA_BIND_HOST%:%SARVATRA_PORT% --noreload
)

pause
