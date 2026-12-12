"""اعلان‌های داخل پنل و ارسال پیامک/ایمیل."""
import json
import logging
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q

from .jalali import jalali_text
from .models import Branch, ManagerAccess, MessageTemplate, Notification
from .roles import is_developer

logger = logging.getLogger(__name__)

# نام قالب در پنل ← متن پیش‌فرض. متغیرها: {name} {date} {time} {branch} {code}
STATUS_MESSAGES = {
    'received': ('appointment_received', '{name} عزیز، درخواست نوبت شما ثبت شد و پس از بررسی نتیجه اعلام می‌شود. کد پیگیری: {code}'),
    'confirmed': ('appointment_confirmed', '{name} عزیز، نوبت شما تأیید شد. {date} {time} - {branch}'),
    'rejected': ('appointment_rejected', '{name} عزیز، متأسفانه درخواست نوبت شما تأیید نشد. برای هماهنگی تماس بگیرید.'),
    'cancelled': ('appointment_cancelled', '{name} عزیز، نوبت شما لغو شد.'),
}


def sms_enabled():
    return bool(settings.KAVENEGAR_API_KEY)


def send_sms(phone, text):
    if not sms_enabled() or not phone:
        return False
    params = {'receptor': phone, 'message': text}
    if settings.KAVENEGAR_SENDER:
        params['sender'] = settings.KAVENEGAR_SENDER
    url = f'https://api.kavenegar.com/v1/{settings.KAVENEGAR_API_KEY}/sms/send.json'
    try:
        with urlopen(url, data=urlencode(params).encode(), timeout=8) as response:
            return json.load(response).get('return', {}).get('status') == 200
    except Exception as exc:  # خطای سرویس پیامک نباید ثبت نوبت را متوقف کند
        logger.warning('SMS failed: %s', type(exc).__name__)
        return False


def send_email(address, subject, text):
    if not settings.EMAIL_HOST_CONFIGURED or not address:
        return False
    try:
        return send_mail(subject, text, settings.DEFAULT_FROM_EMAIL, [address]) == 1
    except Exception as exc:
        logger.warning('Email failed: %s', type(exc).__name__)
        return False


def deliver(notification):
    if notification.channel == Notification.Channel.SMS:
        return send_sms(notification.recipient, notification.body)
    if notification.channel == Notification.Channel.EMAIL:
        return send_email(notification.recipient, notification.title, notification.body)
    return False


def notify_staff(appointment, title):
    lines = [f'{appointment.full_name} - {appointment.phone}', f'شعبه: {appointment.branch}']
    if appointment.preferred_date:
        time = f' ساعت {appointment.start_time:%H:%M}' if appointment.start_time else ''
        lines.append(f'تاریخ: {jalali_text(appointment.preferred_date)}{time}')
    if appointment.service:
        lines.append(f'خدمت: {appointment.service}')
    return Notification.objects.create(
        title=title[:180], body='\n'.join(lines), appointment=appointment,
        branch=Branch.objects.filter(name=appointment.branch).first())


def notify_patient(appointment, event):
    if event not in STATUS_MESSAGES:
        return
    name, default = STATUS_MESSAGES[event]
    values = {
        '{name}': appointment.full_name, '{branch}': appointment.branch,
        '{date}': jalali_text(appointment.preferred_date),
        '{time}': f'{appointment.start_time:%H:%M}' if appointment.start_time else appointment.preferred_time,
        '{code}': str(appointment.tracking_code),
    }
    email = appointment.patient.email if appointment.patient else ''
    for channel, recipient in (('sms', appointment.phone), ('email', email)):
        if not recipient:
            continue
        template = MessageTemplate.objects.filter(name=name if channel == 'sms' else f'{name}_email').first()
        if template and not template.is_active:
            continue
        body = template.body if template else default
        for key, value in values.items():
            body = body.replace(key, value or '')
        item = Notification(
            title=(template.subject if template and template.subject else 'وضعیت نوبت'), body=body,
            channel=channel, recipient=recipient, appointment=appointment,
            branch=Branch.objects.filter(name=appointment.branch).first())
        item.is_sent = deliver(item)
        item.save()


def inbox_for(user):
    """اعلان‌های داخل پنل که این کاربر اجازه دیدنشان را دارد."""
    items = Notification.objects.filter(channel=Notification.Channel.DASHBOARD)
    if is_developer(user):
        return items
    access = {a.module: a for a in ManagerAccess.objects.filter(user=user, can_view=True)}
    query = Q(pk__in=[])
    appointments = access.get('appointments')
    if appointments:
        part = Q(appointment__isnull=False)
        if appointments.branches.exists():
            part &= Q(branch__in=appointments.branches.all())
        query |= part
    general = access.get('notifications') or appointments
    if general:
        part = Q(appointment__isnull=True)
        if general.branches.exists():
            part &= Q(branch__in=general.branches.all()) | Q(branch__isnull=True)
        query |= part
    return items.filter(query)


def unread_count(user):
    return inbox_for(user).exclude(reads__user=user).count()
