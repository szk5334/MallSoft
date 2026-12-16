// ---------- Clink, who tidies ----------
// Clink works in a put-away and on a day off, never in a rush. He rearranges the storage floor for the tidy score:
// moving a whole pile to an empty spot, topping up another pile of its line with it, swapping two piles, splitting a
// shelf rack's pile into full ones, or moving a whole line at once (all its piles, together). What he may do and what
// he counts grow with his level (CL_LV). He tends the tables first; at level 5 he shoves shelf racks to their beacons.
// He never touches the clearance rack, a robot's square, a tile, a beacon's pile, a ✕ pile, a table's held pile or a
// pile another robot is after, and nothing goes on a table but its line. Each move is scored by what it does to the
// floor's worth (clWorth: his tidy points) and how well it gathers the floor (clinkGather), less a little for the walk;
// he makes a move only if it raises one without lowering the worth, so he never undoes his own work and always comes to
// rest. He never drops or mixes anything up. His brain B3 holds the move under way.
const B3 = brain();
const clinkSq = () => ix(0, FH - 1);
// What he knows, by level (sp: spots a second): 1 only merges a line's part-full piles into full ones (merge); 2 gathers
// a line: moves piles and whole lines beside their own (reloc), tends the tables (tbl), and counts nothing but a line's
// own piles together (line); 3 gathers colors: colors and pictures count too, whole colors among them, toward the
// beacons (bcn), swapping piles (swap); 4 lays each bay's colors out in rainbow order where he can (rb); 5 moves racks.
const CL_LV = [null, { sp: 0.8, merge: true, line: true }, { sp: 1.1, reloc: true, tbl: true, line: true }, { sp: 1.6, swap: true, reloc: true, tbl: true, bcn: true },
  { sp: 2.4, swap: true, reloc: true, tbl: true, bcn: true, rb: true }, { sp: 2.4, swap: true, reloc: true, tbl: true, bcn: true, rb: true, rack: true }];
const clinkLvOf = b => { const l = robotLvl(b); return l ? CL_LV[Math.min(l, CL_LV.length - 1)] : null; };
// what the Clink thinking now knows (CLV, set while he plans and steps; asked at any other time, the beacons count)
let CLV = null;
const CL_FULL = { bcn: true };
const clv = () => CLV || CL_FULL;
function asClink(L, f) { const was = CLV; CLV = L; try { return f(); } finally { CLV = was; } }
// the worth he works toward: the tidy score (tidyWorth), or, gathering lines alone, only its sorted lines
const clWorth = () => clv().line ? tidyLook().sorted.size * TIDY_POINTS.sorted : tidyWorth();
function hireClink() {
  if (G.bot3) return;
  G.bot3 = { x: 0.5, y: 5.5, carry: [], yt: {}, made: {}, on: true, sq: clinkSq(), clink: true }; Object.assign(B3, { mode: 'idle', scan: 1, path: [] });
  clearSquare(clinkSq());
}
// where Clink may put things: the storage floor, never a robot's square, a table only its line
const clinkOK = (j, v) => !RACKM[j] && !botSq(j) && tblOk(j, v);
// How well the floor is gathered: each touching pair of piles (the same line 6; knowing colors, the same color 3, the
// same picture 2), less 8 a pile, 3 for each part-full pile a line has beyond one and 6 for each pile walled in, and
// the beacons' pull (bcnGather). Rainbow (rbW): two piles side by side in a bay, the left one's color before the right
// one's 1, after it −1.
const pairW = (a, b) => a === b ? 6 : clv().line ? 0 : (colOf(a) === colOf(b) ? 3 : 0) + (picOf(a) >= 0 && picOf(a) === picOf(b) ? 2 : 0);
const rbW = (a, b) => { const x = colOf(a), y = colOf(b); return x === y ? 0 : x < y ? 1 : -1; };
// a pair across: the pair's weight, and, from Rainbow, its order within a bay (k the left spot)
const pairX = (k, a, b) => pairW(a, b) + (clv().rb && (k % W) % BAY < BAY - 1 ? rbW(a, b) : 0);
// what a spot counts as for gathering: its pile's line (not on the rack), else nothing
const gatherAs = k => { const v = G.items[k]; return v >= 0 && !isFix(v) && !RACKM[k] ? v : -1; };
function clinkGather() {
  let a = 0; const part = {};
  for (let k = 0; k < N; k++) {
    const v = gatherAs(k); if (v < 0) continue;
    a -= 8; if (G.cnt[k] < capAt(k)) part[v] = (part[v] || 0) + 1;
    if (k % W < W - 1) { const u = gatherAs(k + 1); if (u >= 0) a += pairX(k, v, u); }
    if (k + W < FN) { const u = gatherAs(k + W); if (u >= 0) a += pairW(v, u); }
  }
  for (const v in part) a -= 3 * (part[v] - 1);
  a -= 6 * walledN();
  return a + (clv().bcn ? bcnGather() : 0);
}
// clinkGather's terms at and around the spots in C, the rest of the floor as it is: the piles there, their pairs, the
// walled-in things on and beside them, and the pull toward the beacons (m: bcnMaps()). Every term is a whole or half
// number, so the gathering after a change to those spots alone comes out exactly as clinkGather would count it: the
// gathering before, plus what these terms come to after less what they came to before (nearBefore), plus the change in
// the part-full piles' cost. A search scores thousands of moves this way instead of counting the whole floor for each.
const pairAt = (a, b) => { const u = gatherAs(a), v = gatherAs(b); return u >= 0 && v >= 0 ? (b === a + 1 ? pairX(a, u, v) : pairW(u, v)) : 0; };
const pullAt = (k, m) => {
  if (!G.bcn || !clv().bcn) return 0;
  const v = G.items[k]; if (v < 0 || isFix(v) || G.bcn[k]) return 0;
  const c = m.col[colOf(v)]; if (c != null) return -cheb(k, c);
  const p = m.pic[picOf(v)]; return p != null ? -cheb(k, p) / 2 : 0;
};
let nearT = new Int32Array(0), nearN = 0; // the spots already counted for walls, by the count they were counted in
function gatherNear(C, m) {
  if (nearT.length !== N) nearT = new Int32Array(N); const t = ++nearN;
  let a = 0;
  const wall = x => { if (nearT[x] === t) return; nearT[x] = t; if (has(x) && !reach(x)) a -= 6; };
  for (const k of C) {
    if (gatherAs(k) >= 0) a -= 8;
    if (k < FN) {
      const x = k % W;
      // each pair once: right and down always, left and up unless that spot is in C too (it counts the pair)
      if (x < W - 1) a += pairAt(k, k + 1);
      if (x > 0 && !C.includes(k - 1)) a += pairAt(k - 1, k);
      if (k + W < FN) a += pairAt(k, k + W);
      if (k >= W && !C.includes(k - W)) a += pairAt(k - W, k);
      a += pullAt(k, m);
    }
    wall(k); for (const j of nbrs(k)) wall(j);
  }
  return a;
}
// The floor's terms before a search, spot by spot, worked out once: its pile and pull (own), its pairs to the right and
// below, whether it's walled in, and the thing it counts as a part-full pile of (-1: none); and the part-full piles of
// each thing on the whole floor (P).
function gatherBase(m) {
  const B = { own: new Float64Array(N), right: new Int16Array(N), down: new Int16Array(N), wall: new Int8Array(N), part: new Int32Array(N), P: new Map() };
  for (let k = 0; k < N; k++) {
    const v = gatherAs(k);
    B.own[k] = (v >= 0 ? -8 : 0) + (k < FN ? pullAt(k, m) : 0);
    B.right[k] = k < FN && k % W < W - 1 ? pairAt(k, k + 1) : 0;
    B.down[k] = k + W < FN ? pairAt(k, k + W) : 0;
    B.wall[k] = has(k) && !reach(k) ? 1 : 0;
    B.part[k] = v >= 0 && G.cnt[k] < capAt(k) ? v : -1;
    if (B.part[k] >= 0) B.P.set(v, (B.P.get(v) || 0) + 1);
  }
  return B;
}
// gatherNear's count on the floor before, from the spots' terms
function nearBefore(C, B) {
  if (nearT.length !== N) nearT = new Int32Array(N); const t = ++nearN;
  let a = 0;
  for (const k of C) {
    a += B.own[k] + B.right[k] + B.down[k];
    if (k < FN) { const x = k % W; if (x > 0 && !C.includes(k - 1)) a += B.right[k - 1]; if (k >= W && !C.includes(k - W)) a += B.down[k - W]; }
    if (nearT[k] !== t) { nearT[k] = t; a -= 6 * B.wall[k]; }
    for (const j of nbrs(k)) if (nearT[j] !== t) { nearT[j] = t; a -= 6 * B.wall[j]; }
  }
  return a;
}
const partCost = n => n > 0 ? -3 * (n - 1) : 0;
// the gathering with a change to the spots in C, made by make(f) (which makes the change, measures f() and takes it back);
// a0, B: the gathering and gatherBase() before
function gatherWith(C, make, a0, B, m) {
  const b = nearBefore(C, B), pv = [], pc = []; // the things whose part-full piles on C change, and by how many
  const bump = (v, n) => { const i = pv.indexOf(v); if (i < 0) { pv.push(v); pc.push(n); } else pc[i] += n; };
  for (const k of C) if (B.part[k] >= 0) bump(B.part[k], -1);
  return make(() => {
    let d = gatherNear(C, m) - b;
    for (const k of C) { const v = gatherAs(k); if (v >= 0 && G.cnt[k] < capAt(k)) bump(v, 1); }
    for (let i = 0; i < pv.length; i++) { const n0 = B.P.get(pv[i]) || 0; d += partCost(n0 + pc[i]) - partCost(n0); }
    return a0 + d;
  });
}
const planSpots = p => { const C = []; for (const m of p) { if (!C.includes(m.k)) C.push(m.k); if (!C.includes(m.j)) C.push(m.j); } return C; };
// moves tried on the floor, one after another, and taken back: f() is measured with them made
function tryMoves(ms, f) {
  const was = [];
  for (const m of ms) {
    was.push([m.k, G.items[m.k], G.cnt[m.k]], [m.j, G.items[m.j], G.cnt[m.j]]);
    const nk = G.cnt[m.k], nj = G.cnt[m.j];
    if (m.kind === 'move') { G.items[m.j] = m.v; G.cnt[m.j] = nk; clearSpot(m.k); }
    else if (m.kind === 'merge') { G.cnt[m.j] += m.n; G.cnt[m.k] -= m.n; if (!G.cnt[m.k]) clearSpot(m.k); }
    else if (m.kind === 'part') { G.items[m.j] = m.v; G.cnt[m.j] = m.n; G.cnt[m.k] -= m.n; if (!G.cnt[m.k]) clearSpot(m.k); }
    else { G.items[m.j] = m.v; G.cnt[m.j] = nk; G.items[m.k] = m.w; G.cnt[m.k] = nj; }
  }
  const r = f();
  for (let i = was.length - 1; i >= 0; i--) { const [q, v, c] = was[i]; G.items[q] = v; G.cnt[q] = c; }
  return r;
}
// every single move open to Clink now (each as a plan of one)
function clinkMoves(b, L) {
  const busy = otherSrc(brainOf(b)), out = [], wall = sqMask(), ok = (j, v) => !RACKM[j] && !wall[j] && tblOk(j, v);
  for (let k = 0; k < N; k++) {
    const v = G.items[k]; if (v < 0 || isFix(v) || RACKM[k] || wall[k] || busy.has(k) || keepPut(k) || tblHeld(k)) continue;
    for (let j = 0; j < N; j++) {
      if (j === k || busy.has(j) || !ok(j, v)) continue;
      const w = G.items[j];
      if (w < 0) { if (!L.merge && G.cnt[k] <= capAt(j)) out.push({ kind: 'move', k, v, j, n: G.cnt[k] }); }
      else if (w === v) { const n = Math.min(G.cnt[k], capAt(j) - G.cnt[j]); if (n > 0 && (!L.merge || G.cnt[j] < capAt(j) && G.cnt[k] < capAt(k))) out.push({ kind: 'merge', k, v, j, n }); }
      else if (L.swap && k < j && !isFix(w) && !keepPut(j) && !tblHeld(j) && ok(k, w) && G.cnt[k] <= capAt(j) && G.cnt[j] <= capAt(k)) out.push({ kind: 'swap', k, v, j, w, n: G.cnt[k] });
    }
  }
  return out.map(m => [m]);
}
// a whole thing moved at once: its piles, biggest first, onto the empty spots nearest each empty spot in turn, touching
function clinkRelocations(b) {
  const by = new Map(), out = [];
  for (let k = 0; k < N; k++) { const v = G.items[k]; if (v >= 0 && !isFix(v) && !RACKM[k] && !botSq(k)) { let a = by.get(v); if (!a) by.set(v, a = []); a.push(k); } }
  const busy = otherSrc(brainOf(b));
  for (const [v, ks] of by) {
    if (ks.length < 2 || ks.length > 4 || ks.some(k => busy.has(k) || keepPut(k) || tblHeld(k))) continue;
    ks.sort((x, y) => G.cnt[y] - G.cnt[x]);
    const ok = j => G.items[j] === -1 && clinkOK(j, v) && !busy.has(j);
    for (let j0 = 0; j0 < N; j0++) {
      if (!ok(j0)) continue;
      const to = [], seen = new Set([j0]), q = [j0];
      while (q.length && to.length < ks.length) { const j = q.shift(); to.push(j); for (const n of nbrs(j)) if (!seen.has(n) && ok(n)) { seen.add(n); q.push(n); } }
      if (to.length < ks.length || ks.some((k, i) => G.cnt[k] > capAt(to[i]))) continue;
      out.push(ks.map((k, i) => ({ kind: 'move', k, v, j: to[i], n: G.cnt[k] })));
    }
  }
  return out;
}
// A shelf rack's pile too big for one floor pile moves as several, full and touching, one carry each, and not at all
// if there isn't room for them all. 'part': n of it onto the empty spot j.
function clinkSplits(b = G.bot3) {
  const busy = otherSrc(brainOf(b)), out = [];
  for (let k = 0; k < FN; k++) {
    const v = G.items[k]; if (!G.shelf[k] || v < 0 || isFix(v) || busy.has(k) || keepPut(k)) continue;
    const ok = j => j !== k && G.items[j] === -1 && !G.shelf[j] && clinkOK(j, v) && !busy.has(j);
    for (let j0 = 0; j0 < FN; j0++) {
      if (!ok(j0) || G.cnt[k] <= capAt(j0)) continue; // it fits in one: an ordinary move
      const to = [], seen = new Set([j0]), q = [j0]; let room = 0;
      while (q.length && room < G.cnt[k]) { const j = q.shift(); to.push(j); room += capAt(j); for (const n of nbrs(j)) if (!seen.has(n) && ok(n)) { seen.add(n); q.push(n); } }
      if (room < G.cnt[k]) continue;
      let left = G.cnt[k]; out.push(to.map(j => { const n = Math.min(left, capAt(j)); left -= n; return { kind: 'part', k, v, j, n }; }));
    }
  }
  return out;
}
// The best plan from here (one move, or a whole thing's moves), or null when nothing would make the floor tidier. Each
// plan is scored by what it does to the worth and the gathering, less half a point a step of walking.
function clinkBest(b, L) { return asClink(L, () => clinkBest0(b, L)); }
function clinkBest0(b, L) {
  const here = botCell(b), bf = bfsFrom(here), w0 = clWorth(), a0 = clinkGather(), m = bcnMaps(), B = gatherBase(m);
  const ps = clinkMoves(b, L); if (!L.merge) ps.push(...clinkSplits(b)); if (L.reloc) ps.push(...clinkRelocations(b));
  for (const p of ps) p.a = gatherWith(planSpots(p), f => tryMoves(p, f), a0, B, m);
  // the worth is costly to measure: only the most gathering plans, and the top-ups (they can sort a thing outright)
  const look = new Set([...ps.slice().sort((x, y) => y.a - x.a).slice(0, 16), ...ps.filter(p => p[0].kind === 'merge').sort((x, y) => y.a - x.a).slice(0, 10)]);
  let best = null, bs = -Infinity; const tp = liftSqs(), wn0 = withPending(walledN), wcap = wallCap();
  for (const p of look) {
    if (nearerBot(b, p[0].k, bf.d[p[0].k])) continue; // another tidier's, by distance
    // no plan that walls more piles in past the wall budget; one that frees some is welcome
    { const wn = withPending(() => tryMoves(p, walledN)); if (wn > wn0 && wn > wcap) continue; }
    const w = tryMoves(p, clWorth); if (w < w0 || (w === w0 && p.a <= a0)) continue;
    let walk = bf.d[p[0].k]; for (let i = 0; i < p.length; i++) walk += botDist(p[i].k, p[i].j, tp) + (i ? botDist(p[i - 1].j, p[i].k, tp) : 0);
    const sc = (w - w0) * 20 + (p.a - a0) - 0.5 * walk;
    if (sc > bs) { bs = sc; best = p; }
  }
  return best && { plan: best, path: pathTo(bf, best[0].k) };
}
// everything a search looks at: the floor and what's applied to it, your hands and the box (the tidy score counts
// them), the cards (the caps, Robot lifts, the levels), the width, and every robot (where, what it carries, what it's
// after). A search that found nothing is kept by it (s.idle): until one of these changes, the next would find
// nothing again, so it isn't made.
const clinkKey = () => JSON.stringify([G.seed, W, G.items, G.cnt, G.bcn, G.hold, G.shelf, G.uld, G.tbl, G.tblL, G.hand, G.box, G.cards,
  robots().map(([o, os]) => [o.x, o.y, o.carry, o.on, o.sq, os.mode, os.src, os.dst])]);
function clinkPlan(b, s) {
  const L = clinkLvOf(b); if (!L) return;
  if (b.carry.length) { botDropHere(b, botCell(b)); }
  const key = clinkKey();
  if (key !== s.idle) {
    s.idle = null;
    if (L.tbl) { const t = clinkTables(b); if (t) { const m = t.m; goTo(s, 'fetch', t.path, { src: m.k, dst: m.j, mv: m, plan: [] }); return; } }
    if (L.rack) { const r = rackBest(b); if (r) { goTo(s, 'torack', pathTo(bfsFrom(botCell(b)), r.k) || [], { src: r.k, dst: -1, rk: r.k, rv: r.v, dirs: r.dirs, mv: null, plan: [] }); return; } }
    const p = clinkBest(b, L);
    if (p && p.path) { const [m, ...rest] = p.plan; return goTo(s, 'fetch', p.path, { src: m.k, dst: m.j, mv: m, plan: rest }); }
    s.idle = key;
  }
  s.mv = null; s.plan = []; s.scan = 2; const K = sqOf(b);
  if (botCell(b) !== K) goTo(s, 'park', pathTo(bfsFrom(botCell(b)), K), { src: -1, dst: -1 }); else s.mode = 'idle';
}
// The display tables' work, nearest first: a pile a table doesn't take goes to his best spot for it (clinkHome; not a
// beacon's or ✕), and an empty table is refilled with its line from a pile on the floor (not another table's, a
// beacon's, ✕ or a robot square's; a table not yet set is yours to set). Returns {m, path} or null.
function clinkTables(b) {
  const ks = tblSpots(); if (!ks.length) return null;
  const busy = otherSrc(brainOf(b)), bf = bfsFrom(botCell(b)); let best = null;
  const add = (m, d) => { if (d >= 0 && !nearerBot(b, m.k, d) && (!best || d < best.d)) best = { m, d }; };
  for (const k of ks) {
    if (busy.has(k)) continue;
    if (tblWrong(k)) { if (keepPut(k)) continue; const w = G.items[k], h = clinkHome(b, w, G.cnt[k]); if (h) add({ kind: G.items[h.d] === -1 ? 'move' : 'merge', k, v: w, j: h.d, n: G.cnt[k] }, bf.d[k]); continue; }
    if (G.items[k] !== -1) continue;
    for (let j = 0; j < FN; j++) { const v = G.items[j]; if (v >= 0 && tblLock(k) === v && !tblHeld(j) && !keepPut(j) && !botSq(j) && !busy.has(j)) add({ kind: 'merge', k: j, v, j: k, n: Math.min(G.cnt[j], capAt(k)) }, bf.d[j]); }
  }
  return best && { m: best.m, path: pathTo(bf, best.m.k) || [] };
}
// Clink says what Clunk says, in his own eye color: '?' when the pile he was after is gone or marked, '♪' as he puts
// one down (beside his sparkle)
const clinkSay = (b, t) => FL.push({ x: b.x + (t === '♪' ? 0.32 : 0), y: b.y - 0.9, txt: t, t: 0, c: botPal(BOT_HUE(b)).eye });
// at the pile: lift it (all of it, or what a top-up needs) and head for the spot
function clinkPick(b, s) {
  const m = s.mv; if (!m || G.items[m.k] !== m.v || keepPut(m.k)) { Object.assign(s, { mode: 'idle', scan: 0.6, mv: null, plan: [] }); clinkSay(b, '?'); return; }
  const n = m.kind === 'merge' || m.kind === 'part' ? Math.min(m.n, G.cnt[m.k]) : G.cnt[m.k];
  ytInto(b.yt, b.carry, m.v, G.yt[m.k]);
  for (let i = 0; i < n; i++) b.carry.push(m.v);
  if (G.cnt[m.k] <= n) clearSpot(m.k); else setCnt(m.k, G.cnt[m.k] - n);
  beep(880, 0.05, 'triangle', 0.02, 1.6); s.pause = 0.5;
  const p = pathTo(bfsFrom(botCell(b)), m.j); goTo(s, 'carry', p || []);
}
// put n of the front of what's carried on spot j if it can go there; returns how many went
function clinkPut(b, j) {
  const v = b.carry[0]; let n = 0; while (n < b.carry.length && b.carry[n] === v) n++;
  if (!clinkOK(j, v)) return 0;
  const room = G.items[j] === -1 ? capAt(j) : G.items[j] === v ? capAt(j) - G.cnt[j] : 0, x = Math.min(n, room); if (x <= 0) return 0;
  POP.set(j, G.items[j] === -1 ? 0 : 0.12); setPile(j, v, (G.items[j] === -1 ? 0 : G.cnt[j]) + x);
  if (b.yt[v]) G.yt[j] = 1; b.carry.splice(0, x); return x;
}
// The best spot for a pile Clink holds (w, n of it) and must put somewhere: an empty spot it fits on whole, or a pile of
// it with room for all, scored as his moves are (the worth ×20, the gathering, less half a point a step of walking),
// the best even if it isn't tidier than now. Returns { d, path } or null.
function clinkHome(b, w, n) {
  const here = botCell(b), bf = bfsFrom(here), busy = otherSrc(brainOf(b)), cs = [];
  for (let d = 0; d < N; d++) {
    if (d === here || busy.has(d) || !clinkOK(d, w) || bf.d[d] < 0) continue;
    if (G.items[d] === -1 && n <= capAt(d)) cs.push({ d, put: () => { G.items[d] = w; G.cnt[d] = n; } });
    else if (G.items[d] === w && G.cnt[d] + n <= capAt(d)) cs.push({ d, put: () => { G.cnt[d] += n; } });
  }
  const at = (c, f) => { const v = G.items[c.d], k = G.cnt[c.d]; c.put(); const x = f(); G.items[c.d] = v; G.cnt[c.d] = k; return x; };
  const a0 = clinkGather(), m = bcnMaps(), B = gatherBase(m);
  for (const c of cs) c.a = gatherWith([c.d], f => at(c, f), a0, B, m);
  let best = null, bs = -Infinity;
  for (const c of cs.sort((x, y) => y.a - x.a).slice(0, 16)) {
    const sc = at(c, clWorth) * 20 + c.a - 0.5 * bf.d[c.d];
    if (sc > bs) { bs = sc; best = c; }
  }
  return best && { d: best.d, path: pathTo(bf, best.d) };
}
// At a spot he was carrying a pile to, now taken by a pile of something else, he puts his pile there and lifts that
// one, and takes it to his best spot for it (clinkHome). Not a beacon's or ✕ pile, a pile another robot is after or a
// tile. Returns whether he swapped.
function clinkTaken(b, s, j) {
  const v = b.carry[0], w = G.items[j];
  if (v == null || w < 0 || w === v || isFix(w) || keepPut(j) || !clinkOK(j, v) || otherSrc(brainOf(b)).has(j)) return false;
  const y = G.cnt[j], t = G.yt[j]; clearSpot(j); clinkPut(b, j);
  if (b.carry.length) botDropHere(b, j); // what of his didn't fit there goes as near as there's room
  ytInto(b.yt, b.carry, w, t);
  for (let i = 0; i < y; i++) b.carry.push(w);
  beep(980, 0.05, 'triangle', 0.02, 1.6); s.pause = 0.5;
  const h = clinkHome(b, w, y);
  if (h) goTo(s, 'carry', h.path || [], { src: -1, dst: h.d, mv: { kind: 'place', v: w, j: h.d, k: -1 }, plan: [] });
  else { botDropHere(b, j); botStow(b, s); Object.assign(s, { mode: 'idle', scan: 0.4, mv: null, plan: [], src: -1, dst: -1 }); }
  return true;
}
// at the spot: put the pile down (for a swap, first lift the pile there and carry it back to where his came from)
function clinkDrop(b, s) {
  const m = s.mv, j = botCell(b);
  if (s.mode === 'carry' && m && m.kind === 'swap' && G.items[j] === m.w && !keepPut(j)) {
    const y = G.cnt[j], t = G.yt[j]; clearSpot(j); clinkPut(b, j);
    // what of his didn't fit there goes as near as there's room
    if (b.carry.length) { const v = b.carry[0], n = b.carry.length, left = putNear(j, v, n, 99, null, true, !!b.yt[v]); b.carry.splice(0, n - left); }
    ytInto(b.yt, b.carry, m.w, t);
    for (let i = 0; i < y; i++) b.carry.push(m.w);
    beep(980, 0.05, 'triangle', 0.02, 1.6); s.pause = 0.5;
    const p = pathTo(bfsFrom(j), m.k); goTo(s, 'back', p || [], { dst: m.k }); return;
  }
  if (clinkTaken(b, s, j)) return;
  if (G.items[j] !== -1 || fitsWall(j)) clinkPut(b, j); // (an empty spot that would wall in past the budget: not there)
  if (b.carry.length) { botDropHere(b, j); botStow(b, s); }
  beep(1040, 0.06, 'triangle', 0.025, 0.9);
  // the rest of a whole thing's move, while it still makes sense
  const nx = (s.plan || []).shift();
  if (nx && G.items[nx.k] === nx.v && G.items[nx.j] === -1 && !keepPut(nx.k)) { s.pause = 0.5; goTo(s, 'fetch', pathTo(bfsFrom(j), nx.k) || [], { src: nx.k, dst: nx.j, mv: nx }); return; }
  botSay(b, '', null, 'sparkle'); clinkSay(b, '♪');
  Object.assign(s, { mode: 'idle', scan: 0.4, pause: 0.5, mv: null, plan: [], src: -1, dst: -1 });
}
function stepClink(b, s, dt) { const L = clinkLvOf(b); if (L) asClink(L, () => stepClink0(b, s, dt, L)); }
function stepClink0(b, s, dt, L) {
  s.wob += dt; s.blink -= dt; if (s.blink < -3.2) s.blink = 0.15;
  if (!b.on || !(G.phase === 'stock' || G.phase === 'down')) { if (b.carry.length) botSettle(b, s); s.mv = null; s.plan = []; s.mode = b.on && G.phase === 'rush' ? 'nap' : 'idle'; return; }
  if (s.mode === 'nap') s.mode = 'idle';
  // a pile he's heading for, marked ✦ or ✕ on the way: he lets it be at once (and the rest of that plan)
  if (s.mode === 'fetch' && s.mv && keepPut(s.mv.k)) { Object.assign(s, { mode: 'idle', scan: 0.4, path: [], i: 0, mv: null, plan: [], src: -1, dst: -1 }); clinkSay(b, '?'); }
  if (s.pause > 0) { s.pause -= dt; return; }
  if (s.mode === 'idle') { s.scan -= dt; if (s.scan <= 0) { s.scan = 1; clinkPlan(b, s); } return; }
  if (!s.path || s.i >= s.path.length) {
    if (s.mode === 'fetch') clinkPick(b, s); else if (s.mode === 'carry' || s.mode === 'back') clinkDrop(b, s);
    else if (s.mode === 'torack' || s.mode === 'shove') clinkShove(b, s); else { s.mode = 'idle'; s.scan = 1; }
    return;
  }
  botWalk(b, s, L.sp, dt);
}

// ---------- Clink 5: shelf racks to their beacons ----------
// He shoves a shelf rack, with its pile, to the nearest spot touching the beacon its pile answers to (its color's, else
// its picture's), shoving like you do: the line ahead moves along with it. Never onto the clearance rack or off the
// floor, never squeezing piles, never walling in more piles than before (counting every storage pile with no empty side),
// never shoving a beacon's or ✕ pile (anywhere in the line, the rack's own too), a rack already by its beacon, or what
// another robot is after. An empty rack, or one whose pile answers to no beacon, stays put. Racks only ever get
// settled, so he comes to rest. The way is found on copies of the floor: a breadth-first search, each step one shove.
const simFloor = () => ({ items: G.items.slice(), cnt: G.cnt.slice(), bcn: G.bcn.slice(), hold: G.hold.slice(), shelf: G.shelf.slice(), tbl: G.tbl.slice() });
const simApplied = (F, k) => !!(F.shelf[k] || F.tbl[k] >= 0);
const simOcc = (F, k) => F.items[k] !== -1 || simApplied(F, k);
// things walled in on a copy (a pile on a rack or table never is)
function simWalled(F) {
  let n = 0;
  for (let k = 0; k < FN; k++) if (F.items[k] !== -1 && !simApplied(F, k) && !nbrs(k).some(j => F.items[j] === -1)) n++;
  return n;
}
// is there a beacon v answers to; does a rack at p with v on it touch it
const rackSpec = (F, v) => bcnFor(v, F.items, F.bcn) >= 0 ? 1 : 0;
const rackBy = (F, p, v) => { const t = bcnFor(v, F.items, F.bcn); return t >= 0 && nbrs(p).includes(t); };
const rackSettled = (F, p) => { const v = F.items[p]; if (!F.shelf[p] || v < 0 || isFix(v)) return false; return rackBy(F, p, v); };
function simShove(F, k, d, busy) {
  const line = [k]; let n = step(k, d);
  while (digOpen(n) && simOcc(F, n)) { line.push(n); n = step(n, d); }
  if (!digOpen(n)) return null;
  for (const i of line) { if (RACKM[step(i, d)] || busy.has(i)) return null; if (F.hold[i] || (i !== k && (F.bcn[i] || rackSettled(F, i)))) return null; }
  const C = { items: F.items.slice(), cnt: F.cnt.slice(), bcn: F.bcn.slice(), hold: F.hold.slice(), shelf: F.shelf.slice(), tbl: F.tbl.slice() };
  for (let i = line.length - 1; i >= 0; i--) {
    const a = line[i], b = step(a, d);
    for (const f of ['items', 'cnt', 'bcn', 'hold', 'shelf', 'tbl']) C[f][b] = C[f][a];
    C.items[a] = -1; C.cnt[a] = 0; C.bcn[a] = 0; C.hold[a] = 0; C.shelf[a] = 0; C.tbl[a] = -1;
  }
  return C;
}
// the shoves that take the rack on k to its beacon, fewest first; [] when it's there, null when there's no way
function rackPlan(k, busy) {
  const F0 = simFloor(), v = F0.items[k];
  if (!F0.shelf[k] || v < 0 || isFix(v)) return null;
  if (F0.bcn[k]) return []; // the rack's pile is the beacon
  if (!rackSpec(F0, v)) return null;
  if (rackBy(F0, k, v)) return [];
  const seen = new Set([k]), q = [{ p: k, F: F0, w: simWalled(F0), dirs: [] }];
  for (let h = 0; h < q.length; h++) {
    const c = q[h];
    for (const d of DIRS) {
      const p = step(c.p, d); if (p < 0 || seen.has(p)) continue;
      const F = simShove(c.F, c.p, d, busy); if (!F) continue;
      const w = simWalled(F); if (w > c.w) continue;
      seen.add(p); const dirs = [...c.dirs, d];
      if (rackBy(F, p, v)) return dirs;
      q.push({ p, F, w, dirs });
    }
  }
  return null;
}
// the rack to take next: the one with the fewest shoves to go, then the nearest to Clink
function rackBest(b) {
  const busy = otherSrc(brainOf(b)), here = botCell(b), tp = liftSqs(); let best = null;
  for (let k = 0; k < FN; k++) {
    if (!G.shelf[k] || G.items[k] < 0 || busy.has(k)) continue;
    const dirs = rackPlan(k, busy); if (!dirs || !dirs.length) continue;
    const sc = dirs.length * 100 + botDist(here, k, tp);
    if (!best || sc < best.sc) best = { k, v: G.items[k], dirs, sc };
  }
  return best;
}
// at the rack: one shove (checked again on the floor as it is now), then on to where the rack went; there, with no
// shoves left, he's done
function clinkShove(b, s) {
  const k = s.rk, d = s.dirs && s.dirs[0], done = () => Object.assign(s, { mode: 'idle', scan: 0.4, pause: 0.3, dirs: [], src: -1, dst: -1 });
  if (!d || !G.shelf[k] || G.items[k] !== s.rv) return done();
  const busy = otherSrc(brainOf(b)), F = simFloor(), F2 = simShove(F, k, d, busy);
  if (!F2 || simWalled(F2) > simWalled(F)) return done();
  digShove(k, d, false);
  const nk = step(k, d); s.dirs.shift();
  if (!s.dirs.length) { botSay(b, '', null, 'sparkle'); beep(1040, 0.06, 'triangle', 0.025, 0.9); }
  goTo(s, 'shove', [nk], { rk: nk, src: nk });
}
