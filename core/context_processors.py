from .data import SITE
from .views import _branches_data

def site(request):
    return {'SITE': SITE, 'BRANCHES': _branches_data()}

def dashboard_role(request):
    from .roles import is_developer
    from .models import ManagerAccess
    developer = is_developer(request.user)
    if developer:
        accesses = [m[0] for m in ManagerAccess.MODULES]
    elif request.user.is_authenticated:
        accesses = list(ManagerAccess.objects.filter(user=request.user, can_view=True).values_list('module', flat=True))
    else:
        accesses = []
    unread = 0
    if request.path.startswith('/manager/') and request.user.is_authenticated:
        from .notify import unread_count
        unread = unread_count(request.user)
    return {'unread_count': unread, 'is_developer': developer, 'dashboard_modules': accesses}
