// ---------- lines: the cap, the draft, the leaving picks, discontinued lines, Reissue ----------

// ---------- discontinued lines ----------
// A discontinued line is never sent again; its last ones carry the purple ticket and the museum starts a market for
// it. On every day off from the second (with 8 or more live lines) the least popular of the older half goes.
const isGone = p => G.gone.includes(p);
const liveLines = () => knownProds().filter(p => !isGone(p));
function discontinue() {
  const kn = liveLines(); if (kn.length < 8) return null;
  const old = kn.slice(0, Math.ceil(kn.length / 2)), w = p => weightOf(p) || 0;
  return retire(old.reduce((a, q) => w(q) < w(a) ? q : a));
}
// once the floor is in sight again, each of a just-discontinued line's piles pops and a purple ticket rises (goneShow)
const GONE_NEW = [];
function retire(p) {
  G.gone.push(p); colNew(p); repaint(); floorDirty(); GONE_NEW.push(p);
  return p;
}
function goneShow() {
  if (!GONE_NEW.length) return;
  const ps = new Set(GONE_NEW.splice(0));
  for (let k = 0; k < FN; k++) if (ps.has(G.items[k]) && onView(k)) { POP.set(k, 0); FL.push({ x: k % W + 0.5, y: (k / W | 0) + 0.35, t: 0, ticket: true }); }
}

// ---------- the line cap ----------
// At most one live line for every LINE_SPOTS storage spots, never fewer than LINE_MIN. Within LINE_NEAR of it, new
// lines come once a day; each line past it after a delivery's new lines makes way (the leaving card), at most the new
// lines and LINE_STEP more a delivery.
const LINE_SPOTS = 3, LINE_MIN = 20, LINE_NEAR = 4, LINE_STEP = 3;
const lineCap = () => Math.max(LINE_MIN, Math.floor(FN / LINE_SPOTS));
const nearCap = () => liveLines().length > lineCap() - LINE_NEAR;

// ---------- the draft ----------
// Wherever new lines are due, DRAFT_DEAL lines never had are dealt from the catalogue's lines with unlocked pictures
// and you pick DRAFT_TAKE for the truck; a picture unlocked that no line shows yet is always among them (one not dealt
// before, if any: G.dOff). The deal is saved (G.dft), so a card up when the game is left comes back the same.
const DRAFT_DEAL = 4, DRAFT_TAKE = 2, LEAVE_SPARE = 2;
// the tests let the game pick: the first lines dealt, the least popular to leave
let DRAFT_AUTO = false;
// pictures unlocked that no line shows yet (all: those already dealt too)
function picsWaiting(all) {
  const seen = new Set(knownProds().map(picOf)), off = new Set(G.dOff), o = [];
  for (let g = 0; g < NPIC; g++) if (PTIER[g] > 0 && picOpen(g) && !seen.has(g) && (all || !off.has(g))) o.push(g);
  return o;
}
function draftDeal() {
  const kn = new Set(knownProds()), pool = shuffle(CAT.map((_, i) => i).filter(p => !kn.has(p) && !isGone(p) && picOpen(CAT[p].g)));
  const o = [], wait = picsWaiting(true), fresh = wait.filter(g => !G.dOff.includes(g));
  const g0 = rnd(fresh.length ? fresh : wait), p0 = g0 == null ? -1 : pool.find(p => CAT[p].g === g0);
  if (p0 != null && p0 >= 0) { o.push(p0); G.dOff = [...new Set([...G.dOff, g0])]; }
  for (const p of pool) { if (o.length >= DRAFT_DEAL) break; if (!o.includes(p)) o.push(p); }
  return o;
}
// a draft due: its card (with DRAFT_TAKE or fewer to deal, those), then go on
function draftThen(go) {
  if (!G.dft) G.dft = draftDeal();
  const o = G.dft;
  if (DRAFT_AUTO || o.length <= DRAFT_TAKE) { draftTake(o.slice(0, DRAFT_TAKE)); go(); return; }
  draftCard(shuffle(o.slice()), ps => { draftTake(ps); go(); });
}
function draftTake(ps) { G.dft = null; G.xl = G.xl.concat(ps); G.newLines.push(...ps); }

// ---------- leaving near the cap ----------
// n = min(over the cap, new lines + LINE_STEP) must go, from live lines that aren't new, a table's, the season's or a
// Grapevine pick (none left: any but the new); the older half by weight, least popular first, then the newer half, the
// first n + LEAVE_SPARE. Returns {n, c} or null.
function leavePlan() {
  const cap = lineCap(), fresh = new Set(G.newLines), keep = new Set(fresh), live = liveLines();
  const n = Math.min(live.length - cap, fresh.size + LINE_STEP); if (n <= 0) return null;
  for (const l of G.tblL) if (l >= 0) keep.add(l);
  const sf = seaFor(); if (sf >= 0) for (const p of seaS().spec[sf]) keep.add(p);
  if (G.grape) for (const p of G.grape.l) keep.add(p);
  let pool = live.filter(p => !keep.has(p)); if (!pool.length) pool = live.filter(p => !fresh.has(p)); if (!pool.length) return null;
  const w = p => weightOf(p) || 0, by = (a, b) => w(a) - w(b), h = Math.ceil(pool.length / 2);
  const c = pool.slice(0, h).sort(by).concat(pool.slice(h).sort(by)).slice(0, n + LEAVE_SPARE);
  return { n: Math.min(n, c.length), c };
}
// past the cap: the leaving card (with nothing to choose, the game picks), then go on
function leaveThen(go) {
  const pl = G.lvo || (G.lvo = leavePlan());
  if (!pl) { go(); return; }
  if (DRAFT_AUTO || pl.c.length <= pl.n) { leaveTake(pl.c.slice(0, pl.n)); go(); return; }
  leaveCard(pl, ps => { leaveTake(ps); go(); });
}
function leaveTake(ps) { G.lvo = null; for (const p of ps) retire(p); }
// the game's own pick
function capLines() { const pl = leavePlan(); if (!pl) return []; const o = pl.c.slice(0, pl.n); leaveTake(o); return o; }

// ---------- Reissue ----------
// A missed line: discontinued, none left anywhere, not sold to the museum this shop. Reissuing one costs every star it
// earned this shop (G.ern: its things' sale price wherever they sold, Happy hour's doubling in) and brings it back as a
// live line on the next delivery (G.rei), new there.
function lineEarn(p, v) { if (G && v > 0 && p >= 0) G.ern[p] = (G.ern[p] || 0) + v; }
const reissueCost = p => Math.round(G.ern[p] || 0);
function missedLines() {
  if (!G) return [];
  const st = stockCounts(), sold = new Set(G.musS);
  return G.gone.filter(p => !(st[p] > 0) && !sold.has(p)).sort((a, b) => reissueCost(a) - reissueCost(b));
}
const reissueFrom = () => { const m = missedLines(); return m.length ? reissueCost(m[0]) : 0; };
function reissue(p) {
  G.gone = G.gone.filter(q => q !== p);
  delete G.goneAt[p]; delete G.cm[p];
  G.rei = [...new Set([...G.rei, p])];
  repaint(); floorDirty();
}
