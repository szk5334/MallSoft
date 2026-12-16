// ---------- feedback: things flying, rows leaving, the stars counting up ----------
// Everything here is for the eye only: it reads the screen as it is at the moment something happens and animates copies
// on a layer above the page (#fx), so the game's own state never waits on it. With reduced motion asked for, the
// copies don't fly; the counts still count.
const fxLayer = () => $('#fx');
const rectOf = el => { if (!el) return null; const r = el.getBoundingClientRect(); return r.width ? r : null; };
const mid = r => [r.left + r.width / 2, r.top + r.height / 2];
// fly an element from one place to another along a smooth arc (a curve sampled into keyframes, eased in the sampling,
// so there's no corner), or straight there with arc off, then remove it; scale is its size on landing, fade whether it
// fades as it lands
function flyEl(el, from, to, ms, scale = 1, then, fade = false, arc = true) {
  fxLayer().appendChild(el);
  const [x0, y0] = from, [x1, y1] = to, d = Math.hypot(x1 - x0, y1 - y0), lift = arc ? Math.min(70, d * 0.22) : 0;
  const cx = (x0 + x1) / 2, cy = arc ? Math.min(y0, y1) - lift : (y0 + y1) / 2; // the control point: above the higher end, or on the line
  el.style.left = x0 + 'px'; el.style.top = y0 + 'px';
  // an arc eases in and out; a straight flight leaves at once and slows into its place
  const ease = arc ? u => u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2 : u => 1 - Math.pow(1 - u, 3), N = 18, ks = [];
  for (let k = 0; k <= N; k++) {
    const u = ease(k / N), a = (1 - u) * (1 - u), b = 2 * (1 - u) * u, c = u * u;
    const x = a * x0 + b * cx + c * x1 - x0, y = a * y0 + b * cy + c * y1 - y0, s = 1 + (scale - 1) * u;
    ks.push({ transform: `translate(calc(-50% + ${x.toFixed(1)}px), calc(-50% + ${y.toFixed(1)}px)) scale(${s.toFixed(3)})`, opacity: fade ? 1 - 0.3 * u : 1 });
  }
  const an = el.animate(ks, { duration: ms, easing: 'linear', fill: 'forwards' });
  an.onfinish = () => { if (then) { wakeNow(); then(); } el.remove(); };
}
// stars from where they were earned to the count in the bar, one star for each (a lot of them come as at most 15,
// sharing it out); the count goes up as each one lands. held: the count waits for them (false for stars it already
// shows, like the tidy score while you put away).
const STAR_MAX = 15;
let starsAir = 0;
function fxStars(n, from, held = true) { fxStarsFrom([[from, n]], held); }
// stars from several places at once (what sold from each spot of the floor): at most STAR_MAX in all, each place at
// least one while there's room, the stars shared out by what each place earned; nowhere to fly from, ★ just pops
function fxStarsFrom(srcs, held = true) {
  const to = rectOf($('#stars')); if (!to) return;
  // (a place that isn't showing, such as the orders list behind the box, flies from your hands)
  const ss = srcs.map(([f, n]) => [(f && f.getBoundingClientRect ? rectOf(f) : f) || rectOf($('#hand')), Math.max(0, Math.round(n || 0))]).filter(s => s[1] > 0);
  const tot = sum(ss, s => s[1]); if (!tot) return;
  if (calm() || ss.some(s => !s[0])) { starPop(); return; }
  const k = Math.min(tot, STAR_MAX), [x1, y1] = mid(to), fl = [];
  // how many stars fly from each place (largest remainders), and how much each carries
  const want = ss.map(s => s[1] / tot * k), got = want.map(w => Math.max(1, Math.floor(w)));
  while (sum(got, x => x) > k) { const i = got.indexOf(Math.max(...got)); got[i]--; }
  while (sum(got, x => x) < k) { let i = 0; for (let j = 1; j < got.length; j++) if (want[j] - got[j] > want[i] - got[i]) i = j; got[i]++; }
  ss.forEach(([r, n], j) => { const m = Math.min(got[j], n); for (let i = 0; i < m; i++) fl.push([r, Math.floor(n / m) + (i < n % m ? 1 : 0)]); });
  if (held) starsAir += tot;
  fl.forEach(([r, share], i) => {
    const [x0, y0] = mid(r), el = document.createElement('div'); el.className = 'fxstar'; el.textContent = '★';
    const sx = x0 + (Math.random() - 0.5) * Math.min(r.width * 0.6, 60), sy = y0 + (Math.random() - 0.5) * Math.min(r.height * 0.5, 20);
    setTimeout(() => flyEl(el, [sx, sy], [x1, y1], 560 + Math.random() * 120, 0.6, () => {
      if (held) { starsAir = Math.max(0, starsAir - share); if (starShown != null) starShown = Math.min(starShown + share, Math.max(0, starHave() - starsAir)); }
      starPop(); beep(880 + Math.min(i, 12) * 55, 0.05, 'sine', 0.03);
    }), i * 55);
  });
}
// a sold thing's picture lifting off its spot and fading as its stars fly out of it : Flash sale, Clearout, Fire sale, the clearance rack's own sales and a
// dressed table's pay. One picture a spot, drawn as the floor draws it, 600 ms.
const RISE_MS = 600;
function fxRise(k, p) {
  if (calm() || p == null || p < 0) return;
  const r = spotBox(k), el = document.createElement('img'); el.className = 'fxrise'; el.src = iconURL(p, 144); el.alt = '';
  Object.assign(el.style, { left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px' });
  fxLayer().appendChild(el);
  const a = el.animate([{ transform: 'none', opacity: 0.95 }, { transform: `translateY(${-r.height * 0.7}px) scale(.8)`, opacity: 0 }], { duration: RISE_MS, easing: 'ease-out', fill: 'forwards' });
  a.onfinish = () => el.remove();
}
// a floor spot's place on the screen, for stars flying from it (a spot of a wider floor that isn't on screen flies from
// the nearest edge of the floor)
const spotBox = k => { const [x, y] = spotXY(k); return { left: clamp(x, OX, OX + (BAY - 1) * S), top: y, width: S, height: S }; };
// a burst of stars flying out from an element in every direction and fading (a big level)
function fxBurst(from, n = 12) {
  const r = rectOf(from); if (!r || calm()) return;
  const [x0, y0] = mid(r);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2 + Math.random() * 0.3, d = 90 + Math.random() * 70;
    const el = document.createElement('div'); el.className = 'fxstar'; el.textContent = '★';
    setTimeout(() => flyEl(el, [x0, y0], [x0 + Math.cos(a) * d, y0 + Math.sin(a) * d], 700 + Math.random() * 200, 0.5, null, true, false), i * 25);
  }
}
// things leaving your hands for an order: each flies from its place in the hand to the order's row
function fxGive(handRects, ids, to) {
  if (calm() || !to) return;
  const [x1, y1] = mid(to);
  handRects.forEach((r, i) => {
    if (!r) return;
    const im = document.createElement('img'); im.className = 'fxtile'; im.src = iconURL(ids[i]);
    im.style.width = r.width + 'px'; im.style.height = r.height + 'px';
    setTimeout(() => flyEl(im, mid(r), [x1 + (i - ids.length / 2) * 6, y1], 380, 0.55, null, true), i * 45);
  });
}
const handRects = () => [...document.querySelectorAll('#hand > img')].map(rectOf);
// Putting down: what leaves your hands glides straight from its slot to the spot on the floor, as picking up does the
// other way; the pile shows only what has landed, counting up as each one arrives (AIR: in the air, by spot).
const AIR = new Map();
// ak: the key it's counted under in AIR and POP
function fxPut(k, ids, rects, ak = k) {
  if (calm() || !ids.length) return false;
  const to = w2s(kx(k) + 0.5, ky(k) + 0.5); let n = 0;
  ids.forEach((p, i) => {
    const r = rects[i]; if (!r) return;
    n++;
    const f = document.createElement('img'); f.className = 'fxtile'; f.src = iconURL(p); f.style.width = r.width + 'px'; f.style.height = r.height + 'px';
    const land = () => { const m = (AIR.get(ak) || 0) - 1; if (m > 0) AIR.set(ak, m); else { AIR.delete(ak); if (SQW.delete(ak)) squash(ak); } POP.set(ak, 0.12); floorDirty(); };
    const go = () => flyEl(f, mid(r), to, 280, S * 0.92 / r.width, land, false, false);
    if (!i) go(); else setTimeout(go, i * 45);
  });
  if (n) { AIR.set(ak, (AIR.get(ak) || 0) + n); floorDirty(); }
  return n > 0;
}
// Rehome a color's piles gliding to their new spots (rules/relayout.js): the pile's tile slides straight from where it was
// to where it goes, and the spot shows empty till it lands (AIR holds its whole count); off screen at both ends, it pops
function fxGlide(a, b, v) {
  if (calm() || (!onView(a) && !onView(b))) { POP.set(b, 0.12); return; }
  const f = document.createElement('img'), w = S * 0.92; f.className = 'fxtile'; f.src = iconURL(v); f.style.width = f.style.height = w + 'px';
  AIR.set(b, (AIR.get(b) || 0) + G.cnt[b]); floorDirty();
  flyEl(f, w2s(kx(a) + 0.5, ky(a) + 0.5), w2s(kx(b) + 0.5, ky(b) + 0.5), 450, 1, () => { AIR.delete(b); POP.set(b, 0.12); floorDirty(); }, false, false);
}
// a row leaving the orders list: it stays in its place while it flashes and slides away (ok gold to the right, bad red
// to the left, board gray downwards), then the list closes up, so the rows below don't jump; any other row (outside the
// list) leaves as a copy on the effect layer
function fxRowOut(el, kind) {
  const r = rectOf(el); if (!r) return;
  const list = el.parentElement && el.parentElement.id === 'boardS' ? el.parentElement : null;
  if (list) {
    const bi = el.querySelector('.bi'), c = el.cloneNode(true);
    if (kind === 'ok') shineRow(c, bi);
    LEAVE.push({ id: ++leaveN, no: +el.dataset.no || 0, cls: el.className, html: c.innerHTML, sx: bi ? bi.scrollLeft : 0, h: r.height, mb: getComputedStyle(el).marginBottom, kind, t0: performance.now() });
    panelDirty(); return;
  }
  if (calm()) return;
  const c = el.cloneNode(true); c.classList.add('fxrow', 'fx-' + kind);
  c.style.left = r.left + 'px'; c.style.top = r.top + 'px'; c.style.width = r.width + 'px'; c.style.height = r.height + 'px';
  fxLayer().appendChild(c);
  const dx = kind === 'ok' ? r.width * 0.6 : kind === 'bad' ? -r.width * 0.6 : 0, dy = 0;
  const a = c.animate([{ transform: 'none', opacity: 1 }, { transform: 'scale(1.04)', opacity: 1, offset: 0.25 },
    { transform: `translate(${dx}px, ${dy}px) scale(.96)`, opacity: 0 }], { duration: 520, easing: 'ease-in' });
  a.onfinish = () => c.remove();
}
// A served row's pictures glow in their own color and pop, and those in sight throw sparkles, left to right, while the
// row slides out: all inside the slide's own 0.52 s (style.css: pglow, ppop, psprk), painted once, nothing per frame.
// Its pictures show at full strength as it goes (not dimmed as done).
const GLOW_COL = b => b === BLACK_B ? '#7f849c' : COLS[b];
function shineRow(c, bi) {
  const box = bi && rectOf(bi), live = bi ? [...bi.children] : []; let k = 0;
  [...(c.querySelector('.bi') || c).children].forEach((sp, j) => {
    const im = sp.querySelector('img[data-p]'), d = im && dec(+im.dataset.p); if (!d) return;
    const r = live[j] && rectOf(live[j]), seen = !!(r && box && r.right > box.left + 4 && r.left < box.right - 4);
    sp.classList.remove('done'); sp.classList.add('sh'); if (seen) sp.classList.add('sp');
    sp.style.setProperty('--gc', GLOW_COL(d.b)); sp.style.setProperty('--i', Math.min(seen ? k++ : 0, 5));
  });
}
// The Night Crew's floor (rules/relayout.js): the lights are down over the floor, a moon over it, then the new floor
// fades in. For the eye only, one-shot.
function fxNight() {
  if (calm()) return;
  const el = document.createElement('div'); el.className = 'fxnight'; el.innerHTML = icFx('night');
  Object.assign(el.style, { left: Math.round(OX) + 'px', top: Math.round(OY) + 'px', width: Math.round(BAY * S) + 'px', height: Math.round(H * S) + 'px' });
  fxLayer().appendChild(el);
  el.animate([{ opacity: 0.94 }, { opacity: 0.94, offset: 0.3 }, { opacity: 0 }], { duration: 1500, easing: 'ease-in', fill: 'both' }).onfinish = () => el.remove();
}
// The rush ends: the orders list closes out. Its rows sweep out one after another, a CLOSED sign stamps over
// the list with the till's ring, and confetti bursts from it; the list underneath is already empty. For the eye only.
const CF_CLOSE = { chips: 60, stars: 8, sparks: 8 };
function fxClose() {
  const pr = rectOf($('#dock')); if (calm() || !pr) return;
  const rows = panel === 'board' ? [...document.querySelectorAll('#boardS .br')].filter(el => { const r = rectOf(el); return r && r.bottom > pr.top && r.top < pr.bottom; }) : [];
  rows.forEach((el, i) => {
    const r = rectOf(el), c = el.cloneNode(true); c.classList.add('fxrow');
    c.style.left = r.left + 'px'; c.style.top = r.top + 'px'; c.style.width = r.width + 'px'; c.style.height = r.height + 'px';
    fxLayer().appendChild(c);
    c.animate([{ transform: 'none', opacity: 1 }, { transform: `translateX(${Math.round(r.width * 0.8)}px) rotate(5deg)`, opacity: 0 }],
      { duration: 420, delay: i * 70, easing: 'ease-in', fill: 'both' }).onfinish = () => c.remove();
  });
  const at = rows.length * 70 + 120, P = rectOf($('#boardP')) || pr, cx = P.left + P.width / 2, cy = P.top + Math.min(P.height, 160) / 2 + 20;
  const st = document.createElement('div'); st.className = 'fxclosed'; st.textContent = 'CLOSED';
  st.style.left = cx + 'px'; st.style.top = cy + 'px'; fxLayer().appendChild(st);
  const tf = s => `translate(-50%, -50%) rotate(-8deg) scale(${s})`;
  st.animate([{ transform: tf(2.4), opacity: 0 }, { transform: tf(1), opacity: 1, offset: 0.14 }, { transform: tf(1), opacity: 1, offset: 0.8 }, { transform: tf(1), opacity: 0 }],
    { duration: 1800, delay: at, easing: 'ease-out', fill: 'both' }).onfinish = () => st.remove();
  setTimeout(() => { feel('bought'); cfBurst(cx, cy, { ...CF_CLOSE, lo: 260, hi: 720 }); }, at + 200);
  return { cx, cy, at };
}
// rows leaving the orders list, drawn in place by orderRows until they've slid out and closed up. A row slides out
// (0.52 s), its gap waits (LEAVE_GAP) so a tap meant for the row below still lands on it, then closes (0.24 s); while
// the list is closing up, a tap on it is let go (listShifting), so it can't land on the wrong order.
const LEAVE = [], LEAVE_GAP = 0.6, LEAVE_S = 0.52 + LEAVE_GAP + 0.24; let leaveN = 0;
const listShifting = () => { const now = performance.now(); return LEAVE.some(l => { const a = (now - l.t0) / 1000; return a > 0.52 + LEAVE_GAP - 0.02 && a < LEAVE_S + 0.08; }); };
function leaving() {
  const now = performance.now();
  for (let i = LEAVE.length - 1; i >= 0; i--) if ((now - LEAVE[i].t0) / 1000 > LEAVE_S) LEAVE.splice(i, 1);
  return LEAVE;
}
// the list's rows ([number, html], in the order the customers came) with the leaving ones put back where they were, by
// their customer's number: never by their place on the page, which shifts as other rows leave
function withLeaving(rows) {
  const out = rows.slice();
  for (const l of leaving().slice().sort((a, b) => a.no - b.no)) {
    const a = ((performance.now() - l.t0) / 1000).toFixed(3), dx = l.kind === 'ok' ? '60%' : l.kind === 'bad' ? '-60%' : '0%';
    const at = out.findIndex(r => r[0] > l.no);
    out.splice(at < 0 ? out.length : at, 0, [l.no, `<div class="${l.cls} gone fx-${l.kind}" data-lv="${l.id}" data-no="${l.no}" aria-hidden="true" style="--h:${l.h}px;--mb:${l.mb};--d:-${a}s;--dx:${dx}">${l.html}</div>`]);
  }
  return out.map(r => r[1]);
}
const rowOf = h => document.querySelector(`#boardS .br[data-bh="${h}"]`);

// ---------- the stars in the bar ----------
// The count runs up to what you have, quickly; it pops when stars arrive and dips red when they go down.
let starShown = null, starT = 0, starRoll = false; // starRoll: it rolled at the last look (else its first step is a frame's)
const starHave = () => G.stars;
const pkShown = () => Math.floor(starShown == null ? starHave() : starShown);
function starPop() { const el = $('#stars'); if (!el) return; replay(el, 'pop'); }
function starDip() { const el = $('#stars'); if (!el) return; replay(el, 'dip'); }
function starsNow() {
  const want = Math.max(0, starHave() - starsAir), now = performance.now(), roll = starShown != null && starShown < want, dt = starRoll ? Math.min(0.1, (now - starT) / 1000) : 1 / 60; starT = now; starRoll = roll;
  if (starShown == null) { starShown = want; return want; }
  if (want < starShown) { if (starShown - want >= 1 && G.phase === 'stock') starDip(); starShown = want; }
  else if (want > starShown) {
    const was = Math.floor(starShown); starShown = Math.min(want, starShown + Math.max(6, (want - starShown) * 6) * dt);
    if (Math.floor(starShown) > was && !$('#stars').classList.contains('pop')) starPop();
    if (G.phase === 'stock') starGrow($('#stars'));
    if (Math.floor(starShown / 100) > Math.floor(was / 100)) starHundred($('#stars'));
  }
  return Math.floor(starShown);
}


// ---------- arrivals ----------
// New rows glow in, in place, so nothing moves under a finger (the animation carries on across redraws: each row
// remembers when it first showed); a soft bell for a new customer at the counter.
const BORN = new WeakMap();
function bornAgo(o) { const now = performance.now(); if (!BORN.has(o)) BORN.set(o, now); return (now - BORN.get(o)) / 1000; }
const NEW_S = 0.6;
// the style that keeps a row's slide-in going where it was, or nothing once it's done
const inStyle = (o, an = 'slidein') => { const a = bornAgo(o); return a < NEW_S ? ` style="animation:${an} ${NEW_S}s ease-out ${-a.toFixed(3)}s both"` : ''; };
const sArrive = () => { beep(1320, 0.09, 'sine', 0.035); beep(1760, 0.12, 'sine', 0.03, 1, 0.07); };
let lastCust = new Set(), nowCust = new Set();
function arrivals() {
  if (G.phase !== 'rush') { lastCust.clear(); return; }
  nowCust.clear(); for (const h of HS) if (h.open && h.cust) nowCust.add(h.cust);
  let n = 0; for (const c of nowCust) if (!lastCust.has(c)) n++;
  if (n && lastCust.size + n > 0 && !ovOpen()) sArrive();
  const t = lastCust; lastCust = nowCust; nowCust = t;
}
// The panel and the orders: the shop opens on the orders list and keeps it until it closes (only a tap switches it);
// closing shows the box. Otherwise an order coming in shows the orders list only over a box with no
// things in it (still unloading, the box stays; emptied with orders on the list, boxBump shows them); the last
// customer's order gone, with things in the box, shows the box; a delivery with orders on the list leaves them
// (boxShow).
let ordSeen = -1, liveSeen = -1;
function ordersIn() {
  const n = orderCount(), live = byArrival().length, dock = false;
  if (ordSeen >= 0 && !dock && !shopOpen()) {
    if (panel === 'tray' && n > ordSeen && !boxThings()) { panel = 'board'; panelDirty(); }
    else if (panel === 'board' && live === 0 && liveSeen > 0 && boxThings() > 0) { panel = 'tray'; panelDirty(); }
  }
  ordSeen = n; liveSeen = live;
}
// a delivery landing: 📦 bumps when the box gains things; the box emptied of things while it shows (tiles left in it
// don't count), with an order on the list, the panel goes back to the orders list
let boxSeen = -1, thingsSeen = -1;
function boxBump() {
  const n = boxCount(), t = boxThings();
  if (boxSeen >= 0 && n > boxSeen) replay($('#boxB'), 'bump');
  if (thingsSeen > 0 && !t && panel === 'tray' && orderCount() && !shopOpen()) showPanel('board');
  boxSeen = n; thingsSeen = t;
}

// ---------- the clock ----------
// The last 10 seconds of a rush pulse; the last 5 tick.
let tickSec = -1;
function clockFx() {
  const ph = $('#phase'), on = G.phase === 'rush' && isFinite(G.phaseT) && !ovOpen();
  pulse(ph, 'urgent', on && G.phaseT <= 10, G.phaseT + 0.5, 0.5, true);
  const s = on ? Math.ceil(G.phaseT) : -1;
  if (s !== tickSec) { if (s > 0 && s <= 5) feel('lastSeconds', s); tickSec = s; }
}

// ---------- into your hands ----------
// Whatever lands in your hands (from the floor or the box) flies there from where you tapped, to its
// own slot. The hand is drawn here: a new slot is born hidden and its flight starts in the same frame (no flash of the
// tile before it flies), and things added at the end are appended rather than the whole hand being redrawn.
let lastTap = null, handPrev = [], handRest = null;
const INFLIGHT = new Set();
document.addEventListener('pointerdown', e => { lastTap = { x: e.clientX, y: e.clientY, t: performance.now() }; }, true);
const handImg = (p, i, hide, lift) => `<img src="${iconURL(p, 144, ytHand(p))}" alt="" class="${i === 0 ? 'first' : ''}${lift ? ' lift' : ''}"${hide ? ' style="visibility:hidden"' : ''}>`;
function renderHand() {
  const el = $('#hand'), cur = G.hand.slice(), prev = handPrev;
  const rest = cap() + '/' + TILE;
  const added = cur.length > prev.length && prev.every((p, i) => cur[i] === p);
  const fly = added && !calm() && lastTap && performance.now() - lastTap.t < 800;
  if (!added) INFLIGHT.clear();
  if (fly) for (let i = prev.length; i < cur.length; i++) INFLIGHT.add(i);
  if (added && prev.length && rest === handRest) {
    const capEl = el.querySelector('.cap:last-child');
    capEl.insertAdjacentHTML('beforebegin', cur.slice(prev.length).map((p, k) => handImg(p, prev.length + k, fly)).join(''));
    capEl.textContent = `${cur.length}/${cap()}`;
  } else {
    el.innerHTML = (cur.length ? cur.map((p, i) => handImg(p, i, INFLIGHT.has(i), i < handLift)).join('') : '<span class="cap">Hands empty</span>') + `<span class="cap">${cur.length}/${cap()}</span>`;
  }
  handPrev = cur; handRest = rest; handLift = 0;
  if (!fly) return;
  const ims = [...el.querySelectorAll(':scope > img')], from = [lastTap.x, lastTap.y];
  for (let i = prev.length; i < cur.length; i++) {
    const r = rectOf(ims[i]); if (!r) { INFLIGHT.delete(i); continue; }
    const f = document.createElement('img'); f.className = 'fxtile'; f.src = ims[i].src; f.style.width = r.width + 'px'; f.style.height = r.height + 'px';
    const land = () => { if (!INFLIGHT.delete(i)) return; const im = el.querySelectorAll(':scope > img')[i]; if (im) im.style.visibility = ''; };
    const go = () => flyEl(f, from, mid(r), 280, 1, land, false, false); // straight to its slot, no rise first
    if (i === prev.length) go(); else setTimeout(go, (i - prev.length) * 45);
  }
}
function fxFrame() { arrivals(); ordersIn(); boxBump(); clockFx(); }
