// ---------- confetti: every tap, and perfect services ----------
// One canvas over everything (#cf, never takes a touch) with a particle list drawn only while something is flying. A
// finger lifting off the play screen bursts confetti in the tiles' colors with gold stars and sparkles: they explode out from the
// finger, slow, and stream down off the screen, fluttering. A perfect service sprays five times its old confetti up out
// of its row (view/feel.js). ☰ → Options → Tap confetti turns the taps' off (kept per phone); reduced motion turns all of
// it off. CF: the particles, {k: 'c' chip | 's' star | 'p' sparkle, x, y, vx, vy, r (spin), vr, w, h, col, t (age),
// fall (its streaming speed), sw (sway), ph}.
const CF = [], CF_MAX = 900, CF_G = 520, CF_DRAG = 2.6;
// a tap's burst: 32 chips, and several stars and sparkles; a perfect service's: 80 chips
const CF_TAP = { chips: 32, stars: 6, sparks: 6 }, CF_PERFECT = 80;
let CONFETTI = store.get('stockroom.tapcf') === '1'; // Tap confetti: off unless switched on
const cfCv = $('#cf'), cfX = cfCv.getContext('2d');
let cfDrawn = false;
function cfSize() { cfCv.width = Math.round(VW * DPR); cfCv.height = Math.round(VH * DPR); cfDrawn = true; }
// one particle flung from x, y at angle a (radians) and speed v (px/s)
function cfAdd(k, x, y, a, v) {
  const p = { k, x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 120, r: Math.random() * 6.3, vr: (Math.random() - 0.5) * 14, t: 0, ph: Math.random() * 6.3,
    sw: 18 + Math.random() * 30, fall: k === 'c' ? 150 + Math.random() * 110 : 95 + Math.random() * 70 };
  if (k === 'c') { p.w = 6 + Math.random() * 5; p.h = 4 + Math.random() * 3; p.col = CONF[(Math.random() * CONF.length) | 0]; }
  else { p.w = k === 's' ? 13 + Math.random() * 7 : 10 + Math.random() * 8; p.vr *= 0.25; }
  CF.push(p);
}
// a burst at x, y: chips, stars and sparkles all round (spread: the arc they fly in, up the middle; fast: their speed)
function cfBurst(x, y, { chips = 0, stars = 0, sparks = 0, spread = Math.PI * 2, lo = 260, hi = 700 } = {}) {
  if (calm()) return;
  wake();
  const one = k => cfAdd(k, x + (Math.random() - 0.5) * 8, y + (Math.random() - 0.5) * 8, -Math.PI / 2 + (Math.random() - 0.5) * spread, lo + Math.random() * (hi - lo));
  for (let i = 0; i < chips; i++) one('c');
  for (let i = 0; i < stars; i++) one('s');
  for (let i = 0; i < sparks; i++) one('p');
  if (CF.length > CF_MAX) CF.splice(0, CF.length - CF_MAX);
  wake();
}
// every frame: they fly out, slow down and fall, then stream down at their own speed, swaying, until off the screen
function cfStep(dt) {
  if (!CF.length) return;
  const d = Math.exp(-CF_DRAG * dt);
  for (let i = CF.length - 1; i >= 0; i--) {
    const p = CF[i]; p.t += dt;
    p.vx *= d; p.vy = p.vy * d + CF_G * dt; if (p.vy > p.fall) p.vy += (p.fall - p.vy) * Math.min(1, 4 * dt);
    p.x += p.vx * dt + Math.sin(p.ph + p.t * 3) * p.sw * dt * Math.min(1, p.t); p.y += p.vy * dt; p.r += p.vr * dt;
    if (p.y > VH + 30 || p.x < -40 || p.x > VW + 40 || p.t > 14) CF.splice(i, 1);
  }
}
// a star (five points) or a sparkle (four, curved) around 0, 0
function cfStar(g, s, pts, inner) {
  g.beginPath();
  for (let i = 0; i < pts * 2; i++) { const a = -Math.PI / 2 + i * Math.PI / pts, r = i % 2 ? s * inner : s; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
  g.closePath();
}
function cfDraw() {
  if (!CF.length) { if (cfDrawn) { cfX.clearRect(0, 0, cfCv.width, cfCv.height); cfDrawn = false; } return; }
  const g = cfX; g.setTransform(DPR, 0, 0, DPR, 0, 0); g.clearRect(0, 0, VW, VH); cfDrawn = true;
  g.lineJoin = 'round';
  for (const p of CF) {
    g.save(); g.translate(p.x, p.y); g.rotate(p.r);
    if (p.k === 'c') { g.scale(1, Math.cos(p.t * 9 + p.ph)); g.fillStyle = p.col; g.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); }
    else if (p.k === 's') { cfStar(g, p.w / 2, 5, 0.45); g.fillStyle = '#ffd23f'; g.strokeStyle = '#11111b'; g.lineWidth = 1.6; g.stroke(); g.fill(); }
    else { g.globalAlpha = 0.55 + 0.45 * Math.abs(Math.sin(p.t * 7 + p.ph)); cfStar(g, p.w / 2, 4, 0.28); g.fillStyle = '#f9e2af'; g.fill(); }
    g.restore();
  }
}

// ---------- every lift of a finger on the play screen ----------
// A touch that lifts (a tap, a hold, the end of a drag): a burst where it lifted, but not while the menu, a card or the
// store is up (those aren't the play screen), nor for a touch the browser took over (a scroll).
{
  let tp = null;
  addEventListener('pointerdown', e => { tp = ovOpen() || stoOpen() ? null : e.pointerId; }, true);
  addEventListener('pointercancel', () => { tp = null; }, true);
  addEventListener('pointerup', e => { if (tp !== e.pointerId) return; tp = null; if (CONFETTI && !ovOpen() && !stoOpen()) cfBurst(e.clientX, e.clientY, CF_TAP); }, true);
}
