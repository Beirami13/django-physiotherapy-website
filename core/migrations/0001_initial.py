import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name='Appointment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tracking_code', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('full_name', models.CharField(max_length=150, verbose_name='نام و نام خانوادگی')),
                ('phone', models.CharField(max_length=20, verbose_name='شماره تماس')),
                ('branch', models.CharField(max_length=100, verbose_name='شعبه')),
                ('service', models.CharField(blank=True, max_length=150, verbose_name='خدمت موردنظر')),
                ('preferred_date', models.DateField(blank=True, null=True, verbose_name='تاریخ ترجیحی')),
                ('preferred_time', models.CharField(blank=True, max_length=40, verbose_name='بازه زمانی ترجیحی')),
                ('note', models.TextField(blank=True, verbose_name='توضیح')),
                ('status', models.CharField(choices=[('pending', 'در انتظار بررسی'), ('confirmed', 'تأیید شده'), ('rejected', 'رد شده'), ('cancelled', 'لغو شده'), ('completed', 'انجام شده')], default='pending', max_length=20, verbose_name='وضعیت')),
                ('manager_note', models.TextField(blank=True, verbose_name='یادداشت مدیر')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='آخرین تغییر')),
            ],
            options={'verbose_name': 'درخواست نوبت', 'verbose_name_plural': 'درخواست‌های نوبت', 'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='ActivityLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action', models.CharField(max_length=180)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('actor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'گزارش فعالیت', 'verbose_name_plural': 'گزارش فعالیت‌ها', 'ordering': ['-created_at']},
        ),
    ]
