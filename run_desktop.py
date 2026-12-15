import os
import socket
import sys
import threading
import time
import webbrowser
import django
from django.core.management import call_command

# Ensure environment is configured
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ollama_web.settings')
django.setup()

BIND_HOST = os.environ.get('SARVATRA_BIND_HOST', '0.0.0.0')
BIND_PORT = int(os.environ.get('SARVATRA_PORT', '80'))


def _url_suffix():
    return '' if BIND_PORT == 80 else f':{BIND_PORT}'


def open_browser():
    time.sleep(1.5)
    try:
        webbrowser.open(f'http://127.0.0.1{_url_suffix()}')
    except Exception:
        pass


def main():
    print("=" * 65)
    print("     Sarvatra AI - College of Military Engineering, Pune")
    print("=" * 65)
    print("\n[*] Verifying database and admin account...")
    try:
        call_command('migrate', interactive=False)
    except Exception as e:
        print(f"[Notice] Migration: {e}")

    suffix = _url_suffix()
    print(f"[*] Opening local browser: http://127.0.0.1{suffix} ...")
    threading.Thread(target=open_browser, daemon=True).start()

    print(f"[*] Server active on {BIND_HOST}:{BIND_PORT}")
    print(f"[*] Local Access:   http://127.0.0.1{suffix}")
    try:
        lan_ips = sorted({
            info[4][0]
            for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
            if not info[4][0].startswith('127.')
        })
        for ip in lan_ips:
            print(f"[*] Network Access: http://{ip}{suffix}")
    except Exception:
        pass
    print("    Close this console window to exit.\n")
    try:
        try:
            from waitress import serve
            from ollama_web.wsgi import application
            serve(application, host=BIND_HOST, port=BIND_PORT, threads=16)
        except ImportError:
            call_command('runserver', f'{BIND_HOST}:{BIND_PORT}', use_reloader=False)
    except KeyboardInterrupt:
        print("\nExiting Sarvatra AI.")


if __name__ == '__main__':
    main()
