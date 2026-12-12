from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from .roles import is_developer, is_management

def manager_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('manager_login')
        if not is_management(request.user):
            messages.error(request, 'شما اجازه دسترسی به پنل مدیریت را ندارید.')
            return redirect('home')
        return view(request, *args, **kwargs)
    return wrapped

def developer_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('manager_login')
        if not is_developer(request.user):
            messages.error(request, 'این بخش فقط برای توسعه‌دهنده در دسترس است.')
            return redirect('dashboard')
        return view(request, *args, **kwargs)
    return wrapped
