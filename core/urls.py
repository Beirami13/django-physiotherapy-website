from . import views_dashboard as dashboard_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("services/", views.services, name="services"),
    path("team/", views.team, name="team"),
    path("branches/", views.branches, name="branches"),
    path("branches/<slug:slug>/", views.branch_detail, name="branch_detail"),
    path("exercises/", views.exercises, name="exercises"),
    path("reviews/", views.reviews, name="reviews"),
    path("booking/", views.booking, name="booking"),
    path("blog/", views.blog, name="blog"),
    path("blog/<slug:slug>/", views.blog_detail, name="blog_detail"),
    path("contact/", views.contact, name="contact"),
]

# پنل اختصاصی مدیریت
urlpatterns += [
    path("manager/login/", dashboard_views.manager_login, name="manager_login"),
    path("manager/logout/", dashboard_views.manager_logout, name="manager_logout"),
    path("manager/", dashboard_views.dashboard, name="dashboard"),
    path("manager/appointments/", dashboard_views.appointments, name="dashboard_appointments"),
    path("manager/appointments/<int:pk>/", dashboard_views.appointment_update, name="dashboard_appointment_detail"),
    path("manager/accounts/", dashboard_views.managers, name="dashboard_managers"),
    path("manager/accounts/<int:pk>/toggle/", dashboard_views.manager_toggle, name="dashboard_manager_toggle"),
    path("manager/accounts/<int:pk>/access/", dashboard_views.manager_access_edit, name="dashboard_manager_access"),
]

urlpatterns += [
    path('manager/appointments/new/', dashboard_views.appointment_create, name='dashboard_appointment_add'),
    path('manager/reports/', dashboard_views.activity_reports, name='dashboard_reports'),
    path('manager/content/<str:kind>/', dashboard_views.cms_list, name='dashboard_cms_list'),
    path('manager/content/<str:kind>/new/', dashboard_views.cms_edit, name='dashboard_cms_add'),
    path('manager/content/<str:kind>/<int:pk>/edit/', dashboard_views.cms_edit, name='dashboard_cms_edit'),
    path('manager/content/<str:kind>/<int:pk>/delete/', dashboard_views.cms_delete, name='dashboard_cms_delete'),
]

urlpatterns += [
    path("booking/slots/", views.booking_slots, name="booking_slots"),
    path("booking/track/", views.track, name="track"),
    path("manager/inbox/", dashboard_views.inbox, name="dashboard_inbox"),
    path("manager/inbox/count/", dashboard_views.inbox_count, name="dashboard_inbox_count"),
    path("manager/password/", dashboard_views.change_password, name="dashboard_password"),
    path("manager/accounts/<int:pk>/password/", dashboard_views.manager_password, name="dashboard_manager_password"),
]
