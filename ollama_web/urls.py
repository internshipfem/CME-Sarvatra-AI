"""ollama_web URL Configuration

Air-gapped deployment configured for standalone WSGI / Waitress / Desktop execution.
"""
import mimetypes
import os
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve

# Ensure Windows air-gapped registries never serve JS/CSS as text/plain
mimetypes.add_type('application/javascript', '.js', strict=True)
mimetypes.add_type('application/javascript', '.mjs', strict=True)
mimetypes.add_type('text/css', '.css', strict=True)
mimetypes.add_type('image/png', '.png', strict=True)
mimetypes.add_type('image/svg+xml', '.svg', strict=True)
mimetypes.add_type('application/json', '.json', strict=True)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('chat.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
else:
    # Air-gapped production standalone fallback (Waitress without external reverse proxy)
    static_dir = settings.STATIC_ROOT if (os.path.exists(settings.STATIC_ROOT) and os.listdir(settings.STATIC_ROOT)) else (settings.BASE_DIR / 'static')
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': static_dir}),
    ]
