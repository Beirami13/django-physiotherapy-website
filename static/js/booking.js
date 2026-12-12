/* نمایش روزها و ساعت‌های خالی بر اساس برنامه کاری شعبه */
(function () {
  'use strict';
  var form = document.querySelector('[data-booking]');
  if (!form) return;
  var box = form.querySelector('[data-slot-box]');
  var days = form.querySelector('[data-days]');
  var times = form.querySelector('[data-times]');
  var date = form.querySelector('[name="preferred_date"]');
  var latest = 0;

  function fill(select, items, placeholder) {
    select.innerHTML = '';
    select.add(new Option(placeholder, ''));
    items.forEach(function (i) { select.add(new Option(i.label, i.value)); });
  }

  function load() {
    var branch = form.querySelector('[name="branch"]:checked');
    if (!branch) return;
    var service = form.querySelector('[name="service"]');
    var query = new URLSearchParams({ branch: branch.value, date: date.value, service: service ? service.value : '' });
    var id = ++latest;
    fetch(form.getAttribute('data-slots-url') + '?' + query)
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (id !== latest) return;
        box.hidden = !data.scheduled;
        fill(days, data.days, 'انتخاب روز');
        days.value = date.value;
        var slots = data.slots.map(function (t) { return { value: t, label: t }; });
        fill(times, slots, !date.value ? 'ابتدا روز را انتخاب کنید' : slots.length ? 'انتخاب ساعت (اختیاری)' : 'ساعت خالی وجود ندارد');
      })
      .catch(function () { box.hidden = true; });
  }

  days.addEventListener('change', function () { date.value = days.value; load(); });
  form.addEventListener('change', function (e) {
    if (['branch', 'preferred_date', 'service'].indexOf(e.target.name) !== -1) load();
  });
  load();
})();
