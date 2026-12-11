from .data import BRANCHES, SITE


def site(request):
    """اطلاعات عمومی تأییدشده در همه قالب‌ها در دسترس است."""
    return {"SITE": SITE, "BRANCHES": BRANCHES}
