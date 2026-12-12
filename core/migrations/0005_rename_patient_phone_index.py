from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('core', '0004_clinic_operations')]
    operations = [
        migrations.RenameIndex(model_name='patient', new_name='core_patien_phone_1ef98b_idx', old_name='core_patien_phone_b6e7c2_idx'),
    ]
