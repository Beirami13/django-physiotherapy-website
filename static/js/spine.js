/* ستون فقرات هیرو: از حالت خمیده به حالت راست‌قامت می‌رسد (تنها انیمیشن صفحه) */
(function () {
  'use strict';
  var svg = document.getElementById('spine');
  if (!svg) return;

  var NS = 'http://www.w3.org/2000/svg';
  var N = 14, TOP = 56, BOTTOM = 470, CX = 200, SWING = 64;
  var FINAL = 0.3;   // خمیدگی طبیعی نهایی
  var START = 1.25;  // خمیدگی اولیه

  function el(name, attrs, parent) {
    var node = document.createElementNS(NS, name);
    for (var k in attrs) node.setAttribute(k, attrs[k]);
    (parent || svg).appendChild(node);
    return node;
  }

  // محور راستی (خط‌چین کهربایی)
  el('line', { 'class': 'sp-axis', x1: CX, y1: 20, x2: CX, y2: 500 });

  var discs = [];
  for (var d = 0; d < N - 1; d++) {
    discs.push(el('ellipse', { 'class': 'sp-disc', rx: 20, ry: 4.5 }));
  }

  var verts = [];
  for (var i = 0; i < N; i++) {
    var t = i / (N - 1);
    var w = 40 + t * 46;
    var g = el('g', {});
    el('circle', { 'class': 'sp-wing', cx: -(w / 2 + 9), cy: 0, r: 5 }, g);
    el('circle', { 'class': 'sp-wing', cx: (w / 2 + 9), cy: 0, r: 5 }, g);
    el('rect', { 'class': 'sp-body', x: -w / 2, y: -13, width: w, height: 26, rx: 11 }, g);
    verts.push({ g: g, w: w });
  }

  function pos(t, amp) {
    var a = amp * SWING;
    return {
      x: CX + a * Math.sin(t * Math.PI * 2),
      y: TOP + t * (BOTTOM - TOP),
      slope: (a * Math.PI * 2 * Math.cos(t * Math.PI * 2)) / (BOTTOM - TOP)
    };
  }

  function draw(amp) {
    for (var i = 0; i < N; i++) {
      var p = pos(i / (N - 1), amp);
      var angle = Math.atan(p.slope) * 180 / Math.PI;
      verts[i].g.setAttribute('transform', 'translate(' + p.x + ' ' + p.y + ') rotate(' + angle + ')');
    }
    for (var j = 0; j < N - 1; j++) {
      var q = pos((j + 0.5) / (N - 1), amp);
      var a2 = Math.atan(q.slope) * 180 / Math.PI;
      discs[j].setAttribute('transform', 'translate(' + q.x + ' ' + q.y + ') rotate(' + a2 + ')');
    }
  }

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) { draw(FINAL); return; }

  draw(START);
  var DELAY = 450, DURATION = 2600, begin = null;
  function ease(x) { return 1 - Math.pow(1 - x, 3); }
  function frame(ts) {
    if (begin === null) begin = ts;
    var p = Math.min(Math.max((ts - begin - DELAY) / DURATION, 0), 1);
    draw(START + (FINAL - START) * ease(p));
    if (p < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
