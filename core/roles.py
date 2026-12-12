from django.contrib.auth.models import Group
from django.db import transaction

USER = 'User'
MANAGER = 'Manager'
DEVELOPER = 'Developer'


def user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.groups.filter(name=DEVELOPER).exists():
        return DEVELOPER
    if user.groups.filter(name=MANAGER).exists():
        return MANAGER
    return USER


def is_management(user):
    return user_role(user) in (MANAGER, DEVELOPER)


def is_developer(user):
    return user_role(user) == DEVELOPER


@transaction.atomic
def assign_role(user, role):
    if role not in (USER, MANAGER, DEVELOPER):
        raise ValueError('نقش نامعتبر است.')
    user.groups.clear()
    if role != USER:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    user.is_staff = role == DEVELOPER
    user.is_superuser = role == DEVELOPER
    user.save(update_fields=['is_staff', 'is_superuser'])
