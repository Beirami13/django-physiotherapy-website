import re
from urllib.parse import parse_qs, urlparse

_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def normalize_phone(value):
    """ارقام فارسی/عربی را انگلیسی و جداکننده‌ها را حذف می‌کند."""
    return re.sub(r'[\s\-()]', '', (value or '').translate(_DIGITS))


def is_valid_phone(value):
    return bool(re.fullmatch(r'\+?[0-9]{10,15}', value))


def video_embed_url(url):
    """برای پیوندهای یوتیوب و آپارات نشانی قابل نمایش در iframe برمی‌گرداند."""
    if not url:
        return ''
    parsed = urlparse(url)
    host = (parsed.hostname or '').removeprefix('www.').removeprefix('m.')
    parts = [p for p in parsed.path.split('/') if p]
    video_id = ''
    if host == 'youtu.be' and parts:
        video_id = parts[0]
    elif host == 'youtube.com':
        if parts[:1] == ['watch']:
            video_id = parse_qs(parsed.query).get('v', [''])[0]
        elif len(parts) == 2 and parts[0] in ('shorts', 'embed'):
            video_id = parts[1]
    if video_id and re.fullmatch(r'[\w-]+', video_id):
        return f'https://www.youtube.com/embed/{video_id}'
    if host == 'aparat.com' and len(parts) == 2 and parts[0] == 'v' and re.fullmatch(r'\w+', parts[1]):
        return f'https://www.aparat.com/video/video/embed/videohash/{parts[1]}/vt/frame'
    return ''
