/* کتابخانهٔ تمرین: تب‌های ناحیه + انتخاب تمرین از لیست پخش */
(function () {
  'use strict';
  var lib = document.querySelector('[data-library]');
  if (!lib) return;
  var tabs = Array.prototype.slice.call(lib.querySelectorAll('[data-tab]'));
  var panels = Array.prototype.slice.call(lib.querySelectorAll('[data-panel]'));

  function show(slug, focus) {
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-tab') === slug;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      if (on && focus) t.focus();
    });
    panels.forEach(function (p) { p.hidden = p.getAttribute('data-panel') !== slug; });
  }

  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { show(t.getAttribute('data-tab')); history.replaceState(null, '', '#' + t.getAttribute('data-tab')); });
    t.addEventListener('keydown', function (e) {
      var d = e.key === 'ArrowLeft' ? 1 : e.key === 'ArrowRight' ? -1 : 0; // RTL: چپ = بعدی
      if (!d) return;
      e.preventDefault();
      show(tabs[(i + d + tabs.length) % tabs.length].getAttribute('data-tab'), true);
    });
  });

  var start = (location.hash || '').replace('#', '');
  if (start && tabs.some(function (t) { return t.getAttribute('data-tab') === start; })) show(start);

  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  lib.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ex]');
    if (!b) return;
    var player = b.closest('[data-player]');
    player.querySelectorAll('[data-ex]').forEach(function (x) { x.classList.toggle('is-active', x === b); });
    var screen = player.querySelector('[data-screen]');
    var embed = b.getAttribute('data-embed'), video = b.getAttribute('data-video'), poster = b.getAttribute('data-poster');
    if (embed) screen.innerHTML = '<iframe src="' + esc(embed) + '" title="' + esc(b.getAttribute('data-title')) + '" allowfullscreen loading="lazy"></iframe>';
    else if (video) screen.innerHTML = '<video src="' + esc(video) + '"' + (poster ? ' poster="' + esc(poster) + '"' : '') + ' controls preload="metadata"></video>';
    else screen.innerHTML = '<span class="play-btn"><svg class="icon"><use href="#i-play"/></svg></span>';
    player.querySelector('[data-title]').textContent = b.getAttribute('data-title');
    player.querySelector('[data-desc]').textContent = b.getAttribute('data-desc');
    var tips = (b.getAttribute('data-tips') || '').split('|').filter(Boolean);
    player.querySelector('[data-tips]').innerHTML = tips.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('');
    var ap = b.getAttribute('data-approved');
    player.querySelector('[data-approved]').textContent = ap ? 'تأیید محتوا: ' + ap : '';
  });
})();
