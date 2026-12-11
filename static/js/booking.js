/* رزرو آنلاین نوبت (فقط فرانت‌اند). ساعت‌های پر، نمونهٔ آزمایشی‌اند و در مرحلهٔ بک‌اند از دیتابیس می‌آیند. */
(function () {
  'use strict';
  var root = document.querySelector('[data-booking]');
  if (!root) return;

  var data = JSON.parse(document.getElementById('booking-data').textContent);
  var panel = root.querySelector('[data-panel]');
  var steps = root.querySelectorAll('[data-stepper] li');
  var backBtn = root.querySelector('[data-back]');
  var nextBtn = root.querySelector('[data-next]');
  var navRow = root.querySelector('[data-nav-row]');
  var summary = {
    branch: root.querySelector('[data-s="branch"]'),
    service: root.querySelector('[data-s="service"]'),
    staff: root.querySelector('[data-s="staff"]'),
    time: root.querySelector('[data-s="time"]')
  };

  var state = { step: 1, branch: null, service: null, staff: null, date: null, time: null,
                name: '', phone: '', note: '', errors: {}, done: false };

  // ---------- ابزارها ----------
  function toFa(v) { return String(v).replace(/\d/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.charAt(d); }); }
  function toEn(v) { return String(v).replace(/[۰-۹]/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.indexOf(d); }); }
  function pad(n) { return n < 10 ? '0' + n : String(n); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function byId(list, id) { for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i]; return null; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function fromIso(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function fmtMin(m) { return toFa(pad(Math.floor(m / 60)) + ':' + pad(m % 60)); }

  var fmtDay = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { weekday: 'long', day: 'numeric', month: 'long' });
  var fmtWeek = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { weekday: 'short' });
  var fmtNum = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { day: 'numeric' });
  var fmtMonth = new Intl.DateTimeFormat('fa-IR-u-ca-persian', { month: 'long' });

  // ---------- داده‌های وابسته ----------
  function staffFor(branchId, serviceId) {
    return data.staff.filter(function (p) {
      return (!branchId || p.branches.indexOf(branchId) > -1) &&
             (!serviceId || p.services.indexOf(serviceId) > -1);
    });
  }
  function servicesFor(branchId) {
    return data.services.filter(function (s) { return staffFor(branchId, s.id).length > 0; });
  }
  function dayEnd(branch, date) { return date.getDay() === 4 ? branch.thu_end : branch.end; }

  function dates() {
    var b = byId(data.branches, state.branch), out = [];
    if (!b) return out;
    var d = new Date(); d.setHours(0, 0, 0, 0);
    for (var i = 0; i < 21 && out.length < 14; i++) {
      if (b.closed_days.indexOf(d.getDay()) === -1) out.push(new Date(d));
      d.setDate(d.getDate() + 1);
    }
    return out;
  }

  function demoBooked(dateIso, staffId, m) {
    var s = dateIso + '|' + staffId + '|' + m, h = 7;
    for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
    return h % 4 === 0;
  }

  function slots() {
    var b = byId(data.branches, state.branch), s = byId(data.services, state.service);
    if (!b || !s || !state.date || !state.staff) return [];
    var date = fromIso(state.date), out = [];
    var now = new Date(), isToday = iso(now) === state.date;
    var nowMin = now.getHours() * 60 + now.getMinutes() + 60;
    for (var m = b.start * 60; m + s.duration <= dayEnd(b, date) * 60; m += 30) {
      out.push({ m: m, off: (isToday && m < nowMin) || demoBooked(state.date, state.staff, m) });
    }
    return out;
  }

  // انتخاب‌های بعدی که دیگر معتبر نیستند پاک می‌شوند
  function sanitize() {
    if (state.service && !servicesFor(state.branch).some(function (s) { return s.id === state.service; })) state.service = null;
    if (state.staff && !staffFor(state.branch, state.service).some(function (p) { return p.id === state.staff; })) state.staff = null;
    if (state.date && !dates().some(function (d) { return iso(d) === state.date; })) state.date = null;
    if (state.time !== null && !slots().some(function (x) { return x.m === state.time && !x.off; })) state.time = null;
  }

  // ---------- رندر مرحله‌ها ----------
  function head(t, sub) { return '<h2 class="panel-title" tabindex="-1" data-focus>' + t + '</h2><p class="panel-sub">' + sub + '</p>'; }

  function viewBranch() {
    return head('کدام شعبه؟', 'شعبه‌ای را انتخاب کنید که برای شما نزدیک‌تر است.') +
      '<div class="options">' + data.branches.map(function (b) {
        return '<button type="button" class="option" data-pick="branch" data-id="' + b.id + '" aria-pressed="' + (state.branch === b.id) + '">' +
          '<span class="option-ico"><svg class="icon"><use href="#i-pin"/></svg></span>' +
          '<span class="option-body"><strong>' + esc(b.name) + '</strong><small>' + esc(b.address) + '</small></span></button>';
      }).join('') + '</div>';
  }

  function viewService() {
    return head('چه خدمتی لازم دارید؟', 'مدت هر جلسه کنار خدمت نوشته شده است.') +
      '<div class="options">' + servicesFor(state.branch).map(function (s) {
        return '<button type="button" class="option" data-pick="service" data-id="' + s.id + '" aria-pressed="' + (state.service === s.id) + '">' +
          '<span class="option-ico"><svg class="icon"><use href="#i-' + s.icon + '"/></svg></span>' +
          '<span class="option-body"><strong>' + esc(s.title) + '</strong><small>' + toFa(s.duration) + ' دقیقه</small></span></button>';
      }).join('') + '</div>';
  }

  function viewStaff() {
    var list = staffFor(state.branch, state.service);
    var body = list.length ? '<div class="options">' + list.map(function (p) {
      return '<button type="button" class="option" data-pick="staff" data-id="' + p.id + '" aria-pressed="' + (state.staff === p.id) + '">' +
        '<span class="option-ico option-ico--avatar" aria-hidden="true">' + esc(p.initial) + '</span>' +
        '<span class="option-body"><strong>' + esc(p.name) + '</strong><small>' + esc(p.role) + '</small></span></button>';
    }).join('') + '</div>' : '<p class="empty">برای این شعبه و خدمت متخصصی ثبت نشده است. خدمت دیگری انتخاب کنید.</p>';
    return head('با کدام متخصص؟', 'فقط متخصصانی نشان داده می‌شوند که این خدمت را در این شعبه انجام می‌دهند.') + body;
  }

  function viewTime() {
    var chips = dates().map(function (d) {
      var key = iso(d), on = state.date === key;
      return '<button type="button" class="chip" data-pick="date" data-id="' + key + '" aria-pressed="' + on + '">' +
        '<span>' + fmtWeek.format(d) + '</span><strong>' + fmtNum.format(d) + '</strong><span>' + fmtMonth.format(d) + '</span></button>';
    }).join('');
    var sl = slots(), times = '';
    if (!state.date) {
      times = '<p class="empty">ابتدا یک روز انتخاب کنید.</p>';
    } else if (!sl.length) {
      times = '<p class="empty">برای این روز زمانی وجود ندارد.</p>';
    } else {
      times = '<div class="slots">' + sl.map(function (x) {
        return '<button type="button" class="slot" data-pick="time" data-id="' + x.m + '"' + (x.off ? ' disabled' : '') +
          ' aria-pressed="' + (state.time === x.m) + '">' + fmtMin(x.m) + '</button>';
      }).join('') + '</div><p class="legend">ساعت‌های خاکستری پر شده‌اند.</p>';
    }
    return head('روز و ساعت', 'جمعه‌ها تعطیل است.') + '<div class="chips">' + chips + '</div>' + times;
  }

  function field(id, label, value, extra, err) {
    return '<div class="field' + (err ? ' has-error' : '') + '"><label for="' + id + '">' + label + '</label>' + extra.replace('{v}', esc(value)) +
      (err ? '<p class="field-error" id="' + id + '-err">' + err + '</p>' : '') + '</div>';
  }

  function viewInfo() {
    var e = state.errors;
    return head('مشخصات شما', 'نتیجهٔ بررسی درخواست به این شماره پیامک می‌شود.') +
      '<div class="form">' +
      field('b-name', 'نام و نام خانوادگی', state.name, '<input id="b-name" type="text" autocomplete="name" value="{v}" data-input="name">', e.name) +
      field('b-phone', 'شمارهٔ موبایل', state.phone, '<input id="b-phone" type="tel" inputmode="numeric" dir="ltr" placeholder="09123456789" autocomplete="tel" value="{v}" data-input="phone">', e.phone) +
      field('b-note', 'توضیح (اختیاری)', state.note, '<textarea id="b-note" rows="3" data-input="note">{v}</textarea>', '') +
      '</div>';
  }

  function viewDone() {
    var code = 'GH-' + toFa(Math.floor(10000 + Math.random() * 90000));
    return '<div class="done"><span class="done-ico"><svg class="icon"><use href="#i-check"/></svg></span>' +
      '<h2 class="panel-title" tabindex="-1" data-focus>درخواست شما ثبت شد</h2>' +
      '<p class="panel-sub">' + esc(state.name) + ' عزیز، درخواست نوبت شما در انتظار تأیید مدیر کلینیک است و نتیجه با پیامک اعلام می‌شود.</p>' +
      '<p class="done-code">کد پیگیری: <strong dir="ltr">' + code + '</strong></p>' +
      '<p class="note-inline">این نمایش آزمایشی است و درخواست هنوز به سرور ارسال نمی‌شود.</p>' +
      '<button class="btn btn-dark" type="button" data-restart>رزرو نوبت جدید</button></div>';
  }

  // ---------- اعتبارسنجی ----------
  function valid(step) {
    if (step === 1) return !!state.branch;
    if (step === 2) return !!state.service;
    if (step === 3) return !!state.staff;
    if (step === 4) return !!state.date && state.time !== null;
    return true;
  }
  function validateInfo() {
    state.errors = {};
    if (state.name.trim().length < 3) state.errors.name = 'نام و نام خانوادگی را کامل وارد کنید.';
    if (!/^09\d{9}$/.test(toEn(state.phone).replace(/\s|-/g, ''))) state.errors.phone = 'شمارهٔ موبایل را به‌صورت 09123456789 وارد کنید.';
    return !state.errors.name && !state.errors.phone;
  }

  // ---------- خلاصه و رندر ----------
  function updateSummary() {
    var b = byId(data.branches, state.branch), s = byId(data.services, state.service), p = byId(data.staff, state.staff);
    var none = 'انتخاب نشده';
    summary.branch.textContent = b ? b.name : none;
    summary.service.textContent = s ? s.title + ' (' + toFa(s.duration) + ' دقیقه)' : none;
    summary.staff.textContent = p ? p.name : none;
    summary.time.textContent = state.date && state.time !== null ? fmtDay.format(fromIso(state.date)) + '، ساعت ' + fmtMin(state.time) : none;
  }

  function render(focus) {
    var views = { 1: viewBranch, 2: viewService, 3: viewStaff, 4: viewTime, 5: viewInfo };
    panel.innerHTML = state.done ? viewDone() : views[state.step]();
    steps.forEach(function (li) {
      var n = +li.getAttribute('data-step');
      li.classList.toggle('is-current', !state.done && n === state.step);
      li.classList.toggle('is-done', state.done || n < state.step);
      if (n === state.step && !state.done) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
    });
    navRow.hidden = state.done;
    backBtn.style.visibility = state.step === 1 ? 'hidden' : 'visible';
    nextBtn.textContent = state.step === 5 ? 'ثبت درخواست' : 'مرحلهٔ بعد';
    nextBtn.disabled = !valid(state.step);
    updateSummary();
    if (focus) { var h = panel.querySelector('[data-focus]'); if (h) h.focus({ preventScroll: true }); }
  }

  function go(n) { state.step = n; render(true); root.scrollIntoView({ behavior: 'smooth', block: 'start' }); }

  // ---------- رویدادها ----------
  panel.addEventListener('click', function (e) {
    if (e.target.closest('[data-restart]')) { window.location.href = window.location.pathname; return; }
    var b = e.target.closest('[data-pick]');
    if (!b || b.disabled) return;
    var kind = b.getAttribute('data-pick'), id = b.getAttribute('data-id');
    if (kind === 'date') state.date = id; else state[kind] = +id;
    if (kind === 'branch' || kind === 'service' || kind === 'staff') { state.time = null; }
    if (kind === 'date') { state.time = null; }
    sanitize();
    if (kind === 'branch' || kind === 'service' || kind === 'staff') { go(state.step + 1); } else { render(false); }
  });

  panel.addEventListener('input', function (e) {
    var k = e.target.getAttribute('data-input');
    if (k) { state[k] = e.target.value; }
  });

  nextBtn.addEventListener('click', function () {
    if (state.step < 5) { if (valid(state.step)) go(state.step + 1); return; }
    if (validateInfo()) { state.done = true; render(true); } else { render(false); var f = panel.querySelector('.has-error input'); if (f) f.focus(); }
  });
  backBtn.addEventListener('click', function () { if (state.step > 1) go(state.step - 1); });

  // ---------- پیش‌انتخاب از آدرس (?branch=1&staff=2) ----------
  var q = new URLSearchParams(window.location.search);
  var qb = +q.get('branch'), qs = +q.get('staff');
  if (qs && byId(data.staff, qs)) {
    state.staff = qs;
    if (!qb) qb = byId(data.staff, qs).branches[0];
  }
  if (qb && byId(data.branches, qb)) { state.branch = qb; state.step = 2; }
  sanitize();
  render(false);
})();
