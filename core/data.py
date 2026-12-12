"""
داده‌های فرانت‌اند مرکز تخصصی فیزیوتراپی سلامت ستاره کرمانی.

قانون این فایل: فقط اطلاعات تأییدشده وارد می‌شود (نام، شعار، شماره‌ها، اینستاگرام، نام دو محدوده).
هر چیزی که هنوز از مرکز گرفته نشده (آدرس، ساعت کاری، خدمات، تجهیزات، تیم، نظرات، مقالات،
ویدیوها) عمداً خالی است و صفحه‌ها برای حالت خالی طراحی شده‌اند.
وقتی اطلاعات رسمی را گرفتید، فقط همین‌جا پر کنید؛ صفحه‌ها خودکار نمایش می‌دهند.
در مرحلهٔ بک‌اند، این لیست‌ها با مدل‌های دیتابیس و پنل مدیریت جایگزین می‌شوند.
"""

SITE = {
    "name": "مرکز تخصصی فیزیوتراپی سلامت ستاره کرمانی",
    "short_name": "سلامت",
    "tagline": "درمان درد با علم دقیق",
    "intro": "تکنولوژی پیشرفته و لمس انسانی؛ جایی که حرکت و زندگی دوباره برمی‌گردد.",
    # display: نمایش در صفحه | tel: لینک تماس (ارقام انگلیسی برای کارکرد روی موبایل)
    "phones": [
        {"display": "۰۲۶-۳۴۴۸۷۴۲۱", "tel": "02634487421"},
        {"display": "۰۲۶-۳۴۰۰۳۱۳۰", "tel": "02634003130"},
    ],
    "email": "",
    "instagram": "https://www.instagram.com/salamat_physioterapy/",
    "instagram_username": "@salamat_physioterapy",
}

# برای هر شعبه: وقتی address، phone، map_url یا (latitude و longitude) پر شود، صفحه‌ها خودکار نشان می‌دهند.
# hours: [("شنبه تا چهارشنبه", "۸ تا ۲۰"), ...]  |  equipment: [{"name": "...", "text": "..."}]  |  services: ["..."]
BRANCHES = [
    {
        "id": 1, "slug": "azimieh", "name": "شعبه عظیمیه", "area": "عظیمیه",
        "address": "", "phone": "", "map_url": "", "latitude": None, "longitude": None,
        "hours": [], "equipment": [], "services": [], "staff": [],
        "description": "",
    },
    {
        "id": 2, "slug": "gohardasht", "name": "شعبه گوهردشت", "area": "گوهردشت",
        "address": "", "phone": "", "map_url": "", "latitude": None, "longitude": None,
        "hours": [], "equipment": [], "services": [], "staff": [],
        "description": "",
    },
]

# ---- محتوایی که باید از مرکز گرفته شود (فعلاً خالی) ----
# SERVICES: {"id", "icon", "title", "text", "duration"}
SERVICES = []
# STAFF: {"id", "name", "initial", "role", "bio"}
STAFF = []
# REVIEWS: {"name", "text", "rating", "branch"}  (فقط نظر واقعی و تأییدشده)
REVIEWS = []
# ARTICLES: {"slug", "title", "category", "date", "read", "excerpt", "body": [{"t": "h"|"p", "x": "..."}]}
ARTICLES = []
FAQ = []

# دسته‌بندی‌های کتابخانهٔ تمرین (پیشنهاد ساختار؛ نه ادعای وجود محتوا)
EXERCISE_CATEGORIES = [
    {"slug": "back", "title": "کمر", "icon": "spine"},
    {"slug": "neck", "title": "گردن", "icon": "spine"},
    {"slug": "knee", "title": "زانو", "icon": "joint"},
    {"slug": "shoulder", "title": "شانه", "icon": "hand"},
    {"slug": "wrist", "title": "مچ و دست", "icon": "hand"},
    {"slug": "general", "title": "عمومی", "icon": "run"},
]

# EXERCISES: هر تمرین فقط بعد از تأیید متخصص مرکز اضافه شود.
# {"slug": "...", "category": "back", "title": "...", "description": "...", "tips": ["..."],
#  "embed_url": "آدرس iframe (آپارات/یوتیوب)" یا "video_url": "آدرس mp4", "approved_by": "نام متخصص"}
EXERCISES = []
