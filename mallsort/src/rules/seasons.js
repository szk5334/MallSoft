// ---------- seasons ----------
// From day 4 (rush SEA_R0 + 1) the year turns through SEA_N buying seasons, each two days of the season, then a prep
// day; a year is 12 days, then it comes round again. A season is drawn afresh as the season before it opens: as many
// colors, pictures (unlocked) and lines (seen on the floor before) as its size, avoiding the season before's where it
// can. A line fits a season when its color or picture is the season's, or it's one of its lines (never a discontinued
// line). G.sea: {pal, kind, spec} by season; G.seaK: the calendar's place when it last turned; G.seen: every line seen
// on the floor.
const SEA_R0 = 9, SEA_N = 4, SEA_DAYS = 2, YEAR_DAYS = 12;
// a season's size: SEA_N0 of each, one more for every SEA_PICS pictures unlocked past the first SEA_PICS, SEA_NMAX at
// most; SEA_NEW new lines as each opens
const SEA_N0 = 2, SEA_NMAX = 6, SEA_PICS = 16, SEA_NEW = 2;
// a line in season pays SEA_PAY; last season's lines are held to SEA_LAST of the truck; SEA_ADD of customers add some
const SEA_PAY = 1.5, SEA_LAST = 0.1, SEA_ADD = 0.5;
// the standing order of each table's line, in crates (every table set: SEA_CRATES_ALL)
const SEA_CRATES = 1, SEA_CRATES_ALL = 3;

// where the calendar is at rush r (the one on, or coming): null before day 4. s: the season of r's three days; prep:
// its third day; next: the season after; left: days of it left; first: its first day
function seaAt(r = G && G.rounds) {
  if (!G || !(r >= SEA_R0)) return null;
  const d = ((r - SEA_R0) / 3) | 0, j = d % YEAR_DAYS, s = (j / 3) | 0, ph = j % 3;
  return { s, prep: ph === SEA_DAYS, next: (s + 1) % SEA_N, left: ph === SEA_DAYS ? 1 : SEA_DAYS - ph, first: ph === 0 };
}
const seaOn = () => !!seaAt();
// the season in force (-1: none, or a prep day); the one the tables are dressed for (on a prep day, the next)
const seaNow = () => { const a = seaAt(); return a && !a.prep ? a.s : -1; };
const seaFor = () => { const a = seaAt(); return a ? (a.prep ? a.next : a.s) : -1; };
function seaS() {
  if (!G.sea) G.sea = { pal: [[], [], [], []], kind: [[], [], [], []], spec: [[], [], [], []] };
  return G.sea;
}
const picsOpen = () => { let n = 0; for (let g = 0; g < NPIC; g++) if (picOpen(g)) n++; return n; };
const seaSize = () => Math.min(SEA_NMAX, SEA_N0 + Math.max(0, Math.floor((picsOpen() - SEA_PICS) / SEA_PICS)));
// season s drawn afresh: its colors (at the top size anywhere from SEA_N0 to SEA_NMAX), pictures and lines
function seaDraw(s) {
  const S = seaS(), n = seaSize(), b4 = (s + SEA_N - 1) % SEA_N;
  const pick = (all, avoid) => shuffle(all.filter(x => !avoid.includes(x))).concat(shuffle(all.filter(x => avoid.includes(x)))).slice(0, n);
  S.pal[s] = pick([...Array(NCOL).keys()], S.pal[b4]).slice(0, n < SEA_NMAX ? n : SEA_N0 + ((Math.random() * (SEA_NMAX - SEA_N0 + 1)) | 0));
  S.kind[s] = pick([...Array(NPIC).keys()].filter(picOpen), S.kind[b4]);
  S.spec[s] = []; seaSpec(s);
}
const seenLines = () => Object.keys(G.seen).map(Number);
function seenScan() { for (let k = 0; k < N; k++) { const v = G.items[k]; if (v >= 0 && v < 10000) G.seen[v] = 1; } }
const seaHue = (s, p) => { const d = dec(p), S = seaS(); return !!d && (S.pal[s].includes(d.b) || S.kind[s].includes(d.g)); };
const seaFits = (s, p) => s >= 0 && !isGone(p) && (seaHue(s, p) || seaS().spec[s].includes(p));
const seaPool = s => knownProds().filter(p => seaFits(s, p));
// a season's own lines topped up to as many as its pictures, from lines seen that don't already fit it
function seaSpec(s) {
  const S = seaS(), sp = S.spec[s], have = sp.filter(p => !isGone(p)).length;
  const c = shuffle(seenLines().filter(p => !isGone(p) && !seaFits(s, p)));
  for (let i = have; i < S.kind[s].length && c.length; i++) sp.push(c.pop());
}
// The calendar, checked after every summary and on loading. A new place: trending ends; switching on, the season being
// dressed for is drawn; its lines are topped up; a season opening draws the next and the Grapevine guesses; on a prep
// day (and at switch-on) every table takes afresh. Returns the season that opens with the coming day (its card shows
// on the day off), else -1.
function seaTurn() {
  const a = seaAt(); if (!a) return -1;
  seenScan(); seaS();
  const key = a.prep + ':' + a.s; if (G.seaK === key) return -1;
  const was = G.seaK; G.seaK = key; G.hot = null; G.hotD = null;
  const s = a.prep ? a.next : a.s;
  if (!was) seaDraw(s);
  seaSpec(s);
  if (!a.prep) { seaDraw(a.next); grapeDraw(); }
  if (a.prep || !was) tblRepick();
  floorDirty(); repaint();
  return a.first && !a.prep ? s : -1;
}

// ---------- display tables ----------
// G.tbl[k]: what the table on spot k takes (-1: no table; TBL_NEW: nothing yet, set down before seasons began;
// TBL_FIT: any line that fits the season it's dressed for); G.tblL[k]: the line it's set to (-1: none yet), the first
// that lands on it, until the next prep day. No two tables share a line. Tables cost 25★, 10 more for each bought, at
// most TBL_MAX and TBL_BAY more a bay. Dressed full as the shop opens, each pays TBL_PAY (TBL_ALL more each when every
// table is).
const TBL_PAY = 3, TBL_ALL = 2, TBL_MAX = 12, TBL_BAY = 4;
const TBL_NEW = 29999, TBL_FIT = 29998;
const tblAt = k => !!G && G.tbl[k] >= 0;
const tblLock = k => G.tblL[k] >= 0 ? G.tblL[k] : -1;
const tblFits = (w, v) => v >= 0 && !isFix(v) && w === TBL_FIT && seaFits(seaFor(), v);
// the lines the tables are set to (TBL_LK, kept by tblLockScan)
let TBL_LK = new Set(), lkG = null;
const tblTakes = (k, v) => { const l = tblLock(k); return l >= 0 ? v === l : tblFits(G.tbl[k], v) && !TBL_LK.has(v); };
// what may go on spot k; a table holding its line; one holding something it no longer takes (a red ticket)
const tblOk = (k, v) => !tblAt(k) || tblTakes(k, v);
const tblHeld = k => tblAt(k) && G.items[k] >= 0 && tblTakes(k, G.items[k]);
const tblWrong = k => tblAt(k) && G.items[k] >= 0 && !tblTakes(k, G.items[k]);
// an empty table set to v (the robots refill only a table's own line)
const tblWants = (k, v) => tblAt(k) && G.items[k] === -1 && tblLock(k) === v;
const tblNew = k => tblAt(k) && G.tbl[k] === TBL_NEW;
const tblLockSync = () => { lkG = G; TBL_LK = new Set((G ? G.tblL : []).filter(l => l >= 0)); };
// every step: the first line on a table becomes its line
function tblLockScan() {
  if (!G) return;
  if (lkG !== G) tblLockSync();
  let ch = false;
  for (let k = 0; k < FN; k++) {
    if (G.tbl[k] < 0) { if (G.tblL[k] >= 0) { G.tblL[k] = -1; ch = true; } continue; }
    if (G.tblL[k] < 0 && G.items[k] >= 0 && tblFits(G.tbl[k], G.items[k]) && !TBL_LK.has(G.items[k])) { G.tblL[k] = G.items[k]; TBL_LK.add(G.items[k]); ch = true; }
  }
  if (ch) { TBL_LK = new Set(G.tblL.filter(l => l >= 0)); floorDirty(); }
}
function tblSpots() { const o = []; if (G) for (let k = 0; k < FN; k++) if (G.tbl[k] >= 0) o.push(k); return o; }
const tblMax = () => TBL_MAX + TBL_BAY * (Math.ceil(W / BAY) - 1);
// the tables taking something: how many, how many are set, and their lines, in season (none on a prep day)
function dispState() {
  const o = { n: 0, f: 0, lines: new Set() }; if (!G) return o;
  const on = seaNow() >= 0;
  for (let k = 0; k < FN; k++) if (G.tbl[k] >= 0 && G.tbl[k] !== TBL_NEW) { o.n++; const l = tblLock(k); if (l >= 0) { o.f++; if (on) o.lines.add(l); } }
  return o;
}
const inSeason = p => seaNow() >= 0 && dispState().lines.has(p);
// customers want a line in season more, by the share of the tables set
const dispBoost = p => { if (seaNow() < 0) return 1; const d = dispState(); return d.lines.has(p) ? 1 + d.f / d.n : 1; };
function tblPick(k) { G.tbl[k] = TBL_FIT; floorDirty(); }
// every table takes afresh, its line let go; a day starting, the tables set down before seasons take something
function tblRepick() { const ks = tblSpots(); TBL_LK = new Set(); G.tblL.fill(-1); for (const k of ks) G.tbl[k] = -2; for (const k of ks) tblPick(k); }
function tblAssign() { for (const k of tblSpots()) if (G.tbl[k] === TBL_NEW) tblPick(k); }
// A table lifted as its tile remembers what it took and its line (G.tblUp: {w, l, at: the calendar's place}); set down
// again before the calendar turns it keeps them (if no other table has the line since); after, it takes afresh. The
// table tiles are alike: the last one lifted is the next set down; trashing a table tile forgets the last one lifted.
function tblUp(k) { G.tblUp.push({ w: G.tbl[k], l: tblLock(k), at: G.seaK }); G.tblL[k] = -1; TBL_LK = new Set(G.tblL.filter(l => l >= 0)); }
function tblDown(k) {
  const held = tileCount(isTblT) + 1, up = G.tblUp = G.tblUp.slice(-held), r = up.pop();
  G.tblL[k] = -1;
  if (seaOn() && (!r || r.at !== G.seaK || r.w === TBL_NEW)) { G.tbl[k] = -2; tblPick(k); return; }
  if (!r || r.w === TBL_NEW || !seaOn()) { G.tbl[k] = TBL_NEW; return; }
  G.tbl[k] = r.w; if (r.l >= 0 && !TBL_LK.has(r.l)) { G.tblL[k] = r.l; TBL_LK.add(r.l); } floorDirty();
}
// an empty table set to v that a robot can walk to, nearest first (-1: none)
function tblFor(v, bf, busy) {
  let best = -1; for (let k = 0; k < FN; k++) if (tblWants(k, v) && bf.d[k] >= 0 && !(busy && busy.has(k)) && (best < 0 || bf.d[k] < bf.d[best])) best = k;
  return best;
}
// a table dressed full: its line, to its cap
const tblFull = k => tblHeld(k) && G.cnt[k] >= capAt(k);
// the shop opens: each table dressed full pays in its season; a Promotion running doubles it (the doubled half doesn't
// fill the level bar) and uses an opening; the stars fly from the table, its pile rising
function tblPay() {
  if (seaNow() < 0) return;
  const ks = tblSpots().filter(k => !tblNew(k)), f = ks.filter(tblFull); if (!f.length) return;
  const pr = G.promo > 0, each = (TBL_PAY + (f.length === ks.length ? TBL_ALL : 0)) * (pr ? 2 : 1); if (pr) G.promo--;
  for (const k of f) {
    const s0 = G.stars;
    if (pr) { earn('display', each / 2); earn('display', each / 2, false); } else earn('display', each);
    fxRise(k, G.items[k]); fxStars(G.stars - s0, spotBox(k));
  }
}

// ---------- what a season does to the truck ----------
// last season's lines, held back to SEA_LAST of the crates (null: no season; on a prep day, the season just ended)
function seaTruck() {
  const a = seaAt(); if (!a) return null;
  const now = a.prep ? -1 : a.s, last = a.prep ? a.s : (a.s + SEA_N - 1) % SEA_N;
  return { last: new Set(seaPool(last).filter(p => now < 0 || !seaFits(now, p))) };
}
function seaCrate(avail, plan, lastN, most) {
  if (!plan || lastN < most) return avail;
  const rest = avail.filter(p => !plan.last.has(p));
  return rest.length ? rest : avail;
}
// a season's first delivery: two new lines that fit it (unlocked pictures), brought in with it
function seaNewLines() {
  const a = seaAt(); if (!a || a.prep || !a.first || (G.rounds - SEA_R0) % 3) return [];
  const kn = new Set(knownProds()), c = shuffle(CAT.map((_, i) => i).filter(p => !kn.has(p) && !isGone(p) && picOpen(CAT[p].g) && seaHue(a.s, p)));
  const o = c.slice(0, SEA_NEW); G.xl = G.xl.concat(o); G.newLines.push(...o); return o;
}
// on top of the truck: a crate of each new line; the Head start's crate of each of the coming season's lines (the prep
// day's first delivery); the tables' standing orders
function seaExtra(fresh) {
  const add = (p, n) => { if (p >= 0 && n > 0) G.ord[p] = (G.ord[p] || 0) + n; };
  for (const p of fresh) add(p, 1);
  const a = seaAt();
  if (a && a.prep && lvl('head') && !((G.rounds - SEA_R0) % 3)) for (const p of seaS().spec[a.next]) if (!isGone(p)) add(p, 1);
  for (const [p, n] of Object.entries(seaStand())) add(+p, n);
}
// the tables' standing orders this delivery, {line: crates} (the truck counts them inside itself)
function seaStand() {
  const o = {}; if (seaNow() < 0) return o;
  const d = dispState(), per = d.n && d.f === d.n ? SEA_CRATES_ALL : SEA_CRATES;
  for (const p of d.lines) if (!isGone(p)) o[p] = per;
  return o;
}
// half the customers in a season add 1–3 of a line in season they don't already want and you have
function seaAddOn(order, av) {
  if (seaNow() < 0 || Math.random() >= SEA_ADD) return 0;
  const ds = [...dispState().lines].filter(p => (av[p] || 0) > 0 && !order.some(o => o.p === p)); if (!ds.length) return 0;
  const p = wpickBy(ds, weightOf), n = Math.min(av[p], 1 + ((Math.random() * 3) | 0));
  order.push({ p, n, got: 0 }); return n;
}

// ---------- the Grapevine and the yellow ticket ----------
// As each season opens (and at once when bought), the Grapevine guesses at as many lines as the coming season has:
// each a real one at GRAPE_ACC by level, else a decoy (a line you hold, else any known, that isn't the coming season's,
// in season or discontinued). For each line guessed one pile carries the yellow ticket: a floor pile at random, else a
// box pile, else the first to turn up (grapeWait, every step). Things taken from a ticketed pile carry it, into your
// hands, a robot's arms or the box; in hands or arms the whole line carries it once any does; it spreads to a pile
// they're added to or merged with. G.grape: {s: the season, l: the lines, w: those still to ticket}; G.yt[k] a floor
// pile's; a box pile's third field; G.yh[p] and a robot's yt[p] the lines carried.
const GRAPE_ACC = [0, 0.65, 0.72, 0.79, 0.85, 0.9];
function grapeDraw() {
  const a = seaAt(), l = lvl('grape'); G.grape = null;
  G.yt.fill(0); G.yh = {}; for (const b of G.box) b.length = Math.min(b.length, 2); for (const [b] of robots()) b.yt = {};
  if (a && l) {
    const t = a.next, real = shuffle(seaS().spec[t].filter(p => !isGone(p))), n = real.length, st = stockCounts(), ds = dispState().lines;
    const fake = c => shuffle(c.filter(p => !isGone(p) && !seaFits(t, p) && !ds.has(p)));
    let decoys = fake(knownProds().filter(p => (st[p] || 0) > 0)); if (!decoys.length) decoys = fake(knownProds());
    const o = []; for (let i = 0; i < n; i++) o.push(real.length && (Math.random() < GRAPE_ACC[l] || !decoys.length) ? real.pop() : decoys.pop());
    const ls = o.filter(p => p != null);
    G.grape = { s: t, l: ls, w: ls.slice() };
    grapeWait();
  }
  repaint(); floorDirty(); panelDirty(); handDirty();
}
function grapeWait() {
  const gr = G.grape; if (!gr || !gr.w.length) return;
  gr.w = gr.w.filter(p => {
    const ks = []; for (let k = 0; k < N; k++) if (G.items[k] === p) ks.push(k);
    if (ks.length) { G.yt[rnd(ks)] = 1; floorDirty(); return false; }
    const bs = G.box.filter(b => b[0] === p && b[1] > 0);
    if (bs.length) { rnd(bs)[2] = 1; panelDirty(); return false; }
    return true;
  });
}
// a line guessed for the season coming, and where its ticket shows
const grapeOn = p => !!(G && G.grape && G.grape.l.includes(p)) && (a => !!a && a.next === G.grape.s)(seaAt());
const ytAt = k => !!(G && G.yt[k]) && grapeOn(G.items[k]);
const ytBox = b => !!(b && b[2]) && grapeOn(b[0]);
const ytHand = p => !!(G && G.yh[p]) && grapeOn(p);
// line p coming into a list (hands, a robot's arms) whose ticketed lines are h, from a ticketed source or not (t)
function ytInto(h, list, p, t) { if (!list.includes(p)) delete h[p]; if (t) h[p] = 1; }
