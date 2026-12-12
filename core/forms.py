from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from .models import Appointment, ManagerAccess, Branch, Patient, ClinicService, StaffMember, Exercise
from .roles import MANAGER
from .booking import check_time, is_open_day
from .utils import is_valid_phone, normalize_phone

User = get_user_model()

class AppointmentCleanMixin:
    def clean(self):
        data = super().clean()
        error = check_time(data.get('branch'), data.get('preferred_date'), data.get('start_time'), data.get('service', ''))
        if error:
            self.add_error('start_time', error)
        date = data.get('preferred_date')
        branch = Branch.objects.filter(name=data.get('branch')).first()
        if date and branch and not is_open_day(branch, date):
            self.add_error('preferred_date', 'شعبه در این روز تعطیل است.')
        return data

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])
        if not is_valid_phone(phone):
            raise forms.ValidationError('شماره تماس معتبر وارد کنید.')
        return phone

    def clean_preferred_date(self):
        date = self.cleaned_data.get('preferred_date')
        if date and date < timezone.localdate():
            raise forms.ValidationError('تاریخ ترجیحی نمی‌تواند در گذشته باشد.')
        return date


class AppointmentRequestForm(AppointmentCleanMixin, forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['full_name', 'phone', 'branch', 'service', 'preferred_date', 'preferred_time', 'start_time', 'note']
        widgets = {
            'preferred_date': forms.DateInput(attrs={'type': 'date'}),
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def save(self, commit=True):
        appointment = super().save(commit=False)
        branch = Branch.objects.filter(name=appointment.branch).first()
        if branch:
            patient = Patient.objects.filter(branch=branch, phone=appointment.phone).order_by('pk').first()
            if not patient:
                patient = Patient.objects.create(branch=branch, phone=appointment.phone, full_name=appointment.full_name)
            appointment.patient = patient
        service = ClinicService.objects.filter(title=appointment.service).first() if appointment.service else None
        if service: appointment.clinic_service = service
        if commit: appointment.save()
        return appointment

class ManagerAppointmentForm(AppointmentCleanMixin, forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['full_name','phone','branch','service','preferred_date','preferred_time','start_time','note']
        widgets = {'start_time': forms.TimeInput(attrs={'type':'time'}), 'preferred_date': forms.DateInput(attrs={'type':'date'}), 'note': forms.Textarea(attrs={'rows':3})}


    def save(self, commit=True):
        appointment = super().save(commit=False)
        branch = Branch.objects.filter(name=appointment.branch).first()
        if branch:
            patient = Patient.objects.filter(branch=branch, phone=appointment.phone).order_by('pk').first()
            if not patient:
                patient = Patient.objects.create(branch=branch, phone=appointment.phone, full_name=appointment.full_name)
            appointment.patient = patient
        service = ClinicService.objects.filter(title=appointment.service).first() if appointment.service else None
        if service: appointment.clinic_service = service
        if commit: appointment.save()
        return appointment

class ManagerCreateForm(forms.Form):
    username = forms.CharField(label='نام کاربری', max_length=150)
    first_name = forms.CharField(label='نام', max_length=150)
    last_name = forms.CharField(label='نام خانوادگی', max_length=150)
    password1 = forms.CharField(label='رمز عبور', widget=forms.PasswordInput)
    password2 = forms.CharField(label='تکرار رمز عبور', widget=forms.PasswordInput)
    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('این نام کاربری قبلاً استفاده شده است.')
        return username
    def clean(self):
        data = super().clean()
        p1, p2 = data.get('password1'), data.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'تکرار رمز عبور یکسان نیست.')
        if p1:
            try: validate_password(p1)
            except forms.ValidationError as e: self.add_error('password1', e)
        return data
    view_modules = forms.MultipleChoiceField(label='اجازه مشاهده بخش‌ها', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    add_modules = forms.MultipleChoiceField(label='اجازه افزودن', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    change_modules = forms.MultipleChoiceField(label='اجازه ویرایش', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    delete_modules = forms.MultipleChoiceField(label='اجازه حذف', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    branches = forms.ModelMultipleChoiceField(label='محدودیت شعبه (خالی = همه شعبه‌ها)', queryset=Branch.objects.all(), required=False, widget=forms.CheckboxSelectMultiple)
    @transaction.atomic
    def save(self):
        user = User.objects.create_user(username=self.cleaned_data['username'], password=self.cleaned_data['password1'], first_name=self.cleaned_data['first_name'], last_name=self.cleaned_data['last_name'])
        from .roles import assign_role
        assign_role(user, MANAGER)
        view, add = set(self.cleaned_data.get('view_modules', [])), set(self.cleaned_data.get('add_modules', []))
        change, delete = set(self.cleaned_data.get('change_modules', [])), set(self.cleaned_data.get('delete_modules', []))
        for module, label in ManagerAccess.MODULES:
            if module in view or module in add or module in change or module in delete:
                access = ManagerAccess.objects.create(user=user, module=module, can_view=(module in view or module in add or module in change or module in delete), can_add=module in add, can_change=module in change, can_delete=module in delete)
                access.branches.set(self.cleaned_data.get('branches', []))
        return user

class ManagerAccessForm(forms.Form):
    view_modules = forms.MultipleChoiceField(label='اجازه مشاهده بخش‌ها', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    add_modules = forms.MultipleChoiceField(label='اجازه افزودن', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    change_modules = forms.MultipleChoiceField(label='اجازه ویرایش', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    delete_modules = forms.MultipleChoiceField(label='اجازه حذف', choices=ManagerAccess.MODULES, required=False, widget=forms.CheckboxSelectMultiple)
    branches = forms.ModelMultipleChoiceField(label='محدودیت شعبه (خالی = همه شعبه‌ها)', queryset=Branch.objects.all(), required=False, widget=forms.CheckboxSelectMultiple)

    @transaction.atomic
    def save(self, user):
        ManagerAccess.objects.filter(user=user).delete()
        view = set(self.cleaned_data.get('view_modules', []))
        add = set(self.cleaned_data.get('add_modules', []))
        change = set(self.cleaned_data.get('change_modules', []))
        delete = set(self.cleaned_data.get('delete_modules', []))
        for module, _ in ManagerAccess.MODULES:
            if module in view or module in add or module in change or module in delete:
                access = ManagerAccess.objects.create(
                    user=user, module=module,
                    can_view=(module in view or module in add or module in change or module in delete),
                    can_add=module in add, can_change=module in change, can_delete=module in delete,
                )
                access.branches.set(self.cleaned_data.get('branches', []))


class ReviewForm(forms.Form):
    name = forms.CharField(label='نام نمایشی', max_length=120)
    rating = forms.IntegerField(label='امتیاز', min_value=1, max_value=5)
    text = forms.CharField(label='متن نظر', max_length=2000)
    branch = forms.CharField(label='شعبه', max_length=20, required=False)
    website = forms.CharField(required=False)  # تله ربات


class ContactForm(forms.Form):
    name = forms.CharField(label='نام و نام خانوادگی', min_length=3, max_length=100)
    phone = forms.CharField(label='شمارهٔ موبایل', max_length=20)
    subject = forms.CharField(label='موضوع', max_length=120, required=False)
    message = forms.CharField(label='پیام', max_length=3000)
    website = forms.CharField(required=False)  # تله ربات

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])
        if not is_valid_phone(phone):
            raise forms.ValidationError('شماره تماس معتبر وارد کنید.')
        return phone


class AppointmentScheduleForm(forms.ModelForm):
    """تعیین تاریخ، ساعت و درمانگر توسط مدیر."""
    class Meta:
        model = Appointment
        fields = ['preferred_date', 'start_time', 'therapist']
        labels = {'preferred_date': 'تاریخ نوبت'}
        widgets = {'preferred_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'start_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        therapists = StaffMember.objects.filter(is_active=True)
        branch = Branch.objects.filter(name=self.instance.branch).first()
        if branch:
            therapists = therapists.filter(branches=branch)
        self.fields['therapist'].queryset = therapists



class ExerciseForm(forms.ModelForm):
    class Meta:
        model = Exercise
        fields = [
            'title',
            'body_area',
            'instructions',
            'cautions',
            'image',
            'video_file',
            'video_thumbnail',
            'is_published',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'عنوان تمرین'
            }),
            'body_area': forms.TextInput(attrs={
                'placeholder': 'مثلاً زانو، کمر یا گردن'
            }),
            'instructions': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'روش انجام تمرین'
            }),
            'cautions': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'نکات احتیاطی'
            }),
        }

    def clean_video_file(self):
        video = self.cleaned_data.get('video_file')

        if video and video.size > 100 * 1024 * 1024:
            raise forms.ValidationError(
                'حجم ویدئو نباید بیشتر از ۱۰۰ مگابایت باشد.'
            )

        return video
