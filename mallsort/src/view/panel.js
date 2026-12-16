// ---------- the panel: the orders list, the box tray ----------
// One panel under the floor, the orders list by default; 📦 swaps it for the box tray.
let panel = 'board';
// A delivery landing (a truck, an early truck, a surprise, a rush delivery) opens the box, unless customers' orders are
// on the list: then it stays on the orders. The collector alone doesn't keep it there.
// The Shop while it's open keeps the orders list: nothing switches the panel but your own tap.
const shopOpen = () => (G.phase === 'rush');
const showPanel = p => { if (panel !== p) { panel = p; panelDirty(); } };
function boxShow() { if (!shopOpen() && boxLive() && !byArrival().length) showPanel('tray'); }
function setPanel(p) { panel = panel === p ? 'board' : p; panelDirty(); dockFrame(); }
// counter customers in the order they came in (each is numbered as they arrive), so a new one always joins the end of
// the list and nothing moves under your finger
const custNo = (c, h) => c.no || h + 1;
const byArrival = () => HS.map((hs, h) => [hs, h]).filter(([hs]) => hs.cust).sort((a, b) => custNo(a[0].cust, a[1]) - custNo(b[0].cust, b[1]));
const orderCount = () => byArrival().length;
const img = (p, px) => `<img src="${iconURL(p, px)}" alt="">`;
// a wild line (rules/orders.js) shows its color as a swatch or its picture on a plain face
const pic = o => `<span class="${o.got >= o.n ? 'done' : ''}${o.w ? ' wild' : ''}">${o.clr ? `<b class="ct">${ic('tag')}</b>` : ''}<img src="${o.w ? wildURL(o) : iconURL(o.p)}" data-p="${o.p}" alt=""><i>×${Math.max(0, o.n - o.got)}</i></span>`;
const lineVal = o => o.val != null ? o.val : o.w ? sum(o.gv, priceOf) + Math.max(0, o.n - o.got) * priceOf(Math.max(0, wildPick(o))) : o.n * priceOf(o.p);
// the orders list: in a rush the counter's orders
function orderRows() {
  const rows = []; let h = '';
  if (G.phase === 'rush') for (const [hs, i] of byArrival()) {
    const c = hs.cust; if (!hs.open) continue;
    const val = sum(c.order, lineVal), no = custNo(c, i);
    rows.push([no, `<button class="br" data-bh="${i}" data-no="${no}"${inStyle(c)}><b class="bn">${no}</b><span class="bi">${c.order.map(pic).join('')}</span><span class="bd">${val}★</span><span class="pb"></span></button>`]);
  }
  h = withLeaving(rows).join('');
  return rows.length || leaving().length ? h : '<p class="omuted">No orders right now.</p>';
}
// redraw a part of the panel, keeping where its scrolling lists were
function keepScroll(root, sels, draw) {
  const keep = sels.map(q => { const e = root.querySelector(q); return e ? [q, e.scrollLeft, e.scrollTop] : null; }).filter(Boolean);
  draw();
  for (const [q, x, y] of keep) { const e = root.querySelector(q); if (e) { e.scrollLeft = x; e.scrollTop = y; if (x || y) e.kept = [e.scrollLeft, e.scrollTop]; } }
}
// the scroll a redraw puts back fires a scroll event of its own: that one isn't a swipe
function keptScroll(e) {
  const k = e.kept; if (!k) return false; e.kept = null;
  return Math.abs(e.scrollLeft - k[0]) < 1 && Math.abs(e.scrollTop - k[1]) < 1;
}
// a long order's pictures scroll sideways on their own row (.bi); each row keeps where it was, by its counter spot
// (a leaving row by its leave id)
const rowKey = r => r.dataset.bh != null ? 'h' + r.dataset.bh : r.dataset.lv != null ? 'l' + r.dataset.lv : null;
function renderBoard() {
  const sx = new Map();
  for (const b of $('#boardP').querySelectorAll('#boardS .bi')) { const k = rowKey(b.parentElement); if (k && b.scrollLeft) sx.set(k, b.scrollLeft); }
  for (const l of LEAVE) if (l.sx && !sx.has('l' + l.id)) sx.set('l' + l.id, l.sx);
  keepScroll($('#boardP'), ['#boardS'], () => { $('#boardP').innerHTML = `<h4>${ic('orders')} Orders</h4><div id="boardS">${orderRows()}</div>`; });
  if (sx.size) for (const b of $('#boardP').querySelectorAll('#boardS .bi')) { const x = sx.get(rowKey(b.parentElement)); if (x) b.scrollLeft = x; }
}
function renderTray() {
  const nb = boxCount(), head = `${ic('box')} Delivery box · ${plural(nb, 'thing')}`;
  const hole = '<span class="tt hole"></span>';
  // an empty box looks like an empty orders list
  const body = G.box.length
    ? `<div id="trayS">${G.box.map(([p, m], i) => m <= 0 || CK.bots.some(b => b.L === i) ? hole : `<button class="tt${CK.moved.has(G.box[i]) && performance.now() - CK.hop < 400 ? ' ckm' : ''}" data-b="${i}"${inStyle(G.box[i], 'drop')}><img src="${iconURL(p, 144, ytBox(G.box[i]))}" alt="">${m > 1 ? `<i>${m}</i>` : ''}</button>`).join('')}${'<span class="tt ckh"></span>'.repeat(CK.bots.length)}</div>`
    : '<div class="plist"><p class="omuted">Nothing in the box right now.</p></div>';
  // Clank goes back in before the scroll is put back, or the tray would be narrower for a moment and its scroll clamped
  // (read as a swipe: Clank would set down what he holds, and the tray redraw, over and over)
  keepScroll($('#tray'), ['#trayS'], () => { $('#tray').innerHTML = `<h4>${head}</h4>` + body; ckAttach(); });
  hintTray(false); ckDraw();
}
function renderDock() {
  dockGen++;
  const nb = boxCount(), ob = orderCount();
  $('#tray').classList.toggle('hidden', panel !== 'tray'); $('#boardP').classList.toggle('hidden', panel !== 'board');
  $('#boxB').innerHTML = `${ic('box')}${nb ? `<b>${nb}</b>` : ''}`; $('#boxB').classList.toggle('on', panel === 'tray');
  $('#callB').innerHTML = `${ic('orders')}${ob ? `<b>${ob}</b>` : ''}`; $('#callB').classList.toggle('on', panel === 'board');
  if (panel === 'board') renderBoard(); else renderTray();
}
// The panel is redrawn only when what it shows changes, and never under a finger (a redrawn row would swallow the
// lift) or while the magnifier is up. Its key is a number mixed from what it shows.
let pressing = false;
$('#dock').addEventListener('pointerdown', () => { pressing = true; });
for (const t of ['pointerup', 'pointercancel', 'touchend', 'touchcancel']) addEventListener(t, () => { pressing = false; });
// nor while the list or one of its rows is still scrolling (a swipe's fling): it's redrawn once the scroll settles
let panScroll = 0;
$('#dock').addEventListener('scroll', e => { if (e.target instanceof Element && keptScroll(e.target) || hintSliding()) return; clearTimeout(panScroll); panScroll = setTimeout(() => { panScroll = 0; dockFrame(); }, 160); }, { capture: true, passive: true });
const PANELS = ['tray', 'board'], PHASES = ['stock', 'rush', 'down', 'sum'];
const hmix = (h, x) => Math.imul(h ^ (x | 0), 16777619) >>> 0;
function dockKey() {
  let h = hmix(2166136261, PANELS.indexOf(panel)); h = hmix(h, PHASES.indexOf(G.phase));
  for (const hs of HS) { h = hmix(h, -7); if (hs.cust) for (const o of hs.cust.order) { h = hmix(h, o.p); h = hmix(h, o.got); h = hmix(h, o.n); if (o.w) { h = hmix(h, o.w === 'c' ? 1 : 2); h = hmix(h, o.v); } } }
  for (const l of leaving()) h = hmix(h, l.id);
  for (const b of CK.bots) h = hmix(h, b.L);
  for (const b of G.box) { h = hmix(h, b[0]); h = hmix(h, b[1]); h = hmix(h, ytBox(b) ? 1 : 0); }
  h = hmix(h, UV('stack')); h = hmix(h, (-1));
  return h;
}
function dockFrame() {
  const key = dockKey();
  if (key !== UI.dock && !pressing && !panScroll && !hintSliding() && magH == null) { UI.dock = key; renderDock(); }
  bars();
}
// Patience runs on the compositor: each bar is an animation of its own, kept in step with the customer's clock and
// stopped while the clock stands (patience frozen, the game paused). The bar shows what's left of the stars-for-speed
// tier they're in (3★ green, 2★ amber, 1★ red, empty).
const BARS = new Map();
const tierAt = c => c.t <= c.t3 ? 3 : c.t <= 2 * c.t3 ? 2 : 1;
function barRun(el, frames, dur, at, going) {
  let a = BARS.get(el);
  if (a && (a.dur !== dur || a.frames !== frames)) { if (a.anim) a.anim.cancel(); a = null; }
  // a bar just put on the page starts on the compositor once it has been painted: till then it stands where it is
  if (!a) { a = { anim: null, dur, frames }; BARS.set(el, a); el.style.transform = `scaleX(${barAt(frames, at / dur)})`; barLater(el); }
  a.at = at; a.atT = performance.now(); a.going = going;
  const A = a.anim; if (!A) return;
  const ms = at * 1000;
  if (going) { if (A.playState !== 'running' || Math.abs(A.currentTime - ms) > 120) { A.currentTime = ms; A.play(); } }
  else if (A.playState !== 'paused' || A.currentTime !== ms) { A.pause(); A.currentTime = ms; }
}
// the bar's width at a fraction of its animation
const barAt = (frames, f) => f < 0.5 ? 1 - 2 * f : f < 1 ? 2 - 2 * f : 0;
const BAR_NEW = new Set();
function barLater(el) {
  if (!BAR_NEW.size) requestAnimationFrame(() => requestAnimationFrame(() => {
    for (const e of BAR_NEW) {
      const a = BARS.get(e); if (!a || !e.isConnected) continue;
      a.anim = e.animate(a.frames, { duration: a.dur * 1000, fill: 'both' }); e.style.transform = '';
      const s = a.going; a.going = null; barRun(e, a.frames, a.dur, a.at + (s ? (performance.now() - a.atT) / 1000 : 0), s);
    }
    BAR_NEW.clear();
  }));
  BAR_NEW.add(el);
}
const PAT_BAR = [{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)', offset: 0.5 }, { transform: 'scaleX(1)', offset: 0.5 }, { transform: 'scaleX(0)' }];
const clockStill = () => paused() || levelDue() || stoOpen();
// the rows' bars, found again each time the panel is drawn (dockGen): [counter spot, bar]
let dockGen = 0, barGen = -1;
const BLIST = [];
function bars() {
  if (barGen !== dockGen) {
    barGen = dockGen; BLIST.length = 0;
    for (const [e, a] of BARS) if (!e.isConnected) { if (a.anim) a.anim.cancel(); BARS.delete(e); }
    for (const r of $('#boardP').querySelectorAll('.br[data-bh]')) BLIST.push([+r.dataset.bh, r.querySelector('.pb')]);
  }
  const still = clockStill(), patient = timersOff() || G.freezeT > 0;
  if (panel === 'board') for (const [h, b] of BLIST) {
    const hs = HS[h], c = hs && hs.cust; if (!c || !b) continue;
    const tier = tierAt(c), going = !still && !patient && G.phase === 'rush';
    barRun(b, PAT_BAR, 2 * c.t3, c.t, going);
    if (b.dataset.tier !== String(tier)) b.dataset.tier = tier;
  }
}
// when the bars next change color, in seconds (customers' tiers)
function barsDue() {
  if (panel !== 'board' || G.phase !== 'rush' || timersOff() || G.freezeT > 0) return Infinity;
  let t = Infinity;
  for (const hs of HS) { const c = hs.open && hs.cust; if (!c) continue;
    for (const e of [c.t3, 2 * c.t3]) if (e > c.t) t = Math.min(t, e - c.t); }
  return t;
}

// ---------- the magnifier: press and hold an order to see it up close ----------
// It stays open until the finger lifts, wherever it slides; a list taller than it can show follows the finger.
let magH = null;
// one line: the thing big, and how many
const magLine = o => `<div class="mrow${o.got >= o.n ? ' done' : ''}"><img class="mbig" src="${o.w ? wildURL(o, 288) : iconURL(o.p, 288)}" alt=""><span class="mcol"><span class="mn">×${Math.max(0, o.n - o.got)}</span></span></div>`;
// h: a counter spot
function showMag(h) {
  const c = HS[h] && HS[h].cust; if (!c) return hideMag();
  const head = `<b>${custNo(c, h)}</b>Order ${custNo(c, h)}`, many = c.order.length > 3, body = c.order.map(magLine).join('');
  const m = $('#mag'); magH = h; m.classList.toggle('many', many); m.innerHTML = `<h3>${head}</h3>` + body; m.classList.remove('hidden'); m.scrollTop = 0;
}
function hideMag() { magH = null; $('#mag').classList.add('hidden'); }
// While the finger is down the page mustn't scroll (a scroll would cancel the touch); instead the magnifier follows the
// finger: near the top of the screen shows its top, near the bottom its bottom.
const magFollow = y => { const m = $('#mag'), room = m.scrollHeight - m.clientHeight; if (room <= 0) return; m.scrollTop = clamp((y - VH * 0.2) / (VH * 0.6), 0, 1) * room; };
document.addEventListener('touchmove', e => { if (magH == null) return; if (e.cancelable) e.preventDefault(); if (e.touches[0]) magFollow(e.touches[0].clientY); }, { passive: false });
document.addEventListener('pointermove', e => { if (magH != null && e.pointerType === 'mouse' && e.buttons) magFollow(e.clientY); });
// it closes when the finger lifts: pointerup for a mouse; for a finger, touchend (touch events keep coming even if the
// browser takes the touch over for a scroll and cancels the pointer)
addEventListener('pointerup', e => { if (magH != null && e.pointerType !== 'touch') hideMag(); });
addEventListener('touchend', e => { if (magH != null && !e.touches.length) hideMag(); });
addEventListener('touchcancel', () => { if (magH != null) hideMag(); });
// press and hold on an element matching sel inside el: hold(it) after HOLD ms unless the finger moved; returns a check
// for the click that follows, which is swallowed after a hold
function holdable(el, sel, hold) {
  let t = 0, p = null, used = false;
  el.addEventListener('contextmenu', e => e.preventDefault());
  el.addEventListener('pointerdown', e => { const r = e.target.closest(sel); used = false; clearTimeout(t); if (!r) return; p = [e.clientX, e.clientY]; t = setTimeout(() => { used = true; p = null; hold(r); }, HOLD); });
  el.addEventListener('pointermove', e => { if (p && Math.hypot(e.clientX - p[0], e.clientY - p[1]) > 12) { clearTimeout(t); p = null; } });
  const up = () => { clearTimeout(t); p = null; }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  return () => { if (used) { used = false; return true; } return false; };
}

// The soft hint in the box: the hinted line's piles pulse as the floor's do (HINT_SHOW, the same wash and frame); a tray
// drawn again mid-glow picks it up where it was (renderTray calls this), a new hint starts it over.
function hintTray(fresh) {
  const s = panel === 'tray' && $('#trayS'); if (!s) return [];
  const on = [];
  for (const e of s.querySelectorAll('.tt[data-b]')) {
    const b = G.box[+e.dataset.b], h = !!HINT && !!b && b[1] > 0 && hintFits(HINT, b[0]);
    if (!h) { e.classList.remove('hint'); continue; }
    e.style.setProperty('--hd', -(HINT_SHOW - HINT.t).toFixed(3) + 's');
    if (fresh) replay(e, 'hint'); else e.classList.add('hint');
    on.push(e);
  }
  return on;
}
// the box slides so the first glowing pile is in sight; the slide isn't a swipe, so Clank keeps working and the tray
// isn't drawn again under it (HSCR: till when)
let HSCR = 0;
function hintSlide(s, e) {
  const l = s.scrollLeft, w = s.clientWidth, x = e.offsetLeft, ew = e.offsetWidth;
  if (x >= l && x + ew <= l + w) return;
  const to = Math.max(0, Math.min(s.scrollWidth - w, Math.round(x - (w - ew) / 2)));
  HSCR = performance.now() + 700; s.scrollTo({ left: to, behavior: calm() ? 'auto' : 'smooth' });
}
const hintSliding = () => performance.now() < HSCR;
// a new hint: the scroll bar may light a bay; the box's piles pulse (sliding into sight), else with the line only in a
// shut box, 📦 pulses
function hintSeen(box) {
  mmDirty();
  const on = hintTray(true); if (on.length) hintSlide($('#trayS'), on[0]);
  else if (box) replay($('#boxB'), 'hint');
}
