const STORE_SEC = [['u', 'Upgrades'], ['c', 'Charges'], ['o', 'One-time'], ['t', 'Timed']];
// a tile's picture: a fixture's or a charge's silhouette, else its icon
const stoName = e => CARD[e.id].name;
const stoIcon = e => hasSil(e.id) ? icFx(e.id) : CARD[e.id].icon ? ic(CARD[e.id].icon) : '★';

// ---------- buying ----------
let stoList = [], stoBought = new Set();
// A tap on a picked tile buys it: a till rings, stars fly from ★ to the tile, the tile stamps. One that can't be bought
// shakes, with the error beep (★ dips when it's too dear). Rehome a color and Repack a bay arm and the store shuts (the
// stars go on the floor's tap); Reissue opens its card (the stars go on the line picked).
function storeBuy(id, el) {
  const e = stoE(id); if (!e) return false;
  const st = stoState(e);
  if (st !== 'ok') { sErr(); if (el) shake(el); if (st === 'dear') starDip(); return false; }
  const price = stoPrice(id);
  if (id === 'rehome' || id === 'repack') { arm(id, price); storeSlide(0); return true; }
  if (id === 'reissue') return reissueCard();
  if (!buyItem(e)) { sErr(); if (el) shake(el); return false; }
  if (isTileItem(e)) stoBought.add('box');
  spend(price);
  feel('bought'); panelDirty(); UI.chg = ''; save();
  if (el) stoSpend(price, el);
  stoRender(id);
  return true;
}
// what you paid flies out of ★ to what you bought (one star each, at most 8)
function stoSpend(n, el) {
  const fr = rectOf($('#stars')), to = rectOf(el); if (!fr || !to || calm()) return;
  const k = Math.min(8, Math.max(1, Math.round(n / 5))), [x0, y0] = mid(fr), [x1, y1] = mid(to);
  for (let i = 0; i < k; i++) {
    const s = document.createElement('div'); s.className = 'fxstar'; s.textContent = '★';
    setTimeout(() => flyEl(s, [x0, y0], [x1 + (Math.random() - 0.5) * 24, y1 + (Math.random() - 0.5) * 16], 420 + Math.random() * 80, 0.6, null, true), i * 45);
  }
}

// ---------- the panel ----------
// a wooden slide: lower going out, higher going back
const sDrawer = open => { beep(open ? 140 : 190, 0.09, 'sawtooth', 0.03, open ? 0.7 : 1.4); beep(open ? 90 : 120, 0.12, 'sine', 0.05); };
// A drawer from the side: 🛒 beside ☰ on the bar slides it in from the right, and again slides it out (as does a tap
// beside it). stoO: how open (0 shut … 1 open); stoTo: where it's sliding to. Not saved: a reload finds it shut.
let stoO = 0, stoTo = 0, stoLast = 0;
const STO_SLIDE = 6; // a sixth of a second
const stoOpen = () => stoO > 0;
const stoUsable = () => !!G;
const stoW = () => Math.min(VW - Math.max(44, VW * 0.12), 440);
function storeSlide(to) {
  wake(); if (to) disarm(); // an armed tool lets go when the store opens
  if (to && !stoUsable()) return;
  if (to && stoO === 0) { stoBought = new Set(); stoList = STORE.filter(stoShown); stoRender(); }
  if (stoTo !== to) sDrawer(!!to);
  stoTo = to;
}
const storeToggle = () => {
  if (menuUp && ovOpen()) closeOv(); if (!stoUsable() || ovOpen()) return; ensureAudio();
  storeSlide(stoTo === 1 ? 0 : 1);
};
// the veil and 🛒 shut and open it. A tile: the first tap picks it (pressed in) and shows what it does; a tap on the
// picked tile buys it (a collector's: sells them all), which closes its card and lets it go; one that can't be bought
// shakes and stays picked. Press and hold picks it too, the card showing as the hold does.
// A tap anywhere else in the panel, a scroll, or shutting the store lets the pick go. (stoPick: the picked tile's key.)
$('#stoV').addEventListener('pointerdown', e => { e.preventDefault(); storeSlide(0); });
$('#stoB').addEventListener('click', storeToggle);
{
  const p = $('#sto'); let hold = null;
  p.addEventListener('pointerdown', e => {
    const b = e.target.closest('[data-s],[data-c]'); if (!b) return; ensureAudio();
    hold = { b, x: e.clientX, y: e.clientY, shown: false, t: setTimeout(() => { if (hold) { hold.shown = true; stoTipShow(b); } }, HOLD) };
  });
  p.addEventListener('pointermove', e => { if (hold && !hold.shown && Math.hypot(e.clientX - hold.x, e.clientY - hold.y) > 12) { clearTimeout(hold.t); hold = null; } });
  p.addEventListener('pointerup', e => {
    if (!hold) { if (!e.target.closest('[data-s],[data-c]')) stoUnpick(); return; }
    const h0 = hold; hold = null; clearTimeout(h0.t);
    const key = stoKey(h0.b);
    if (h0.shown || key !== stoPick) { stoPickTile(h0.b); return; }
    if (h0.b.dataset.c != null) { if (!colSell(+h0.b.dataset.c, h0.b)) { sErr(); shake(h0.b); } else { stoPick = ''; stoTipHide(); stoRender(); } }
    else if (storeBuy(h0.b.dataset.s, h0.b)) stoUnpick();
    else { const nb = $(`#sto [data-s="${h0.b.dataset.s}"]`); if (nb) stoPickTile(nb, true); else stoUnpick(); }
  });
  p.addEventListener('pointercancel', () => { if (hold) { clearTimeout(hold.t); hold = null; } });
  p.addEventListener('scroll', () => stoUnpick(), true);
  p.addEventListener('touchmove', e => { if (hold && hold.shown) e.preventDefault(); }, { passive: false });
}
const stoDesc = e => cap1(CARD[e.id].lv(stoLeveled(e) ? lvl(e.id) + 1 : 1) || '');
function stoTipShow(b, quiet) {
  const t = $('#stoTip'), r = b.getBoundingClientRect();
  if (b.dataset.c != null) { const p = +b.dataset.c, n = colHave(p); t.innerHTML = `<b>${COL_TAG} Last ones</b><span>${plural(n, 'thing')} at ${colBid(p)}★ each: ${n * colBid(p)}★ for all.</span><small>Tap again to sell them all</small>`; }
  else {
    const e = stoE(b.dataset.s), st = stoState(e);
    const act = st === 'ok' ? (e.id === 'reissue' ? `Tap again to pick a line: from ★${stoPrice(e.id)}` : `Tap again to buy: ★${stoPrice(e.id)}`) : st === 'dear' ? `★${stoPrice(e.id)}: not enough stars yet` : st === 'max' ? (e.id === 'floor' ? `All ${BAYS_MAX} bays` : e.id === 'robots' ? 'All robots' : 'At its top') : st === 'full' ? 'You have as many as you can' : stoNow(e) ? `${nowWhy(e.id)}: not now` : 'Not yet';
    t.innerHTML = e.id === 'robots' ? rbTip(act) : `<b>${stoIcon(e)} ${stoName(e)}</b><span>${stoDesc(e)}</span><small>${act}</small>`;
  }
  t.classList.remove('hidden');
  const th = t.offsetHeight, top = r.top - th - 8 < 60 ? r.bottom + 8 : r.top - th - 8;
  t.style.top = Math.round(top) + 'px'; if (!quiet) sTick();
}
const stoTipHide = () => $('#stoTip').classList.add('hidden');
let stoPick = '';
const stoKey = b => b.dataset.c != null ? 'c' + b.dataset.c : 's' + b.dataset.s;
// pick a tile: pressed in, its card shown (quiet: no tick, after a buy)
function stoPickTile(b, quiet) {
  $('#sto').querySelectorAll('.stt.pick').forEach(x => x.classList.remove('pick'));
  stoPick = stoKey(b); b.classList.add('pick'); stoTipShow(b, quiet);
}
function stoUnpick() { if (!stoPick) return; stoPick = ''; $('#sto').querySelectorAll('.stt.pick').forEach(x => x.classList.remove('pick')); stoTipHide(); }
// the Robots path's card: the next step and what it does, what's waiting, and what a second tap would do
function rbTip(act) {
  const i = rbNext(), w = rbWaiting();
  const step = i >= 0 ? `<b>${ic(rbIcon(i))} ${RB_STEPS[i][2]}</b><span>${RB_STEPS[i][4]}</span>` : `<b>${ic('robot')} Robots</b>`;
  return step + (w.length ? `<span>Waiting: ${w.join(', ')}</span>` : '') + `<small>${act}</small>`;
}
// the Robots path's tile: the next step's robot, what it does in a few words, its price and its place on the path; at
// the end, All robots
const rbTile = st => {
  const i = rbNext(), n = RB_STEPS.length;
  const face = st === 'max' ? `<span class="si">${ic('robot')}</span><span class="sn">All robots</span>`
    : i < 0 ? `<span class="si">${ic('robot')}</span><span class="sn">Robots</span><span class="sl">Waiting</span>`
    : `<span class="si">${ic(rbIcon(i))}</span><span class="sn">${RB_STEPS[i][2]}</span><span class="sl">Step ${i + 1} of ${n}</span><span class="sp">★${stoPrice('robots')}</span>`;
  return `<button class="stt ${st}" data-s="robots" data-st="${st}">${face}</button>`;
};
const stoTile = e => {
  if (e.id === 'robots') return rbTile(stoState(e));
  const st = stoState(e), held = isTileItem(e) ? fixCount(e.id) : e.id === 'floor' ? W - BAY : 0;
  const sub = stoNow(e) && st === 'no' ? nowWhy(e.id) : stoLeveled(e) ? (st === 'max' ? (e.cost.length > 1 ? 'Top level' : 'Bought') : lvl(e.id) ? `Level ${lvl(e.id) + 1}` : 'Get it') : e.id === 'floor' && st === 'max' ? `All ${BAYS_MAX} bays` : st === 'full' ? (e.id === 'uld' ? 'One a bay' : 'All you can') : '';
  // a price shows only where a tap could buy it, in red when it's too dear; one you have as many of as you can, or
  // at its top, shows none (a dimmed tile with a price read as too dear)
  const pr = st === 'max' || st === 'full' || (st === 'no' && stoNow(e)) ? '' : `${e.id === 'reissue' ? 'from ' : ''}★${stoPrice(e.id)}`;
  return `<button class="stt ${st}" data-s="${e.id}" data-st="${st}"><span class="si">${stoIcon(e)}</span><span class="sn">${stoName(e)}</span>${sub ? `<span class="sl">${sub}</span>` : ''}<span class="sp">${pr}</span>${held ? `<span class="sh">×${held}</span>` : ''}</button>`;
};
// The museum's section (rules/museum.js): each last one you have as its tile,
// how many, and the offer (stars a thing, and its signs); tap sells all of it, press and hold reads.
const colTile = p => `<button class="stt colt" data-c="${p}"><span class="si"><img src="${iconURL(p)}" alt=""></span><span class="sp">${colBid(p)}★${colSignHTML(p)}</span><span class="sh">×${colHave(p)}</span></button>`;
const colSec = () => { const ls = colLines(); return ls.length ? `<div class="sth">${COL_TAG} Museum</div><div class="stoG" style="grid-template-columns:repeat(3,minmax(0,1fr))">${ls.map(colTile).join('')}</div>` : ''; };
// the panel's contents (keeping its scroll); stamp: the tile just bought, which stamps. The sections in order, each
// under its heading; One-time and Timed share a row, side by side.
function stoRender(stamp) {
  const p = $('#sto'); if (!p || !G) return;
  keepScroll(p, ['.stoS'], () => {
    const of = s => stoList.filter(e => e.sec === s), name = s => STORE_SEC.find(x => x[0] === s)[1];
    const sec = (s, es, n = 3) => `<div class="sth">${name(s)}</div><div class="stoG" style="grid-template-columns:repeat(${n},minmax(0,1fr))">${es.map(stoTile).join('')}</div>`;
    const o = of('o'), t = of('t'), n = Math.max(3, o.length + t.length);
    const pair = o.length && t.length ? `<div class="stoPair" style="grid-template-columns:repeat(${n},minmax(0,1fr))"><div style="grid-column:span ${o.length}">${sec('o', o, o.length)}</div><div style="grid-column:span ${t.length}">${sec('t', t, t.length)}</div></div>`
      : (o.length ? sec('o', o) : '') + (t.length ? sec('t', t) : '');
    p.innerHTML = `<h4>${ic('cart')} Store</h4><div class="stoP"><b id="stoPk">★${pkShown()}</b><span>to spend</span><small>Tap a tile to read it, again to buy</small></div><div class="stoS">`
      + colSec() + ['u', 'c'].map(s => of(s).length ? sec(s, of(s)) : '').join('') + pair + '</div>';
  });
  if (stamp) p.querySelectorAll(`[data-s="${stamp}"]`).forEach(b => { b.classList.add('stamp'); });
  if (stoPick) { const b = p.querySelector(stoPick[0] === 'c' ? `[data-c="${stoPick.slice(1)}"]` : `[data-s="${stoPick.slice(1)}"]`); if (b) b.classList.add('pick'); else stoUnpick(); }
}
// every frame: the slide, and while it's open where the panel sits and the stars on it
function storeHud() {
  const use = stoUsable(), sb = $('#stoB');
  if (!use) { stoO = 0; stoTo = 0; }
  if (stoTo != null && stoO !== stoTo) {
    const now = performance.now(), dt = stoLast ? Math.min(0.05, (now - stoLast) / 1000) : 1 / 60; stoLast = now;
    const was = stoO; stoO = stoTo > stoO ? Math.min(stoTo, stoO + STO_SLIDE * dt) : Math.max(stoTo, stoO - STO_SLIDE * dt);
    if (was > 0 && stoO === 0) stoClosed();
  } else stoLast = 0;
  const p = $('#sto'), v = $('#stoV');
  sb.classList.toggle('hidden', !use); p.classList.toggle('hidden', !use || stoO <= 0); v.classList.toggle('hidden', !use || stoO <= 0);
  if (!use) return;
  sb.classList.toggle('on', stoTo === 1); sb.classList.toggle('col', colBadge()); // a +++ offer at the museum
  if (stoO <= 0) return; // shut: nothing to place
  const top = HUDB + 2 + 'px', w = stoW(), x = `translateX(${Math.round(w * (1 - stoO))}px)`;
  if (p.style.top !== top) p.style.top = v.style.top = top;
  if (p.style.width !== w + 'px') p.style.width = w + 'px';
  if (p.style.transform !== x) p.style.transform = x;
  { const pk = $('#stoPk'); if (pk) setText(pk, `★${pkShown()}`); }
}
// shut: if something went into the box, 📦 bumps
function stoClosed() {
  stoUnpick(); stoTipHide(); const ids = [...stoBought]; stoBought = new Set(); UI.chg = '';
  setTimeout(() => { if (ids.includes('box')) replay($('#boxB'), 'bump'); }, 60);
}
