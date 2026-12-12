import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

def link_existing_appointments(apps, schema_editor):
    Appointment = apps.get_model('core', 'Appointment')
    Branch = apps.get_model('core', 'Branch')
    Patient = apps.get_model('core', 'Patient')
    ClinicService = apps.get_model('core', 'ClinicService')
    for appointment in Appointment.objects.all().iterator():
        branch = Branch.objects.filter(name=appointment.branch).first()
        updates = []
        if branch:
            patient, _ = Patient.objects.get_or_create(
                branch_id=branch.pk, phone=appointment.phone,
                defaults={'full_name': appointment.full_name},
            )
            appointment.patient_id = patient.pk
            updates.append('patient')
        service = ClinicService.objects.filter(title=appointment.service).first() if appointment.service else None
        if service:
            appointment.clinic_service_id = service.pk
            updates.append('clinic_service')
        if updates:
            appointment.save(update_fields=updates)


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0003_service_branches'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AlterField(
            model_name='manageraccess', name='module',
            field=models.CharField(max_length=30, verbose_name='بخش', choices=[
                ('appointments','نوبت‌ها'),('branches','شعبه‌ها'),('services','خدمات'),('staff','کارکنان'),
                ('equipment','تجهیزات'),('articles','مقالات'),('exercises','تمرین‌ها'),('gallery','گالری'),
                ('reviews','نظرات'),('reports','گزارش فعالیت'),('patients','مراجعان'),('patient_notes','یادداشت پرونده'),
                ('treatment_plans','برنامه‌های درمان'),('treatment_sessions','جلسات درمان'),('invoices','فاکتورها'),
                ('payments','پرداخت‌ها'),('expenses','هزینه‌ها'),('schedules','برنامه کاری'),('availability','زمان‌های درمانگر'),
                ('holidays','تعطیلات'),('notifications','اعلان‌ها'),('message_templates','قالب پیام‌ها')]),
        ),
        migrations.CreateModel(name='Patient', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('full_name',models.CharField(max_length=150,verbose_name='نام و نام خانوادگی')),
            ('phone',models.CharField(db_index=True,max_length=20,verbose_name='شماره تماس')),
            ('email',models.EmailField(blank=True,max_length=254,verbose_name='ایمیل')),
            ('birth_date',models.DateField(blank=True,null=True,verbose_name='تاریخ تولد')),
            ('address',models.TextField(blank=True,verbose_name='نشانی')),
            ('emergency_contact',models.CharField(blank=True,max_length=150,verbose_name='تماس اضطراری')),
            ('created_at',models.DateTimeField(auto_now_add=True,verbose_name='تاریخ تشکیل پرونده')),
            ('updated_at',models.DateTimeField(auto_now=True,verbose_name='آخرین ویرایش')),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='patients',to='core.branch',verbose_name='شعبه')),
        ], options={'ordering':['full_name'],'verbose_name':'مراجع','verbose_name_plural':'مراجعان'}),
        migrations.AddIndex(model_name='patient', index=models.Index(fields=['phone','branch'], name='core_patien_phone_b6e7c2_idx')),
        migrations.AddField(model_name='appointment', name='patient', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='appointments', to='core.patient', verbose_name='پرونده مراجع')),
        migrations.AddField(model_name='appointment', name='clinic_service', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.clinicservice', verbose_name='خدمت ثبت‌شده')),
        migrations.AddField(model_name='appointment', name='therapist', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.staffmember', verbose_name='درمانگر')),
        migrations.RunPython(link_existing_appointments, migrations.RunPython.noop),
        migrations.CreateModel(name='PatientNote', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('note',models.TextField(verbose_name='یادداشت محرمانه')),
            ('created_at',models.DateTimeField(auto_now_add=True,verbose_name='زمان ثبت')),
            ('author',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL,verbose_name='ثبت‌کننده')),
            ('patient',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='notes',to='core.patient',verbose_name='مراجع')),
        ], options={'ordering':['-created_at'],'verbose_name':'یادداشت پرونده','verbose_name_plural':'یادداشت‌های پرونده'}),
        migrations.CreateModel(name='TreatmentPlan', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('title',models.CharField(max_length=180,verbose_name='عنوان برنامه')),
            ('clinical_summary',models.TextField(blank=True,verbose_name='خلاصه ارزیابی و برنامه درمان')),
            ('start_date',models.DateField(blank=True,null=True,verbose_name='تاریخ شروع')),
            ('end_date',models.DateField(blank=True,null=True,verbose_name='تاریخ پایان')),
            ('state',models.CharField(choices=[('active','فعال'),('completed','تکمیل‌شده'),('cancelled','لغوشده')],default='active',max_length=12,verbose_name='وضعیت')),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='core.branch',verbose_name='شعبه')),
            ('patient',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='treatment_plans',to='core.patient',verbose_name='مراجع')),
            ('therapist',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.staffmember',verbose_name='درمانگر')),
        ], options={'ordering':['-created_at'],'verbose_name':'برنامه درمان','verbose_name_plural':'برنامه‌های درمان'}),
        migrations.CreateModel(name='TreatmentSession', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('session_date',models.DateTimeField(verbose_name='زمان جلسه')),
            ('duration_minutes',models.PositiveSmallIntegerField(default=30,verbose_name='مدت جلسه (دقیقه)')),
            ('progress_note',models.TextField(blank=True,verbose_name='یادداشت پیشرفت')),
            ('completed',models.BooleanField(default=False,verbose_name='جلسه انجام شد')),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('appointment',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.appointment',verbose_name='نوبت مرتبط')),
            ('plan',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='sessions',to='core.treatmentplan',verbose_name='برنامه درمان')),
            ('therapist',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.staffmember',verbose_name='درمانگر')),
        ], options={'ordering':['-session_date'],'verbose_name':'جلسه درمان','verbose_name_plural':'جلسات درمان'}),
        migrations.CreateModel(name='WorkSchedule', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('weekday',models.PositiveSmallIntegerField(choices=[(0,'شنبه'),(1,'یکشنبه'),(2,'دوشنبه'),(3,'سه‌شنبه'),(4,'چهارشنبه'),(5,'پنجشنبه'),(6,'جمعه')],verbose_name='روز هفته')),
            ('start_time',models.TimeField(verbose_name='شروع')),('end_time',models.TimeField(verbose_name='پایان')),
            ('is_closed',models.BooleanField(default=False,verbose_name='تعطیل')),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='work_schedules',to='core.branch',verbose_name='شعبه')),
        ], options={'ordering':['branch','weekday','start_time'],'verbose_name':'برنامه کاری شعبه','verbose_name_plural':'برنامه کاری شعبه‌ها'}),
        migrations.CreateModel(name='TherapistAvailability', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('weekday',models.PositiveSmallIntegerField(choices=[(0,'شنبه'),(1,'یکشنبه'),(2,'دوشنبه'),(3,'سه‌شنبه'),(4,'چهارشنبه'),(5,'پنجشنبه'),(6,'جمعه')],verbose_name='روز هفته')),
            ('start_time',models.TimeField(verbose_name='شروع')),('end_time',models.TimeField(verbose_name='پایان')),
            ('is_available',models.BooleanField(default=True,verbose_name='در دسترس')),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to='core.branch',verbose_name='شعبه')),
            ('therapist',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='availability',to='core.staffmember',verbose_name='درمانگر')),
        ], options={'ordering':['weekday','start_time'],'verbose_name':'زمان در دسترس درمانگر','verbose_name_plural':'زمان‌های در دسترس درمانگران'}),
        migrations.CreateModel(name='Holiday', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('date',models.DateField(verbose_name='تاریخ تعطیلی')),('title',models.CharField(blank=True,max_length=150,verbose_name='عنوان')),
            ('is_all_day',models.BooleanField(default=True,verbose_name='تمام روز')),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='holiday_dates',to='core.branch',verbose_name='شعبه')),
        ], options={'ordering':['date'],'verbose_name':'تعطیلی','verbose_name_plural':'تعطیلات'}),
        migrations.AddConstraint(model_name='holiday', constraint=models.UniqueConstraint(fields=('branch','date'),name='uniq_branch_holiday_date')),
        migrations.CreateModel(name='Invoice', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('number',models.CharField(max_length=40,unique=True,verbose_name='شماره فاکتور')),
            ('description',models.CharField(blank=True,max_length=250,verbose_name='شرح')),
            ('total_amount',models.PositiveBigIntegerField(default=0,verbose_name='مبلغ کل (ریال)')),
            ('state',models.CharField(choices=[('draft','پیش‌نویس'),('issued','صادرشده'),('partial','پرداخت ناقص'),('paid','تسویه‌شده'),('void','باطل‌شده')],default='draft',max_length=10,verbose_name='وضعیت')),
            ('issued_at',models.DateField(blank=True,null=True,verbose_name='تاریخ صدور')),('due_date',models.DateField(blank=True,null=True,verbose_name='سررسید')),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='core.branch',verbose_name='شعبه')),
            ('patient',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='invoices',to='core.patient',verbose_name='مراجع')),
        ], options={'ordering':['-created_at'],'verbose_name':'فاکتور','verbose_name_plural':'فاکتورها'}),
        migrations.CreateModel(name='Payment', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('amount',models.PositiveBigIntegerField(verbose_name='مبلغ (ریال)')),
            ('method',models.CharField(choices=[('cash','نقدی'),('card','کارت‌خوان'),('transfer','انتقال بانکی'),('other','سایر')],default='card',max_length=12,verbose_name='روش پرداخت')),
            ('reference',models.CharField(blank=True,max_length=100,verbose_name='شماره پیگیری')),
            ('paid_at',models.DateTimeField(auto_now_add=True,verbose_name='زمان پرداخت')),
            ('invoice',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='payments',to='core.invoice',verbose_name='فاکتور')),
            ('received_by',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL,verbose_name='دریافت‌کننده')),
        ], options={'ordering':['-paid_at'],'verbose_name':'پرداخت','verbose_name_plural':'پرداخت‌ها'}),
        migrations.CreateModel(name='Expense', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('title',models.CharField(max_length=180,verbose_name='عنوان هزینه')),('amount',models.PositiveBigIntegerField(verbose_name='مبلغ (ریال)')),
            ('expense_date',models.DateField(verbose_name='تاریخ هزینه')),('description',models.TextField(blank=True,verbose_name='توضیحات')),
            ('branch',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='core.branch',verbose_name='شعبه')),
            ('created_by',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
        ], options={'ordering':['-expense_date'],'verbose_name':'هزینه','verbose_name_plural':'هزینه‌ها'}),
        migrations.CreateModel(name='Notification', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('title',models.CharField(max_length=180,verbose_name='عنوان')),('body',models.TextField(verbose_name='متن پیام')),
            ('channel',models.CharField(choices=[('dashboard','داخل پنل'),('sms','پیامک (نیازمند اتصال سرویس)'),('email','ایمیل')],default='dashboard',max_length=12,verbose_name='کانال')),
            ('recipient',models.CharField(blank=True,max_length=150,verbose_name='گیرنده')),('branch',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='core.branch',verbose_name='شعبه مرتبط')),('is_sent',models.BooleanField(default=False,verbose_name='ارسال شده')),
            ('created_at',models.DateTimeField(auto_now_add=True)),
        ], options={'ordering':['-created_at'],'verbose_name':'اعلان','verbose_name_plural':'اعلان‌ها'}),
        migrations.CreateModel(name='MessageTemplate', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('name',models.CharField(max_length=120,unique=True,verbose_name='نام قالب')),('subject',models.CharField(blank=True,max_length=180,verbose_name='موضوع')),
            ('body',models.TextField(verbose_name='متن قالب')),
            ('channel',models.CharField(choices=[('dashboard','داخل پنل'),('sms','پیامک (نیازمند اتصال سرویس)'),('email','ایمیل')],default='sms',max_length=12,verbose_name='کانال')),
            ('is_active',models.BooleanField(default=True,verbose_name='فعال')),
        ], options={'verbose_name':'قالب پیام','verbose_name_plural':'قالب‌های پیام'}),
        migrations.CreateModel(name='AppointmentStatusHistory', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('old_status',models.CharField(blank=True,choices=[('pending','در انتظار بررسی'),('confirmed','تأیید شده'),('rejected','رد شده'),('cancelled','لغو شده'),('completed','انجام شده')],max_length=20,verbose_name='وضعیت قبلی')),
            ('new_status',models.CharField(choices=[('pending','در انتظار بررسی'),('confirmed','تأیید شده'),('rejected','رد شده'),('cancelled','لغو شده'),('completed','انجام شده')],max_length=20,verbose_name='وضعیت جدید')),
            ('note',models.TextField(blank=True,verbose_name='یادداشت')),('created_at',models.DateTimeField(auto_now_add=True)),
            ('appointment',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='status_history',to='core.appointment')),
            ('changed_by',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
        ], options={'ordering':['-created_at'],'verbose_name':'تاریخچه وضعیت نوبت','verbose_name_plural':'تاریخچه وضعیت نوبت‌ها'}),
    ]
