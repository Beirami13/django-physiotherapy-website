from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from getpass import getpass
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from core.roles import DEVELOPER, assign_role

class Command(BaseCommand):
    help = 'ساخت حساب توسعه‌دهنده پنل سلامت'
    def handle(self, *args, **options):
        User = get_user_model()
        username = input('نام کاربری توسعه‌دهنده: ').strip()
        if not username: raise CommandError('نام کاربری الزامی است.')
        if User.objects.filter(username=username).exists(): raise CommandError('این نام کاربری وجود دارد.')
        password = getpass('رمز عبور: ')
        confirm = getpass('تکرار رمز عبور: ')
        if password != confirm: raise CommandError('رمزهای عبور یکسان نیستند.')
        try: validate_password(password)
        except ValidationError as exc: raise CommandError('; '.join(exc.messages))
        user = User.objects.create_user(username=username, password=password)
        assign_role(user, DEVELOPER)
        self.stdout.write(self.style.SUCCESS('حساب توسعه‌دهنده ساخته شد.'))
