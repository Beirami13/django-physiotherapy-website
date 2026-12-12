"""محدودیت ساده تعداد تلاش با cache جنگو."""
from django.core.cache import cache


def _key(request, scope, extra=''):
    return f"limit:{scope}:{request.META.get('REMOTE_ADDR', '')}:{extra}".replace(' ', '_')


def too_many(request, scope, limit, extra=''):
    return cache.get(_key(request, scope, extra), 0) >= limit


def hit(request, scope, seconds, extra=''):
    key = _key(request, scope, extra)
    cache.add(key, 0, seconds)
    cache.incr(key)


def reset(request, scope, extra=''):
    cache.delete(_key(request, scope, extra))
