from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('core', '0002_clinic_cms')]
    operations = [
        migrations.AddField(
            model_name='clinicservice',
            name='branches',
            field=models.ManyToManyField(blank=True, to='core.branch', verbose_name='شعبه‌های ارائه‌دهنده'),
        ),
    ]
