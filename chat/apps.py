from django.apps import AppConfig
from django.db.backends.signals import connection_created


def on_connection_created(sender, connection, **kwargs):
    if connection.vendor == 'sqlite':
        try:
            with connection.cursor() as cursor:
                cursor.execute('PRAGMA journal_mode=WAL;')
        except Exception:
            pass


class ChatConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'chat'

    def ready(self):
        connection_created.connect(on_connection_created)
