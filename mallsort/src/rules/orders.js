// ---------- customers and orders ----------
// The counter has 5 spots, min(5, 2 + More orders + tiers) open. Tiers: a counter more from rush 4 and another from
// rush 16; customers in more of a hurry from rush 9 (×0.85 patience) and 19 (×0.75).
const rushNo = () => G.rounds + 1; // the rush that's on, or the next one
const tierCounters = () => (rushNo() >= 4 ? 1 : 0) + (rushNo() >= 16 ? 1 : 0);
const tierPatience = () => rushNo() >= 19 ? 0.75 : rushNo() >= 9 ? 0.85 : 1;
const moreCounters = () => lvl('orders') + tierCounters();
const openN = () => Math.min(5, 2 + moreCounters());

// ---------- how many come ----------
// The ramp: min(10, 3 + ⌊0.6 × rounds⌋) customers a rush, plus a counter's worth for each More orders level and tier.
const custBase = () => Math.min(10, 3 + Math.floor(G.rounds * 0.6)) + moreCounters();
// things a customer takes on average at rush number r
const eItemsAt = r => (1 + (r >= 1 ? 0.45 : 0) + (r >= 4 ? 0.3 : 0)) * (1 + Math.min(6, 2 + ((r / 2) | 0))) / 2;
// Demand follows stock: as a rush opens it wants DEMAND of everything for sale (RS.want). Customers keep coming until
// their asks reach it, never fewer than the ramp's nor more than CUST_MAX times it. Where the ramp's customers would
// fall short, orders grow (RS.om, up to ORDER_GROW) and the rush runs longer (up to RUSH_GROW). An order takes about
// E_REAL of eItemsAt in practice (a line runs short).
const DEMAND = 0.2, ORDER_GROW = 1.5, RUSH_GROW = 1.6, E_REAL = 0.8, CUST_MAX = 3;
const saleCount = () => { let n = 0; for (const [p, m] of Object.entries(forSale())) if (m > 0 && !isFix(+p)) n += m; return n; };
// the rush's want and order size; returns how much longer the rush runs (1: not at all)
function demandPlan() {
  RS.om = 1; RS.asked = 0; RS.want = Math.round(DEMAND * saleCount());
  const base = custBase(), need = RS.want / (E_REAL * eItemsAt(G.rounds)); if (need <= base) return 1;
  RS.om = Math.min(ORDER_GROW, Math.sqrt(need / base));
  return Math.min(RUSH_GROW, Math.sqrt(need / RS.om / base));
}
// the rush's customers as it stands: those come so far, and as many more as the asks still short of the want take at
// the size orders have come in
const custDemand = () => Math.min(CUST_MAX * custBase(), Math.max(custBase(), RS.total + (RS.asked < RS.want
  ? Math.ceil((RS.want - RS.asked) / (RS.total ? RS.asked / RS.total : E_REAL * eItemsAt(G.rounds) * RS.om)) : 0)));
const custN = () => G.phase === 'rush' && RS && RS.want ? custDemand() : custBase();
const orderGrow = () => RS && RS.om > 1 ? RS.om : 1;

// ---------- what's for sale ----------
// everything you have, less what's in ✕ piles
const forSale = () => {
  const av = stockCounts();
  for (let k = 0; k < N; k++) if (holdAt(k) && G.items[k] >= 0) av[G.items[k]] -= G.cnt[k];
  return av;
};
// what the customers at the counter still want, thing by thing (their wild lines counted against the fitting lines with
// the most left, so those stay fillable); the selling charges and the clearance rack leave this much
function promised() {
  const m = {}, wild = [];
  for (const hs of HS) if (hs.cust) for (const o of hs.cust.order) if (o.n > o.got) { if (o.w) wild.push(o); else m[o.p] = (m[o.p] || 0) + o.n - o.got; }
  if (wild.length) {
    const st = stockCounts();
    for (const o of wild) {
      let need = o.n - o.got;
      const ls = Object.keys(st).map(Number).filter(p => fitsWild(o, p)).sort((a, b) => (st[b] - (m[b] || 0)) - (st[a] - (m[a] || 0)));
      for (const p of ls) { if (need <= 0) break; const x = Math.min(need, Math.max(0, st[p] - (m[p] || 0))); if (x) { m[p] = (m[p] || 0) + x; need -= x; } }
    }
  }
  return m;
}

// ---------- wild lines ----------
// A wild line asks for any thing of a color ({w: 'c', v: the color}) or any color of a picture ({w: 'p', v: the
// picture}), only one with WILD_LINES or more lines free to promise; p is -1, gv the lines handed over. Filled all from
// one line it pays WILD_BONUS more.
const WILD_P = 0.2, WILD_LINES = 3, WILD_BONUS = 10;
const fitsWild = (o, p) => p >= 0 && !isFix(p) && (o.w === 'c' ? colOf(p) === o.v : picOf(p) === o.v);
const fits = (o, p) => o.w ? fitsWild(o, p) : o.p === p;
// the colors and pictures a wild line could ask for now, from what's free to promise (av)
function wildKeys(av) {
  const by = new Map();
  for (const id in av) {
    const p = +id; if (!(av[p] > 0) || isFix(p)) continue;
    for (const k of ['c' + colOf(p), 'p' + picOf(p)]) { let a = by.get(k); if (!a) by.set(k, a = []); a.push(p); }
  }
  return [...by].filter(([, ps]) => ps.length >= WILD_LINES).map(([k, ps]) => ({ w: k[0], v: +k.slice(1), ps }));
}
// the line that best fills a wild line: the one that fits with the most in stock
function wildPick(o) { const st = stockCounts(); let best = -1; for (const p of knownProds()) if (fitsWild(o, p) && (best < 0 || (st[p] || 0) > (st[best] || 0))) best = p; return best; }
// a wild line from what's free to promise, none of whose lines are in the order (null: none can be asked for)
function wildLine(av, used, maxN, om) {
  const ks = wildKeys(av).filter(k => !k.ps.some(p => used.has(p))); if (!ks.length) return null;
  const k = wpickBy(ks, k => sum(k.ps, weightOf)), tot = sum(k.ps, p => av[p]);
  return { w: k.w, v: k.v, p: -1, n: Math.min(tot, Math.ceil((1 + ((Math.random() * Math.min(tot, maxN)) | 0)) * om)), got: 0, gv: [] };
}

// ---------- a customer ----------
// {order: [{p, n, got, clr?: a clearance-rack line, val?: its value}], t: how long they've waited, t3: their
// quick-service time, no: their number in the rush}. Orders hold only what's free to promise as they're made.
const maxNow = () => Math.min(6, 2 + ((G.rounds / 2) | 0));
const wantsP = (o, p) => o.got < o.n && fits(o, p);
// the line a thing in hand goes to: a plain line that wants it first, then a wild one
const wantLine = (c, p) => c.order.find(o => !o.w && wantsP(o, p)) || c.order.find(o => o.w && wantsP(o, p));
const nextLine = c => c.order.find(o => o.got < o.n);
const rating = c => c.t <= c.t3 ? 3 : c.t <= 2 * c.t3 ? 2 : 1;
function newCust() {
  const av = forSale(), pr = promised();
  for (const p in pr) av[p] = (av[p] || 0) - pr[p];
  const kn = knownProds().filter(p => av[p] > 0); if (!kn.length) return null;
  const want = 1 + (G.rounds >= 1 && Math.random() < 0.45 ? 1 : 0) + (G.rounds >= 4 && Math.random() < 0.3 ? 1 : 0);
  const order = [], used = new Set(), maxN = maxNow(), om = orderGrow(); let tot = 0;
  const take = p => Math.min(av[p], Math.ceil((1 + ((Math.random() * Math.min(av[p], maxN)) | 0)) * om));
  const wl = Math.random() < WILD_P ? wildLine(av, used, maxN, om) : null;
  for (let i = wl ? 1 : 0; i < want; i++) {
    const p = wpickBy(kn.filter(q => !used.has(q) && !(wl && fitsWild(wl, q))), weightOf); if (p == null) break; used.add(p);
    const n = take(p); order.push({ p, n, got: 0 }); tot += n;
  }
  if (wl) { order.push(wl); tot += wl.n; }
  tot += seaAddOn(order, av);
  // a clearance-rack line: 2–4 of it (Bargain hunters 2: 3–5), at the rack's price for that many
  const rk = rackStock(av).filter(([p]) => !order.some(o => o.p === p));
  if (rk.length && Math.random() < (lvl('bargain') ? 0.9 : 0.55)) {
    const [p, m] = rnd(rk), n = Math.min(m, (lvl('bargain') >= 2 ? 3 : 2) + ((Math.random() * 3) | 0));
    order.push({ p, n, got: 0, clr: true, val: rackVal(p, n) }); tot += n;
  }
  return { order, t: 0, t3: (10 + 4 * tot + 4 * order.length) * UV('patience') };
}

// ---------- serving ----------
// A tap on an order: everything in your hands it still wants goes over, wherever it is in your hands and whichever
// line it fills; the rest stays, in order. False when nothing you hold is wanted (the row shakes).
function serveAt(h) {
  if (ovOpen()) return true;
  const hs = HS[h]; if (!hs || !hs.open) return true;
  const c = hs.cust; if (!c) return false;
  let moved = 0, clr = 0;
  const hr = handRects(), fr = [], fp = [];
  for (let i = 0; i < G.hand.length;) {
    const p = G.hand[i], o = wantLine(c, p);
    if (!o) { i++; continue; }
    fr.push(hr[i + moved]); fp.push(p);
    G.hand.splice(i, 1); o.got++; moved++; if (o.clr) clr++; if (o.w) o.gv.push(p);
  }
  if (moved) { sold(moved - clr); fxGive(fr, fp, rectOf(rowOf(h))); hintPoke(); }
  if (!nextLine(c)) { complete(h); return true; }
  if (moved) { sGive(moved); return true; }
  sErr(); return false;
}
// a customer gone: served ('ok') or short ('bad'); the spot's next one comes after cd s
const custGone = (hs, cd, kind) => { if (kind) fxRowOut(rowOf(HS.indexOf(hs)), kind); hs.cust = null; hs.cd = cd; };
// a customer with everything: the sale, the stars for speed and the bonuses
function complete(h) {
  const hs = HS[h], c = hs.cust, st = rating(c), hh = timedOn('happy') ? 2 : 1, s0 = G.stars, row = rowOf(h);
  for (const o of c.order) {
    if (o.clr) { earn('rack', o.val * hh); lineEarn(o.p, o.val * hh); continue; }
    if (o.w) {
      earn('sales', sum(o.gv, priceOf) * hh); for (const q of o.gv) lineEarn(q, priceOf(q) * hh);
      if (o.got >= o.n && new Set(o.gv).size === 1) earn('wild', WILD_BONUS);
      continue;
    }
    earn('sales', o.got * priceOf(o.p) * hh); lineEarn(o.p, o.got * priceOf(o.p) * hh);
  }
  earn('speed', st); RS.served++; if (st === 3) RS.perfect++;
  feel('served', st, row);
  RS.pst = st === 3 ? (RS.pst || 0) + 1 : 0;
  if (st === 3 && sum(c.order, o => o.got) >= GIFT_MIN) earn('gift', lvl('gift'));
  if (lunchNow()) earn('lunch', lvl('lunch'));
  if (st === 3) { earn('tip', lvl('tip')); if (lvl('combo')) { earn('combo', Math.min(RS.combo || 0, COMBO_MAX[lvl('combo')])); RS.combo = (RS.combo || 0) + 1; } }
  else RS.combo = 0;
  fxStars(G.stars - s0, row || $('#hand'));
  custGone(hs, 1.5 + Math.random() * 2.5, 'ok'); sChime();
}

// ---------- running short ----------
// Four times a second in a rush: a line someone still wants that stock can no longer cover (the rack sold it, it was
// cleared) shrinks to what's left; a customer left with nothing more to get completes (with anything got) or leaves.
function shortCheck() {
  if (G.phase !== 'rush') return;
  const st = stockCounts();
  HS.forEach((hs, h) => {
    const c = hs.cust; if (!c) return;
    let dropped = 0;
    for (const o of c.order) {
      const left = o.n - o.got; if (left <= 0) continue;
      const short = left - (o.w ? sum(Object.keys(st).map(Number).filter(p => fitsWild(o, p)), p => st[p]) : st[o.p] || 0); if (short <= 0) continue;
      o.n -= short; dropped += short; if (o.clr) o.val = rackVal(o.p, o.n);
    }
    if (!dropped) return;
    c.order = c.order.filter(o => o.n > 0);
    if (!c.order.some(o => o.got < o.n)) { if (c.order.some(o => o.got)) complete(h); else custGone(hs, 1.5 + Math.random() * 2, 'bad'); }
  });
}
