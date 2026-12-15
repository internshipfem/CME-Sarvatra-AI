from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('chat', '0007_generateddocument_previous_version'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='default_letterhead',
            field=models.CharField(blank=True, default='hq_cme', max_length=50),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='default_tele',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='default_unit_code',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='default_weekly_to',
            field=models.CharField(blank=True, default='HQ FE&M', max_length=100),
        ),
    ]
