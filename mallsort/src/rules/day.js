// ---------- the day ----------
// A shop runs in rushes: delivery → put-away → rush → summary, and after every third rush a day off. G.rounds counts
// rushes finished.

// ---------- stars ----------
// Every star the game pays goes through earn, by kind, so a rush's summary adds up to its total; Overtime pay ×1.5.
// (bar: false for stars that don't fill the level bar: a Promotion's doubled half)
function earn(kind, n, bar = true) {
  if (!n) return;
  if (n > 0 && lvl('overtime')) n = Math.round(n * 1.5);
  G.stars += n; if (n > 0) { G.life += n; if (bar) gainXP(n); }
  if (G.phase === 'rush' && RS) { RS.stars += n; RS.k[kind] = (RS.k[kind] || 0) + n; }
}
// earn, the stars flying up from where they were earned (srcs: [place, its share]), shared out in whole stars
function earnFrom(kind, n, srcs) { const s0 = G.stars; earn(kind, n); fxStarsFrom(shareOut(G.stars - s0, srcs)); }
function shareOut(got, srcs) {
  const t = sum(srcs, s => s[1]) || 1, w = srcs.map(s => s[1] / t * got), o = w.map(Math.floor);
  for (let left = got - sum(o); left > 0; left--) { let i = 0; for (let j = 1; j < o.length; j++) if (w[j] - o[j] > w[i] - o[i]) i = j; o[i]++; }
  return srcs.map((s, i) => [s[0], o[i]]);
}
const spend = n => { G.stars -= n; };

// ---------- clocks ----------
// The put-away's clock: min(PUT_CAP, 30 + 2 × things in the box) s, +PUT_PLUS a Long put-away level. The rush's:
// 75 + 12 × min(6, rounds) s, +12 a Longer shifts level, then × the rush's growth from demand.
const PUT_CAP = 180;
const putLen = n => Math.min(PUT_CAP, 30 + 2 * n) + PUT_PLUS * lvl('putaway');
const rushLen = () => 75 + 12 * Math.min(6, G.rounds) + UV('clock');
// Timers off (an option, per phone): no put-away or rush clock, patience doesn't run; switching takes effect at once.
let NOTIME = store.get('stockroom.notime') === '1';
const timersOff = () => !!G && NOTIME;
const clockOr = t => timersOff() ? Infinity : t;
function setTimers(off) {
  const was = NOTIME; NOTIME = !!off; store.set('stockroom.notime', NOTIME ? '1' : '0');
  if (was === NOTIME) return;
  if (G.phase === 'stock') G.phaseT = clockOr(putLen(boxThings()));
  else if (G.phase === 'rush') G.phaseT = clockOr(rushLen());
  save();
}

// ---------- the delivery ----------
// New lines first if due (the draft: rules/lines.js); a day starting, the tables set down since ask for something; a
// season opening, its new lines; past the line cap, the leaving card. Then the trends, the market's drift and supply,
// the truck. A card up when the game was left comes back as it was (G.oo: the delivery waiting on it).
function openOrder() {
  if (G.oo) { leaveThen(orderOn); return; }
  const near = nearCap(), due = near ? G.rounds % 3 === 0 : G.dn <= 5 || G.dn % 2 === 0;
  G.newLines = G.rei.length ? G.rei.splice(0) : [];
  if (G.dft || due || (!near && picsWaiting().length)) draftThen(orderMid); else orderMid();
}
function orderMid() {
  if (G.rounds % 3 === 0) tblAssign();
  G.oo = { fresh: seaNewLines() };
  leaveThen(orderOn);
}
function orderOn() {
  const fresh = G.oo.fresh, sea = seaOn(); G.oo = null;
  if (!sea && !G.hot && G.rounds >= 2 && Math.random() < 0.65) G.hot = { p: rnd(knownProds().filter(p => !isGone(p))), left: 2 };
  if (G.rounds >= 1) for (const q of knownProds()) drift(q);
  if (!sea && !G.hotD && Math.random() < 0.5) G.hotD = { b: (Math.random() * NCOL) | 0, left: 2 };
  rollSupply();
  autoOrder(); seaExtra(fresh); placeOrder();
}

// ---------- the rush ----------
// Open Shop (early: 1★ for every EARLY_EVERY s of put-away left)
function startRush(early) {
  bothBots(botSettle);
  const bonus = early && isFinite(G.phaseT) ? Math.floor(G.phaseT / EARLY_EVERY[lvl('earlybird')]) : 0;
  G.phase = 'rush'; G.phaseT = clockOr(rushLen());
  newRush();
  { const grow = demandPlan(); if (isFinite(G.phaseT)) G.phaseT = Math.round(G.phaseT * grow); }
  showPanel('board');
  tblPay(); seenScan();
  earn('early', bonus); if (bonus) fxStars(bonus, $('#act'));
  // surprises: from rush 3 one, from rush 6 two, each due at a moment or after so many customers, whichever first
  if (G.rounds >= 2) {
    const L = G.phaseT, nd = G.rounds >= 5 ? 2 : 1, cn = custN();
    for (let i = 0; i < nd; i++) { const f = (i + 0.4 + 0.4 * Math.random()) / nd; RS.surprises.push({ t: isFinite(L) ? L * (1 - 0.8 * f) : -1, s: Math.max(1, Math.round(cn * f)) }); }
  }
  storeReprice();
  HS.forEach((h, i) => { h.open = i < openN(); h.cust = null; h.cd = 0.6 + i * 2.2; });
  RS.len = G.phaseT; earlyPlan();
  save(); sBell();
}
// A step of the rush: a surprise or the early truck due; the clearance rack sells; patience runs (not with Timers off or
// Freeze); an empty counter spot takes a new customer as its countdown (at the lunch peak's rate) runs out, while more
// than 6 s are left and fewer than the rush's count have come. It ends at 0, or cleanly when nobody's at the counter
// and either everyone has come or there's no stock at all.
function stepRush(dt) {
  G.phaseT -= dt;
  if (RS.surprises.length && (G.phaseT <= RS.surprises[0].t || RS.served >= RS.surprises[0].s)) { RS.surprises.shift(); surprise(); }
  rackStep(dt); earlyStep();
  const patient = timersOff() || G.freezeT > 0;
  for (const hs of HS) {
    if (!hs.open) continue;
    if (hs.cust) { if (!patient) hs.cust.t += dt; continue; }
    if (G.phaseT > 6 && RS.total < custN()) {
      hs.cd -= dt * peakRate();
      if (hs.cd <= 0) { const c = newCust(); if (c) { hs.cust = c; RS.total++; c.no = RS.total; RS.asked += sum(c.order, o => o.n); } else hs.cd = 2; }
    }
  }
  if (G.phaseT <= 0) endRush(false);
  else if (!HS.some(h => h.cust) && (RS.total >= custN() || totalStock() === 0)) endRush(true);
}
// The lunch peak: where the rush is, 0 → 1 by its clock (with no clock, by customers come); counters fill at ×0.55 for
// the first fifth, rising to ×1.5 by 35%, ×1.5 to 70% (the peak: Lunch crowd pays), ×0.9 after.
const PEAK_MAX = 1.5;
const rushAt = () => isFinite(RS.len) && RS.len > 0 ? 1 - G.phaseT / RS.len : RS.total / Math.max(1, custN());
const lunchNow = () => G.phase === 'rush' && !!RS && (p => p >= 0.35 && p < 0.7)(rushAt());
function peakRate() { const p = rushAt(); return p < 0.2 ? 0.55 : p < 0.35 ? 0.55 + (p - 0.2) / 0.15 * 0.95 : p < 0.7 ? PEAK_MAX : 0.9; }
// a surprise: at even odds 1–3 things of live lines at random, or 4–8 of what you're lowest on, into the box
function surprise() {
  const kn = knownProds().filter(p => !isGone(p)); if (!kn.length) return;
  const list = [];
  if (Math.random() < 0.5) { const n = 1 + ((Math.random() * 3) | 0); for (let i = 0; i < n; i++) list.push(rnd(kn)); }
  else {
    const cnt = stockCounts(); kn.sort((a, b) => (cnt[a] || 0) - (cnt[b] || 0));
    const n = 4 + ((Math.random() * 5) | 0);
    while (list.length < n) { const p = kn[(Math.pow(Math.random(), 2) * Math.min(kn.length, 8)) | 0], m = 1 + ((Math.random() * 3) | 0); for (let i = 0; i < m; i++) list.push(p); }
  }
  toBox(list); sThud(); boxShow();
}
// The clearance rack sells by itself about every clamp(13 − customers, 5, 10) s, ± a quarter: one thing, picked by
// weight, never what the counter is waiting for; its fraction of a star is kept, so its stars add up.
const rackEvery = () => clamp(13 - custN(), 5, 10);
function rackStep(dt) {
  if (RS.selfT == null) RS.selfT = rackEvery() * (0.5 + 0.5 * Math.random());
  RS.selfT -= dt;
  if (RS.selfT > 0) return;
  RS.selfT = rackEvery() * (0.75 + 0.5 * Math.random());
  const st = stockCounts(), pr = promised(), ks = RACKK.filter(k => G.items[k] >= 0 && (st[G.items[k]] || 0) > (pr[G.items[k]] || 0));
  if (ks.length) rackSell(wpickBy(ks, k => weightOf(G.items[k])));
}
function rackSell(k) {
  const v = G.items[k]; if (v < 0) return;
  fxRise(k, v); if (G.cnt[k] <= 1) clearSpot(k); else { setCnt(k, G.cnt[k] - 1); POP.set(k, 0.12); }
  const pay = clrPrice(v) * (timedOn('happy') ? 2 : 1);
  G.rackFrac += pay; lineEarn(v, pay);
  const n = Math.floor(G.rackFrac + 1e-6); G.rackFrac = Math.max(0, G.rackFrac - n);
  const s0 = G.stars; earn('rack', n); floorDirty();
  sRackSold();
  fxStars(G.stars - s0, spotBox(k));
}
// Closing: the list closes out, the box shows; a clean end with anyone served pays 2★; trends age; the museum's offers
// move; the summary.
function endRush(clean) {
  fxClose(); showPanel('tray');
  for (const h of HS) h.cust = null;
  if (clean && RS.served > 0) earnFrom('clean', 2, [[$('#boardP'), 2]]);
  trendsAge();
  G.rounds++; musSync();
  G.served += RS.served;
  G.lastRS = RS; G.phase = 'sum';
  save(); sChime(); showSummary();
}
// After the summary: the next delivery, or after every third rush the day off (from the second, a line is
// discontinued); a day off opening a season shows its card first, the first one you hold last ones the museum's card;
// either then opens the store.
function afterSummary() {
  const first = !G.seaK, s = seaTurn();
  if (G.rounds % 3 === 0) {
    if (G.rounds >= 6) discontinue();
    G.phase = 'down'; G.phaseT = Infinity; save();
    if (s >= 0) seaCard(s, first); else if (!G.musSeen && colLines().length) colCard(); else storeSlide(1);
  } else openOrder();
}
