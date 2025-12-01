# Generated migration for UserPreference model

from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('tasks', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserPreference',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('task_id', models.IntegerField(help_text='The task ID that received feedback')),
                ('was_helpful', models.BooleanField(help_text='Whether the task suggestion was helpful')),
                ('timestamp', models.DateTimeField(default=django.utils.timezone.now, help_text='When the feedback was given')),
                ('strategy_used', models.CharField(default='smart_balance', help_text='Which strategy was used', max_length=50)),
                ('learned_weights', models.JSONField(blank=True, default=dict, help_text='Learned weight adjustments for strategies', null=True)),
            ],
            options={
                'ordering': ['-timestamp'],
            },
        ),
    ]
