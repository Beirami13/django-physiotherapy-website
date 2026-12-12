"""داده نمونه برای بررسی سایت و پنل.

    python manage.py seed_demo            ساخت داده نمونه
    python manage.py seed_demo --remove   حذف داده نمونه
"""
import secrets
from datetime import datetime, time, timedelta
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone

from core.booking import is_open_day
from core.models import (Appointment, Article, Branch, ClinicService, Equipment, Exercise, Expense,
                         GalleryImage, Holiday, Invoice, ManagerAccess, MessageTemplate, Notification,
                         Patient, PatientNote, Payment, Review, StaffMember, TherapistAvailability,
                         TreatmentPlan, TreatmentSession, WorkSchedule)
from core.notify import notify_staff
from core.roles import MANAGER, assign_role

TAG = '(نمونه)'
SLUG = 'demo-'
MANAGER_NAME = 'demo_manager'


def picture(color):
    from PIL import Image
    data = BytesIO()
    Image.new('RGB', (640, 400), color).save(data, 'PNG')
    return ContentFile(data.getvalue())


class Command(BaseCommand):
    help = 'ساخت یا حذف داده نمونه'

    def add_arguments(self, parser):
        parser.add_argument('--remove', action='store_true', help='حذف داده نمونه')

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('داده نمونه فقط در حالت توسعه (DEBUG) مجاز است.')
        if options['remove']:
            try:
                self.remove()
            except ProtectedError:
                raise CommandError('رکوردهایی که خودتان ساخته‌اید به داده نمونه وصل‌اند؛ اول آن‌ها را حذف کنید.')
            self.stdout.write(self.style.SUCCESS('داده نمونه حذف شد.'))
            return
        if Branch.objects.filter(slug__startswith=SLUG).exists():
            self.stdout.write('داده نمونه از قبل وجود دارد. برای ساخت دوباره اول --remove را اجرا کنید.')
            return
        if get_user_model().objects.filter(username=MANAGER_NAME).exists():
            raise CommandError(f'کاربری با نام {MANAGER_NAME} از قبل وجود دارد.')
        password = self.create()
        self.stdout.write(self.style.SUCCESS('داده نمونه ساخته شد.'))
        self.stdout.write(f'ورود مدیر: /manager/login/\nنام کاربری: {MANAGER_NAME}\nرمز عبور: {password}')

    @transaction.atomic
    def create(self):
        today = timezone.localdate()
        branches = [
            Branch.objects.create(name=f'شعبه {name} {TAG}', slug=SLUG + slug, address=f'کرج، آدرس آزمایشی {name}',
                                  phone='02600000000', working_hours='شنبه تا پنجشنبه، ۹ تا ۱۳ و ۱۶ تا ۲۰')
            for name, slug in (('عظیمیه', 'azimieh'), ('گوهردشت', 'gohardasht'))]

        services = []
        for title, minutes in (('فیزیوتراپی کمر', 45), ('توان‌بخشی زانو', 30), ('درمان دستی گردن', 30)):
            service = ClinicService.objects.create(title=f'{title} {TAG}', duration_minutes=minutes,
                                                   description='توضیح آزمایشی خدمت.')
            service.branches.set(branches)
            services.append(service)

        staff = []
        for index, name in enumerate(('سارا محمدی', 'امیر کریمی', 'نگار رضایی', 'رضا احمدی')):
            person = StaffMember.objects.create(full_name=f'{name} {TAG}', title='فیزیوتراپیست', bio='معرفی آزمایشی.')
            person.branches.add(branches[index % 2])
            person.services.set(services)
            staff.append(person)

        for branch in branches:
            for weekday in range(6):
                for start, end in ((time(9), time(13)), (time(16), time(20))):
                    WorkSchedule.objects.create(branch=branch, weekday=weekday, start_time=start, end_time=end)
                    for person in staff:
                        if person.branches.filter(pk=branch.pk).exists():
                            TherapistAvailability.objects.create(therapist=person, branch=branch, weekday=weekday,
                                                                 start_time=start, end_time=end)
            Holiday.objects.create(branch=branch, date=today + timedelta(days=20), title=f'تعطیلی {TAG}')
            Equipment.objects.create(name=f'دستگاه لیزر {TAG}', description='توضیح آزمایشی.', branch=branch)
            Expense.objects.create(branch=branch, title=f'خرید لوازم {TAG}', amount=3_500_000, expense_date=today)

        open_days, day = [], today
        while len(open_days) < 6:
            day += timedelta(days=1)
            if all(is_open_day(b, day) for b in branches):
                open_days.append(day)

        patients = []
        for index, name in enumerate(('مریم حسینی', 'علی مرادی', 'زهرا کاظمی', 'حسین صادقی', 'فاطمه نوری', 'مهدی عباسی')):
            patients.append(Patient.objects.create(full_name=f'{name} {TAG}', phone=f'0900000000{index}',
                                                   branch=branches[index % 2]))

        states = ('pending', 'pending', 'confirmed', 'confirmed', 'rejected', 'cancelled')
        appointments = []
        for index, (patient, state) in enumerate(zip(patients, states)):
            service = services[index % 3]
            therapist = staff[index % 2] if state == 'confirmed' else None
            item = Appointment.objects.create(
                patient=patient, full_name=patient.full_name, phone=patient.phone, branch=patient.branch.name,
                service=service.title, clinic_service=service, therapist=therapist,
                preferred_date=open_days[index], start_time=time(10), status=state)
            appointments.append(item)
            if state == 'pending':
                notify_staff(item, f'درخواست نوبت جدید {TAG}')
        Notification.objects.create(title=f'پیام از سایت {TAG}', body='سلام، برای مشاوره تماس بگیرید.')

        for index, patient in enumerate(patients[:4]):
            therapist = staff[index % 2]
            PatientNote.objects.create(patient=patient, note='یادداشت آزمایشی پرونده.')
            plan = TreatmentPlan.objects.create(patient=patient, branch=patient.branch, therapist=therapist,
                                                title=f'برنامه ۱۰ جلسه‌ای {TAG}', start_date=today)
            TreatmentSession.objects.create(
                plan=plan, therapist=therapist, duration_minutes=45, completed=True,
                session_date=timezone.make_aware(datetime.combine(today - timedelta(days=index + 1), time(10))))
            invoice = Invoice.objects.create(patient=patient, branch=patient.branch, number=f'DEMO-{index + 1}',
                                             total_amount=8_000_000, state='issued', issued_at=today)
            if index < 3:
                amount = 8_000_000 if index == 0 else 3_000_000
                Payment.objects.create(invoice=invoice, amount=amount)
                invoice.state = 'paid' if index == 0 else 'partial'
                invoice.save(update_fields=['state'])

        for index, title in enumerate(('مراقبت از کمر', 'تمرین بعد از آسیب زانو', 'درست نشستن پشت میز'), 1):
            Article.objects.create(title=f'{title} {TAG}', slug=f'{SLUG}article-{index}', category='آموزشی',
                                   excerpt='خلاصه آزمایشی مقاله.', body='متن آزمایشی.\nاین متن توصیه درمانی نیست.',
                                   state='published')
        for area in ('کمر', 'گردن', 'زانو', 'شانه', 'مچ و دست', 'عمومی'):
            Exercise.objects.create(title=f'تمرین {area} {TAG}', body_area=area, is_published=True,
                                    instructions='متن آزمایشی؛ دستور تمرین واقعی نیست.')
        for name, rating in (('لیلا', 5), ('پویا', 4), ('مینا', 5)):
            Review.objects.create(author_name=f'{name} {TAG}', rating=rating, text='نظر آزمایشی.',
                                  is_approved=True, branch_name=branches[0].name)
        for index, color in enumerate(('#18a6a0', '#102b46'), 1):
            image = GalleryImage(title=f'تصویر {index} {TAG}', branch=branches[0], is_published=True)
            image.image.save(f'{SLUG}{index}.png', picture(color))
        for key, text in (('appointment_confirmed', '{name}، نوبت شما: {date} ساعت {time} - {branch}'),):
            if not MessageTemplate.objects.filter(name=key).exists():
                MessageTemplate.objects.create(name=key, subject=f'تأیید نوبت {TAG}', body=text)

        password = secrets.token_urlsafe(9)
        manager = get_user_model().objects.create_user(MANAGER_NAME, password=password, first_name='مدیر',
                                                       last_name='نمونه')
        assign_role(manager, MANAGER)
        for module, _ in ManagerAccess.MODULES:
            ManagerAccess.objects.create(user=manager, module=module, can_add=True, can_change=True, can_delete=True)
        return password

    @transaction.atomic
    def remove(self):
        branches = Branch.objects.filter(slug__startswith=SLUG)
        names = list(branches.values_list('name', flat=True))
        Payment.objects.filter(invoice__branch__in=branches).delete()
        Invoice.objects.filter(branch__in=branches).delete()
        TreatmentPlan.objects.filter(branch__in=branches).delete()
        Expense.objects.filter(branch__in=branches).delete()
        Notification.objects.filter(branch__in=branches).delete()
        Notification.objects.filter(title__endswith=TAG).delete()
        Appointment.objects.filter(branch__in=names).delete()
        Patient.objects.filter(branch__in=branches).delete()
        for image in GalleryImage.objects.filter(title__endswith=TAG):
            image.image.delete(save=False)
            image.delete()
        Equipment.objects.filter(name__endswith=TAG).delete()
        Exercise.objects.filter(title__endswith=TAG).delete()
        Review.objects.filter(author_name__endswith=TAG).delete()
        Article.objects.filter(slug__startswith=SLUG).delete()
        MessageTemplate.objects.filter(subject__endswith=TAG).delete()
        ClinicService.objects.filter(title__endswith=TAG).delete()
        StaffMember.objects.filter(full_name__endswith=TAG).delete()
        branches.delete()
        get_user_model().objects.filter(username=MANAGER_NAME, last_name='نمونه').delete()
