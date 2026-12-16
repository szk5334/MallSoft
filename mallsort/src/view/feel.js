// ---------- feel: what tells you something happened, for the eye and the hand ----------
// The game says what happened (feel('emptied', k), feel('served', stars, row), …); FEEL says how that feels: its sound,
// and what it shows. The copies here live on the
// #fx layer like the rest of view/fx.js and never take taps; with reduced motion asked for nothing flies or puffs. A full
// pile's squash is drawn on the floor (SQ, view/layout.js) and only for the moment it plays, so the floor still sleeps
// when nothing moves. The tidy moments have their own chimes (MOMENT, rules/tidy.js).
const FEEL = {
  emptied: k => fxDust(k),                          // a spot emptied: a puff rises from it
  pushed: (k, d) => fxDust(k, d, 3),                // a pile shoved or pulled off spot k along d: a puff trails it
  filled: (k, before) => fullCheck(k, before),      // a pile added to (it had before): full now, it squashes
  merged: () => sDrop(),                            // like piles shoved together
  served: (st, row) => { if (st === 3) fxPerfect(row); }, // a perfect one bursts
  lastSeconds: s => { beep(s === 1 ? 1100 : 880, 0.05, 'square', 0.025); }, // the rush's last 5 s
  level: big => { if (big) { sFanfare(); fxBurst($('#ovc h2'), 14); } else sChime(); },
  bought: () => sKaching(),                         // the store's till
};
const feel = (ev, ...a) => { wake(); FEEL[ev](...a); };

// a puff of dust from a spot: rising when a spot is emptied, trailing behind a pile that's pushed along d
function fxDust(k, d, n = 6) {
  if (calm()) return;
  const [x, y] = w2s(kx(k) + 0.5, ky(k) + 0.78), back = d ? Math.atan2(-d[1], -d[0]) : null;
  for (let i = 0; i < n; i++) {
    const p = document.createElement('div'), s = S * (0.14 + Math.random() * 0.12);
    p.className = 'fxdust'; p.style.width = p.style.height = s.toFixed(1) + 'px';
    p.style.left = (x - s / 2).toFixed(1) + 'px'; p.style.top = (y - s / 2).toFixed(1) + 'px';
    const a = back != null ? back + (Math.random() - 0.5) * 1.5 : Math.PI + Math.random() * Math.PI, r = S * (0.22 + Math.random() * 0.3);
    fxLayer().appendChild(p);
    p.animate([{ transform: 'translate(0,0) scale(.4)', opacity: 0.75 }, { transform: `translate(${(Math.cos(a) * r).toFixed(1)}px,${(Math.sin(a) * r).toFixed(1)}px) scale(1.35)`, opacity: 0 }],
      { duration: 380 + Math.random() * 200, easing: 'ease-out' }).onfinish = () => p.remove();
  }
}

// a pile filled to its cap squashes, its count flashing gold, with a thunk; one still being put down waits for its last
// thing to land (fxPut, view/fx.js)
const SQW = new Set(), SQ_S = 0.45;
function fullCheck(k, before) {
  const v = G.items[k]; if (v < 0) return;
  const c = capAt(k); if (c < 2 || G.cnt[k] < c || before >= c) return;
  if (AIR.has(k)) SQW.add(k); else squash(k);
}
function squash(k) { SQ.set(k, 0); floorDirty(); beep(196, 0.12, 'triangle', 0.07, 0.8); beep(392, 0.08, 'sine', 0.03, 1, 0.02); }

// a perfect (3★) service: confetti sprayed up out of its row (80 chips, streaming down after: view/confetti.js) and a ★★★
// stamp rising off it
const CONF = ['#f9e2af', '#fab387', '#f5c2e7', '#a6e3a1', '#89b4fa', '#c5a3fe'];
function fxPerfect(row) {
  const r = rectOf(row); if (!r || calm()) return;
  const [x0, y0] = mid(r);
  for (let i = 0; i < 4; i++) cfBurst(x0 + (i - 1.5) * r.width * 0.18, y0, { chips: CF_PERFECT / 4, spread: 2.6, lo: 300, hi: 820 });
  const s = document.createElement('div'); s.className = 'fxstamp'; s.textContent = '★★★';
  s.style.left = x0 + 'px'; s.style.top = y0 + 'px'; fxLayer().appendChild(s);
  s.animate([{ transform: 'translate(-50%,-50%) scale(1.8) rotate(-8deg)', opacity: 0 }, { transform: 'translate(-50%,-50%) scale(1) rotate(-8deg)', opacity: 1, offset: 0.2 },
    { transform: 'translate(-50%,-50%) scale(1) rotate(-8deg)', opacity: 1, offset: 0.6 }, { transform: 'translate(-50%,-130%) scale(.9) rotate(-8deg)', opacity: 0 }],
    { duration: 900, easing: 'ease-out' }).onfinish = () => s.remove();
}

// ---------- the combo: 🔥×n on the bar ----------
// Perfect services in a row within a rush. With the Combo card it's the combo
// that pays; without, the plain streak. It shows from ×2, pops as it grows, runs hotter at 5 and 10, and breaks apart
// when the streak ends.
let comboSeen = 0, comboOf = null;
const comboNow = () => {
  const cb = RS; if (!cb || ((G.phase !== 'rush'))) return 0;
  return lvl('combo') ? cb.combo || 0 : cb.pst || 0;
};
function comboHud() {
  const el = $('#combo'), cb = RS, n = comboNow();
  if (cb !== comboOf) { comboOf = cb; comboSeen = n; } // a new rush or run: no break to show
  if (n >= 2) {
    setHTML(el, `${ic('flame')}×${n}`); const h = String(n >= 10 ? 3 : n >= 5 ? 2 : 1); if (el.dataset.h !== h) el.dataset.h = h;
    if (el.classList.contains('hidden') || n > comboSeen) { el.classList.remove('hidden'); replay(el, 'pop'); }
  } else {
    if (comboSeen >= 2 && !el.classList.contains('hidden')) comboBreak(el);
    setCls(el, 'hidden', true);
  }
  comboSeen = n;
}
function comboBreak(el) {
  beep(330, 0.16, 'triangle', 0.05, 0.6); beep(220, 0.2, 'sine', 0.04, 0.7, 0.08);
  const r = rectOf(el); if (!r || calm()) return;
  for (let i = 0; i < 6; i++) {
    const c = document.createElement('div'); c.className = 'fxshard'; if (i % 2) c.innerHTML = ic('flame'); else c.textContent = '✦';
    const a = -Math.PI / 2 + (i - 2.5) * 0.45, d = 30 + Math.random() * 25, [x, y] = mid(r);
    flyEl(c, [x + (i - 2.5) * 6, y], [x + Math.cos(a) * d, y + 60 + Math.random() * 30], 600, 0.5, null, true, true);
  }
}

// ---------- the stars ----------
// the floor's worth growing while you put away: ★ bounces green, the twin of its red dip; every
// round hundred ★ passes, it glows gold with a bell
let growT = 0;
function starGrow(el) {
  const now = performance.now(); if (!el || now - growT < 420) return; growT = now;
  replay(el, 'grow');
}
let hundT = 0;
function starHundred(el) { const now = performance.now(); if (!el || now - hundT < 1500) return; hundT = now; replay(el, 'hund'); sBell(); }
