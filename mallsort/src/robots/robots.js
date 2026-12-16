// ---------- the robots on the floor ----------
// Clunk unpacks the box and carries strays home (robots/clunk.js); Clink tidies (robots/clink.js); Clank sorts the box
// (robots/clank.js). Bay 1 has a Clunk (G.bot, its top right) and a Clink (G.bot3, the storage floor's bottom left);
// each full bay past the first can hire its own pair (G.xbots, the same corners of its bay: Clunk 2, Clink 2, …). A
// robot's saved state is {x, y, carry, yt (the lines it carries with the yellow ticket), made (the piles it set down),
// on, sq (its square; Bay 1's Clunk's is the top right), clink, id}; what it's doing now is its brain, not saved:
// Clunk's B, Clink's B3, the bays' robots' in XB by id.
const brain = () => ({ path: [], i: 0, mode: 'idle', scan: 0.5, pause: 0, src: -1, dst: -1, v: -1, slipAt: -1, mixed: false, wob: 0, bump: 0, blink: 0 });
const B = brain();
const XB = new Map();
const brainOf = b => b === G.bot ? B : b === G.bot3 ? B3 : (XB.get(b.id) || (XB.set(b.id, brain()), XB.get(b.id)));
// every robot with its brain: Clunk, Clink, then the bays'
const robots = () => { const o = []; if (G.bot) o.push([G.bot, B]); if (G.bot3) o.push([G.bot3, B3]); for (const b of G.xbots) o.push([b, brainOf(b)]); return o; };
const bothBots = f => { for (const [b, s] of robots()) f(b, s); };
const resetBots = () => { for (const s of [B, B3, ...XB.values()]) { s.mode = 'idle'; s.path = []; s.mv = null; s.plan = []; s.dirs = []; } };
// a robot's level: its kind's (every Clunk knows what Clunk knows); a bay's robot once its own card is hired, at least 1
const robotLvl = b => { const k = b.clink ? 'clink' : 'clunk'; return !b.id ? lvl(k) : !lvl(b.id) ? 0 : Math.max(1, lvl(k)); };
// what a robot can do at its level (null: not hired)
function botLv(b = G.bot) { if (!b) return null; if (b.clink) return clinkLvOf(b); const l = robotLvl(b); return l ? BOTL[Math.min(l, BOTL.length - 1)] : null; }
// the spot a robot stands on (and is drawn on)
const botCell = (b = G.bot) => { const x = Math.floor(b.x), y = clamp(Math.floor(b.y), 0, H - 1); return y >= FH ? ix(clamp(x, VIEW, VIEW + RACKN - 1), FH) : ix(clamp(x, 0, W - 1), y); };

// ---------- hiring, and the robots' squares ----------
// A robot's square is cleared for it: a pile there goes as near as there's room; a rack, table or unload square applied
// there goes back in the box as its tile.
const clearSquare = k => { fixToBox(k); if (G.uld[k]) { G.uld[k] = 0; toBoxNow([ULD_T]); } if (G.items[k] >= 0) { const v = G.items[k], n = G.cnt[k], y = G.yt[k]; clearSpot(k); putNear(k, v, n, 99, null, false, y); } };
function hireBot() {
  if (G.bot) return;
  G.bot = { x: BAY - 0.5, y: 0.5, carry: [], yt: {}, made: {}, on: true }; B.mode = 'idle'; B.scan = 1;
  clearSquare(BAY - 1);
}
// a bay's own Clunk or Clink (id clunk2, clink3…), at its bay's corners as Bay 1's are
const BAYBOT = /^(clunk|clink)(\d+)$/;
function hireBayBot(id) {
  const [, kind, n] = id.match(BAYBOT), b = +n - 1, clink = kind === 'clink';
  if (G.xbots.some(x => x.id === id)) return;
  const sq = clink ? ix(b * BAY, FH - 1) : ix(b * BAY + BAY - 1, 0), bot = { id, x: kx(sq) + 0.5, y: ky(sq) + 0.5, carry: [], yt: {}, made: {}, on: true, sq, clink };
  G.xbots.push(bot); Object.assign(brainOf(bot), { mode: 'idle', scan: 1, path: [] });
  clearSquare(sq);
}
// where the box is unpacked (Clunk's square in Bay 1, and the unload squares set down: G.uld); every robot square
const unloadSqs = () => { const o = [BAY - 1]; for (let k = 0; k < FN; k++) if (G.uld[k]) o.push(k); return o; };
const robotSqs = () => { const o = unloadSqs(); for (const [b] of robots()) { const q = sqOf(b); if (!o.includes(q)) o.push(q); } return o; };

// ---------- walking ----------
// Robots walk anywhere on the storage floor, over the piles, a step at a time (off the clearance rack straight up: one
// dragged onto it in a rush walks off). With Robot lifts every robot square (theirs and the unload squares) is a step
// from every other: a robot steps in at one and out at another.
const walkNbrs = c => { if (c >= FN) { const x = kx(c); return x < W ? [ix(x, FH - 1)] : []; } const x = c % W, y = (c / W) | 0, o = []; if (y > 0) o.push(c - W); if (x < W - 1) o.push(c + 1); if (y < FH - 1) o.push(c + W); if (x > 0) o.push(c - 1); return o; };
function bfsFrom(k0) {
  const d = new Int16Array(N).fill(-1), pr = new Int32Array(N).fill(-1), q = [k0], tp = lvl('lifts') ? robotSqs() : null; d[k0] = 0;
  for (let h = 0; h < q.length; h++) {
    const c = q[h], ns = tp && tp.includes(c) ? walkNbrs(c).concat(tp) : walkNbrs(c);
    for (const k of ns) { if (d[k] >= 0) continue; d[k] = d[c] + 1; pr[k] = c; q.push(k); }
  }
  return { d, pr };
}
function pathTo(bf, k) { if (bf.d[k] < 0) return null; const p = []; for (let c = k; bf.d[c] > 0; c = bf.pr[c]) p.push(c); return p.reverse(); }
const goTo = (s, mode, path, more) => Object.assign(s, { mode, path, i: 0 }, more);
// a step along the path (Robot oil walks faster), or a lift from one robot square to another: out at once, a sparkle at
// both. True when it reached the next spot.
function botWalk(b, s, sp, dt) {
  const k = s.path[s.i], tx = kx(k) + 0.5, ty = ky(k) + 0.5, dx = tx - b.x, dy = ty - b.y, d = Math.hypot(dx, dy), st = sp * (1 + OIL * lvl('oil')) * dt;
  if (d > 1.5) { botSay(b, '', null, 'sparkle'); b.x = tx; b.y = ty; s.i++; botSay(b, '', null, 'sparkle'); beep(1320, 0.08, 'sine', 0.025, 0.7); s.pause = 0.3; return true; }
  if (d <= st) { b.x = tx; b.y = ty; s.i++; return true; }
  b.x += dx / d * st; b.y += dy / d * st; return false;
}
// a robot walking (or shoving a rack) moves on screen; any other holds still: no sway, no blink, a steady lamp
const BOT_MOVES = new Set(['fetch', 'carry', 'back', 'park', 'torack', 'shove']);
const botMoving = s => BOT_MOVES.has(s.mode);
// a robot at work now (in a rush only Clunk with the night shift); one not at work naps or waits
const botWorks = b => b.on && (G.phase === 'stock' || G.phase === 'down' || (!b.clink && G.phase === 'rush' && (botLv(b).night)));
// when a still robot at work next does something: its pause running out, or its next look round (a moving one is
// drawn every frame, which wakes the game)
function robotsDue() {
  let t = Infinity;
  for (const [b, s] of robots()) {
    if (!botLv(b) || !botWorks(b) || botMoving(s)) continue;
    t = Math.min(t, s.pause > 0 ? s.pause : s.mode === 'idle' ? Math.max(0, s.scan) : 0);
  }
  return t;
}
// the piles the other robots are fetching or heading for
const otherSrc = s => { const o = new Set(); for (const [, os] of robots()) if (os !== s && (os.mode === 'fetch' || os.mode === 'carry' || os.mode === 'back' || os.mode === 'torack' || os.mode === 'shove')) { o.add(os.src); o.add(os.dst); } return o; };
// The robots split the work by distance: a job is left to another robot of the same kind, awake and working, that is
// nearer to it (from where it stands, then on to its own square) than this one.
function nearerBot(b, k, d) {
  const tp = liftSqs(), mine = d + botDist(k, sqOf(b), tp);
  for (const [o] of robots()) if (o !== b && !!o.clink === !!b.clink && o.on && botLv(o) && botDist(botCell(o), k, tp) + botDist(k, sqOf(o), tp) < mine) return true;
  return false;
}
// How far a robot goes between two spots: straight across, or with Robot lifts, to the robot square nearest the one,
// a step through the lift and on from the robot square nearest the other, when that's shorter. tp: the robot squares
// with Robot lifts (liftSqs), else null.
const liftSqs = () => lvl('lifts') ? robotSqs() : null;
function botDist(a, b, tp = liftSqs()) {
  const d = cheb(a, b); if (!tp) return d;
  let da = Infinity, db = Infinity;
  for (const q of tp) { const x = cheb(a, q), y = cheb(q, b); if (x < da) da = x; if (y < db) db = y; }
  return Math.min(d, da + 1 + db);
}
// (CUR_BOT: the robot stepping now, so the spots it's carrying to aren't held against it: pendingSpots)
let CUR_BOT = null;
const stepBot = dt => { bothBots((b, s) => { CUR_BOT = b; b.clink ? stepClink(b, s, dt) : stepClunk(b, s, dt); CUR_BOT = null; }); bcnTend(dt); };

// ---------- putting things down ----------
// The wall budget: a new pile goes where it, and every pile beside it, can still be reached; where no such spot is left
// the robots may wall piles in, so long as walled-in piles hold no more than WALL_MAX of the storage floor's spots
// (robot squares left out). The Night Crew packs to the same line, and Clink takes no plan that walls more in past it.
// What can't go anywhere goes back in the box.
const WALL_MAX = 0.1;
// how many more walled-in piles the floor may hold now (the storage floor's spots less the robots' squares, 10% of them,
// less those walled in already)
function wallCap() { let n = 0; for (let k = 0; k < FN; k++) if (!botSq(k)) n++; return Math.floor(WALL_MAX * n + 1e-9); }
// The empty spots other robots are carrying piles to (and Clink's swap back) count as taken while the budget is reckoned:
// a pile lifted leaves its spot empty for a while, and another robot mustn't spend that room before it's put down.
function pendingSpots() {
  const o = [];
  for (const [b, s] of robots()) if (b !== CUR_BOT && b.carry.length && (s.mode === 'carry' || s.mode === 'back' || s.mode === 'fetch') && s.dst >= 0 && G.items[s.dst] === -1) o.push(s.dst);
  for (const [b, s] of robots()) if (b !== CUR_BOT && b.clink && s.mode === 'fetch' && s.mv && s.mv.j >= 0 && G.items[s.mv.j] === -1 && !o.includes(s.mv.j)) o.push(s.mv.j);
  return o;
}
// f() reckoned with those spots taken for a moment (-2: a pile on its way)
function withPending(f) { const ps = pendingSpots(); for (const k of ps) G.items[k] = -2; try { return f(); } finally { for (const k of ps) if (G.items[k] === -2) G.items[k] = -1; } }
const wallRoom = () => withPending(() => wallCap() - walledN());
// a new pile on c, empty now: it keeps a way in, or the floor's wall budget still has room for what it walls in
const fitsWall = c => keepsOpen(c) || withPending(() => wallsAdded(c) <= wallCap() - walledN());
// how many piles a new pile on c would wall in (itself, and those beside it it takes the last free side from)
function wallsAdded(c) {
  if (RACKM[c]) return 0;
  const was = G.items[c], js = nbrs(c).filter(j => has(j) && reach(j));
  G.items[c] = -2; let n = reach(c) ? 0 : 1; for (const j of js) if (!reach(j)) n++;
  G.items[c] = was; return n;
}
function keepsOpen(c) {
  if (RACKM[c]) return true;
  const was = G.items[c]; G.items[c] = -2; // a pile there, for a moment
  const ok = reach(c) && nbrs(c).every(j => G.items[j] === -1 || reach(j));
  G.items[c] = was; return ok;
}
// Put n of v down near spot k0, within maxD steps: first an empty display table set to v, then topping up the piles of
// v there (nearest first), then new piles, preferring empty spots beside a pile of v (keep: only where a way in stays
// open, else within the wall budget). how: what a Clunk who hasn't learned it all leaves out (putHow: tbl the tables,
// top the topping up, by the spots beside v). y: the load carries the yellow ticket. Returns how many didn't fit.
const PUT_ALL = { tbl: true, top: true, by: true };
function putNear(k0, v, n, maxD, touched, keep, y, how = PUT_ALL) {
  const yt = c => { if (y) G.yt[c] = 1; };
  const d = new Int16Array(N).fill(-1), q = [k0]; d[k0] = 0;
  for (let h = 0; h < q.length; h++) {
    const c = q[h]; if (d[c] >= maxD) continue;
    for (const k of walkNbrs(c)) { if (d[k] >= 0) continue; d[k] = d[c] + 1; q.push(k); }
  }
  if (how.tbl) for (const c of q) {
    if (n <= 0) break;
    if (tblWants(c, v)) { const m = Math.min(n, capAt(c)); setPile(c, v, m); n -= m; yt(c); POP.set(c, 0); if (touched) touched.push(c); }
  }
  if (how.top) for (const c of q) {
    if (n <= 0) break;
    if (!RACKM[c] && G.items[c] === v && G.cnt[c] < capAt(c) && tblOk(c, v)) { const m = Math.min(n, capAt(c) - G.cnt[c]); setCnt(c, G.cnt[c] + m); n -= m; yt(c); POP.set(c, 0.12); if (touched) touched.push(c); }
  }
  const byV = c => how.by && nbrs(c).some(j => G.items[j] === v), ok = c => free(c) && (!keep || keepsOpen(c));
  while (n > 0) {
    let c = q.find(c => ok(c) && byV(c)) ?? q.find(ok);
    // no spot keeps a way in: the one walling in the fewest piles, within the floor's budget (beside v first, then nearest)
    if (c == null && keep) {
      withPending(() => {
        const left = wallCap() - walledN(); let bs = 1e9;
        if (left > 0) for (const k of q) { if (!free(k)) continue; const w = wallsAdded(k); if (w > left) continue; const s = w * 2 + (byV(k) ? 0 : 1); if (s < bs) { bs = s; c = k; } }
      });
    }
    if (c == null) break;
    const m = Math.min(n, capAt(c)); setPile(c, v, m); n -= m; yt(c); POP.set(c, 0); if (touched) touched.push(c);
  }
  return n;
}
// put down what's carried near k0; returns how many are still carried (Clink needs no way kept in where he planned it;
// what anyone drops anywhere else keeps the budget: botDropHere)
function botUnload(b, k0, maxD, touched, keep = !b.clink) {
  const how = b.clink ? PUT_ALL : putHow(botLv(b));
  while (b.carry.length) {
    const v = b.carry[0]; let n = 0; while (n < b.carry.length && b.carry[n] === v) n++;
    const left = putNear(k0, v, n, maxD, touched, keep, !!b.yt[v], how);
    b.carry.splice(0, n - left); if (left) return left;
  }
  return 0;
}
// put down what's carried right where the robot is: within 2 steps first (topping up a pile of it there, else new
// piles), wider only if there's no room that close, so a slip or a stop leaves things where it happened
function botDropHere(b, k0, touched) { const left = botUnload(b, k0, 2, touched, true); return left ? botUnload(b, k0, 99, touched, true) : 0; }
const botSay = (b, t, c, icn) => FL.push({ x: b.x, y: b.y - 0.9, txt: t, t: 0, c: c || '#7fe3ff', icn });
// what's still carried with nowhere to go: a stray back on the spot it came from, else into the box
function botStow(b, s) {
  if (!b.carry.length) return;
  if (s && s.v >= 0 && G.items[s.src] === -1 && !botSq(s.src) && tblOk(s.src, b.carry[0]) && fitsWall(s.src)) {
    const v = b.carry[0]; let n = 0; while (b.carry[0] === v && n < capAt(s.src)) { n++; b.carry.shift(); }
    setPile(s.src, v, n); if (b.yt[v]) G.yt[s.src] = 1; POP.set(s.src, 0);
  }
  if (b.carry.length) { toBox(b.carry.splice(0), b.yt); panelDirty(); }
}
// stopping work (a rush, switched off): what it carries goes down where it is
function botSettle(b, s) { if (b.carry.length) botDropHere(b, botCell(b)); botStow(b, s); s.mode = 'idle'; s.path = []; }

// ---------- dragging a sleeping robot ----------
// A robot napping on the floor in a rush can be dragged anywhere on the floor, the clearance rack too, a spot at a time
// with the finger, turning as it goes, floating over the piles; it stops at the floor's edge and before another robot.
// Let go and it naps there; it wakes and carries on from wherever it is. Awake robots are busy: they can't be dragged. A
// tap on one still takes from the pile under it.
const napAt = k => robots().find(([b, s]) => botLv(b) && s.mode === 'nap' && botCell(b) === k);
function botDragStart(gs) {
  const at = spotAt(gs.sx, gs.sy); if (!at || !inF(...at)) return false;
  const k = ix(...at);
  const hit = napAt(k); if (!hit) return false;
  Object.assign(gs, { type: 'bot', bot: hit[0], bs: hit[1], k0: k, rk: k });
  return true;
}
// each step toward the finger's spot along the axis it's further off on (STEP_AT)
function botDragMove(gs, e) {
  const b = gs.bot; if (gs.bs.mode !== 'nap') { gs.type = 'done'; return; } // woken under the finger: it's busy again
  const [wx, wy] = s2w(e.clientX, e.clientY);
  for (let guard = 0; guard < 16; guard++) {
    const x = kx(gs.rk), y = ky(gs.rk), rx = wx - x - 0.5, ry = wy - y - 0.5;
    const ox = Math.abs(rx) > STEP_AT ? Math.sign(rx) : 0, oy = Math.abs(ry) > STEP_AT ? Math.sign(ry) : 0; if (!ox && !oy) break;
    const tries = Math.abs(rx) >= Math.abs(ry) ? [[ox, 0], [0, oy]] : [[0, oy], [ox, 0]];
    let moved = false;
    for (const [dx, dy] of tries) {
      if (!dx && !dy) continue;
      const nx = x + dx, ny = y + dy; if (!inF(nx, ny)) continue;
      if (robots().some(([o]) => o !== b && botLv(o) && botCell(o) === ix(nx, ny))) continue;
      gs.rk = ix(nx, ny); moved = true; beep(330, 0.04, 'triangle', 0.02, 1.2); break;
    }
    if (!moved) break;
  }
  const tx = kx(gs.rk) + 0.5, ty = ky(gs.rk) + 0.5;
  if (b.x !== tx || b.y !== ty) { b.x = tx; b.y = ty; }
}
function botDragEnd(gs) { if (gs.bs) { gs.bs.path = []; gs.bs.i = 0; } save(); }
