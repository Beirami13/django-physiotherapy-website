from django.contrib import messages
from django import forms
from django.http import Http404, HttpResponseForbidden
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db import transaction
from django.http import JsonResponse
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from .booking import check_time, lock_branch
from .forms import AppointmentScheduleForm
from .models import NotificationRead
from .notify import deliver, inbox_for, notify_patient, notify_staff, unread_count
from .ratelimit import hit, reset, too_many
from django.db.models.deletion import ProtectedError
from .utils import is_valid_phone, normalize_phone
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from .decorators import manager_required, developer_required
from .forms import ManagerCreateForm, ManagerAppointmentForm, ManagerAccessForm
from .models import Appointment, ActivityLog, ManagerAccess, Branch, ClinicService, StaffMember, Equipment, Article, \
    Exercise, GalleryImage, Review, Patient, PatientNote, TreatmentPlan, TreatmentSession, Invoice, Payment, Expense, \
    WorkSchedule, TherapistAvailability, Holiday, Notification, MessageTemplate, AppointmentStatusHistory
from .roles import user_role, MANAGER, is_developer

User = get_user_model()

STATUS_LABELS = dict(Appointment.Status.choices)


def manager_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if too_many(request, 'login', 5, username):
            messages.error(request, 'تلاش ناموفق زیاد بوده است؛ ۱۵ دقیقه بعد دوباره امتحان کنید.')
            return render(request, 'dashboard/login.html')
        user = authenticate(request, username=username, password=password)
        if user:
            from .roles import is_management
            if is_management(user):
                reset(request, 'login', username)
                login(request, user)
                return redirect('dashboard')
        hit(request, 'login', 900, username)
        messages.error(request, 'نام کاربری یا رمز عبور صحیح نیست، یا این حساب دسترسی مدیریت ندارد.')
    return render(request, 'dashboard/login.html')


def manager_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'با موفقیت خارج شدید.')
    return redirect('manager_login')


@manager_required
def dashboard(request):
    today = timezone.localdate()
    qs = Appointment.objects.all()
    access = get_access(request.user, 'appointments')
    if not has_access(request.user, 'appointments', 'view'):
        qs = qs.none()
    elif access and access.branches.exists():
        qs = qs.filter(branch__in=access.branches.values_list('name', flat=True))
    context = {
        'pending_count': qs.filter(status='pending').count(),
        'today_count': qs.filter(preferred_date=today, status__in=['pending', 'confirmed']).count(),
        'confirmed_count': qs.filter(status='confirmed').count(),
        'total_count': qs.count(),
        'latest_appointments': qs[:8],
        'today': today,
        'role_label': 'توسعه‌دهنده' if user_role(request.user) == 'Developer' else 'مدیر مرکز',
    }
    return render(request, 'dashboard/index.html', context)


@manager_required
def appointments(request):
    if not has_access(request.user, 'appointments', 'view'): return HttpResponseForbidden(
        'اجازه مشاهده نوبت‌ها را ندارید.')
    qs = Appointment.objects.all()
    access = get_access(request.user, 'appointments')
    if access and access.branches.exists(): qs = qs.filter(branch__in=access.branches.values_list('name', flat=True))
    status = request.GET.get('status', '')
    if status in dict(Appointment.Status.choices): qs = qs.filter(status=status)
    search = request.GET.get('q', '').strip()
    if search:
        qs = qs.filter(Q(full_name__icontains=search) | Q(phone__icontains=normalize_phone(search) or search))
    return render(request, 'dashboard/appointments.html',
                  {'search': search, 'appointments': qs, 'status_filter': status,
                   'statuses': Appointment.Status.choices,
                   'can_add_appointment': has_access(request.user, 'appointments', 'add')})


@manager_required
def appointment_update(request, pk):
    if not has_access(request.user, 'appointments', 'view'): return HttpResponseForbidden(
        'اجازه مشاهده نوبت‌ها را ندارید.')
    appointment = get_object_or_404(Appointment, pk=pk)
    access = get_access(request.user, 'appointments')
    if access and access.branches.exists() and not access.branches.filter(
        name=appointment.branch).exists(): return HttpResponseForbidden('این نوبت خارج از محدوده شعبه‌های شماست.')
    if request.method == 'POST':
        if not has_access(request.user, 'appointments', 'change'): return HttpResponseForbidden(
            'اجازه ویرایش نوبت را ندارید.')
        new_status = request.POST.get('status')
        if new_status not in dict(Appointment.Status.choices):
            messages.error(request, 'وضعیت انتخاب‌شده معتبر نیست.')
        else:
            previous_status = appointment.status
            previous_time = (appointment.preferred_date, appointment.start_time)
            with transaction.atomic():
                lock_branch(appointment.branch)
                if 'start_time' in request.POST:
                    schedule = AppointmentScheduleForm(request.POST, instance=appointment)
                else:
                    schedule = None
                if schedule and not schedule.is_valid():
                    for errors in schedule.errors.values():
                        messages.error(request, ' '.join(errors))
                    return redirect('dashboard_appointment_detail', pk=pk)
                appointment.status = new_status
                appointment.manager_note = request.POST.get('manager_note', '').strip()
                if new_status == 'confirmed':
                    error = check_time(appointment.branch, appointment.preferred_date, appointment.start_time,
                                       appointment.service, appointment.therapist, appointment.pk)
                    if error:
                        messages.error(request, error)
                        return redirect('dashboard_appointment_detail', pk=pk)
                appointment.save()
            moved = previous_time != (appointment.preferred_date, appointment.start_time)
            if previous_status != new_status or (moved and new_status == 'confirmed'):
                notify_patient(appointment, new_status)
            if previous_status != new_status:
                AppointmentStatusHistory.objects.create(appointment=appointment, old_status=previous_status,
                                                        new_status=new_status, changed_by=request.user,
                                                        note=appointment.manager_note)
            ActivityLog.objects.create(actor=request.user,
                                       action=f'وضعیت درخواست {appointment.tracking_code} به «{appointment.get_status_display()}» تغییر کرد.')
            messages.success(request, 'درخواست نوبت به‌روزرسانی شد.')
        return redirect('dashboard_appointments')
    return render(request, 'dashboard/appointment_detail.html',
                  {'schedule_form': AppointmentScheduleForm(instance=appointment), 'appointment': appointment,
                   'statuses': Appointment.Status.choices,
                   'history': appointment.status_history.select_related('changed_by'),
                   'can_change': has_access(request.user, 'appointments', 'change')})


@developer_required
def managers(request):
    form = ManagerCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        ActivityLog.objects.create(actor=request.user, action=f'حساب مدیر {user.username} ساخته شد.')
        messages.success(request, 'حساب مدیر ساخته شد.')
        return redirect('dashboard_managers')
    users = User.objects.filter(groups__name=MANAGER).distinct().order_by('username')
    return render(request, 'dashboard/managers.html', {'form': form, 'managers': users})


@developer_required
def manager_toggle(request, pk):
    user = get_object_or_404(User, pk=pk, groups__name=MANAGER)
    if request.method == 'POST':
        user.is_active = not user.is_active
        user.save(update_fields=['is_active'])
        ActivityLog.objects.create(actor=request.user, action=f'وضعیت حساب مدیر {user.username} تغییر کرد.')
        messages.success(request, 'وضعیت حساب تغییر کرد.')
    return redirect('dashboard_managers')


@developer_required
def manager_access_edit(request, pk):
    manager = get_object_or_404(User, pk=pk, groups__name=MANAGER)
    current = list(ManagerAccess.objects.filter(user=manager))
    initial = {
        'view_modules': [a.module for a in current if a.can_view],
        'add_modules': [a.module for a in current if a.can_add],
        'change_modules': [a.module for a in current if a.can_change],
        'delete_modules': [a.module for a in current if a.can_delete],
        'branches': list(current[0].branches.values_list('pk', flat=True)) if current else [],
    }
    form = ManagerAccessForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        form.save(manager)
        ActivityLog.objects.create(actor=request.user, action=f'دسترسی‌های مدیر {manager.username} ویرایش شد.')
        messages.success(request, 'دسترسی‌های مدیر به‌روزرسانی شد.')
        return redirect('dashboard_managers')
    return render(request, 'dashboard/manager_access.html', {'form': form, 'manager': manager})


CMS = {
    'branches': ('شعبه‌ها', Branch,
                 ['name', 'slug', 'address', 'phone', 'working_hours', 'holidays', 'map_url', 'image', 'is_active']),
    'services': ('خدمات', ClinicService, ['title', 'description', 'duration_minutes', 'branches', 'is_active']),
    'staff': ('کارکنان', StaffMember, ['full_name', 'title', 'bio', 'photo', 'branches', 'services', 'is_active']),
    'equipment': ('تجهیزات', Equipment, ['name', 'model', 'description', 'image', 'branch', 'is_active']),
    'articles': ('مقالات', Article, ['title', 'slug', 'category', 'excerpt', 'body', 'cover', 'state', 'published_at']),
    'exercises': ('تمرین‌ها', Exercise, [
        'title',
        'body_area',
        'instructions',
        'cautions',
        'image',
        'video_file',
        'video_thumbnail',
        'is_published'
    ]),
    'gallery': ('گالری', GalleryImage, ['title', 'image', 'branch', 'is_published']),
    'reviews': ('نظرات', Review, ['author_name', 'text', 'rating', 'branch_name', 'is_approved']),
    'patients': ('مراجعان', Patient,
                 ['full_name', 'phone', 'email', 'birth_date', 'address', 'branch', 'emergency_contact']),
    'patient_notes': ('یادداشت پرونده', PatientNote, ['patient', 'note']),
    'treatment_plans': ('برنامه‌های درمان', TreatmentPlan,
                        ['patient', 'branch', 'therapist', 'title', 'clinical_summary', 'start_date', 'end_date',
                         'state']),
    'treatment_sessions': ('جلسات درمان', TreatmentSession,
                           ['plan', 'appointment', 'therapist', 'session_date', 'duration_minutes', 'progress_note',
                            'completed']),
    'invoices': ('فاکتورها', Invoice,
                 ['patient', 'branch', 'number', 'description', 'total_amount', 'state', 'issued_at', 'due_date']),
    'payments': ('پرداخت‌ها', Payment, ['invoice', 'amount', 'method', 'reference']),
    'expenses': ('هزینه‌ها', Expense, ['branch', 'title', 'amount', 'expense_date', 'description']),
    'schedules': ('برنامه کاری', WorkSchedule, ['branch', 'weekday', 'start_time', 'end_time', 'is_closed']),
    'availability': ('زمان‌های درمانگر', TherapistAvailability,
                     ['therapist', 'branch', 'weekday', 'start_time', 'end_time', 'is_available']),
    'holidays': ('تعطیلات', Holiday, ['branch', 'date', 'title', 'is_all_day']),
    'notifications': ('اعلان‌ها', Notification, ['title', 'body', 'channel', 'recipient', 'branch', 'is_sent']),
    'message_templates': ('قالب پیام‌ها', MessageTemplate, ['name', 'subject', 'body', 'channel', 'is_active']),
}


def refresh_invoice_state(invoice):
    if invoice.state == Invoice.State.VOID:
        return
    paid = invoice.payments.aggregate(total=Sum('amount'))['total'] or 0
    if paid:
        invoice.state = Invoice.State.PAID if paid >= invoice.total_amount else Invoice.State.PARTIAL
    elif invoice.state in (Invoice.State.PAID, Invoice.State.PARTIAL):
        invoice.state = Invoice.State.ISSUED
    invoice.save(update_fields=['state'])


def apply_widgets(form):
    for field in form.fields.values():
        if isinstance(field, forms.DateTimeField):
            field.widget = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')
        elif isinstance(field, forms.DateField):
            field.widget = forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')
        elif isinstance(field, forms.TimeField):
            field.widget = forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')
    if 'slug' in form.fields:
        form.fields['slug'].help_text = 'فقط حروف انگلیسی، عدد، خط تیره و زیرخط'
    if 'body_area' in form.fields:
        form.fields['body_area'].help_text = 'کمر، گردن، زانو، شانه، مچ و دست یا عمومی'


def get_access(user, module):
    if is_developer(user): return None
    return ManagerAccess.objects.filter(user=user, module=module).first()


def has_access(user, module, action='view'):
    if is_developer(user): return True
    access = get_access(user, module)
    return bool(access and getattr(access, f'can_{action}', False))


@manager_required
def cms_list(request, kind):
    if kind not in CMS: raise Http404
    title, model, fields = CMS[kind]
    if not has_access(request.user, kind, 'view'): return HttpResponseForbidden('اجازه مشاهده این بخش را ندارید.')
    qs = model.objects.all()
    access = get_access(request.user, kind)
    if access and access.branches.exists():
        branch_ids = access.branches.values_list('pk', flat=True)
        scope = {
            'branches': 'pk__in', 'patients': 'branch_id__in', 'treatment_plans': 'branch_id__in',
            'invoices': 'branch_id__in', 'expenses': 'branch_id__in', 'schedules': 'branch_id__in',
            'availability': 'branch_id__in', 'holidays': 'branch_id__in', 'notifications': 'branch_id__in',
            'patient_notes': 'patient__branch_id__in', 'treatment_sessions': 'plan__branch_id__in',
            'payments': 'invoice__branch_id__in',
        }
        if kind in scope:
            qs = qs.filter(**{scope[kind]: branch_ids})
        elif any(f.name == 'branch' for f in model._meta.fields):
            qs = qs.filter(branch__in=access.branches.all())
        elif any(f.name == 'branches' for f in model._meta.many_to_many):
            qs = qs.filter(branches__in=access.branches.all()).distinct()
            qs = qs.exclude(branches__pk__in=Branch.objects.exclude(pk__in=branch_ids).values('pk')).distinct()
    return render(request, 'dashboard/cms_list.html', {'title': title, 'kind': kind, 'objects': qs,
                                                       'can_add': has_access(request.user, kind, 'add') and not (
                                                                   kind == 'branches' and access and access.branches.exists()),
                                                       'can_change': has_access(request.user, kind, 'change'),
                                                       'can_delete': has_access(request.user, kind, 'delete')})


@manager_required
def cms_edit(request, kind, pk=None):
    if kind not in CMS: raise Http404
    title, model, fields = CMS[kind]
    action = 'change' if pk else 'add'
    if not has_access(request.user, kind, action): return HttpResponseForbidden('اجازه انجام این عملیات را ندارید.')
    instance = get_object_or_404(model, pk=pk) if pk else None
    access = get_access(request.user, kind)
    if access and access.branches.exists() and kind == 'branches':
        if not instance or not access.branches.filter(pk=instance.pk).exists(): return HttpResponseForbidden(
            'امکان افزودن یا ویرایش این شعبه را ندارید.')
    if instance and access and access.branches.exists():
        branch_id = getattr(instance, 'branch_id', None)
        if kind == 'patient_notes':
            branch_id = instance.patient.branch_id
        elif kind == 'treatment_sessions':
            branch_id = instance.plan.branch_id
        elif kind == 'payments':
            branch_id = instance.invoice.branch_id
        branch_bound = {'equipment', 'gallery', 'notifications', 'patients', 'treatment_plans', 'invoices', 'expenses',
                        'schedules', 'availability', 'holidays'}
        if kind in branch_bound and (not branch_id or not access.branches.filter(pk=branch_id).exists()):
            return HttpResponseForbidden('این مورد خارج از محدوده شعبه‌های شماست.')
        branch = getattr(instance, 'branch', None)
        if branch and not access.branches.filter(pk=branch.pk).exists(): return HttpResponseForbidden(
            'این شعبه در محدوده دسترسی شما نیست.')
        if hasattr(instance, 'branches'):
            if not instance.branches.exists() or instance.branches.exclude(
                    pk__in=access.branches.values('pk')).exists():
                return HttpResponseForbidden('این مورد خارج از محدوده شعبه‌های شماست.')
    DynamicForm = type(f'{model.__name__}Form', (forms.ModelForm,),
                       {'Meta': type('Meta', (), {'model': model, 'fields': fields})})
    # قبل از اعتبارسنجی خوانده می‌شود؛ چون فرم مقادیر instance را بازنویسی می‌کند.
    previous_invoice = instance.invoice if kind == 'payments' and instance else None
    previous_branch_name = instance.name if kind == 'branches' and instance else None
    if request.method == 'POST':
        form = DynamicForm(request.POST, request.FILES, instance=instance)
    else:
        form = DynamicForm(instance=instance)
    apply_widgets(form)
    if access and access.branches.exists():
        if 'branch' in form.fields:
            form.fields['branch'].queryset = access.branches.all()
        if 'branches' in form.fields:
            form.fields['branches'].queryset = access.branches.all()
        for field_name in ('branch',):
            if field_name in form.fields and hasattr(form.fields[field_name], 'queryset'):
                form.fields[field_name].queryset = access.branches.all()
        if 'patient' in form.fields: form.fields['patient'].queryset = Patient.objects.filter(
            branch__in=access.branches.all())
        if 'plan' in form.fields: form.fields['plan'].queryset = TreatmentPlan.objects.filter(
            branch__in=access.branches.all())
        if 'invoice' in form.fields: form.fields['invoice'].queryset = Invoice.objects.filter(
            branch__in=access.branches.all())
        if 'appointment' in form.fields: form.fields['appointment'].queryset = Appointment.objects.filter(
            branch__in=access.branches.values_list('name', flat=True))
        if 'therapist' in form.fields: form.fields['therapist'].queryset = StaffMember.objects.filter(
            branches__in=access.branches.all()).distinct()
    if request.method == 'POST' and form.is_valid():
        # جلوگیری از اتصال رکوردهای درمانی/مالی به شعبه یا مراجع خارج از محدوده مدیر
        if kind == 'treatment_plans' and form.cleaned_data['patient'].branch_id != form.cleaned_data['branch'].pk:
            form.add_error('patient', 'شعبه مراجع و برنامه درمان باید یکسان باشد.')
        elif kind == 'invoices' and form.cleaned_data['patient'].branch_id != form.cleaned_data['branch'].pk:
            form.add_error('patient', 'شعبه مراجع و فاکتور باید یکسان باشد.')
        elif kind == 'availability' and not form.cleaned_data['therapist'].branches.filter(
                pk=form.cleaned_data['branch'].pk).exists():
            form.add_error('therapist', 'این درمانگر به شعبه انتخاب‌شده اختصاص ندارد.')
        elif kind == 'treatment_plans' and form.cleaned_data.get('therapist') and not form.cleaned_data[
            'therapist'].branches.filter(pk=form.cleaned_data['branch'].pk).exists():
            form.add_error('therapist', 'این درمانگر به شعبه انتخاب‌شده اختصاص ندارد.')
        elif access and access.branches.exists() and kind in ('equipment', 'gallery',
                                                              'notifications') and not form.cleaned_data.get('branch'):
            form.add_error('branch', 'انتخاب شعبه برای این مورد الزامی است.')
        elif access and access.branches.exists() and kind in ('services', 'staff') and not form.cleaned_data.get(
                'branches'):
            form.add_error('branches', 'حداقل یک شعبه را انتخاب کنید.')
        for name, upload in request.FILES.items():
            if name not in form.fields:
                continue

            if kind == 'exercises' and name == 'video_file':
                max_size = 100 * 1024 * 1024
                error_message = 'حجم ویدئو نباید بیشتر از ۱۰۰ مگابایت باشد.'
            else:
                max_size = 5 * 1024 * 1024
                error_message = 'حجم فایل نباید بیشتر از ۵ مگابایت باشد.'

            if upload.size > max_size:
                form.add_error(name, error_message)
        if kind == 'patients' and not form.errors and not is_valid_phone(normalize_phone(form.cleaned_data['phone'])):
            form.add_error('phone', 'شماره تماس معتبر وارد کنید.')
        if form.errors:
            return render(request, 'dashboard/cms_form.html',
                          {'title': title, 'kind': kind, 'form': form, 'instance': instance})
        obj = form.save(commit=False)
        if kind == 'patient_notes': obj.author = request.user
        if kind == 'payments': obj.received_by = request.user
        if kind == 'expenses': obj.created_by = request.user
        if kind == 'patients': obj.phone = normalize_phone(obj.phone)
        obj.save()
        form.save_m2m()
        if previous_branch_name and previous_branch_name != obj.name:
            # نوبت‌ها شعبه را با نام نگه می‌دارند
            Appointment.objects.filter(branch=previous_branch_name).update(branch=obj.name)
        if kind == 'invoices' and obj.payments.exists():
            refresh_invoice_state(obj)
        if kind == 'payments':
            invoices_to_refresh = [obj.invoice]
            if previous_invoice and previous_invoice.pk != obj.invoice_id:
                invoices_to_refresh.append(previous_invoice)
            for invoice in invoices_to_refresh:
                refresh_invoice_state(invoice)
        if kind == 'notifications' and obj.channel != 'dashboard' and not obj.is_sent:
            if deliver(obj):
                obj.is_sent = True
                obj.save(update_fields=['is_sent'])
            else:
                messages.warning(request, 'پیام ذخیره شد اما ارسال نشد؛ تنظیمات سرویس و گیرنده را بررسی کنید.')
        ActivityLog.objects.create(actor=request.user, action=f'{title}: «{obj}» ذخیره شد.')
        messages.success(request, f'{title} با موفقیت ذخیره شد.')
        return redirect('dashboard_cms_list', kind=kind)
    return render(request, 'dashboard/cms_form.html',
                  {'title': title, 'kind': kind, 'form': form, 'instance': instance})


@manager_required
def cms_delete(request, kind, pk):
    if kind not in CMS: raise Http404
    title, model, fields = CMS[kind]
    if not has_access(request.user, kind, 'delete'): return HttpResponseForbidden('اجازه حذف ندارید.')
    obj = get_object_or_404(model, pk=pk)
    access = get_access(request.user, kind)
    if access and access.branches.exists():
        if kind == 'branches' and not access.branches.filter(pk=obj.pk).exists(): return HttpResponseForbidden(
            'این شعبه خارج از محدوده دسترسی شماست.')
        branch_id = getattr(obj, 'branch_id', None)
        if kind == 'patient_notes':
            branch_id = obj.patient.branch_id
        elif kind == 'treatment_sessions':
            branch_id = obj.plan.branch_id
        elif kind == 'payments':
            branch_id = obj.invoice.branch_id
        branch_bound = {'equipment', 'gallery', 'notifications', 'patients', 'treatment_plans', 'invoices', 'expenses',
                        'schedules', 'availability', 'holidays'}
        if kind in branch_bound and (not branch_id or not access.branches.filter(pk=branch_id).exists()):
            return HttpResponseForbidden('این مورد خارج از محدوده شعبه‌های شماست.')
        branch = getattr(obj, 'branch', None)
        if branch and not access.branches.filter(pk=branch.pk).exists(): return HttpResponseForbidden(
            'این مورد خارج از محدوده شعبه‌های شماست.')
        if hasattr(obj, 'branches'):
            if not obj.branches.exists() or obj.branches.exclude(pk__in=access.branches.values('pk')).exists():
                return HttpResponseForbidden('این مورد خارج از محدوده شعبه‌های شماست.')
    if request.method == 'POST':
        label = str(obj)
        invoice_to_refresh = obj.invoice if kind == 'payments' else None
        try:
            obj.delete()
        except ProtectedError:
            messages.error(request,
                           'این مورد به رکوردهای دیگری (مانند فاکتور، پرداخت یا برنامه درمان) وابسته است و حذف نمی‌شود.')
            return redirect('dashboard_cms_list', kind=kind)
        if invoice_to_refresh:
            refresh_invoice_state(invoice_to_refresh)
        ActivityLog.objects.create(actor=request.user, action=f'{title}: «{label}» حذف شد.')
        messages.success(request, 'مورد انتخاب‌شده حذف شد.')
    return redirect('dashboard_cms_list', kind=kind)


@manager_required
def appointment_create(request):
    if not has_access(request.user, 'appointments', 'add'): return HttpResponseForbidden('اجازه ثبت نوبت ندارید.')
    form = ManagerAppointmentForm(request.POST or None)
    access = get_access(request.user, 'appointments')
    branch_qs = access.branches.all() if access and access.branches.exists() else Branch.objects.filter(is_active=True)
    branch_choices = [(b.name, b.name) for b in branch_qs]
    if not branch_choices:
        from .data import BRANCHES as DEFAULT_BRANCHES
        branch_choices = [(b['name'], b['name']) for b in DEFAULT_BRANCHES]
    form.fields['branch'] = forms.ChoiceField(label='شعبه', choices=branch_choices)
    valid = False
    if request.method == 'POST':
        with transaction.atomic():
            lock_branch(request.POST.get('branch', ''))
            valid = form.is_valid()
            if valid:
                obj = form.save()
                notify_staff(obj, 'نوبت جدید ثبت شد')
    if valid:
        notify_patient(obj, 'received')
        ActivityLog.objects.create(actor=request.user, action=f'نوبت جدید برای {obj.full_name} ثبت شد.')
        messages.success(request, 'نوبت ثبت شد.')
        return redirect('dashboard_appointments')
    return render(request, 'dashboard/appointment_create.html', {'form': form})


@manager_required
def activity_reports(request):
    if not has_access(request.user, 'reports', 'view'): return HttpResponseForbidden(
        'اجازه مشاهده گزارش فعالیت‌ها را ندارید.')
    logs = ActivityLog.objects.select_related('actor')
    if not is_developer(request.user): logs = logs.filter(actor=request.user)
    logs = logs[:200]
    patients = Patient.objects.all()
    payments = Payment.objects.select_related('invoice')
    expenses = Expense.objects.all()
    access = get_access(request.user, 'reports')
    if access and access.branches.exists():
        branch_ids = access.branches.values_list('pk', flat=True)
        patients = patients.filter(branch_id__in=branch_ids)
        payments = payments.filter(invoice__branch_id__in=branch_ids)
        expenses = expenses.filter(branch_id__in=branch_ids)
    revenue = payments.aggregate(total=Sum('amount'))['total'] or 0
    expense_total = expenses.aggregate(total=Sum('amount'))['total'] or 0
    return render(request, 'dashboard/reports.html', {
        'logs': logs, 'patient_count': patients.count(), 'invoice_revenue': revenue,
        'expense_total': expense_total, 'net_total': revenue - expense_total,
    })


@manager_required
def inbox(request):
    items = inbox_for(request.user)
    if request.method == 'POST':
        pk = request.POST.get('pk', '')
        chosen = items.filter(pk=pk) if pk.isdigit() else items.exclude(reads__user=request.user)
        NotificationRead.objects.bulk_create(
            [NotificationRead(notification=n, user=request.user) for n in chosen], ignore_conflicts=True)
        first = chosen.first() if pk.isdigit() else None
        if first and first.appointment_id:
            return redirect('dashboard_appointment_detail', pk=first.appointment_id)
        return redirect('dashboard_inbox')
    read = set(NotificationRead.objects.filter(user=request.user).values_list('notification_id', flat=True))
    rows = list(items[:100])
    for row in rows:
        row.unread = row.pk not in read
    return render(request, 'dashboard/inbox.html', {'items': rows})


@manager_required
def inbox_count(request):
    return JsonResponse({'unread': unread_count(request.user)})


@manager_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, 'رمز عبور تغییر کرد.')
        return redirect('dashboard')
    return render(request, 'dashboard/password.html', {'form': form, 'heading': 'تغییر رمز عبور من'})


@developer_required
def manager_password(request, pk):
    manager = get_object_or_404(User, pk=pk, groups__name=MANAGER)
    form = SetPasswordForm(manager, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        ActivityLog.objects.create(actor=request.user, action=f'رمز مدیر {manager.username} بازنشانی شد.')
        messages.success(request, 'رمز عبور مدیر تغییر کرد.')
        return redirect('dashboard_managers')
    return render(request, 'dashboard/password.html', {'form': form, 'heading': f'رمز جدید برای {manager.username}'})
