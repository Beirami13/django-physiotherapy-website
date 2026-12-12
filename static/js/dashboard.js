/* پیش‌نمایش داشبورد: نمودار و تقویم نمونه */
(function () {
  'use strict';

  var tgl = document.querySelector('[data-dash-toggle]');
  var side = document.getElementById('dash-side');
  if (tgl && side) tgl.addEventListener('click', function () { side.classList.toggle('is-open'); });

  // ---- نمودار نمونه (ماه‌های شمسی) ----
  var chart = document.querySelector('[data-chart]');
  if (chart) {
    var months = ['فرو', 'ارد', 'خرد', 'تیر', 'مرد', 'شهر', 'مهر', 'آبا', 'آذر', 'دی', 'بهم', 'اسف'];
    var ok = [40, 38, 62, 58, 80, 36, 44, 60, 84, 66, 52, 40];
    var wait = [14, 12, 20, 18, 22, 10, 12, 18, 26, 20, 16, 12];
    var no = [6, 5, 8, 6, 10, 4, 5, 8, 10, 8, 6, 5];
    var max = 120;
    chart.innerHTML = months.map(function (m, i) {
      var h1 = ok[i] / max * 100, h2 = wait[i] / max * 100, h3 = no[i] / max * 100;
      return '<div class="bar"><div class="bar-stack"><i class="b-no" style="height:' + h3 + '%"></i><i class="b-wait" style="height:' + h2 + '%"></i><i class="b-ok" style="height:' + h1 + '%"></i></div><span>' + m + '</span></div>';
    }).join('');
  }

  // ---- تقویم شمسی ماه جاری ----
  var cal = document.querySelector('[data-cal]');
  if (cal) {
    var fp = new Intl.DateTimeFormat('en-u-ca-persian', { day: 'numeric', month: 'numeric', year: 'numeric' });
    function parts(d) {
      var o = {}; fp.formatToParts(d).forEach(function (p) { if (p.type === 'day' || p.type === 'month' || p.type === 'year') o[p.type] = parseInt(p.value, 10); });
      return o;
    }
    var today = new Date(), p = parts(today);
    var first = new Date(today); first.setDate(today.getDate() - (p.day - 1));
    var days = 0, d = new Date(first);
    while (parts(d).month === p.month) { days++; d.setDate(d.getDate() + 1); }
    var offset = (first.getDay() + 1) % 7; // شنبه = 0
    var fa = function (n) { return String(n).replace(/\d/g, function (x) { return '۰۱۲۳۴۵۶۷۸۹'.charAt(x); }); };
    var names = ['ش', 'ی', 'د', 'س', 'چ', 'پ', 'ج'];
    var html = names.map(function (n) { return '<span class="cal-h">' + n + '</span>'; }).join('');
    for (var i = 0; i < offset; i++) html += '<span></span>';
    for (var k = 1; k <= days; k++) html += '<span class="cal-d' + (k === p.day ? ' is-today' : '') + '">' + fa(k) + '</span>';
    cal.innerHTML = html;
    var title = document.querySelector('[data-cal-title]');
    if (title) title.textContent = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { month: 'long', year: 'numeric' }).format(today);
  }
})();

/* به‌روزرسانی خودکار تعداد اعلان‌های خوانده‌نشده */
(function () {
  'use strict';
  var badge = document.querySelector('[data-unread]');
  if (!badge) return;
  setInterval(function () {
    fetch(badge.getAttribute('data-url'), { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d) badge.textContent = d.unread; })
      .catch(function () {});
  }, 30000);
})();
