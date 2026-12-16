// ---------- charges: what acts at once when bought ----------
// Each returns false when there's nothing for it to do (the buy then shakes and costs nothing). What they sell is
// cleared: the next truck doesn't bring it back.
const CHARGE = {
  // everything on the clearance rack sells at once, each pile at the rack's price
  flash: () => {
    let n = 0, v = 0; const src = [];
    for (const k of RACKK) if (G.items[k] >= 0) { const x = rackVal(G.items[k], G.cnt[k]); n += G.cnt[k]; v += x; lineEarn(G.items[k], x); src.push([spotBox(k), x]); fxRise(k, G.items[k]); clearSpot(k); POP.set(k, 0); }
    if (!n) return false;
    G.stars += v; G.life += v; gainXP(v);
    fxStarsFrom(src);
  },
  freeze: () => { G.freezeT = 15; },
  sweep: () => { if (!sweep()) return false; },
  night: () => { if (nightCrew() === false) return false; },
  // up to 6 things the counter still wants for its plain and wild lines, free, into the box
  rushdel: () => {
    const list = [];
    for (const h of HS) if (h.cust) for (const o of h.cust.order) if (!o.clr) { const p = o.w ? wildPick(o) : o.p; if (p >= 0) for (let i = o.got; i < o.n && list.length < 6; i++) list.push(p); }
    if (!list.length) return false;
    toBox(list); sThud(); boxShow();
  },
  clearout: () => { if (!clearout()) return false; },
  happy: () => startTimed('happy'),
};
function chargeDo(id) { return CHARGE[id](); }

// Clearout: the three lines you have most of on the floor (✕ piles not counted) sell at half price, from the floor's
// piles (the rack's included, last spot first), never ✕ piles and never below what the counter is waiting for.
// Returns how many sold.
function clearout() {
  const st = {}, keep = promised(); for (let k = 0; k < N; k++) if (G.items[k] >= 0 && !isFix(G.items[k]) && !holdAt(k)) st[G.items[k]] = (st[G.items[k]] || 0) + G.cnt[k];
  const top = Object.entries(st).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([p]) => +p); let n = 0, v = 0; const src = [];
  for (let k = N - 1; k >= 0; k--) if (top.includes(G.items[k]) && !holdAt(k)) {
    const p = G.items[k], x = Math.min(G.cnt[k], Math.max(0, st[p] - (keep[p] || 0))); if (!x) continue;
    st[p] -= x; n += x; v += x * halfPrice(p); lineEarn(p, x * halfPrice(p)); src.push([spotBox(k), x * halfPrice(p)]); fxRise(k, p);
    if (G.cnt[k] <= x) { clearSpot(k); POP.set(k, 0); } else setCnt(k, G.cnt[k] - x);
  }
  if (v) earnFrom('sales', v, src);
  return n;
}
// Fire sale: every floor pile over 4 sells its extra at half price, never from ✕ piles, never below what the counter is
// waiting for
function fireSale() {
  let v = 0; const st = stockCounts(), keep = promised(), src = [];
  for (let k = 0; k < N; k++) if (G.items[k] >= 0 && !isFix(G.items[k]) && G.cnt[k] > 4 && !holdAt(k)) {
    const p = G.items[k], x = Math.min(G.cnt[k] - 4, Math.max(0, st[p] - (keep[p] || 0))); if (!x) continue;
    st[p] -= x; v += x * halfPrice(p); lineEarn(p, x * halfPrice(p)); src.push([spotBox(k), x * halfPrice(p)]); fxRise(k, p); setCnt(k, G.cnt[k] - x); POP.set(k, 0.12);
  }
  if (v) earnFrom('sales', v, src);
}

// ---------- Sweep ----------
// Every line on the storage floor not gathered the way the tidy score counts it (its piles all touching, at most one
// part-full) is gathered into full piles round its home pile (one on a rack or table, a beacon's or a ✕ pile; else its
// biggest cluster's heart), as far as there's room, the robots' way of placing. A line it can't place stays as it was.
// Returns how many lines it gathered.
function lineSpots() {
  const by = new Map();
  for (let k = 0; k < FN; k++) { const v = G.items[k]; if (v >= 0 && !isFix(v)) { let a = by.get(v); if (!a) by.set(v, a = []); a.push(k); } }
  return by;
}
const gathered = ks => { const all = new Set(ks); return ks.filter(k => G.cnt[k] < capAt(k)).length <= 1 && flood([ks[0]], j => all.has(j)).size === ks.length; };
function sweepable() {
  for (const ks of lineSpots().values()) if (ks.length >= 2 && ks.some(k => !applied(k) && !keepPut(k)) && !gathered(ks)) return true;
  return false;
}
function sweep() {
  let moved = 0;
  for (const [v, ks] of lineSpots()) {
    if (ks.length < 2 || gathered(ks)) continue;
    const fixed = ks.filter(k => applied(k) || keepPut(k)), loose = ks.filter(k => !applied(k) && !keepPut(k));
    const home = fixed[0] ?? clusters().get(v).home;
    const was = ks.map(k => [k, G.cnt[k], G.yt[k]]), sig = ks.map(k => k + ':' + G.cnt[k]).join(), y = ks.some(k => G.yt[k]);
    let n = 0; for (const k of loose) if (k !== home) { n += G.cnt[k]; clearSpot(k); }
    const left = putNear(home, v, n, 99, null, false, y);
    if (left) {
      for (let k = 0; k < FN; k++) if (G.items[k] === v && !applied(k) && !keepPut(k)) clearSpot(k);
      for (const [k, c, t] of was) { setPile(k, v, c); G.yt[k] = t; }
      continue;
    }
    const now = []; for (let k = 0; k < FN; k++) if (G.items[k] === v) now.push(k + ':' + G.cnt[k]);
    if (now.join() !== sig) { moved++; for (let k = 0; k < FN; k++) if (G.items[k] === v) POP.set(k, 0.12); }
  }
  return moved;
}
