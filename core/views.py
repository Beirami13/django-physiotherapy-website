from django.http import Http404
from django.shortcuts import render

from .data import (
    ARTICLES, BRANCHES, EXERCISE_CATEGORIES, FAQ, REVIEWS, SERVICES, SITE, STAFF,
)


def home(request):
    return render(request, "home.html", {
        "services": SERVICES[:6],
        "staff": STAFF[:4],
        "articles": ARTICLES[:3],
        "reviews": REVIEWS[:3],
        "exercise_categories": EXERCISE_CATEGORIES[:4],
    })


def about(request):
    return render(request, "about.html")


def services(request):
    return render(request, "services.html", {"services": SERVICES})


def team(request):
    return render(request, "team.html", {"staff": STAFF})


def branches(request):
    return render(request, "branches.html", {"branches": BRANCHES})


def branch_detail(request, slug):
    branch = next((b for b in BRANCHES if b["slug"] == slug), None)
    if branch is None:
        raise Http404
    return render(request, "branch_detail.html", {"branch": branch})


def exercises(request):
    return render(request, "exercises.html", {"categories": EXERCISE_CATEGORIES})


def reviews(request):
    return render(request, "reviews.html", {"reviews": REVIEWS})


def booking(request):
    # تا زمان دریافت برنامه کاری واقعی شعبه‌ها، امکان انتخاب زمان واقعی فعال نمی‌شود.
    return render(request, "booking.html", {"booking_ready": False})


def blog(request):
    return render(request, "blog.html", {"articles": ARTICLES})


def blog_detail(request, slug):
    article = next((a for a in ARTICLES if a["slug"] == slug), None)
    if article is None:
        raise Http404
    related = [a for a in ARTICLES if a["slug"] != slug][:2]
    return render(request, "blog_detail.html", {"article": article, "related": related})


def contact(request):
    return render(request, "contact.html", {"faq": FAQ})
