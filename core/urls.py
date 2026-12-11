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
