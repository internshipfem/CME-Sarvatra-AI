from django.contrib.auth.hashers import check_password, make_password
from django.db import migrations


def disable_default_password(apps, schema_editor):
    users = apps.get_model('auth', 'User').objects.using(schema_editor.connection.alias)
    admin = users.filter(username='admin', is_superuser=True).first()
    if admin and check_password('admin', admin.password):
        users.filter(pk=admin.pk, password=admin.password).update(password=make_password(None))


class Migration(migrations.Migration):
    dependencies = [('chat', '0005_generateddocument_is_final_signatureasset_and_more')]
    operations = [migrations.RunPython(disable_default_password, migrations.RunPython.noop)]
