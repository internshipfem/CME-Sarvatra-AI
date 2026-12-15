from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('chat', '0006_disable_default_admin_password')]
    operations = [
        migrations.AddField(
            model_name='generateddocument',
            name='previous_version',
            field=models.ForeignKey(
                'chat.generateddocument', blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL
            ),
        ),
    ]
