// ---------- the market ----------
// Every line has a fixed popularity (0.5–1.5, from its number and the shop's seed) and a demand that drifts up or down
// at each delivery; before seasons, one line and one color at a time may be trending. A line's weight (how often
// customers and the truck pick it) is popularity × demand × trending × the display boost. Nothing about it is shown.
const PRICE = 2, HOT_PRICE = 5, CRATE = 3;
const popOf = p => 0.5 + (((Math.imul(p + 13, 2246822519) ^ G.seed) >>> 0) % 1000) / 1000;
const hotOf = p => G.hot && G.hot.p === p && G.hot.left > 0 ? 2.5 : 1;
const dmOf = p => G.dm[p] || 1, dirOf = p => G.dd[p] || 0;
const weightOf = p => popOf(p) * dmOf(p) * hotOf(p) * dispBoost(p);
// the trending color makes anything in it pay ×1.5
const colHotOf = p => { if (!G.hotD || !(G.hotD.left > 0)) return false; const d = dec(p); return !!d && d.b === G.hotD.b; };
// A thing's price: 2★ (a trending line 5★); ×1.5 in the trending color, ×1.5 in season, × its album tier's pay.
const priceOf = p => Math.round((hotOf(p) > 1 ? HOT_PRICE : PRICE) * (colHotOf(p) ? 1.5 : 1) * (inSeason(p) ? SEA_PAY : 1) * tierPay(p));
// half price (Clearout, Fire sale)
const halfPrice = p => Math.max(1, Math.round(priceOf(p) / 2));
// the clearance rack pays RACK_PAY of the price (Bargain hunters 3: full), a line's total rounded, at least 1
const RACK_PAY = 2 / 3;
const clrPrice = p => priceOf(p) * (lvl('bargain') >= 3 ? 1 : RACK_PAY);
const rackVal = (p, n) => Math.max(n ? 1 : 0, Math.round(n * clrPrice(p)));
// what's on the clearance rack, as far as av allows: [[thing, how many]]
function rackStock(av) {
  const m = new Map(); for (const k of RACKK) if (G.items[k] >= 0) m.set(G.items[k], (m.get(G.items[k]) || 0) + G.cnt[k]);
  return [...m].map(([p, n]) => [p, Math.min(n, av ? (av[p] || 0) : n)]).filter(x => x[1] > 0);
}
// expected plain sales of each live line in the next rush
function forecast() {
  const kn = knownProds().filter(p => !isGone(p)), tot = sum(kn, weightOf) || 1, n = custN() * eItemsAt(G.rounds), f = {};
  for (const p of kn) f[p] = n * weightOf(p) / tot;
  return f;
}
// a line's demand drifts: its direction re-drawn at 30% (always if it has none) from {down, steady, steady, up}, its
// multiplier moving ×(1 ± 0.22) that way, kept between 0.35 and 2.6
function drift(q) {
  if (G.dd[q] == null || Math.random() < 0.3) G.dd[q] = [-1, 0, 0, 1][(Math.random() * 4) | 0];
  G.dm[q] = clamp((G.dm[q] || 1) * (1 + 0.22 * G.dd[q]), 0.35, 2.6);
  if ((G.dm[q] <= 0.35 && G.dd[q] < 0) || (G.dm[q] >= 2.6 && G.dd[q] > 0)) G.dd[q] = 0;
}
function marketOf(p, avg) {
  const lv = weightOf(p) / avg, d = dirOf(p);
  if (hotOf(p) > 1) return 'in'; if (lv < 0.6 && d <= 0) return 'out'; if (d < 0) return 'going'; if (d > 0) return lv >= 1.1 ? 'in' : 'coming'; return lv >= 1.1 ? 'in' : 'steady';
}
// Supply, rolled at each delivery, in crates: the first two rushes enough for twice the expected sales; after that the
// expected sales × k (0 at 22%, else 0.5–1.8), scarcer for a line in or trending, fuller for one going out. A new line
// gets at least a crate.
function rollSupply() {
  const kn = knownProds(), avgW = (sum(kn, weightOf) / (kn.length || 1)) || 1, f = forecast();
  G.sup = {};
  for (const p of kn) {
    const mk = marketOf(p, avgW); let n;
    if (G.rounds < 2) n = Math.max(2, Math.ceil(f[p] * 2 / CRATE));
    else {
      let k = Math.random() < 0.22 ? 0 : 0.5 + Math.random() * 1.3;
      if (mk === 'in') k *= 0.75; if (mk === 'going' || mk === 'out') k *= 1.3; if (hotOf(p) > 1) k *= 0.6;
      n = Math.round(f[p] * k / CRATE + Math.random() * 0.5); if (G.newLines.includes(p)) n = Math.max(n, 1);
    }
    G.sup[p] = n;
  }
}
// trends last two rushes
const trendsAge = () => { if (G.hot && --G.hot.left <= 0) G.hot = null; if (G.hotD && --G.hotD.left <= 0) G.hotD = null; };

// ---------- the truck ----------
// It brings back what you sold since the last delivery (G.sold: off the floor, the box and your hands, never what was
// cleared), plus a margin of MARGIN0 + MARGIN1 × the ramp, but never more than tops the box up to BOX_PAR things (past
// that it brings less than you sold); at least TRUCK_MIN; Overtime pay ×1.25. It comes in crates of 3, each picked by
// weight, favoring lines you have none or few of, within the supply; an early truck's things and the tables' standing
// orders ride inside it, and in a season last season's lines are held to a tenth of the crates.
const MARGIN0 = 6, MARGIN1 = 8, TRUCK_MIN = 12, BOX_PAR = 20;
function sold(n) { if (G && n > 0) G.sold += n; }
// the ramp: 0 → 1 over the first 7 rushes, then on half as fast
const ramp = () => { const x = G.rounds / 7; return x <= 1 ? x : 1 + (x - 1) / 2; };
const truckMargin = () => Math.min(MARGIN0 + MARGIN1 * ramp(), BOX_PAR - boxThings());
const truckSize = () => Math.round(Math.max(TRUCK_MIN, Math.round(G.sold + truckMargin())) * (lvl('overtime') ? 1.25 : 1));
const smartPick = (kn, want) => wpickBy(kn, p => weightOf(p) * (want.have[p] <= 0 ? 3 : 4 / (4 + want.have[p]))) ?? rnd(kn);
function autoOrder() {
  G.ord = {};
  const st = stockCounts(), kn = knownProds().filter(p => !isGone(p));
  const avail = kn.filter(p => G.sup[p] > 0), pick = { have: {} };
  for (const p of avail) pick.have[p] = st[p] || 0;
  const stand = sum(Object.values(seaStand())) * CRATE;
  const n0 = Math.ceil(Math.max(CRATE, truckSize() - G.early - stand) / CRATE), sea = seaTruck(), most = Math.round(n0 * SEA_LAST); let last = 0;
  for (let n = n0; n > 0 && avail.length; n--) {
    const p = smartPick(seaCrate(avail, sea, last, most), pick); if (sea && sea.last.has(p)) last++;
    G.ord[p] = (G.ord[p] || 0) + 1; pick.have[p] += CRATE;
    if (G.ord[p] >= G.sup[p]) avail.splice(avail.indexOf(p), 1);
  }
  G.sold = 0; G.early = 0;
}

// ---------- deliveries ----------
// The delivery lands in the box, free (Fire sale's doubling doubles it); the put-away starts, its clock set by what's
// in the box.
function placeOrder() {
  const list = [];
  for (const p in G.ord) for (let i = 0; i < G.ord[p] * CRATE; i++) list.push(+p);
  landDelivery(list);
}
function landDelivery(list) {
  if (G.extra && list.length) { const n = Math.round(list.length * (G.extra - 1)); for (let i = 0; i < n; i++) list.push(rnd(list)); G.extra = 0; }
  G.dn++; const n0 = list.length; if (n0) toBox(list);
  G.ord = {}; G.phase = 'stock'; G.phaseT = clockOr(putLen(boxThings()));
  closeOv(); if (n0) { boxShow(); sThud(); }
  save();
}
// The early truck: from rush 4, at 25% as a rush opens (never the rush after one came), half the next truck comes at a
// fraction 35–60% into the rush, free, into the box; the next truck brings that much less.
const EARLY_ODDS = 0.25;
function earlyPlan() {
  if (G.rounds < 3 || G.earlyAt === G.rounds - 1 || Math.random() >= EARLY_ODDS) return;
  const f = 0.35 + 0.25 * Math.random();
  RS.early = { t: isFinite(G.phaseT) ? G.phaseT * (1 - f) : -1, s: Math.max(1, Math.round(custN() * f)) };
}
function earlyStep() {
  const e = RS.early; if (!e || !(G.phaseT <= e.t || RS.served >= e.s)) return;
  RS.early = null; G.earlyAt = G.rounds;
  const st = stockCounts(), avail = knownProds().filter(p => G.sup[p] > 0 && !isGone(p));
  const pick = { have: {} }, got = {}; for (const p of avail) pick.have[p] = st[p] || 0;
  for (let n = Math.ceil(truckSize() / 2 / CRATE); n > 0 && avail.length; n--) {
    const p = smartPick(avail, pick);
    got[p] = (got[p] || 0) + 1; pick.have[p] += CRATE;
    if (got[p] >= G.sup[p]) avail.splice(avail.indexOf(p), 1);
  }
  const list = []; for (const p in got) { G.sup[p] -= got[p]; for (let i = 0; i < got[p] * CRATE; i++) list.push(+p); }
  if (!list.length) return;
  G.early += list.length;
  toBox(list); sThud(); boxShow();
}

// ---------- the sloppy start ----------
// A new shop opens on SLOPPY things of its first lines on the floor (at least SLOPPY_MIN of each) in piles of 1 (40%),
// 2 (40%) or 3–4 (20%), never sorted (each line one pile more than it needs); with 6 or more piles the first fill a
// block in a top corner (3 × 3, or 3 × 2 with fewer than 12), its inner ones walled in, and the rest are scattered, each
// on the spot with the fewest piles beside it that keeps a free side for it and everything beside it. All from the
// shop's seed.
const SLOPPY = 24, SLOPPY_MIN = 3;
function starterDelivery() { G.dn++; G.batch++; sloppyFloor(knownProds()); }
function sloppyFloor(lines) {
  if (!lines.length) return;
  const R = rng((G.seed ^ 0x5a17) >>> 0), n = lines.map(() => SLOPPY_MIN), floor = [];
  for (let i = SLOPPY_MIN * lines.length; i < SLOPPY; i++) n[(R() * lines.length) | 0]++;
  lines.forEach((p, i) => {
    const ps = [];
    for (let m = n[i]; m > 0;) { const r = R(), c = Math.min(m, r < 0.2 ? 3 + ((R() * 2) | 0) : r < 0.6 ? 2 : 1); ps.push([p, c]); m -= c; }
    if (ps.length <= Math.ceil(n[i] / UV('stack'))) { const big = ps.reduce((a, q) => q[1] > a[1] ? q : a); const h = big[1] >> 1; big[1] -= h; ps.push([p, h]); }
    floor.push(...ps);
  });
  shuffleBy(R, floor);
  const used = k => G.items[k] !== -1;
  const ch = floor.length >= 12 ? 3 : 2, right = R() < 0.5, block = [];
  R(); // a draw left unused, so every seed lays out the floor it always has
  if (floor.length >= 6) for (let y = 0; y < ch; y++) for (let x = 0; x < 3; x++) block.push(ix(right ? BAY - 1 - x : x, y));
  for (const k of block) if (floor.length && canPlace(k)) { const [p, c] = floor.shift(); setPile(k, p, c); }
  const ks = []; for (let k = 0; k < FN; k++) if (canPlace(k) && !block.includes(k)) ks.push(k);
  shuffleBy(R, ks);
  const blk = new Set(block);
  const near = k => nbrs(k).filter(j => ks.includes(j) && used(j)).length, open = k => nbrs(k).some(j => ks.includes(j) && !used(j));
  for (const [p, c] of floor) {
    let at = -1, best = 9;
    for (const q of ks) {
      if (used(q) || near(q) >= best) continue;
      setPile(q, p, 0); const fine = open(q) && nbrs(q).every(j => !ks.includes(j) || !used(j) || blk.has(j) || open(j)); setPile(q, -1, 0);
      if (fine) { at = q; best = near(q); if (!best) break; }
    }
    if (at < 0) break; setPile(at, p, c);
  }
}
