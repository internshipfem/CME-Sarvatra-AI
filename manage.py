#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ollama_web.settings')
    
    # Default 'runserver' to 0.0.0.0:80 so the app is accessible across the local network / web
    if len(sys.argv) == 2 and sys.argv[1] == 'runserver':
        bind_host = os.environ.get('SARVATRA_BIND_HOST', '0.0.0.0')
        bind_port = os.environ.get('SARVATRA_PORT', '80')
        sys.argv.append(f'{bind_host}:{bind_port}')

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
