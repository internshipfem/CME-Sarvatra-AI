@echo off
setlocal
cd /d "%~dp0"
if not defined SARVATRA_BIND_HOST set "SARVATRA_BIND_HOST=127.0.0.1"
if not defined SARVATRA_PORT set "SARVATRA_PORT=8000"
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

:: 4. Start Server
echo [*] Starting server on %SARVATRA_BIND_HOST%:%SARVATRA_PORT%...
python -c "import os; from waitress import serve; from ollama_web.wsgi import application; proxy=(os.environ.get('SARVATRA_TRUSTED_PROXY') or '127.0.0.1') if os.environ.get('SARVATRA_HTTPS_PROXY') == '1' else None; serve(application, host=os.environ['SARVATRA_BIND_HOST'], port=int(os.environ['SARVATRA_PORT']), trusted_proxy=proxy, trusted_proxy_headers={'x-forwarded-proto'} if proxy else set())"
if errorlevel 1 exit /b 1

pause
