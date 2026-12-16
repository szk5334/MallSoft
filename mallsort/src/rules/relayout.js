// ---------- laying the floor out again: the Night Crew, Repack a bay, Rehome a color ----------
const ncDay = () => Math.floor(G.rounds / 3);
// a line's place in rainbow order: its color, then its picture
const rainbowKey = p => { const d = dec(p); return d ? keyOf(d.b, d.g) : 1e9; };
// aisle columns: the 2nd of every 3, counted from the layout's left edge (pile · aisle · pile · pile · aisle · pile …)
const ncAisle = c => c % 3 === 1;
// the spots the last layout squeezed piles into, past the aisles (for the tests)
let ncSq = [];

// ---------- the Night Crew ----------
// Between rushes the robots lay the whole floor out again from the ground up, the box's things too (ncLay). That day's
// tidy floor pays nothing (G.ncDay): its live stars come off. The lights go down and the new floor fades in.
function nightCrew() {
  if (G.phase === 'rush' || G.phase === 'sum') return false;
  ncLay(0, W, true);
  G.ncDay = ncDay(); G.stars -= G.tidy.live; G.tidy.live = 0;
  fxNight();
}
const ncQuiet = () => G.ncDay != null && G.ncDay === ncDay();
// The layout over columns x0 … x1 − 1. What stays put: robot squares, unload squares, the clearance rack. Everything else
// comes up (all: the box's things too; tiles on the floor go back in the box), then, counting columns from x0:
// 1. shelf racks along the back row (not on aisles), each with one of the lines you have most of;
// 2. display tables on row 1 in front: a set table keeps its line and is dressed full; one not set yet gets the crew's
//    pick (ncPicks); a new table stays empty; racks and tables with no room go back in the box as tiles;
// 3. the ✕ lines in full piles, in rainbow order, packed into whole columns from the far right, still ✕;
// 4. the main floor: the first column, then each pair after an aisle, walked row by row in a snake, a spot used only
//    where it keeps a free side; too many lines and the least popular wait out; the rest in rainbow order, full piles,
//    one part-full at a line's end; a beacon at each color's head (one to a picture; a bay only where its color and
//    picture have none elsewhere);
// 5. the rest squeezed in, most popular first, each pile on the free spot walling in the fewest piles (beside its line,
//    else its color), within the robots' wall budget;
// 6. what's left back in the box, in piles of up to BOX_CAP, yellow tickets kept.
function ncLay(x0, x1, all) {
  const stack = UV('stack'), rcap = rackCap(), fixedSpot = k => botSq(k) || !!G.uld[k];
  const inX = k => k < FN && kx(k) >= x0 && kx(k) < x1, KS = []; for (let k = 0; k < FN; k++) if (inX(k)) KS.push(k);
  const pool = {}, xpool = {}, yl = new Set(), tbls = [], tiles = []; let racks = 0;
  const add = (o, p, n) => { o[p] = (o[p] || 0) + n; };
  for (const k of KS) {
    if (fixedSpot(k)) continue;
    const v = G.items[k];
    if (v >= 0) { if (isFix(v)) tiles.push([v, G.cnt[k]]); else { add(holdAt(k) ? xpool : pool, v, G.cnt[k]); if (G.yt[k]) yl.add(v); } }
    if (G.shelf[k]) racks++;
    if (tblAt(k)) tbls.push({ w: G.tbl[k], l: tblLock(k) });
    clearSpot(k); G.shelf[k] = 0; G.tbl[k] = -1; G.tblL[k] = -1; G.hid[k] = -1;
  }
  // a line marked ✕ anywhere goes to the ✕ section entire
  for (const p in xpool) if (pool[p]) { xpool[p] += pool[p]; delete pool[p]; }
  if (all) {
    const box = [];
    for (const b of G.box) { if (b[1] <= 0) continue; if (isFix(b[0])) box.push(b); else { add(pool, b[0], b[1]); if (b[2]) yl.add(b[0]); } }
    G.box = box;
  }
  for (const [v, n] of tiles) G.box.push([v, n]);
  tblLockSync();
  const used = new Set(), put = (k, p, n) => { setPile(k, p, n); if (yl.has(p)) G.yt[k] = 1; used.add(k); };
  const take = (o, p, n) => { const m = Math.min(n, o[p] || 0); o[p] -= m; if (!o[p]) delete o[p]; return m; };
  // 1–2. racks along the back row, tables in front
  const row = y => { const o = []; for (let x = x0; x < x1; x++) { const k = ix(x, y); if (!ncAisle(x - x0) && !fixedSpot(k)) o.push(k); } return o; };
  const rk = row(0).slice(0, racks), tk = row(1).slice(0, tbls.length);
  rk.forEach(k => { G.shelf[k] = 1; used.add(k); });
  tbls.slice(0, tk.length).forEach((t, i) => { const k = tk[i]; G.tbl[k] = t.w; G.tblL[k] = t.l; used.add(k); });
  for (let i = rk.length; i < racks; i++) G.box.push([RACK_T, 1]);
  for (let i = tk.length; i < tbls.length; i++) G.box.push([TBL_T, 1]);
  tblLockSync();
  for (const k of tk) { const l = tblLock(k); if (l >= 0) { const n = take(pool, l, stack); if (n) put(k, l, n); } }
  for (const [k, p] of ncPicks(tk.filter(k => G.tbl[k] === TBL_FIT && tblLock(k) < 0), pool, stack)) { G.tblL[k] = p; tblLockSync(); put(k, p, take(pool, p, stack)); }
  const most = Object.keys(pool).map(Number).sort((a, b) => pool[b] - pool[a] || rainbowKey(a) - rainbowKey(b));
  rk.forEach((k, i) => { const p = most[i]; if (p != null && pool[p] > 0) put(k, p, take(pool, p, rcap)); });
  // 3. the ✕ section
  const xs = []; for (const p of Object.keys(xpool).map(Number).sort((a, b) => rainbowKey(a) - rainbowKey(b))) for (let n = xpool[p]; n > 0;) { const m = Math.min(stack, n); xs.push([p, m]); n -= m; }
  const xr = [], xcols = new Set();
  for (let x = x1 - 1; x >= x0 && xr.length < xs.length; x--) { xcols.add(x); for (let y = 0; y < FH; y++) { const k = ix(x, y); if (!fixedSpot(k) && !used.has(k)) xr.push(k); } }
  xr.sort((a, b) => kx(a) - kx(b) || ky(a) - ky(b));
  xs.forEach(([p, m], i) => { const k = xr[i]; if (k == null) { G.box.push([p, m]); return; } put(k, p, m); G.hold[k] = 1; });
  // 4. the main floor
  const aisleK = k => k >= 0 && k < FN && inX(k) && ncAisle(kx(k) - x0) && !xcols.has(kx(k)) && !fixedSpot(k) && !used.has(k);
  const sideOK = k => ky(k) === FH - 1 || [-1, 1].some(d => { const x = kx(k) + d; return x >= x0 && x < x1 && aisleK(ix(x, ky(k))); });
  const spots = [], groups = [[x0]]; for (let c = x0 + 2; c < x1; c += 3) groups.push([c, c + 1]);
  for (const cs of groups) for (let y = 0; y < FH; y++) for (const x of (y % 2 ? cs.slice().reverse() : cs)) {
    if (x >= x1 || xcols.has(x)) continue; const k = ix(x, y);
    if (!fixedSpot(k) && !used.has(k) && sideOK(k)) spots.push(k);
  }
  const piles = p => Math.ceil(pool[p] / stack);
  let lines = Object.keys(pool).map(Number).filter(p => pool[p] > 0);
  const byPop = lines.slice().sort((a, b) => weightOf(a) - weightOf(b) || pool[a] - pool[b]);
  let need = sum(lines, piles); const out = new Set();
  for (const p of byPop) { if (need <= spots.length) break; need -= piles(p); out.add(p); }
  lines = lines.filter(p => !out.has(p)).sort((a, b) => rainbowKey(a) - rainbowKey(b));
  let si = 0; const colHead = new Map(), picB = new Set();
  for (const p of lines) {
    let n = pool[p];
    while (n > 0 && si < spots.length) {
      const m = Math.min(stack, n), k = spots[si++]; put(k, p, m); n -= m;
      const d = dec(p); if (!colHead.has(d.b) && !picB.has(d.g)) { colHead.set(d.b, k); picB.add(d.g); }
    }
    pool[p] = n;
  }
  // 5. squeezed in
  let left = wallRoom(); ncSq = [];
  const rest = Object.keys(pool).map(Number).filter(p => pool[p] > 0).sort((a, b) => weightOf(b) - weightOf(a) || rainbowKey(a) - rainbowKey(b));
  for (const p of rest) {
    const d = dec(p);
    while (pool[p] > 0) {
      let best = -1, bs = 1e9;
      for (const k of KS) {
        if (!free(k) || G.shelf[k] || xcols.has(kx(k))) continue;
        const w = wallsAdded(k); if (w > left) continue;
        const nb = nbrs(k), s = w + (nb.some(j => G.items[j] === p) ? 0 : nb.some(j => G.items[j] >= 0 && !isFix(G.items[j]) && dec(G.items[j]).b === d.b) ? 0.4 : 0.8);
        if (s < bs) { bs = s; best = k; }
      }
      if (best < 0) break;
      const m = Math.min(stack, pool[p]); left -= wallsAdded(best); put(best, p, m); pool[p] -= m; ncSq.push(best);
    }
  }
  const bm = bcnMaps();
  for (const k of colHead.values()) if (all || (bm.col[colOf(G.items[k])] == null && bm.pic[picOf(G.items[k])] == null)) G.bcn[k] = 1;
  // 6. back in the box
  for (const p in pool) for (let n = pool[p]; n > 0;) { const m = Math.min(BOX_CAP, n); G.box.push(yl.has(+p) ? [+p, m, 1] : [+p, m]); n -= m; }
  tblLockScan(); resetBots(); floorDirty(); panelDirty(); TD.poke = true;
}
// the crew's picks for tables not set yet, [spot, line]: lines on hand that fit the season, not another table's, ranked
// by enough to dress it full, then weight, then how many on hand, then a color and picture new among the picks
function ncPicks(ks, pool, stack) {
  if (!ks.length) return [];
  const taken = new Set(G.tblL.filter(l => l >= 0)), cand = Object.keys(pool).map(Number).filter(p => pool[p] > 0 && !taken.has(p) && tblFits(TBL_FIT, p));
  const out = [], cols = new Set(), pics = new Set();
  for (const k of ks) {
    let best = null, bs = null;
    for (const p of cand) {
      if (out.some(o => o[1] === p)) continue;
      const d = dec(p), s = [pool[p] >= stack ? 1 : 0, weightOf(p), pool[p], (cols.has(d.b) ? 0 : 1) + (pics.has(d.g) ? 0 : 1)];
      if (!bs || s[0] > bs[0] || (s[0] === bs[0] && (s[1] > bs[1] + 1e-9 || (Math.abs(s[1] - bs[1]) <= 1e-9 && (s[2] > bs[2] || (s[2] === bs[2] && s[3] > bs[3])))))) { best = p; bs = s; }
    }
    if (best == null) break;
    out.push([k, best]); const d = dec(best); cols.add(d.b); pics.add(d.g);
  }
  return out;
}

// ---------- Repack a bay ----------
// The Night Crew's layout on one bay, from its own things (the box stays as it is); its piles pop. Between rushes.
function repackBay(b) {
  if (G.phase === 'rush' || G.phase === 'sum') return false;
  const x0 = b * BAY, x1 = Math.min(W, x0 + BAY); let any = false;
  for (let x = x0; x < x1; x++) for (let y = 0; y < FH; y++) { const v = G.items[ix(x, y)]; if (v >= 0 && !isFix(v)) any = true; }
  if (!any) return false;
  ncLay(x0, x1, false);
  for (let x = x0; x < x1; x++) for (let y = 0; y < FH; y++) POP.set(ix(x, y), 0);
  return true;
}

// ---------- Rehome a color ----------
// The tapped pile stays and its color's loose piles come together in one block growing out from it, spot by spot
// through the spots nearest it: a pile of the color in the way stays, another pile swaps places with one coming in, an
// empty spot is used only where a pile there keeps every pile round it in reach; the color's piles on racks and tables
// and ✕ piles join where they touch it. Its line comes first, then the rest by picture.
const rehLoose = k => k < FN && G.items[k] >= 0 && !isFix(G.items[k]) && !applied(k) && !holdAt(k);
// a color with piles apart, any of which could move
function rehomeable() {
  const by = new Map();
  for (let k = 0; k < FN; k++) { const v = G.items[k]; if (v >= 0 && !isFix(v)) { const b = colOf(v); let a = by.get(b); if (!a) by.set(b, a = []); a.push(k); } }
  for (const ks of by.values()) { if (ks.length < 2 || !ks.some(rehLoose)) continue; const all = new Set(ks); if (flood([ks[0]], j => all.has(j)).size !== ks.length) return true; }
  return false;
}
// the plan for the color of the pile at k0: [from, to] for each pile that moves (a swapped pile's too)
function rehomePlan(k0) {
  const v0 = G.items[k0], c = colOf(v0), mine = k => G.items[k] >= 0 && !isFix(G.items[k]) && colOf(G.items[k]) === c;
  const loose = []; for (let k = 0; k < FN; k++) if (k !== k0 && mine(k) && rehLoose(k)) loose.push(k);
  if (!loose.length) return [];
  // what a spot costs the block: 0 the color's loose pile, 1 a pile to swap, 2 an empty spot, -1 never, 9 the
  // color's fixed pile (joins free)
  const rank = k => {
    if (k >= FN || botSq(k) || G.uld[k]) return -1;
    if (mine(k)) return rehLoose(k) ? 0 : 9;
    if (G.items[k] === -1) return applied(k) || !keepsOpen(k) ? -1 : 2;
    return isFix(G.items[k]) || applied(k) || keepPut(k) ? -1 : 1;
  };
  const block = new Set([k0]), slots = [], want = loose.length, near = k => Math.abs(kx(k) - kx(k0)) + Math.abs(ky(k) - ky(k0));
  while (slots.length < want) {
    let best = -1, bs = Infinity;
    for (const b of block) for (const j of nbrs(b)) {
      if (block.has(j)) continue; const r = rank(j); if (r < 0) continue;
      const s = r === 9 ? -1 : near(j) + r * 0.6; if (s < bs) { bs = s; best = j; }
    }
    if (best < 0) break;
    block.add(best); if (rank(best) !== 9) slots.push(best);
  }
  const stay = new Set(slots.filter(k => mine(k))), open = slots.filter(k => !mine(k));
  const come = loose.filter(k => !stay.has(k)).sort((a, b) => (G.items[a] !== v0) - (G.items[b] !== v0) || picOf(G.items[a]) - picOf(G.items[b]) || G.items[a] - G.items[b] || near(a) - near(b));
  const moves = [];
  for (let i = 0; i < Math.min(come.length, open.length); i++) { moves.push([come[i], open[i]]); if (G.items[open[i]] >= 0) moves.push([open[i], come[i]]); }
  return moves;
}
// every pile in the plan moves at once, gliding, with its count, beacon and yellow ticket; a plan that would leave more
// walled in than before and more than the wall budget is put back. Returns the moves (none: nothing done).
function rehome(k0) {
  const moves = rehomePlan(k0); if (!moves.length) return [];
  const F = ['items', 'cnt', 'bcn', 'yt'], was = moves.map(([a]) => F.map(f => G[f][a])), w0 = walledN();
  const lay = (to, i) => F.forEach((f, j) => { G[f][to] = was[i][j]; });
  moves.forEach(([a]) => clearSpot(a));
  moves.forEach(([, b], i) => lay(b, i));
  if (walledN() > Math.max(w0, wallCap())) { moves.forEach(([, b]) => clearSpot(b)); moves.forEach(([a], i) => lay(a, i)); return []; }
  for (const [a, b] of moves) { fxGlide(a, b, G.items[b]); tidyMoved(G.items[b]); }
  floorDirty(); return moves;
}
// their prices: REH_BASE and RP_BASE, × REH_UP for each used today
const REH_BASE = 40, RP_BASE = 30, REH_UP = 1.5;
const rehToday = () => G.rehD === ncDay() ? G.rehN : 0;
const rehCost = () => REH_BASE * Math.pow(REH_UP, rehToday());
const rpToday = () => G.rpD === ncDay() ? G.rpN : 0;
const rpCost = () => RP_BASE * Math.pow(REH_UP, rpToday());
