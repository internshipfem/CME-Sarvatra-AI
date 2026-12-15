from django.apps import AppConfig
from django.db.backends.signals import connection_created
from django.db.models.signals import post_migrate


def ensure_default_superuser(using='default'):
    """
    Ensure the default superuser (admin / admin) exists and has a usable password
    when migrations complete, without overwriting custom passwords.
    """
    try:
        from django.db import connections
        conn = connections[using]
        table_names = conn.introspection.table_names()
        if 'auth_user' not in table_names:
            return
        from django.contrib.auth.models import User
        from chat.models import UserProfile

        admin = User.objects.using(using).filter(username='admin').first()
        if admin is None:
            admin = User.objects.db_manager(using).create_superuser('admin', 'admin@localhost', 'admin')
            admin.first_name = 'Admin'
            admin.last_name = 'User'
            admin.save(using=using)
            profile, _ = UserProfile.objects.using(using).get_or_create(user=admin)
            profile.employee_id = 'EMP-001'
            profile.department = 'IT/Admin'
            profile.save(using=using)
        elif not admin.has_usable_password():
            admin.set_password('admin')
            admin.save(using=using, update_fields=['password'])
    except Exception:
        pass


def on_post_migrate(sender, using='default', **kwargs):
    ensure_default_superuser(using=using)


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
        post_migrate.connect(on_post_migrate, sender=self)
        connection_created.connect(on_connection_created)
