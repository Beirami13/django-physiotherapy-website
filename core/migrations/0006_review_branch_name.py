from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0005_rename_patient_phone_index')]
    operations = [
        migrations.AddField(model_name='review', name='branch_name', field=models.CharField(blank=True, max_length=120, verbose_name='شعبه')),
    ]
