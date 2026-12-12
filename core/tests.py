from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (Appointment, Branch, Exercise, Invoice, ManagerAccess, Notification,
                     Patient, Payment, Review)
from .roles import DEVELOPER, MANAGER, assign_role
from .views_dashboard import CMS


class PublicSiteTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.branch = Branch.objects.create(name='شعبه آزمایشی', slug='test')

    def booking(self, **extra):
        data = {'full_name': 'علی رضایی', 'phone': '۰۹۱۲ ۳۴۵ ۶۷۸۹', 'branch': self.branch.name}
        data.update(extra)
        return self.client.post(reverse('booking'), data)

    def test_all_pages_open(self):
        for name in ['home', 'about', 'services', 'team', 'branches', 'exercises', 'reviews',
                     'booking', 'blog', 'contact', 'manager_login']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_booking_normalizes_persian_phone(self):
        self.assertEqual(self.booking().status_code, 200)
        self.assertEqual(Appointment.objects.get().phone, '09123456789')

    def test_booking_rejects_bad_input(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        for extra in ({'phone': 'abcdefghijk'}, {'branch': 'fake'}, {'preferred_date': yesterday}):
            self.booking(**extra)
        self.assertFalse(Appointment.objects.exists())

    def test_branch_preselected(self):
        response = self.client.get(reverse('booking'), {'branch': self.branch.pk})
        self.assertContains(response, 'required checked')

    def test_review_waits_for_approval(self):
        self.client.post(reverse('reviews'), {'name': 'a', 'rating': 4, 'text': 'good', 'branch': self.branch.pk})
        review = Review.objects.get()
        self.assertFalse(review.is_approved)
        self.assertEqual(review.branch_name, self.branch.name)
        review.is_approved = True
        review.save()
        response = self.client.get(reverse('reviews'))
        self.assertEqual(response.context['rating']['stars'], 4)

    def test_contact_saves_message(self):
        self.client.post(reverse('contact'), {'name': 'علی رضایی', 'phone': '09123456789', 'message': 'سلام'})
        self.assertEqual(Notification.objects.count(), 1)

    def test_exercise_with_persian_area_and_youtube(self):
        Exercise.objects.create(title='EX1', body_area='کمر', is_published=True,
                                video_url='https://youtu.be/abc123')
        response = self.client.get(reverse('exercises'))
        self.assertContains(response, 'EX1')
        self.assertContains(response, 'https://www.youtube.com/embed/abc123')


class DashboardTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('dev', password='x')
        assign_role(self.user, DEVELOPER)
        self.client.force_login(self.user)
        self.branch = Branch.objects.create(name='A', slug='a')
        self.patient = Patient.objects.create(full_name='p', phone='09120000000', branch=self.branch)
        self.first = Invoice.objects.create(patient=self.patient, branch=self.branch, number='1', total_amount=100)
        self.second = Invoice.objects.create(patient=self.patient, branch=self.branch, number='2', total_amount=100)

    def url(self, name, *args):
        return reverse('dashboard_cms_' + name, args=args)

    def test_every_section_opens_and_survives_bad_input(self):
        for kind in CMS:
            self.assertEqual(self.client.get(self.url('list', kind)).status_code, 200, kind)
            self.assertEqual(self.client.get(self.url('add', kind)).status_code, 200, kind)
            self.assertEqual(self.client.post(self.url('add', kind), {'x': '1'}).status_code, 200, kind)
        for name in ['dashboard', 'dashboard_appointments', 'dashboard_reports', 'dashboard_managers']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_lists_with_records_open(self):
        from .models import ClinicService, Holiday, Exercise, MessageTemplate
        ClinicService.objects.create(title='s')
        Holiday.objects.create(branch=self.branch, date=timezone.localdate())
        Exercise.objects.create(title='e')
        MessageTemplate.objects.create(name='m', body='b')
        for kind in CMS:
            self.assertEqual(self.client.get(self.url('list', kind)).status_code, 200, kind)
            for obj in CMS[kind][1].objects.all():
                self.assertEqual(self.client.get(self.url('edit', kind, obj.pk)).status_code, 200, kind)

    def test_moving_payment_updates_both_invoices(self):
        data = {'invoice': self.first.pk, 'amount': 100, 'method': 'cash'}
        self.client.post(self.url('add', 'payments'), data)
        data['invoice'] = self.second.pk
        self.client.post(self.url('edit', 'payments', Payment.objects.get().pk), data)
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual((self.first.state, self.second.state), ('issued', 'paid'))

    def test_protected_delete_does_not_crash(self):
        response = self.client.post(self.url('delete', 'patients', self.patient.pk))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Patient.objects.filter(pk=self.patient.pk).exists())

    def test_branch_rename_keeps_appointments(self):
        Appointment.objects.create(full_name='n', phone='09120000000', branch='A')
        self.client.post(self.url('edit', 'branches', self.branch.pk), {'name': 'B', 'slug': 'a', 'is_active': 'on'})
        self.assertEqual(Appointment.objects.get().branch, 'B')

    def test_limited_manager_is_blocked(self):
        manager = get_user_model().objects.create_user('m', password='x')
        assign_role(manager, MANAGER)
        ManagerAccess.objects.create(user=manager, module='patients')
        self.client.force_login(manager)
        self.assertEqual(self.client.get(self.url('list', 'patients')).status_code, 200)
        self.assertEqual(self.client.get(self.url('list', 'invoices')).status_code, 403)
        self.assertEqual(self.client.get(self.url('add', 'patients')).status_code, 403)


from django.core.cache import cache
from datetime import time
from .jalali import jalali_text, to_jalali, weekday_index
from .models import NotificationRead, TherapistAvailability, StaffMember, WorkSchedule


class BookingAndInboxTests(TestCase):
    def setUp(self):
        cache.clear()
        self.branch = Branch.objects.create(name='A', slug='a')
        self.day = timezone.localdate() + timedelta(days=3)
        WorkSchedule.objects.create(branch=self.branch, weekday=weekday_index(self.day),
                                    start_time=time(9), end_time=time(11))
        self.manager = get_user_model().objects.create_user('m', password='Strong-pass-123')
        assign_role(self.manager, MANAGER)
        for module in ('appointments', 'notifications'):
            ManagerAccess.objects.create(user=self.manager, module=module, can_change=True, can_add=True)

    def book(self, **extra):
        data = {'full_name': 'علی', 'phone': '09123456789', 'branch': 'A',
                'preferred_date': self.day.isoformat(), 'start_time': '09:00'}
        data.update(extra)
        return self.client.post(reverse('booking'), data)

    def slot_list(self):
        return self.client.get(reverse('booking_slots'), {'branch': 'A', 'date': self.day.isoformat()}).json()['slots']

    def test_jalali(self):
        from datetime import date
        self.assertEqual(to_jalali(date(2026, 3, 21)), (1405, 1, 1))
        self.assertEqual(to_jalali(date(2025, 3, 20)), (1403, 12, 30))

    def test_closed_day_rejected(self):
        self.book(preferred_date=(self.day + timedelta(days=1)).isoformat(), start_time='')
        self.assertFalse(Appointment.objects.exists())

    def test_no_double_booking(self):
        self.assertIn('09:00', self.slot_list())
        self.book()
        self.book(phone='09120000001')
        self.assertEqual(Appointment.objects.count(), 1)
        self.assertNotIn('09:00', self.slot_list())

    def test_capacity_follows_therapists(self):
        for name in ('x', 'y'):
            person = StaffMember.objects.create(full_name=name)
            person.branches.add(self.branch)
            TherapistAvailability.objects.create(therapist=person, branch=self.branch,
                weekday=weekday_index(self.day), start_time=time(9), end_time=time(11))
        for i in range(3):
            self.book(phone=f'0912000000{i}')
        self.assertEqual(Appointment.objects.count(), 2)

    def test_manager_gets_notification_and_confirms(self):
        self.book()
        self.client.force_login(self.manager)
        count = reverse('dashboard_inbox_count')
        self.assertEqual(self.client.get(count).json()['unread'], 1)
        self.assertContains(self.client.get(reverse('dashboard_inbox')), 'درخواست نوبت جدید')
        appointment = Appointment.objects.get()
        url = reverse('dashboard_appointment_detail', args=[appointment.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {'status': 'confirmed', 'preferred_date': self.day.isoformat(),
                               'start_time': '09:30', 'therapist': '', 'manager_note': ''})
        appointment.refresh_from_db()
        self.assertEqual((appointment.status, appointment.start_time), ('confirmed', time(9, 30)))
        self.assertTrue(Notification.objects.filter(channel='sms', recipient=appointment.phone).exists())
        self.client.post(reverse('dashboard_inbox'))
        self.assertEqual(self.client.get(count).json()['unread'], 0)
        self.assertEqual(NotificationRead.objects.count(), 1)

    def test_other_branch_manager_does_not_see_it(self):
        other = Branch.objects.create(name='B', slug='b')
        for access in self.manager.clinic_access.all():
            access.branches.set([other])
        self.book()
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse('dashboard_inbox_count')).json()['unread'], 0)

    def test_track_and_cancel(self):
        self.book()
        appointment = Appointment.objects.get()
        data = {'code': str(appointment.tracking_code), 'phone': appointment.phone, 'action': 'cancel'}
        self.assertEqual(self.client.post(reverse('track'), data).status_code, 200)
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'cancelled')
        self.assertIn('09:00', self.slot_list())

    def test_login_is_limited(self):
        for _ in range(5):
            self.client.post(reverse('manager_login'), {'username': 'm', 'password': 'bad'})
        self.client.post(reverse('manager_login'), {'username': 'm', 'password': 'Strong-pass-123'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_manager_pages(self):
        self.client.force_login(self.manager)
        for name in ['dashboard', 'dashboard_inbox', 'dashboard_password', 'dashboard_appointments',
                     'dashboard_appointment_add']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse('dashboard_reports')).status_code, 403)
        self.assertEqual(self.client.get(reverse('track')).status_code, 200)


class DemoDataTests(TestCase):
    def test_seed_crawl_and_remove(self):
        import re
        import tempfile
        from io import StringIO
        from django.core.management import call_command
        cache.clear()
        keep = Branch.objects.create(name='واقعی', slug='real')
        with tempfile.TemporaryDirectory() as media, self.settings(DEBUG=True, MEDIA_ROOT=media):
            call_command('seed_demo', stdout=StringIO())
            call_command('seed_demo', stdout=StringIO())  # اجرای دوباره چیزی تکرار نمی‌کند
            self.assertEqual(Branch.objects.count(), 3)
            developer = get_user_model().objects.create_user('dev', password='x')
            assign_role(developer, DEVELOPER)
            for user in (None, get_user_model().objects.get(username='demo_manager'), developer):
                self.client.logout()
                if user:
                    self.client.force_login(user)
                queue, seen = ['/', '/manager/' if user else '/booking/'], set()
                while queue:
                    url = queue.pop()
                    if url in seen:
                        continue
                    seen.add(url)
                    response = self.client.get(url)
                    self.assertIn(response.status_code, (200, 302), f'{user}: {url}')
                    if response.status_code != 200 or not response['Content-Type'].startswith('text/html'):
                        continue
                    for link in re.findall(r'href="(/[^"#]*)"', response.content.decode()):
                        if not link.startswith(('/static/', '/media/', '/admin/')):
                            queue.append(link)
                self.assertGreater(len(seen), 15)
            call_command('seed_demo', '--remove', stdout=StringIO())
        self.assertEqual(list(Branch.objects.all()), [keep])
        for model in (Appointment, Patient, Invoice, Payment, Notification, StaffMember, Review):
            self.assertFalse(model.objects.exists(), model.__name__)
