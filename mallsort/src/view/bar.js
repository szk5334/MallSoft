// ---------- the bar, the hand, the main button ----------
// the play-time clock sits at the bar's far right, by 🛒 ☰; when the bar is too full for it (a rush with the season
// and 🔥 up) it wraps out of sight on its own (style.css #clkW), so nothing is measured
const clockText = () => `${ic('stopwatch')}${fmtPlayed(G.ct)}`;
// the bar's phase and its clock
function phaseText() {
  if (G.phase === 'stock') return (isFinite(G.phaseT) ? `Delivery ${fmt(G.phaseT)}` : 'Delivery') + rushPips();
  if (G.phase === 'rush') return `${isFinite(G.phaseT) ? 'Open ' + fmt(G.phaseT) : 'Open'} · ${Math.max(0, custN() - RS.served)} left` + rushPips();
  return G.phase === 'down' ? 'Day off' : 'Closed' + rushPips();
}
// Which rush of the day this is (a day is 3 rushes, then a day off): three pips after the phase, those done filled, this
// one in yellow. Closed shows the rush just done as done.
function rushPips() {
  const done = G.phase === 'sum' ? (G.rounds - 1) % 3 + 1 : G.rounds % 3, now = G.phase === 'sum' ? -1 : done;
  return `<span class="rp">${[0, 1, 2].map(i => `<i class="${i < done ? 'd' : i === now ? 'n' : ''}"></i>`).join('')}</span>`;
}
// The bar is for reading (the phase, stars, the season (rules/seasons.js), the clock, 🛒 ☰); what you tap (the robots) and
// the running timers sit in the tool row after 📋 📦. One row, always. The floor is laid out under it (view/layout.js).
// Each part is written only when what it shows changes: BAR keeps the values it was last written from, compared as
// numbers before any text is built.
const BAR = { ph: null, phT: 0, left: 0, rnd: 0, hot: null, ct: -1, rec: -2, st: -1, menu: null, shake: null, hand: [], cap: 0, tile: 0 };
function hud() {
  const rush = G.phase === 'rush', phT = isFinite(G.phaseT) ? Math.ceil(Math.max(0, G.phaseT)) : -1, left = rush ? Math.max(0, custN() - RS.served) : 0;
  if (G.phase !== BAR.ph || phT !== BAR.phT || left !== BAR.left || G.rounds !== BAR.rnd) { BAR.ph = G.phase; BAR.phT = phT; BAR.left = left; BAR.rnd = G.rounds; setHTML($('#phase'), phaseText()); }
  const hot = rush && G.phaseT < 20; if (hot !== BAR.hot) { BAR.hot = hot; $('#phase').classList.toggle('hot', hot); }
  const ct = Math.max(0, Math.floor(G.ct + 1e-6)); if (ct !== BAR.ct) { BAR.ct = ct; setHTML($('#clk'), clockText()); }
  // photo mode (view/photo.js); recording a GIF, red with the seconds left
  const rec = REC ? Math.max(0, Math.ceil(REC.secs - REC.t)) : -1;
  if (rec !== BAR.rec) { BAR.rec = rec; const pb = $('#phoB'); pb.classList.toggle('rec', !!REC); setHTML(pb, REC ? `<b>●${rec}</b>` : ic('camera')); }
  const st = starsNow(); if (st !== BAR.st) { BAR.st = st; setText($('#stars'), `★ ${st}`); }
  { const m = menuUp && ovOpen(); if (m !== BAR.menu) { BAR.menu = m; document.body.classList.toggle('menuup', m); $('#menuB').classList.toggle('on', m); } }
  storeHud(); comboHud(); seaHud();
  fxFrame();
  botBtn(); bcnBtn();
  if (!handSame()) { BAR.hand = G.hand.slice(); BAR.cap = cap(); BAR.tile = TILE; UI.hand = 'drawn'; renderHand(); }
  const sh = shakeT > 0; if (sh !== BAR.shake) { BAR.shake = sh; $('#hand').classList.toggle('shake', sh); }
  timersHud(); dockFrame();
  // the main button: Open Shop (with the early bonus), Next delivery on a day off, Close up in an untimed rush
  let ak = G.phase + (timersOff() ? 't' : ''); if (G.phase === 'stock') ak += Math.floor((isFinite(G.phaseT) ? G.phaseT : 0) / 15);
  if (ak !== UI.act) {
    UI.act = ak; const a = $('#act');
    a.classList.toggle('hidden', !(G.phase === 'stock' || G.phase === 'down' || (G.phase === 'rush' && timersOff())));
    if (G.phase === 'stock') { const b = isFinite(G.phaseT) ? Math.floor(G.phaseT / 15) : 0; setHTML(a, 'Open Shop' + (b ? `<small>+${b}★ early</small>` : '')); }
    else if (G.phase === 'down') setHTML(a, 'Next delivery');
    else if (G.phase === 'rush') setHTML(a, 'Close up');
    a.disabled = false;
  }
}
// the hand as it was last drawn (UI.hand cleared: draw it again)
function handSame() {
  const h = G.hand, k = BAR.hand;
  if (UI.hand === '' || h.length !== k.length || cap() !== BAR.cap || TILE !== BAR.tile) return false;
  for (let i = 0; i < h.length; i++) if (h[i] !== k[i]) return false;
  return true;
}
// 🤖 in the tool row: shown once a robot is hired, dimmed while they're off, 💤 while the lead one naps
let botBK = -1;
function botBtn() {
  const lead = robots().find(([b]) => botLv(b)), k = !lead ? 0 : 1 + (lead[0].on ? 2 : 0) + (lead[0].on && lead[1].mode === 'nap' ? 4 : 0);
  if (k === botBK) return;
  botBK = k; const bb = $('#botB'); bb.classList.toggle('hidden', !lead);
  if (lead) { const [b, s] = lead; bb.classList.toggle('off', !b.on); setHTML(bb, ic(b.on && s.mode === 'nap' ? 'nap' : 'robot') + (b.on ? '' : '<small>off</small>')); }
}
function actPress() {
  if (ovOpen()) return;
  if (G.phase === 'stock') startRush(true);
  else if (G.phase === 'down') openOrder();
  else if (G.phase === 'rush' && timersOff()) endRush(false);
}


// ---------- wiring ----------
const on = (sel, f) => $(sel).addEventListener('click', e => { ensureAudio(); f(e); });
on('#act', actPress);
on('#menuB', () => { if (menuUp && ovOpen()) closeOv(); else if (!ovOpen()) showMenu(); });
// 🤖 switches the robots only on a tap: a press held (to see what it is) switches nothing
let botDownAt = 0; $('#botB').addEventListener('pointerdown', () => { botDownAt = performance.now(); });
on('#botB', () => {
  if (botDownAt && performance.now() - botDownAt >= HOLD) return;
  const all = robots(); if (!all.length) return; const v = !all[0][0].on;
  bothBots((b, s) => { b.on = v; if (!v) botSettle(b, s); }); botBtn(); save();
});
// ✦ and ✕ arm (again lets go); the armed Rehome or Repack button lets it go, free
on('#bcnB', () => { if (bcnShown()) arm(armed('bcn') ? null : 'bcn'); });
on('#holdB', () => { if (bcnShown()) arm(armed('hold') ? null : 'hold'); });
on('#rehB', () => { if (armed('rehome') || armed('repack')) arm(null); });
on('#boxB', () => setPanel('tray'));
{
  $('#callB').addEventListener('click', () => { ensureAudio(); if (panel !== 'board') setPanel('board'); });
}
{
  const BP = $('#boardP'), held = holdable(BP, '.br:not(.gone)', r => showMag(+r.dataset.bh));
  const serveRow = r => serveAt(+r.dataset.bh);
  BP.addEventListener('click', e => {
    ensureAudio(); if (held()) return;
    const r = e.target.closest('.br'); if (!r || r.classList.contains('gone') || listShifting()) return;
    if (serveRow(r) === false) shake(r); dockFrame();
  });
}
const heldB = holdable($('#tray'), '[data-b]', t => { takeBox(+t.dataset.b, true); dockFrame(); });
on('#tray', e => { if (heldB()) return; const t = e.target.closest('[data-b]'); if (t) { takeBox(+t.dataset.b); dockFrame(); } });
// tap a thing in your hands: it and the rest of its kind come to the front (the front run is what goes down); a rack's
// or a fixture's tile also opens its card (what it is, Trash: rules/fixtures.js)
let handLift = 0;
function handFront(i) {
  const v = G.hand[i]; if (v == null) return false;
  if (isFix(v)) setTimeout(() => fixCard(v), 0);
  const n = toFront(v); if (!n) return false;
  handLift = n; sTick(); return true;
}
on('#hand', e => { const im = e.target.closest('#hand > img'); if (im) handFront([...$('#hand').querySelectorAll(':scope > img')].indexOf(im)); });

// the tool row's ✦ and ✕ (shown once a robot is hired) and the armed Rehome or Repack button
let bcnBK = null;
function bcnBtn() {
  const show = bcnShown(); if (!show && (armed('bcn') || armed('hold'))) ARM = null;
  const k = (show ? 1 : 0) + ':' + (ARM ? ARM.id : ''); if (k === bcnBK) return; bcnBK = k;
  for (const [id, on] of [['#bcnB', armed('bcn')], ['#holdB', armed('hold')]]) { const b = $(id); b.classList.toggle('hidden', !show); b.classList.toggle('on', on); }
  const r = $('#rehB'), ri = armed('rehome') || armed('repack') ? ARM.id : ''; r.classList.toggle('hidden', !ri); r.classList.toggle('on', !!ri);
  if (ri && r.dataset.k !== ri) { r.dataset.k = ri; r.innerHTML = ic(ri); r.setAttribute('aria-label', CARD[ri].name + ': tap the floor'); }
}
// the running timers in the tool row: Happy hour, Freeze, a Promotion's openings left
function timersHud() {
  let any = G.freezeT > 0 || G.promo > 0; if (!any) for (const id in G.timed) if (G.timed[id] > 0) { any = true; break; }
  if (!any && UI.chg === '' && TM_OFF) return;
  const ch = $('#chg'), tm = !any ? '' : Object.entries(G.timed).filter(([, t]) => t > 0).map(([id, t]) => `<span class="tmd">${cardIc(CARD[id])}${Math.ceil(t)}</span>`).join('') + (G.freezeT > 0 ? `<span class="tmd">${icFx('freeze')}${Math.ceil(G.freezeT)}</span>` : '')
    + (G.promo > 0 ? `<span class="tmd" id="promoT">${icFx('promo')}${G.promo}</span>` : '');
  ch.classList.toggle('hidden', !tm); TM_OFF = !tm;
  if (tm !== UI.chg) { UI.chg = tm; ch.innerHTML = tm; }
}
let TM_OFF = false;
// The bar's season mark: the season's colors (two rows of smaller squares past two), its days left and how many tables
// are set; dimmed on a prep day, showing the season coming. A change to what's in season repaints every tile that shows
// a ticket. A tap opens the season card.
let seaUIK = '';
function seaHud() {
  const a = seaAt(), el = $('#sea'); el.classList.toggle('hidden', !a);
  if (!a) { if (seaUIK) { seaUIK = ''; panelDirty(); handDirty(); floorDirty(); } return; }
  const d = dispState(), P = seaS().pal[a.prep ? a.next : a.s];
  setHTML(el, `<b${P.length > 2 ? ' class="two"' : ''}>${P.map(b => `<i style="background:${COLS[b]}"></i>`).join('')}</b>${a.prep ? 'Prep<span class="pd"> day</span>' : a.left + 'd'}${d.n && !a.prep ? `<span class="sn"> · ${d.f}/${d.n}</span>` : ''}`);
  el.classList.toggle('prep', a.prep);
  const k = (a.prep ? 'p' : a.s) + '|' + [...d.lines].join(',') + '|' + (G.grape ? G.grape.s + ':' + G.grape.l.join(',') : '');
  if (k !== seaUIK) { seaUIK = k; panelDirty(); handDirty(); floorDirty(); }
}
$('#sea').addEventListener('click', () => { const a = seaAt(); if (a && !ovOpen()) seaCard(a.prep ? a.next : a.s, false, true); });
