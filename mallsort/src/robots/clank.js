// ---------- Clank, the box robot ----------
// He lives in the 📦 box, never on the floor: a robot like Clunk and Clink, in teal, rolling about over the box tray's
// piles. He sorts the box by color in palette order (red … cream), from level 2 by picture within a color; tiles at the
// far end; holes last, where the box trims them. He never merges.
// He sorts by swapping: he rolls to the nearest pile out of place and lifts it (its slot shows empty), rolls to the
// nearest slot that wants its key and doesn't have it, swaps it for the pile there, then carries that one on, until his
// hands come up empty (a hole) or he brings it back where he lifted the first. The pile he holds stays in the box all
// along, in the slot he lifted it from (L), so the box's count never changes under him. A pile he can't place he leaves
// until the box changes (skip).
// Nothing moves under your finger: he works only while nobody touches the play screen (calmIn), nor while the tray is
// pressed or scrolled by a finger; a finger down and he sets down what he holds and says '?'. Levels: 1 by color, 2 by
// picture too and twice as fast, 3 faster again, 4 a second Clank. With nothing to sort he rolls home and sits: the
// first empty slot past the box's last pile (the second Clank the one after). His place is in slots (x a column, y a
// row of 3); not saved.
const CK_SPD = [0, 2.5, 5, 7.5, 7.5], CK_BEAT = [0, 0.25, 0.15, 0.1, 0.1], CK_HOLE = 2e9;
// bots: each Clank; moved: the pile just put in place (its glow), hop: when; sayN: counts what he said (the panel's key);
// n: the box's length as last seen
const CK = { bots: [], moved: new Set(), hop: -1e9, sayN: 0 };
const clankLv = () => G ? lvl('clank') : 0;
// where a pile goes: things by color, then (from his second level) by picture; tiles last
const ckKey = b => isFix(b[0]) ? 1e9 : (d => d ? d.b * 128 + (clankLv() >= 2 ? d.g : 0) : 1e9 - 1)(dec(b[0]));
// a slot's key, a hole last of all
const ckK = i => G.box[i] && G.box[i][1] > 0 ? ckKey(G.box[i]) : CK_HOLE;
// the key each slot wants: every slot's, sorted
const ckWantK = () => G.box.map((_, i) => ckK(i)).sort((a, b) => a - b);
const ckXY = i => [Math.floor(i / 3), i % 3];
const ckDist = (b, i) => { const [x, y] = ckXY(i); return Math.hypot(x - b.x, y - b.y); };
// his home: past the last pile
const ckHome = i => G.box.length + i;
const ckAtHome = (b, i) => { const [x, y] = ckXY(ckHome(i)); return b.x === x && b.y === y; };
// a step toward slot i; true once he's there
function ckWalk(b, i, dt) {
  const [tx, ty] = ckXY(i), dx = tx - b.x, dy = ty - b.y, d = Math.hypot(dx, dy), s = CK_SPD[clankLv()] * dt;
  if (d > s) { b.x += dx / d * s; b.y += dy / d * s; b.wob += dt; b.moving = true; return false; }
  b.x = tx; b.y = ty; b.moving = false; return true;
}
// the Clanks there are: one, two from level 4 (the second starts at the box's far end)
function ckBots() {
  const n = clankLv() >= 4 ? 2 : clankLv() ? 1 : 0;
  while (CK.bots.length < n) { const [x, y] = ckXY(ckHome(CK.bots.length)); CK.bots.push({ x, y, L: -1, ref: null, to: -1, beat: 0, wob: 0, moving: false, on: false, asked: false, say: '', sayAt: -1e9 }); }
  CK.bots.length = n; return CK.bots;
}
// is there sorting to do: a key out of order, or a hole at the end to trim
function clankWork() {
  if (!clankLv() || !G.box.length) return false;
  if (G.box[G.box.length - 1][1] <= 0) return true;
  for (let i = 1; i < G.box.length; i++) if (ckK(i) < ckK(i - 1)) return true;
  return false;
}
const ckBusyIn = b => b.L >= 0 || b.to >= 0;
// he says what Clunk says, over his head: '?' when a finger stops him mid-sort, '♪' as the box comes out sorted
function clankSay(b, t) { b.say = t; b.sayAt = performance.now(); CK.sayN++; }
// set down what he holds (it never left its slot) and stop
function ckDrop(b) { b.L = -1; b.ref = null; b.to = -1; b.beat = 0; b.moving = false; panelDirty(); }
// the slots the other Clank is busy with
const ckTaken = (o, s) => !!o && (o.L === s || o.to === s);
// where what he holds goes next: the nearest slot that wants its key and doesn't have it, else back where he lifted it
// (-1: nowhere)
function ckDest(b, o) {
  const K = ckK(b.L), wk = ckWantK(); let best = -1, bd = Infinity;
  for (let s = 0; s < G.box.length; s++) {
    if (s === b.L || ckTaken(o, s) || wk[s] !== K || ckK(s) === K) continue;
    const d = ckDist(b, s); if (d < bd) { bd = d; best = s; }
  }
  return best >= 0 ? best : wk[b.L] === K ? b.L : -1;
}
// what to lift next: the nearest pile out of place (the other Clank's apart)
function ckLiftAt(b, o) {
  const wk = ckWantK(); let best = -1, bd = Infinity;
  for (let i = 0; i < G.box.length; i++) {
    if (G.box[i][1] <= 0 || ckK(i) === wk[i] || ckTaken(o, i) || (b.skip && b.skip.has(i))) continue;
    const d = ckDist(b, i); if (d < bd) { bd = d; best = i; }
  }
  return best;
}
// he's at his slot: lift, swap, or set down
function ckAct(b, o) {
  const at = b.to;
  if (b.L < 0) { // lifting
    if (G.box[at] && G.box[at][1] > 0 && ckK(at) !== ckWantK()[at] && !ckTaken(o, at)) {
      b.L = at; b.ref = G.box[at]; const d = ckDest(b, o);
      if (d < 0 || d === at) { (b.skip ||= new Set()).add(at); ckDrop(b); return; }
      b.to = d;
    } else b.to = -1;
    panelDirty(); return;
  }
  if (at === b.L) { ckDrop(b); return; } // back where he lifted the first: set it down
  // still a slot that wants what he holds? else on to the next that does
  if (ckTaken(o, at) || ckK(at) === ckK(b.L) || ckWantK()[at] !== ckK(b.L)) { b.to = ckDest(b, o); if (b.to < 0) ckDrop(b); return; }
  const box = G.box; [box[b.L], box[at]] = [box[at], box[b.L]];
  CK.moved = new Set([box[at]]); CK.hop = performance.now(); b.ref = box[b.L]; panelDirty(); for (const x of CK.bots) x.skip = null;
  if (box[b.L][1] <= 0) { ckDrop(b); return; } // his hands come up empty: a hole
  b.to = ckDest(b, o); if (b.to < 0) ckDrop(b);
}
function ckStepBot(b, o, dt) {
  const lv = clankLv();
  if (b.L >= 0 && (G.box[b.L] !== b.ref || b.ref[1] <= 0)) ckDrop(b); // the box changed under him (a delivery compacting, the condenser emptying it)
  if (b.to < 0) { const i = ckLiftAt(b, o); if (i < 0) { ckWalk(b, ckHome(CK.bots.indexOf(b)), dt); return; } b.to = i; b.on = true; b.asked = false; }
  if (b.beat > 0) { b.beat -= dt; if (b.beat <= 0) { b.beat = 0; ckAct(b, o); } return; }
  if (ckWalk(b, b.to, dt)) b.beat = CK_BEAT[lv];
}
// every step: they work only while there's sorting to do and nobody touches the play screen
function clankStep(dt) {
  const bots = ckBots(); if (!bots.length) return;
  if (CK.n !== G.box.length) { CK.n = G.box.length; for (const b of bots) b.skip = null; } // the box grew or shrank: try every pile again
  if (calmIn() > 0 || pressing || panScroll) {
    for (const b of bots) if (b.on) { if (ckBusyIn(b) || b.moving) ckDrop(b); if (!b.asked) { b.asked = true; clankSay(b, '?'); } }
    return;
  }
  // holes at the box's end go at once
  if (!bots.some(b => b.L >= 0)) { let cut = false; while (G.box.length && G.box[G.box.length - 1][1] <= 0) { G.box.pop(); cut = true; } if (cut) panelDirty(); }
  if (!clankWork()) {
    for (const b of bots) { if (ckBusyIn(b)) ckDrop(b); b.skip = null; }
    if (bots.some(b => b.on)) { bots.forEach(b => { b.on = false; }); clankSay(bots[0], '♪'); }
    bots.forEach((b, i) => { if (!ckAtHome(b, i)) ckWalk(b, ckHome(i), dt); else b.moving = false; }); // home, past the last pile
    return;
  }
  bots.forEach((b, i) => ckStepBot(b, bots[1 - i], dt));
}
// his next move, for the loop's sleep: every frame while he works (he's moving), else when the screen goes calm
function clankDue() {
  const home = CK.bots.some((b, i) => !ckAtHome(b, i));
  if ((!clankWork() && !home) || !isFinite(calmIn())) return Infinity;
  if (calmIn() > 0) return calmIn();
  if (!clankWork()) return 0; // rolling home
  const b = CK.bots; return b.some(x => ckBusyIn(x) || x.moving) || (b.length && ckLiftAt(b[0], b[1]) >= 0) || G.box[G.box.length - 1][1] <= 0 ? 0 : Infinity;
}
