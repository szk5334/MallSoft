// ---------- Clunk, who unpacks ----------
// Clunk works in a put-away and on a day off (with the night shift, in a rush too); otherwise he naps (in a rush) or
// idles. At the nearest unload square he unpacks the box and carries each load where he knows it goes; as he learns,
// he carries strays back to the rest of their line, tops off part-full piles first, fills an empty display table set
// to the line, and starts a new line beside its color's beacon, else its color's biggest group. He fumbles: now and
// then he drops his load on the way (a slip), or takes it to a lookalike's pile (a mix-up: a line sharing its color or
// picture). Piles he set down are his own: he won't fetch them as strays.
// What he knows, by level (sp: spots a second; carry; slip, mix: their odds; aim 1 the nearest free spot from where he
// stands, 2 beside the rest of its line, 3 topping off first; strays: he fetches them; colors: tables and beacons;
// night: he works in rushes too).
const BOTL = [null, { sp: 1.3, carry: 4, slip: 0.2, mix: 0, aim: 1 }, { sp: 1.8, carry: 4, slip: 0.2, mix: 0.18, aim: 2, strays: true },
  { sp: 2.6, carry: 8, slip: 0.04, mix: 0.04, aim: 3, strays: true }, { sp: 2.6, carry: 8, slip: 0, mix: 0, aim: 3, strays: true, colors: true },
  { sp: 2.6, carry: 12, slip: 0, mix: 0, aim: 3, strays: true, colors: true, night: true }];
// how he puts a load down (putNear's way): topping off piles of it, beside piles of it, filling an empty table set to it
const putHow = L => ({ top: L.aim >= 3, by: L.aim >= 2, tbl: !!L.colors });
// each thing on the storage floor: its home pile (the most of it close by) and the group around it
function clusters() {
  const by = new Map();
  for (let k = 0; k < N; k++) { const v = G.items[k]; if (v >= 0 && !isFix(v) && !RACKM[k]) { let a = by.get(v); if (!a) by.set(v, a = []); a.push(k); } }
  const out = new Map();
  for (const [v, ks] of by) {
    let home = -1, hs = -1;
    for (const k of ks) { let sc = 0; for (const j of ks) if (cheb(k, j) <= 1) sc += G.cnt[j]; if (sc > hs) { hs = sc; home = k; } }
    const set = new Set([home]); let grew = true;
    while (grew) { grew = false; for (const j of ks) if (!set.has(j)) { for (const i of set) if (cheb(i, j) <= 1) { set.add(j); grew = true; break; } } }
    out.set(v, { v, home, set, ks });
  }
  return out;
}
// room for v by Clunk's rule at his level L: what its piles can still take (topping off), and the spots a new pile could go
// (one that would wall piles in counts while the wall budget allows it)
function botRoom(v, L) {
  let n = 0, left = null; const h = putHow(L);
  for (let k = 0; k < N; k++) { if (RACKM[k]) continue; if (G.items[k] === v) { if (h.top && tblOk(k, v)) n += Math.max(0, capAt(k) - G.cnt[k]); } else if ((free(k) || (h.tbl && tblWants(k, v))) && (keepsOpen(k) || ((left ??= wallRoom()) > 0 && withPending(() => wallsAdded(k)) <= left))) n += capAt(k); }
  return n;
}
// Where a load of v can go beside the rest of its line (c, its cluster): a pile of v with room in its group, nearest the
// home pile (top: topping off); else the free spot nearest the group, within 3 of it (closer than a stray), that keeps a
// way in, else one within the wall budget; -1 when there's none (put down any further off it would be a stray again,
// and he'd fetch it forever).
function roomBy(c, v, top = true) {
  let best = -1, bd = 1e9;
  if (top) for (const k of c.set) if (G.items[k] === v && !RACKM[k] && tblOk(k, v) && G.cnt[k] < capAt(k)) { const d = cheb(k, c.home); if (d < bd) { bd = d; best = k; } }
  if (best >= 0) return best;
  const near = [];
  for (let j = 0; j < FN; j++) {
    if (!free(j)) continue;
    let md = 9; for (const k of c.set) { md = Math.min(md, cheb(j, k)); if (md === 1) break; } if (md > 3) continue;
    near.push([md * 100 + cheb(j, c.home), j]);
  }
  near.sort((a, b) => a[0] - b[0]);
  for (const [, j] of near) if (keepsOpen(j)) return j;
  return withPending(() => { const left = wallCap() - walledN(); if (left > 0) for (const [, j] of near) if (wallsAdded(j) <= left) return j; return -1; });
}
// a pile of v with room anywhere on the storage floor, nearest k0 (-1: none)
function partNear(v, k0) {
  let best = -1, bd = 1e9;
  for (let k = 0; k < FN; k++) if (G.items[k] === v && !RACKM[k] && tblOk(k, v) && G.cnt[k] < capAt(k)) { const d = cheb(k, k0); if (d < bd) { bd = d; best = k; } }
  return best;
}
// something in the box he can put away (he leaves tiles there)
const boxForBots = L => G.box.some(([p, m]) => m > 0 && p >= 0 && !isFix(p) && botRoom(p, L) > 0);
// what to do next: the box first (at the nearest unload square), then a stray (once he knows lines), else home
function botPlan(b = G.bot, s = B) {
  const here = botCell(b), bf = bfsFrom(here), cl = clusters(), K = sqOf(b), other = otherSrc(s), L = botLv(b);
  if (b.carry.length) return botPlanDeliver(b, s, bf, cl);
  for (const k in b.made) if (G.items[k] !== b.made[k]) delete b.made[k];
  if (boxForBots(L)) { const U = unloadSqs().filter(u => bf.d[u] >= 0).sort((a, c) => bf.d[a] - bf.d[c])[0] ?? K; return goTo(s, 'fetch', here === U ? [] : pathTo(bf, U), { src: U, v: -2 }); }
  // strays: piles of 1–2, four or more spots from their group, only while the group has room for them
  let best = null, bd = 1e9; const room = new Map();
  if (L.strays) for (const [, c] of cl) for (const k of c.ks) {
    if (c.set.has(k) || b.made[k] === c.v || G.cnt[k] > 2 || other.has(k) || keepPut(k) || tblHeld(k) || nearerBot(b, k, bf.d[k])) continue;
    let md = 99; for (const i of c.set) md = Math.min(md, cheb(i, k)); if (md < 4) continue;
    if (!room.has(c.v)) room.set(c.v, roomBy(c, c.v, L.aim >= 3) >= 0); if (!room.get(c.v)) continue;
    if (bf.d[k] < bd) { bd = bf.d[k]; best = { k, v: c.v }; }
  }
  if (best) return goTo(s, 'fetch', pathTo(bf, best.k), { src: best.k, v: best.v });
  s.mode = 'idle'; if (here !== K) goTo(s, 'park', pathTo(bf, K));
}
function botPick(b, s) {
  const L = botLv(b), k = s.src;
  if (s.v === -2) {
    const bi = G.box.findIndex(([p, m]) => m > 0 && p >= 0 && !isFix(p) && botRoom(p, L) > 0); if (bi < 0) { s.mode = 'idle'; s.scan = 0.6; return; }
    // the first pile, then more of the same thing from the other piles in the box, as much as he can carry
    const v = G.box[bi][0];
    for (const pile of G.box) { if (pile[0] !== v || pile[1] <= 0) continue; const n = Math.min(pile[1], L.carry - b.carry.length); ytInto(b.yt, b.carry, v, pile[2]); for (let i = 0; i < n; i++) b.carry.push(v); pile[1] -= n; if (b.carry.length >= L.carry) break; }
    if (!boxLive()) G.box = [];
  } else {
    if (G.items[k] !== s.v || keepPut(k)) { s.mode = 'idle'; s.scan = 0.6; botSay(b, '?'); return; } // gone, or marked ✦ or ✕ on the way
    const n = Math.min(G.cnt[k], L.carry); ytInto(b.yt, b.carry, s.v, G.yt[k]); for (let i = 0; i < n; i++) b.carry.push(s.v);
    if (G.cnt[k] <= n) clearSpot(k); else setCnt(k, G.cnt[k] - n);
  }
  beep(640, 0.05, 'square', 0.025, 1.4); s.pause = 0.45; botPlanDeliver(b, s, bfsFrom(botCell(b)), clusters());
}
// Where to take the load, by what he knows: knowing colors, an empty table set to it first; knowing lines, beside the
// rest of it (roomBy; topping off, else the nearest pile of it with room anywhere, else its home pile); knowing colors,
// a line with no pile yet goes to its color's beacon, else its color's biggest group; otherwise the nearest free spot
// from where he stands. In a mix-up, a lookalike's group. Maybe slipping on the way (a path longer than 3).
function botPlanDeliver(b, s, bf, cl) {
  const L = botLv(b), v = b.carry[0], here = botCell(b), tk = L.colors ? tblFor(v, bf, otherSrc(s)) : -1; s.mixed = false; s.slipAt = -1;
  let tgt = tk >= 0 ? { v, home: tk } : L.aim >= 2 ? cl.get(v) : null;
  if (tk < 0 && tgt) { let d = roomBy(tgt, v, L.aim >= 3); if (d < 0 && L.aim >= 3) d = partNear(v, tgt.home); if (d >= 0) tgt = { v, home: d }; }
  if (!tgt && L.colors) { const t = bcnColFor(v); if (t >= 0) tgt = { v, home: t }; else { let n = 0; for (const c of cl.values()) if (colOf(c.v) === colOf(v)) { let m = 0; for (const k of c.set) m += G.cnt[k]; if (m > n) { n = m; tgt = { v, home: c.home }; } } } }
  if (!tgt) { const d = nearFree(bf, v); if (d >= 0) tgt = { v, home: d }; }
  if (Math.random() < L.mix) {
    const alts = [...cl.values()].filter(c => c.v !== v && (colOf(c.v) === colOf(v) || picOf(c.v) === picOf(v)));
    if (alts.length) { tgt = rnd(alts); s.mixed = true; }
  }
  const p = tgt ? pathTo(bf, tgt.home) : null;
  if (!p) { botDropHere(b, here); botStow(b, s); s.mode = 'idle'; s.scan = 1.5; return; }
  goTo(s, 'carry', p, { dst: tgt.home, slipAt: p.length > 3 && Math.random() < L.slip ? 1 + ((Math.random() * (p.length - 2)) | 0) : -1 });
}
// the free spot nearest where he stands (bf) that keeps a way in, else one within the floor's wall budget (-1: none)
function nearFree(bf, v) {
  let best = -1, bd = 1e9, wb = -1, wd = 1e9;
  for (let k = 0; k < FN; k++) {
    if (!free(k) || bf.d[k] < 0 || bf.d[k] >= bd) continue;
    if (keepsOpen(k)) { best = k; bd = bf.d[k]; } else if (bf.d[k] < wd && fitsWall(k)) { wb = k; wd = bf.d[k]; }
  }
  return best >= 0 ? best : wb;
}
function botDeliver(b, s) {
  const put = [], v = b.carry[0], left = botUnload(b, s.dst, 6, put);
  for (const k of put) b.made[k] = v; beep(520, 0.06, 'square', 0.025, 0.8); botSay(b, s.mixed ? '?' : '♪');
  // what won't fit by the rest of its line: wherever there's room (his too)
  if (left) { const t = []; botDropHere(b, botCell(b), t); for (const k of t) b.made[k] = v; botStow(b, s); }
  Object.assign(s, { mode: 'idle', scan: 0.8, pause: 0.4 });
}
function botSlip(b, s) { botDropHere(b, botCell(b)); botStow(b, s); Object.assign(s, { mode: 'idle', scan: 1.2, bump: 0.7 }); beep(180, 0.12, 'square', 0.05, 0.5); beep(130, 0.15, 'square', 0.04, 0.6, 0.1); botSay(b, 'oops!', '#ffd23f'); }
function stepClunk(b, s, dt) {
  const L = botLv(b); if (!L) return;
  s.wob += dt; if (s.bump > 0) s.bump = Math.max(0, s.bump - dt); s.blink -= dt; if (s.blink < -3.2) s.blink = 0.15;
  const night = L.night;
  const work = b.on && (G.phase === 'stock' || G.phase === 'down' || (G.phase === 'rush' && night));
  if (!work) { if (b.carry.length) botSettle(b, s); s.mode = b.on && G.phase === 'rush' ? 'nap' : 'idle'; return; }
  if (s.mode === 'nap') s.mode = 'idle';
  // a pile he's heading for, marked ✦ or ✕ on the way: he lets it be at once
  if (s.mode === 'fetch' && s.v !== -2 && keepPut(s.src)) { Object.assign(s, { mode: 'idle', scan: 0.6, path: [], i: 0, src: -1 }); botSay(b, '?'); }
  if (s.pause > 0) { s.pause -= dt; return; }
  if (s.mode === 'idle') { s.scan -= dt; if (s.scan <= 0) { s.scan = 1.2; botPlan(b, s); } return; }
  if (!s.path || s.i >= s.path.length) { if (s.mode === 'fetch') botPick(b, s); else if (s.mode === 'carry') botDeliver(b, s); else { s.mode = 'idle'; s.scan = 1.2; } return; }
  if (botWalk(b, s, L.sp, dt) && s.mode === 'carry' && s.i === s.slipAt) botSlip(b, s);
}
