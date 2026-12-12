"""محاسبه سانس‌های خالی و جلوگیری از تداخل نوبت‌ها."""
from datetime import datetime, timedelta

from django.conf import settings
from django.db.models import F, Q
from django.utils import timezone

from .jalali import weekday_index
from .models import Appointment, Branch, ClinicService, Holiday, TherapistAvailability

DEFAULT_DURATION = 30


def lock_branch(name):
    """داخل transaction.atomic صدا زده شود تا دو رزرو هم‌زمان پشت سر هم بررسی شوند."""
    Branch.objects.filter(name=name).update(is_active=F('is_active'))


def duration_for(service_title):
    service = ClinicService.objects.filter(title=service_title).first() if service_title else None
    return (service and service.duration_minutes) or DEFAULT_DURATION


def _minutes(value):
    return value.hour * 60 + value.minute


def has_schedule(branch):
    return branch.work_schedules.exists()


def is_open_day(branch, date):
    if Holiday.objects.filter(branch=branch, date=date, is_all_day=True).exists():
        return False
    if not has_schedule(branch):
        return True
    return branch.work_schedules.filter(weekday=weekday_index(date), is_closed=False).exists()


def active_appointments():
    """درخواست تأییدنشده فقط تا مدت محدود سانس را نگه می‌دارد."""
    limit = timezone.now() - timedelta(hours=settings.APPOINTMENT_HOLD_HOURS)
    return Appointment.objects.filter(
        Q(status=Appointment.Status.CONFIRMED) | Q(status=Appointment.Status.PENDING, created_at__gte=limit))


def _overlapping(queryset, start, duration):
    begin, end = _minutes(start), _minutes(start) + duration
    result = []
    for item in queryset.exclude(start_time=None):
        other = _minutes(item.start_time)
        if other < end and begin < other + duration_for(item.service):
            result.append(item)
    return result


def capacity(branch, date, start, duration):
    """تعداد درمانگران حاضر در آن بازه؛ اگر زمان درمانگران تعریف نشده باشد، یک نفر."""
    records = TherapistAvailability.objects.filter(branch=branch)
    if not records.exists():
        return 1
    begin, end = _minutes(start), _minutes(start) + duration
    return len({r.therapist_id for r in records.filter(weekday=weekday_index(date), is_available=True,
                                                         therapist__is_active=True)
                if _minutes(r.start_time) <= begin and end <= _minutes(r.end_time)})


def is_free(branch, date, start, service_title='', exclude_pk=None):
    duration = duration_for(service_title)
    queryset = active_appointments().filter(branch=branch.name, preferred_date=date).exclude(pk=exclude_pk)
    return len(_overlapping(queryset, start, duration)) < capacity(branch, date, start, duration)


def therapist_busy(therapist, date, start, service_title='', exclude_pk=None):
    queryset = active_appointments().filter(therapist=therapist, preferred_date=date).exclude(pk=exclude_pk)
    return bool(_overlapping(queryset, start, duration_for(service_title)))


def available_slots(branch, date, service_title=''):
    today = timezone.localdate()
    if date < today or not is_open_day(branch, date):
        return []
    duration = duration_for(service_title)
    now = timezone.localtime()
    slots = []
    for shift in branch.work_schedules.filter(weekday=weekday_index(date), is_closed=False).order_by('start_time'):
        current = datetime.combine(date, shift.start_time)
        end = datetime.combine(date, shift.end_time)
        while current + timedelta(minutes=duration) <= end:
            start = current.time()
            if not (date == today and _minutes(start) <= _minutes(now.time())) and is_free(branch, date, start, service_title):
                slots.append(start)
            current += timedelta(minutes=duration)
    return slots


def check_time(branch_name, date, start, service='', therapist=None, exclude_pk=None):
    """متن خطا برمی‌گرداند؛ اگر مشکلی نباشد رشته خالی."""
    if not start:
        return ''
    if not date:
        return 'برای انتخاب ساعت، تاریخ را هم وارد کنید.'
    branch = Branch.objects.filter(name=branch_name).first()
    if branch:
        if not is_open_day(branch, date):
            return 'شعبه در این روز تعطیل است.'
        if not is_free(branch, date, start, service, exclude_pk):
            return 'ظرفیت این ساعت تکمیل است.'
    if therapist and therapist_busy(therapist, date, start, service, exclude_pk):
        return 'این درمانگر در این ساعت نوبت دیگری دارد.'
    return ''
