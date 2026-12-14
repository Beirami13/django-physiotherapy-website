
import uuid

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'در انتظار بررسی'
        CONFIRMED = 'confirmed', 'تأیید شده'
        REJECTED = 'rejected', 'رد شده'
        CANCELLED = 'cancelled', 'لغو شده'
        COMPLETED = 'completed', 'انجام شده'

    tracking_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    patient = models.ForeignKey(
        'Patient',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
        verbose_name='پرونده مراجع'
    )
    clinic_service = models.ForeignKey(
        'ClinicService',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='خدمت ثبت‌شده'
    )
    therapist = models.ForeignKey(
        'StaffMember',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='درمانگر'
    )
    full_name = models.CharField('نام و نام خانوادگی', max_length=150)
    phone = models.CharField('شماره تماس', max_length=20)
    branch = models.CharField('شعبه', max_length=100)
    service = models.CharField('خدمت موردنظر', max_length=150, blank=True)
    preferred_date = models.DateField('تاریخ ترجیحی', null=True, blank=True)
    preferred_time = models.CharField('بازه زمانی ترجیحی', max_length=40, blank=True)
    start_time = models.TimeField('ساعت نوبت', null=True, blank=True)
    note = models.TextField('توضیح', blank=True)
    status = models.CharField(
        'وضعیت',
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    manager_note = models.TextField('یادداشت مدیر', blank=True)
    created_at = models.DateTimeField('زمان ثبت', auto_now_add=True)
    updated_at = models.DateTimeField('آخرین تغییر', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'درخواست نوبت'
        verbose_name_plural = 'درخواست‌های نوبت'

    def __str__(self):
        return f'{self.full_name} - {self.get_status_display()}'


class ActivityLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    action = models.CharField(max_length=180)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'گزارش فعالیت'
        verbose_name_plural = 'گزارش فعالیت‌ها'

    def save(self, *args, **kwargs):
        self.action = self.action[:180]
        super().save(*args, **kwargs)


class Branch(models.Model):
    name = models.CharField('نام شعبه', max_length=120)
    slug = models.SlugField('شناسه نشانی', unique=True)
    address = models.TextField('آدرس', blank=True)
    phone = models.CharField('تلفن', max_length=30, blank=True)
    working_hours = models.TextField('ساعات کاری', blank=True)
    holidays = models.TextField('تعطیلات', blank=True)
    map_url = models.URLField('پیوند نقشه', blank=True)
    image = models.ImageField('تصویر شعبه', upload_to='branches/', blank=True)
    is_active = models.BooleanField('فعال', default=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'شعبه'
        verbose_name_plural = 'شعبه‌ها'

    def __str__(self):
        return self.name


class ClinicService(models.Model):
    title = models.CharField('عنوان خدمت', max_length=150)
    description = models.TextField('توضیحات', blank=True)
    duration_minutes = models.PositiveSmallIntegerField('مدت (دقیقه)', default=30)
    is_active = models.BooleanField('فعال', default=True)
    branches = models.ManyToManyField(
        'Branch',
        blank=True,
        verbose_name='شعبه‌های ارائه‌دهنده'
    )

    class Meta:
        ordering = ['title']
        verbose_name = 'خدمت'
        verbose_name_plural = 'خدمات'

    def __str__(self):
        return self.title


class StaffMember(models.Model):
    full_name = models.CharField('نام و نام خانوادگی', max_length=150)
    title = models.CharField('عنوان/تخصص', max_length=150, blank=True)
    bio = models.TextField('معرفی', blank=True)
    photo = models.ImageField('تصویر', upload_to='staff/', blank=True)
    branches = models.ManyToManyField(
        Branch,
        blank=True,
        verbose_name='شعبه‌ها'
    )
    services = models.ManyToManyField(
        ClinicService,
        blank=True,
        verbose_name='خدمات'
    )
    is_active = models.BooleanField('فعال', default=True)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'کارمند'
        verbose_name_plural = 'کارکنان'

    def __str__(self):
        return self.full_name


class Equipment(models.Model):
    name = models.CharField('نام دستگاه', max_length=150)
    model = models.CharField('مدل', max_length=120, blank=True)
    description = models.TextField('توضیحات', blank=True)
    image = models.ImageField('تصویر دستگاه', upload_to='equipment/', blank=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='شعبه'
    )
    is_active = models.BooleanField('فعال', default=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'دستگاه'
        verbose_name_plural = 'تجهیزات'

    def __str__(self):
        return self.name


class Article(models.Model):
    class State(models.TextChoices):
        DRAFT = 'draft', 'پیش‌نویس'
        PUBLISHED = 'published', 'منتشرشده'

    title = models.CharField('عنوان', max_length=200)
    slug = models.SlugField('شناسه نشانی', unique=True)
    category = models.CharField('دسته‌بندی', max_length=100, blank=True)
    excerpt = models.CharField('خلاصه', max_length=300, blank=True)
    body = models.TextField('متن مقاله')
    cover = models.ImageField('تصویر شاخص', upload_to='articles/', blank=True)
    state = models.CharField(
        'وضعیت',
        max_length=12,
        choices=State.choices,
        default=State.DRAFT
    )
    published_at = models.DateTimeField('زمان انتشار', null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        verbose_name = 'مقاله'
        verbose_name_plural = 'مقالات'

    def save(self, *args, **kwargs):
        if self.state == self.State.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Exercise(models.Model):
    title = models.CharField('عنوان تمرین', max_length=180)
    body_area = models.CharField('ناحیه بدن', max_length=100, blank=True)
    instructions = models.TextField('روش انجام', blank=True)
    cautions = models.TextField('نکات احتیاطی', blank=True)

    image = models.ImageField(
        'تصویر تمرین',
        upload_to='exercises/',
        blank=True
    )

    video_file = models.FileField(
        'ویدئوی تمرین',
        upload_to='exercises/videos/',
        blank=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['mp4', 'webm', 'mov']
            )
        ]
    )

    video_thumbnail = models.ImageField(
        'تصویر کاور ویدئو',
        upload_to='exercises/thumbnails/',
        blank=True
    )

    is_published = models.BooleanField(
        'منتشر شود',
        default=False
    )

    class Meta:
        ordering = ['title']
        verbose_name = 'تمرین'
        verbose_name_plural = 'تمرین‌ها'

    def __str__(self):
        return self.title

    @property
    def has_video(self):
        return bool(self.video_file)


class GalleryImage(models.Model):
    title = models.CharField('عنوان تصویر', max_length=150)
    image = models.ImageField('تصویر', upload_to='gallery/')
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='شعبه'
    )
    is_published = models.BooleanField('نمایش در سایت', default=False)

    class Meta:
        ordering = ['title']
        verbose_name = 'تصویر گالری'
        verbose_name_plural = 'گالری'

    def __str__(self):
        return self.title


class Review(models.Model):
    author_name = models.CharField('نام ارسال‌کننده', max_length=120)
    text = models.TextField('متن نظر')
    branch_name = models.CharField('شعبه', max_length=120, blank=True)
    rating = models.PositiveSmallIntegerField('امتیاز', default=5)
    is_approved = models.BooleanField('تأیید انتشار', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'نظر'
        verbose_name_plural = 'نظرات'

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.rating is not None and not 1 <= self.rating <= 5:
            raise ValidationError({
                'rating': 'امتیاز باید بین ۱ تا ۵ باشد.'
            })

    def __str__(self):
        return self.author_name


class ManagerAccess(models.Model):
    MODULES = [
        ('appointments', 'نوبت‌ها'),
        ('branches', 'شعبه‌ها'),
        ('services', 'خدمات'),
        ('staff', 'کارکنان'),
        ('equipment', 'تجهیزات'),
        ('articles', 'مقالات'),
        ('exercises', 'تمرین‌ها'),
        ('gallery', 'گالری'),
        ('reviews', 'نظرات'),
        ('reports', 'گزارش فعالیت'),
        ('patients', 'مراجعان'),
        ('patient_notes', 'یادداشت پرونده'),
        ('treatment_plans', 'برنامه‌های درمان'),
        ('treatment_sessions', 'جلسات درمان'),
        ('invoices', 'فاکتورها'),
        ('payments', 'پرداخت‌ها'),
        ('expenses', 'هزینه‌ها'),
        ('schedules', 'برنامه کاری'),
        ('availability', 'زمان‌های درمانگر'),
        ('holidays', 'تعطیلات'),
        ('notifications', 'اعلان‌ها'),
        ('message_templates', 'قالب پیام‌ها'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='clinic_access'
    )
    module = models.CharField(
        'بخش',
        max_length=30,
        choices=MODULES
    )
    can_view = models.BooleanField('مشاهده', default=True)
    can_add = models.BooleanField('افزودن', default=False)
    can_change = models.BooleanField('ویرایش', default=False)
    can_delete = models.BooleanField('حذف', default=False)
    branches = models.ManyToManyField(
        Branch,
        blank=True,
        verbose_name='محدود به شعبه‌ها'
    )

    class Meta:
        unique_together = [('user', 'module')]
        verbose_name = 'دسترسی مدیر'
        verbose_name_plural = 'دسترسی‌های مدیران'

    def __str__(self):
        return f'{self.user} - {self.get_module_display()}'


# -------------------- پرونده مراجعان و درمان --------------------

class Patient(models.Model):
    full_name = models.CharField('نام و نام خانوادگی', max_length=150)
    phone = models.CharField('شماره تماس', max_length=20, db_index=True)
    email = models.EmailField('ایمیل', blank=True)
    birth_date = models.DateField('تاریخ تولد', null=True, blank=True)
    address = models.TextField('نشانی', blank=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        related_name='patients',
        verbose_name='شعبه'
    )
    emergency_contact = models.CharField(
        'تماس اضطراری',
        max_length=150,
        blank=True
    )
    created_at = models.DateTimeField('تاریخ تشکیل پرونده', auto_now_add=True)
    updated_at = models.DateTimeField('آخرین ویرایش', auto_now=True)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'مراجع'
        verbose_name_plural = 'مراجعان'
        indexes = [
            models.Index(fields=['phone', 'branch'])
        ]

    def __str__(self):
        return f'{self.full_name} - {self.phone}'


class PatientNote(models.Model):
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='notes',
        verbose_name='مراجع'
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='ثبت‌کننده'
    )
    note = models.TextField('یادداشت محرمانه')
    created_at = models.DateTimeField('زمان ثبت', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'یادداشت پرونده'
        verbose_name_plural = 'یادداشت‌های پرونده'

    def __str__(self):
        return f'یادداشت {self.patient}'


class TreatmentPlan(models.Model):
    class State(models.TextChoices):
        ACTIVE = 'active', 'فعال'
        COMPLETED = 'completed', 'تکمیل‌شده'
        CANCELLED = 'cancelled', 'لغوشده'

    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name='treatment_plans',
        verbose_name='مراجع'
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        verbose_name='شعبه'
    )
    therapist = models.ForeignKey(
        StaffMember,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='درمانگر'
    )
    title = models.CharField('عنوان برنامه', max_length=180)
    clinical_summary = models.TextField(
        'خلاصه ارزیابی و برنامه درمان',
        blank=True
    )
    start_date = models.DateField('تاریخ شروع', null=True, blank=True)
    end_date = models.DateField('تاریخ پایان', null=True, blank=True)
    state = models.CharField(
        'وضعیت',
        max_length=12,
        choices=State.choices,
        default=State.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'برنامه درمان'
        verbose_name_plural = 'برنامه‌های درمان'

    def clean(self):
        from django.core.exceptions import ValidationError

        errors = {}

        if (
            self.patient_id
            and self.branch_id
            and self.patient.branch_id != self.branch_id
        ):
            errors['patient'] = 'شعبه مراجع و برنامه درمان باید یکسان باشد.'

        if (
            self.therapist_id
            and self.branch_id
            and not self.therapist.branches.filter(
                pk=self.branch_id
            ).exists()
        ):
            errors['therapist'] = 'درمانگر به شعبه انتخاب‌شده اختصاص ندارد.'

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f'{self.patient} - {self.title}'


class TreatmentSession(models.Model):
    plan = models.ForeignKey(
        TreatmentPlan,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name='برنامه درمان'
    )
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='نوبت مرتبط'
    )
    therapist = models.ForeignKey(
        StaffMember,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='درمانگر'
    )
    session_date = models.DateTimeField('زمان جلسه')
    duration_minutes = models.PositiveSmallIntegerField(
        'مدت جلسه (دقیقه)',
        default=30
    )
    progress_note = models.TextField('یادداشت پیشرفت', blank=True)
    completed = models.BooleanField('جلسه انجام شد', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-session_date']
        verbose_name = 'جلسه درمان'
        verbose_name_plural = 'جلسات درمان'

    def clean(self):
        from django.core.exceptions import ValidationError

        if (
            self.duration_minutes is not None
            and self.duration_minutes < 1
        ):
            raise ValidationError({
                'duration_minutes': 'مدت جلسه باید بیشتر از صفر باشد.'
            })

        if (
            self.therapist_id
            and self.plan_id
            and not self.therapist.branches.filter(
                pk=self.plan.branch_id
            ).exists()
        ):
            raise ValidationError({
                'therapist': 'درمانگر به شعبه برنامه درمان اختصاص ندارد.'
            })

    def __str__(self):
        return f'{self.plan} - {self.session_date:%Y-%m-%d}'


# -------------------- زمان‌بندی --------------------

class WorkSchedule(models.Model):
    WEEKDAYS = [
        (0, 'شنبه'),
        (1, 'یکشنبه'),
        (2, 'دوشنبه'),
        (3, 'سه‌شنبه'),
        (4, 'چهارشنبه'),
        (5, 'پنجشنبه'),
        (6, 'جمعه')
    ]

    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='work_schedules',
        verbose_name='شعبه'
    )
    weekday = models.PositiveSmallIntegerField(
        'روز هفته',
        choices=WEEKDAYS
    )
    start_time = models.TimeField('شروع')
    end_time = models.TimeField('پایان')
    is_closed = models.BooleanField('تعطیل', default=False)

    class Meta:
        ordering = ['branch', 'weekday', 'start_time']
        verbose_name = 'برنامه کاری شعبه'
        verbose_name_plural = 'برنامه کاری شعبه‌ها'

    def clean(self):
        from django.core.exceptions import ValidationError

        if (
            not self.is_closed
            and self.start_time
            and self.end_time
            and self.end_time <= self.start_time
        ):
            raise ValidationError({
                'end_time': 'ساعت پایان باید بعد از ساعت شروع باشد.'
            })

        if (
            not self.is_closed
            and self.branch_id
            and self.weekday is not None
            and self.start_time
            and self.end_time
        ):
            overlap = WorkSchedule.objects.filter(
                branch_id=self.branch_id,
                weekday=self.weekday,
                is_closed=False,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            )

            if self.pk:
                overlap = overlap.exclude(pk=self.pk)

            if overlap.exists():
                raise ValidationError(
                    'بازه کاری با برنامه دیگری هم‌پوشانی دارد.'
                )

    def __str__(self):
        return f'{self.branch} - {self.get_weekday_display()}'


class TherapistAvailability(models.Model):
    therapist = models.ForeignKey(
        StaffMember,
        on_delete=models.CASCADE,
        related_name='availability',
        verbose_name='درمانگر'
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        verbose_name='شعبه'
    )
    weekday = models.PositiveSmallIntegerField(
        'روز هفته',
        choices=WorkSchedule.WEEKDAYS
    )
    start_time = models.TimeField('شروع')
    end_time = models.TimeField('پایان')
    is_available = models.BooleanField('در دسترس', default=True)

    class Meta:
        ordering = ['weekday', 'start_time']
        verbose_name = 'زمان در دسترس درمانگر'
        verbose_name_plural = 'زمان‌های در دسترس درمانگران'

    def clean(self):
        from django.core.exceptions import ValidationError

        if (
            self.end_time
            and self.start_time
            and self.end_time <= self.start_time
        ):
            raise ValidationError({
                'end_time': 'ساعت پایان باید بعد از ساعت شروع باشد.'
            })

        if (
            self.therapist_id
            and self.branch_id
            and not self.therapist.branches.filter(
                pk=self.branch_id
            ).exists()
        ):
            raise ValidationError({
                'therapist': 'درمانگر به این شعبه اختصاص ندارد.'
            })

        if not (
            self.therapist_id
            and self.branch_id
            and self.weekday is not None
            and self.start_time
            and self.end_time
        ):
            return

        overlap = TherapistAvailability.objects.filter(
            therapist_id=self.therapist_id,
            branch_id=self.branch_id,
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        )

        if self.pk:
            overlap = overlap.exclude(pk=self.pk)

        if overlap.exists():
            raise ValidationError(
                'زمان در دسترس با بازه دیگری هم‌پوشانی دارد.'
            )

    def __str__(self):
        return f'{self.therapist} - {self.get_weekday_display()}'


class Holiday(models.Model):
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='holiday_dates',
        verbose_name='شعبه'
    )
    date = models.DateField('تاریخ تعطیلی')
    title = models.CharField('عنوان', max_length=150, blank=True)
    is_all_day = models.BooleanField('تمام روز', default=True)

    class Meta:
        ordering = ['date']
        verbose_name = 'تعطیلی'
        verbose_name_plural = 'تعطیلات'
        constraints = [
            models.UniqueConstraint(
                fields=['branch', 'date'],
                name='uniq_branch_holiday_date'
            )
        ]

    def __str__(self):
        return f'{self.branch} - {self.date}'


# -------------------- مالی --------------------

class Invoice(models.Model):
    class State(models.TextChoices):
        DRAFT = 'draft', 'پیش‌نویس'
        ISSUED = 'issued', 'صادرشده'
        PARTIAL = 'partial', 'پرداخت ناقص'
        PAID = 'paid', 'تسویه‌شده'
        VOID = 'void', 'باطل‌شده'

    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name='invoices',
        verbose_name='مراجع'
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        verbose_name='شعبه'
    )
    number = models.CharField('شماره فاکتور', max_length=40, unique=True)
    description = models.CharField('شرح', max_length=250, blank=True)
    total_amount = models.PositiveBigIntegerField(
        'مبلغ کل (ریال)',
        default=0
    )
    state = models.CharField(
        'وضعیت',
        max_length=10,
        choices=State.choices,
        default=State.DRAFT
    )
    issued_at = models.DateField('تاریخ صدور', null=True, blank=True)
    due_date = models.DateField('سررسید', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'فاکتور'
        verbose_name_plural = 'فاکتورها'

    def clean(self):
        from django.core.exceptions import ValidationError

        if (
            self.patient_id
            and self.branch_id
            and self.patient.branch_id != self.branch_id
        ):
            raise ValidationError({
                'patient': 'شعبه مراجع و فاکتور باید یکسان باشد.'
            })

        if self.pk and self.total_amount is not None:
            paid = self.payments.aggregate(
                total=models.Sum('amount')
            )['total'] or 0

            if paid > self.total_amount:
                raise ValidationError({
                    'total_amount': (
                        'مبلغ فاکتور نمی‌تواند از مجموع پرداخت‌های '
                        'ثبت‌شده کمتر باشد.'
                    )
                })

    def __str__(self):
        return self.number


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = 'cash', 'نقدی'
        CARD = 'card', 'کارت‌خوان'
        TRANSFER = 'transfer', 'انتقال بانکی'
        OTHER = 'other', 'سایر'

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name='فاکتور'
    )
    amount = models.PositiveBigIntegerField('مبلغ (ریال)')
    method = models.CharField(
        'روش پرداخت',
        max_length=12,
        choices=Method.choices,
        default=Method.CARD
    )
    reference = models.CharField('شماره پیگیری', max_length=100, blank=True)
    paid_at = models.DateTimeField('زمان پرداخت', auto_now_add=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='دریافت‌کننده'
    )

    class Meta:
        ordering = ['-paid_at']
        verbose_name = 'پرداخت'
        verbose_name_plural = 'پرداخت‌ها'

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.amount is None:
            return

        if self.amount <= 0:
            raise ValidationError({
                'amount': 'مبلغ پرداخت باید بیشتر از صفر باشد.'
            })

        if self.invoice_id:
            if self.invoice.state == Invoice.State.VOID:
                raise ValidationError({
                    'invoice': 'برای فاکتور باطل‌شده پرداخت ثبت نمی‌شود.'
                })

            already = self.invoice.payments.exclude(
                pk=self.pk
            ).aggregate(
                total=models.Sum('amount')
            )['total'] or 0

            if already + self.amount > self.invoice.total_amount:
                raise ValidationError({
                    'amount': 'مبلغ پرداخت از مانده فاکتور بیشتر است.'
                })

    def __str__(self):
        return f'{self.invoice} - {self.amount}'


class Expense(models.Model):
    branch = models.ForeignKey(
        Branch,
        on_delete=models.PROTECT,
        verbose_name='شعبه'
    )
    title = models.CharField('عنوان هزینه', max_length=180)
    amount = models.PositiveBigIntegerField('مبلغ (ریال)')
    expense_date = models.DateField('تاریخ هزینه')
    description = models.TextField('توضیحات', blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    class Meta:
        ordering = ['-expense_date']
        verbose_name = 'هزینه'
        verbose_name_plural = 'هزینه‌ها'

    def __str__(self):
        return self.title


# -------------------- اعلان‌ها و پیام‌ها --------------------

class Notification(models.Model):
    class Channel(models.TextChoices):
        DASHBOARD = 'dashboard', 'داخل پنل'
        SMS = 'sms', 'پیامک (نیازمند اتصال سرویس)'
        EMAIL = 'email', 'ایمیل'

    title = models.CharField('عنوان', max_length=180)
    body = models.TextField('متن پیام')
    channel = models.CharField(
        'کانال',
        max_length=12,
        choices=Channel.choices,
        default=Channel.DASHBOARD
    )
    recipient = models.CharField('گیرنده', max_length=150, blank=True)
    branch = models.ForeignKey(
        Branch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='شعبه مرتبط'
    )
    is_sent = models.BooleanField('ارسال شده', default=False)
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        editable=False,
        related_name='alerts'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'اعلان'
        verbose_name_plural = 'اعلان‌ها'

    def __str__(self):
        return self.title


class MessageTemplate(models.Model):
    name = models.CharField('نام قالب', max_length=120, unique=True)
    subject = models.CharField('موضوع', max_length=180, blank=True)
    body = models.TextField('متن قالب')
    channel = models.CharField(
        'کانال',
        max_length=12,
        choices=Notification.Channel.choices,
        default=Notification.Channel.SMS
    )
    is_active = models.BooleanField('فعال', default=True)

    class Meta:
        verbose_name = 'قالب پیام'
        verbose_name_plural = 'قالب‌های پیام'

    def __str__(self):
        return self.name


class AppointmentStatusHistory(models.Model):
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.CASCADE,
        related_name='status_history'
    )
    old_status = models.CharField(
        'وضعیت قبلی',
        max_length=20,
        choices=Appointment.Status.choices,
        blank=True
    )
    new_status = models.CharField(
        'وضعیت جدید',
        max_length=20,
        choices=Appointment.Status.choices
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    note = models.TextField('یادداشت', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'تاریخچه وضعیت نوبت'
        verbose_name_plural = 'تاریخچه وضعیت نوبت‌ها'

    def __str__(self):
        return (
            f'{self.appointment} - '
            f'{self.get_new_status_display()}'
        )


class NotificationRead(models.Model):
    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='reads'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['notification', 'user'],
                name='uniq_notification_read'
            )
        ]
