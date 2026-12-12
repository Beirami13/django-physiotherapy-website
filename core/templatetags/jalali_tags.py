from django import template

from core.jalali import jalali_text

register = template.Library()
register.filter('jalali', jalali_text)
