"""تبدیل تاریخ میلادی به شمسی، بدون وابستگی خارجی."""
MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور', 'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
WEEKDAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']


def weekday_index(date):
    """شنبه = ۰ (هماهنگ با WorkSchedule)."""
    return (date.weekday() + 2) % 7


def to_jalali(date):
    gy, gm, gd = date.year, date.month, date.day
    days_before = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100
            + (gy2 + 399) // 400 + gd + days_before[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        return jy, 1 + days // 31, 1 + days % 31
    return jy, 7 + (days - 186) // 30, 1 + (days - 186) % 30


def jalali_text(date):
    if not date:
        return ''
    _, month, day = to_jalali(date)
    return f'{WEEKDAYS[weekday_index(date)]} {day} {MONTHS[month - 1]} {to_jalali(date)[0]}'
