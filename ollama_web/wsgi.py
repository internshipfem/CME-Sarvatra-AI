"""
WSGI config for ollama_web project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/3.2/howto/deployment/wsgi/
"""

import mimetypes
import os

from django.core.wsgi import get_wsgi_application

mimetypes.add_type('application/javascript', '.js', strict=True)
mimetypes.add_type('application/javascript', '.mjs', strict=True)
mimetypes.add_type('text/css', '.css', strict=True)
mimetypes.add_type('image/png', '.png', strict=True)
mimetypes.add_type('image/svg+xml', '.svg', strict=True)
mimetypes.add_type('application/json', '.json', strict=True)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ollama_web.settings')

application = get_wsgi_application()
