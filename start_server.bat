@echo off
setlocal
cd /d "%~dp0"
if not defined SARVATRA_BIND_HOST set "SARVATRA_BIND_HOST=0.0.0.0"
if not defined SARVATRA_PORT set "SARVATRA_PORT=80"
echo ======================================================================
echo           Sarvatra AI - College of Military Engineering, Pune
echo                 Production Node Initializer (Air-Gapped)
echo ======================================================================

:: 1. Activate virtual environment if present
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

:: 2. Ensure database schema is migrated
echo [*] Applying migrations...
python manage.py migrate --noinput
if errorlevel 1 exit /b 1

:: 3. Collect static files
echo [*] Checking static assets...
python manage.py collectstatic --noinput
if errorlevel 1 exit /b 1

:: 4. Display Local and LAN access URLs
python -c "import os, socket; port=os.environ['SARVATRA_PORT']; suffix='' if port=='80' else f':{port}'; print(f'[*] Local Access:   http://127.0.0.1{suffix}'); ips=sorted({i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET) if not i[4][0].startswith('127.')}); [print(f'[*] Network Access: http://{ip}{suffix}') for ip in ips]"

:: 5. Start Server
echo [*] Starting server on %SARVATRA_BIND_HOST%:%SARVATRA_PORT%...
echo     (If port 80 is blocked or in use, run as Administrator or set SARVATRA_PORT=8080)
python -c "import os; from waitress import serve; from ollama_web.wsgi import application; proxy=(os.environ.get('SARVATRA_TRUSTED_PROXY') or '127.0.0.1') if os.environ.get('SARVATRA_HTTPS_PROXY') == '1' else None; serve(application, host=os.environ['SARVATRA_BIND_HOST'], port=int(os.environ['SARVATRA_PORT']), threads=16, trusted_proxy=proxy, trusted_proxy_headers={'x-forwarded-proto'} if proxy else set())"
if errorlevel 1 (
    echo [ERROR] Failed to start server on %SARVATRA_BIND_HOST%:%SARVATRA_PORT%.
    pause
    exit /b 1
)

pause
