from django.contrib import admin
from .models import Appointment, ActivityLog

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'branch', 'preferred_date', 'status', 'created_at')
    list_filter = ('status', 'branch', 'preferred_date')
    search_fields = ('full_name', 'phone', 'tracking_code')
    readonly_fields = ('tracking_code', 'created_at', 'updated_at')

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('actor', 'action', 'created_at')
    readonly_fields = ('actor', 'action', 'created_at')

from .models import (Branch, ClinicService, StaffMember, Equipment, Article, Exercise, GalleryImage, Review, ManagerAccess, Patient, PatientNote, TreatmentPlan, TreatmentSession, Invoice, Payment, Expense, WorkSchedule, TherapistAvailability, Holiday, Notification, MessageTemplate, AppointmentStatusHistory)

from .models import NotificationRead

admin.site.register([NotificationRead, Branch, ClinicService, StaffMember, Equipment, Article, Exercise, GalleryImage, Review, ManagerAccess, Patient, PatientNote, TreatmentPlan, TreatmentSession, Invoice, Payment, Expense, WorkSchedule, TherapistAvailability, Holiday, Notification, MessageTemplate, AppointmentStatusHistory])
