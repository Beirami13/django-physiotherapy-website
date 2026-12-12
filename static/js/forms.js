/* فرم‌های نمایشی (رزرو، تماس، نظر): اعتبارسنجی سمت کاربر، بدون ارسال به سرور */
(function () {
  'use strict';
  function toEn(v) { return String(v).replace(/[۰-۹]/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.indexOf(d); }); }

  document.querySelectorAll('[data-demo-form]').forEach(function (form) {
    var result = form.querySelector('[data-result]');

    // پیش‌انتخاب شعبه از آدرس: ?branch=1
    var qb = new URLSearchParams(location.search).get('branch');
    if (qb) { var r = form.querySelector('[data-branch="' + qb + '"]'); if (r) r.checked = true; }

    function setError(field, msg) {
      field.classList.toggle('has-error', !!msg);
      var old = field.querySelector('.field-error');
      if (old) old.remove();
      if (msg) { var p = document.createElement('p'); p.className = 'field-error'; p.textContent = msg; field.appendChild(p); }
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var ok = true;
      var name = form.querySelector('[name="name"]');
      var phone = form.querySelector('[name="phone"]');
      if (name) {
        var bad = name.value.trim().length < 3;
        setError(name.closest('.field'), bad ? 'نام را کامل وارد کنید.' : '');
        if (bad) ok = false;
      }
      if (phone) {
        var badP = !/^09\d{9}$/.test(toEn(phone.value).replace(/[\s-]/g, ''));
        setError(phone.closest('.field'), badP ? 'شمارهٔ موبایل را به‌صورت 09123456789 وارد کنید.' : '');
        if (badP) ok = false;
      }
      if (!ok) { var first = form.querySelector('.has-error input'); if (first) first.focus(); return; }
      if (result) { result.hidden = false; result.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }
    });
  });
})();
