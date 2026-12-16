import argparse
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
import django
from django.core.management import call_command

# Ensure frozen executable uses directory next to exe as working dir
if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(os.path.abspath(sys.executable)))

# Ensure environment is configured
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ollama_web.settings')
django.setup()

DEFAULT_PORT = 80
FALLBACK_PORTS = (80, 8000, 8080, 8888)


def _url_suffix(port):
    return '' if int(port) == 80 else f':{int(port)}'


def is_sarvatra_running(port, timeout=0.8):
    """Return True if an existing Sarvatra AI server responds on loopback port."""
    try:
        url = f'http://127.0.0.1{_url_suffix(port)}/api/health/'
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= getattr(resp, 'status', 200) < 500
    except Exception:
        return False


def _can_bind_port(host, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((host, int(port)))
        return True
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except Exception:
            pass


def resolve_bind_port(bind_host, preferred_port, strict=False):
    """Pick a usable TCP port and detect an already-running Sarvatra instance.

    Returns (port, already_running).
    """
    preferred = int(preferred_port)
    if is_sarvatra_running(preferred):
        return preferred, True
    if _can_bind_port(bind_host, preferred):
        return preferred, False
    if strict:
        return preferred, False

    for candidate in FALLBACK_PORTS:
        if candidate == preferred:
            continue
        if is_sarvatra_running(candidate):
            return candidate, True
        if _can_bind_port(bind_host, candidate):
            return candidate, False
    return preferred, False


def open_browser(port):
    time.sleep(1.5)
    try:
        webbrowser.open(f'http://127.0.0.1{_url_suffix(port)}')
    except Exception:
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(description='Sarvatra AI Production & Desktop Launcher')
    parser.add_argument('--no-browser', action='store_true', help='Do not launch a web browser automatically')
    parser.add_argument('--skip-prepare', action='store_true', help='Skip migrate check on startup')
    args, _ = parser.parse_known_args(argv)

    bind_host = os.environ.get('SARVATRA_BIND_HOST', '0.0.0.0')
    preferred_port = int(os.environ.get('SARVATRA_PORT', str(DEFAULT_PORT)))
    strict_port = os.environ.get('SARVATRA_STRICT_PORT', '0') == '1'

    print("=" * 65)
    print("     Sarvatra AI - College of Military Engineering, Pune")
    print("=" * 65)

    active_port, already_running = resolve_bind_port(bind_host, preferred_port, strict=strict_port)
    suffix = _url_suffix(active_port)

    if already_running:
        print(f"\n[INFO] Sarvatra AI is already active at http://127.0.0.1{suffix}")
        print("       Skipping duplicate server startup.")
        if not args.no_browser:
            try:
                webbrowser.open(f'http://127.0.0.1{suffix}')
            except Exception:
                pass
        return 0

    if not args.skip_prepare:
        print("\n[*] Verifying database and admin account...")
        try:
            call_command('migrate', interactive=False)
        except Exception as e:
            print(f"[Notice] Migration: {e}")

    if active_port != preferred_port:
        print(f"\n[!] Port {preferred_port} requires Administrator rights or is in use.")
        print(f"    Automatically switched to available port {active_port}.")

    if not args.no_browser:
        print(f"[*] Opening local browser: http://127.0.0.1{suffix} ...")
        threading.Thread(target=open_browser, args=(active_port,), daemon=True).start()

    print(f"[*] Server active on {bind_host}:{active_port}")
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
            proxy = (os.environ.get('SARVATRA_TRUSTED_PROXY') or '127.0.0.1') if os.environ.get('SARVATRA_HTTPS_PROXY') == '1' else None
            serve(
                application,
                host=bind_host,
                port=active_port,
                threads=16,
                trusted_proxy=proxy,
                trusted_proxy_headers={'x-forwarded-proto'} if proxy else set(),
            )
        except ImportError:
            call_command('runserver', f'{bind_host}:{active_port}', use_reloader=False)
    except KeyboardInterrupt:
        print("\nExiting Sarvatra AI.")
    except OSError as exc:
        print(f"\n[ERROR] Failed to bind {bind_host}:{active_port}: {exc}")
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
