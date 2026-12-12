from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect
from .forms import AppointmentRequestForm, ContactForm, ReviewForm
from .utils import normalize_phone, video_embed_url
from .models import Appointment, Branch as BranchModel, ClinicService, StaffMember, Article as ArticleModel, Exercise as ExerciseModel, Review as ReviewModel, GalleryImage, Notification, AppointmentStatusHistory
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from datetime import date as Date, timedelta
import uuid
from django.db import transaction
from django.http import JsonResponse
from . import booking as slots
from .jalali import jalali_text
from .notify import notify_patient, notify_staff
from .ratelimit import hit, too_many

from .data import (
    ARTICLES, BRANCHES, EXERCISE_CATEGORIES, EXERCISES, FAQ, REVIEWS, SERVICES, STAFF,
)


def _services_data():
    rows = list(ClinicService.objects.filter(is_active=True))
    return [{'id':x.pk,'icon':'heal','title':x.title,'text':x.description,'duration':x.duration_minutes} for x in rows] if ClinicService.objects.exists() else SERVICES

def _staff_data():
    rows = list(StaffMember.objects.filter(is_active=True).prefetch_related('branches','services'))
    return [{'id':x.pk,'name':x.full_name,'initial':x.full_name[:1],'role':x.title,'bio':x.bio,'photo':x.photo} for x in rows] if StaffMember.objects.exists() else STAFF

def _articles_data():
    rows = list(ArticleModel.objects.filter(state='published').order_by('-published_at', '-pk'))
    return [{'id':x.pk,'slug':x.slug,'title':x.title,'category':x.category,'cover':x.cover,'date':x.published_at,'read':None,'excerpt':x.excerpt,'body':[{'t':'p','x':line} for line in x.body.splitlines() if line.strip()]} for x in rows] if ArticleModel.objects.exists() else ARTICLES

def _branches_data():
    rows = list(BranchModel.objects.filter(is_active=True))
    result = []
    for x in rows:
        result.append({'id':x.pk,'slug':x.slug,'name':x.name,'area':x.name,'image':x.image,'address':x.address,'phone':x.phone,'map_url':x.map_url,'latitude':None,'longitude':None,'hours':[],'hours_text':x.working_hours,'equipment':[{'name':e.name,'text':e.description,'image':e.image} for e in x.equipment_set.filter(is_active=True)],'services':list(x.clinicservice_set.filter(is_active=True).values_list('title',flat=True)),'staff':list(x.staffmember_set.filter(is_active=True).values_list('full_name',flat=True)),'description':'','holidays':x.holidays})
    return result if BranchModel.objects.exists() else BRANCHES

def _reviews_data():
    rows = list(ReviewModel.objects.filter(is_approved=True))
    return [{'name':x.author_name,'text':x.text,'rating':x.rating,'branch':x.branch_name} for x in rows] if ReviewModel.objects.exists() else REVIEWS


def _category_slug(body_area):
    """ناحیه بدن واردشده در پنل (فارسی یا انگلیسی) را به دسته کتابخانه وصل می‌کند."""
    value = (body_area or '').strip().lower().replace('ي', 'ی').replace('ك', 'ک')
    for c in EXERCISE_CATEGORIES:
        if value in (c['slug'], c['title']) or (value and value in c['title'].split()):
            return c['slug']
    return 'general'


def _categories_with_items():
    live = list(ExerciseModel.objects.filter(is_published=True))
    exercise_rows = [{'category':_category_slug(x.body_area),'title':x.title,'description':x.instructions,'tips':[x.cautions] if x.cautions else [],'video_url':'' if video_embed_url(x.video_url) else x.video_url,'embed_url':video_embed_url(x.video_url),'approved_by':'تأییدشده برای انتشار','image':x.image} for x in live] or EXERCISES
    out = []
    for c in EXERCISE_CATEGORIES:
        items = [e for e in exercise_rows if e["category"] == c["slug"]]
        out.append({**c, "items": items, "count": len(items)})
    return out


def _rating_summary():
    live_reviews = _reviews_data()
    rated = [r["rating"] for r in live_reviews if r.get("rating")]
    total = len(rated)
    bars = [{"star": n, "count": rated.count(n), "percent": round(rated.count(n) * 100 / total) if total else 0}
            for n in (5, 4, 3, 2, 1)]
    if not rated:
        return {"count": 0, "average": None, "stars": 0, "bars": bars}
    average = round(sum(rated) / total, 1)
    return {"count": total, "average": average, "stars": int(average + 0.5), "bars": bars}


def home(request):
    return render(request, "home.html", {
        "services": _services_data()[:6],
        "staff": _staff_data()[:4],
        "articles": _articles_data()[:3],
        "reviews": _reviews_data()[:3],
        "rating": _rating_summary(),
        "exercise_categories": _categories_with_items(),
    })


def about(request):
    gallery = GalleryImage.objects.filter(is_published=True)
    return render(request, "about.html", {"gallery": gallery})


def services(request):
    return render(request, "services.html", {"services": _services_data()})


def team(request):
    return render(request, "team.html", {"staff": _staff_data()})


def branches(request):
    return render(request, "branches.html", {"branches": _branches_data()})


def branch_detail(request, slug):
    branches_data = _branches_data()
    branch = next((b for b in branches_data if b["slug"] == slug), None)
    if branch is None:
        raise Http404
    other = [b for b in branches_data if b["slug"] != slug]
    return render(request, "branch_detail.html", {"branch": branch, "other_branches": other})


def exercises(request):
    cats = _categories_with_items()
    return render(request, "exercises.html", {"categories": cats, "total": sum(c["count"] for c in cats)})


def reviews(request):
    form = ReviewForm(request.POST or None) if request.method == "POST" else ReviewForm()
    if request.method == "POST" and too_many(request, "review", 10):
        form.add_error(None, "تعداد درخواست‌ها زیاد است؛ کمی بعد دوباره تلاش کنید.")
    elif request.method == "POST" and form.is_valid():
        hit(request, "review", 3600)
        data = form.cleaned_data
        if not data["website"]:
            branch_name = next((b["name"] for b in _branches_data() if str(b["id"]) == data["branch"]), "")
            ReviewModel.objects.create(author_name=data["name"], text=data["text"], rating=data["rating"], branch_name=branch_name)
        return redirect(request.path + "?sent=1")
    return render(request, "reviews.html", {
        "reviews": _reviews_data(), "rating": _rating_summary(),
        "form": form, "sent": request.GET.get("sent") == "1",
    })


def booking(request):
    form = AppointmentRequestForm(request.POST or None)
    branch_names = [b["name"] for b in _branches_data()]
    if request.method == "POST" and too_many(request, "booking", 10):
        form.add_error(None, "تعداد درخواست‌ها زیاد است؛ کمی بعد دوباره تلاش کنید.")
    elif request.method == "POST":
        with transaction.atomic():
            slots.lock_branch(request.POST.get("branch", ""))
            appointment = None
            if form.is_valid():
                if form.cleaned_data["branch"] in branch_names:
                    appointment = form.save()
                    notify_staff(appointment, "درخواست نوبت جدید")
                else:
                    form.add_error("branch", "شعبه انتخاب‌شده معتبر نیست.")
        if appointment:
            hit(request, "booking", 3600)
            notify_patient(appointment, "received")
            return render(request, "booking_success.html", {"appointment": appointment})
    selected_branch = request.POST.get("branch", "")
    if request.method == "GET":
        selected_branch = next((b["name"] for b in _branches_data() if str(b["id"]) == request.GET.get("branch")), "")
    return render(request, "booking.html", {
        "services": _services_data(), "form": form,
        "selected_branch": selected_branch, "today": timezone.localdate().isoformat(),
    })


def blog(request):
    query = request.GET.get("q", "").strip()
    articles = _articles_data()
    if query:
        needle = query.casefold()
        articles = [a for a in articles if needle in " ".join(
            [a["title"], a.get("excerpt", ""), a.get("category", "")] + [x["x"] for x in a.get("body", [])]).casefold()]
    return render(request, "blog.html", {"articles": articles, "query": query})


def blog_detail(request, slug):
    articles_data = _articles_data()
    article = next((a for a in articles_data if a["slug"] == slug), None)
    if article is None:
        raise Http404
    related = [a for a in articles_data if a["slug"] != slug][:2]
    return render(request, "blog_detail.html", {"article": article, "related": related})


def contact(request):
    form = ContactForm(request.POST) if request.method == "POST" else ContactForm()
    if request.method == "POST" and too_many(request, "contact", 10):
        form.add_error(None, "تعداد درخواست‌ها زیاد است؛ کمی بعد دوباره تلاش کنید.")
    elif request.method == "POST" and form.is_valid():
        hit(request, "contact", 3600)
        data = form.cleaned_data
        if not data["website"]:
            Notification.objects.create(
                title=f"پیام از سایت: {data['subject'] or data['name']}"[:180],
                body=f"فرستنده: {data['name']}\nتلفن: {data['phone']}\n\n{data['message']}",
                recipient="مدیر مرکز",
            )
        return redirect(request.path + "?sent=1")
    return render(request, "contact.html", {"faq": FAQ, "form": form, "sent": request.GET.get("sent") == "1"})


def booking_slots(request):
    """روزها و ساعت‌های خالی یک شعبه برای فرم رزرو."""
    branch = BranchModel.objects.filter(name=request.GET.get("branch", ""), is_active=True).first()
    if not branch or not slots.has_schedule(branch):
        return JsonResponse({"scheduled": False, "days": [], "slots": []})
    service = request.GET.get("service", "")
    today = timezone.localdate()
    days = []
    for offset in range(30):
        day = today + timedelta(days=offset)
        if slots.is_open_day(branch, day):
            days.append({"value": day.isoformat(), "label": jalali_text(day)})
        if len(days) == 14:
            break
    try:
        chosen = Date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        chosen = None
    times = []
    if chosen and today <= chosen <= today + timedelta(days=90):
        times = [t.strftime("%H:%M") for t in slots.available_slots(branch, chosen, service)]
    return JsonResponse({"scheduled": True, "days": days, "slots": times})


def track(request):
    """پیگیری و لغو نوبت با کد پیگیری و شماره تماس."""
    context = {}
    if request.method == "POST":
        if too_many(request, "track", 20):
            context["error"] = "تعداد تلاش‌ها زیاد است؛ کمی بعد دوباره تلاش کنید."
        else:
            hit(request, "track", 900)
            code = request.POST.get("code", "").strip()
            phone = normalize_phone(request.POST.get("phone", ""))
            appointment = None
            try:
                appointment = Appointment.objects.filter(tracking_code=uuid.UUID(code), phone=phone).first()
            except ValueError:
                pass
            if not appointment:
                context["error"] = "نوبتی با این مشخصات پیدا نشد."
            else:
                active = appointment.status in ("pending", "confirmed") and (
                    not appointment.preferred_date or appointment.preferred_date >= timezone.localdate())
                if active and request.POST.get("action") == "cancel":
                    AppointmentStatusHistory.objects.create(
                        appointment=appointment, old_status=appointment.status, new_status="cancelled",
                        note="لغو توسط مراجع")
                    appointment.status = "cancelled"
                    appointment.save(update_fields=["status", "updated_at"])
                    notify_staff(appointment, "لغو نوبت توسط مراجع")
                    notify_patient(appointment, "cancelled")
                    active = False
                context.update(appointment=appointment, can_cancel=active, code=code, phone=phone)
    return render(request, "track.html", context)
