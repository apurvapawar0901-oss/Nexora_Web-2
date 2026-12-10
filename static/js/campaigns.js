/* NEXORA Campaign Studio — Distinct 5-Edition Canvas & Countdown Engine */
(function () {
  'use strict';
  var body = document.body;
  var edition = body.dataset.campaign;
  if (!edition) return;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* 1. Live Countdown Timers */
  function updateCountdowns() {
    document.querySelectorAll('[data-countdown]').forEach(function (el) {
      var target = Date.parse(el.dataset.countdown);
      if (isNaN(target)) { el.hidden = true; return; }
      var diff = target - Date.now();
      if (diff <= 0) { el.textContent = 'Offer ending soon'; return; }
      var d = Math.floor(diff / 86400000);
      var h = Math.floor((diff % 86400000) / 3600000);
      var m = Math.floor((diff % 3600000) / 60000);
      var s = Math.floor((diff % 60000) / 1000);
      el.textContent = (d > 0 ? d + 'd ' : '') +
        String(h).padStart(2, '0') + 'h ' +
        String(m).padStart(2, '0') + 'm ' +
        String(s).padStart(2, '0') + 's';
    });
  }
  if (document.querySelector('[data-countdown]')) {
    updateCountdowns();
    setInterval(updateCountdowns, 1000);
  }

  /* 2. Edition-Specific Seasonal Canvas Effects */
  var canvas = document.getElementById('nxSeasonCanvas');
  if (!canvas || reduce || body.dataset.anim === '0') return;
  var ctx = canvas.getContext('2d');
  if (!ctx) return;

  var intensity = Math.max(0.15, Math.min(1, parseFloat(body.dataset.decoIntensity || '0.5')));
  var speedMult = body.dataset.animSpeed === 'fast' ? 1.45 : (body.dataset.animSpeed === 'slow' ? 0.65 : 1);
  var w = 0, h = 0;

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener('resize', resize);

  /* Particles for Diwali / Christmas / Black Friday / Mega Clearance */
  var count = Math.round((edition === 'christmas' ? 58 : 38) * intensity);
  var particles = [];
  for (var i = 0; i < count; i++) {
    particles.push({
      x: Math.random() * w,
      y: Math.random() * h,
      r: edition === 'christmas' ? (1.8 + Math.random() * 2.8) : (1.3 + Math.random() * 2.4),
      vx: (Math.random() - 0.5) * (edition === 'christmas' ? 0.7 : 0.55) * speedMult,
      vy: edition === 'christmas' ? (0.65 + Math.random() * 1.15) * speedMult : (-0.35 - Math.random() * 0.65) * speedMult,
      a: 0.28 + Math.random() * 0.55,
      phase: Math.random() * Math.PI * 2,
      hue: edition === 'diwali' ? (i % 3 === 0 ? '#f59e0b' : '#f2c96d')
        : (edition === 'new-year' ? (i % 2 === 0 ? '#e8c56b' : '#93c5fd')
        : (edition === 'black-friday' ? (i % 2 === 0 ? '#facc15' : '#f97316')
        : (edition === 'mega-clearance' ? (i % 2 === 0 ? '#ef4444' : '#facc15') : '#ffffff')))
    });
  }

  /* Subtle Fireworks Bursts for New Year Edition */
  var bursts = [];
  function spawnBurst() {
    var cx = w * (0.15 + Math.random() * 0.7);
    var cy = h * (0.12 + Math.random() * 0.42);
    var color = Math.random() > 0.45 ? '#e8c56b' : (Math.random() > 0.5 ? '#93c5fd' : '#e2e8f0');
    var spokes = 16;
    for (var k = 0; k < spokes; k++) {
      var ang = (Math.PI * 2 * k) / spokes;
      var spd = (1.1 + Math.random() * 1.6) * speedMult;
      bursts.push({ x: cx, y: cy, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, life: 1, color: color });
    }
  }
  if (edition === 'new-year') {
    spawnBurst();
    setInterval(function () { if (bursts.length < 70) spawnBurst(); }, Math.round(2200 / speedMult));
  }

  function draw() {
    ctx.clearRect(0, 0, w, h);

    for (var i = 0; i < particles.length; i++) {
      var p = particles[i];
      p.phase += 0.03;
      p.x += p.vx + (edition === 'christmas' ? Math.sin(p.phase) * 0.35 : 0);
      p.y += p.vy;
      if (p.y > h + 12) { p.y = -12; p.x = Math.random() * w; }
      if (p.y < -12) { p.y = h + 12; p.x = Math.random() * w; }
      if (p.x > w + 12) p.x = -12;
      if (p.x < -12) p.x = w + 12;

      ctx.globalAlpha = p.a * (0.75 + 0.25 * Math.sin(p.phase));
      ctx.fillStyle = p.hue;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }

    if (edition === 'new-year') {
      for (var j = bursts.length - 1; j >= 0; j--) {
        var b = bursts[j];
        b.x += b.vx;
        b.y += b.vy;
        b.vy += 0.015;
        b.life -= 0.016;
        if (b.life <= 0) { bursts.splice(j, 1); continue; }
        ctx.globalAlpha = b.life * 0.85;
        ctx.fillStyle = b.color;
        ctx.beginPath();
        ctx.arc(b.x, b.y, 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
})();
