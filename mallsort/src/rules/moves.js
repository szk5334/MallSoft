// ---------- moving things: hands, taps, holds, shoves and pulls ----------
const HOLD = 380; // ms: a press and hold
// Your hands hold UV('carry') in a line; the front run (the first thing and those of its kind right after it) is what
// goes down. Full hands shake.
const cap = () => UV('carry');
const handFull = () => { if (G.hand.length < cap()) return false; sErr(); handShake(); return true; };
const runLen = () => { if (!G.hand.length) return 0; let n = 1; while (n < G.hand.length && G.hand[n] === G.hand[0]) n++; return n; };
// a thing tapped in your hands comes to the front with the rest of its kind, the others keeping their order; returns
// how many moved (0: already in front)
function toFront(v) {
  if (G.hand[0] === v) return 0;
  const run = G.hand.filter(p => p === v); G.hand.splice(0, G.hand.length, ...run, ...G.hand.filter(p => p !== v));
  save(); return run.length;
}

// ---------- the floor by hand ----------
// A tap: a pile, take one (walled in, it shakes with a padlock); an empty spot, put the front run down; a robot's or
// unload square shakes. With a tool armed the tap is the tool's (rules/marks.js).
function floorTap(x, y) {
  if (ovOpen() || !inF(x, y)) return;
  const k = ix(x, y);
  if (armed('rehome') || armed('repack')) { relayTap(k); return; }
  if (armed('bcn') || armed('hold')) { armTap(k); return; }
  if (botSq(k)) { shakeSpot(k); return; }
  if (G.items[k] !== -1 && !reach(k)) { lockedSpot(k); return; }
  if (G.items[k] !== -1) pickAt(k);
  else if (G.hand.length) putAt(k);
}
// what a hold on empty spot k does: 'lift' an applied rack, table or unload square, 'apply' the tile first in your
// hands, or nothing
const holdEmpty = k => G.items[k] !== -1 ? null : G.uld[k] ? 'lift' : applied(k) ? (botSq(k) ? null : 'lift') : isFix(G.hand[0]) && canApply(k) ? 'apply' : null;
// A hold: on a pile with its thing in front of your hands, add the front run; on another pile, take it all; on an
// empty spot, apply or lift (else a tap).
function floorHold(x, y) {
  if (ovOpen() || !inF(x, y)) return;
  const k = ix(x, y), he = holdEmpty(k);
  if (he === 'lift') { liftAt(k); return; }
  if (he === 'apply') { applyAt(k); return; }
  if (G.items[k] === -1 && isFix(G.hand[0])) { shakeSpot(k); return; }
  if (G.items[k] === -1) { floorTap(x, y); return; }
  if (!reach(k)) { lockedSpot(k); return; }
  if (G.hand.length && G.hand[0] === G.items[k]) addAt(k); else takeAll(k);
}
// take one; it flies to its own slot in your hands
function pickAt(k) {
  const v = G.items[k];
  if (handFull()) return;
  ytInto(G.yh, G.hand, v, G.yt[k]);
  G.hand.push(v);
  if (G.cnt[k] <= 1) { clearSpot(k); feel('emptied', k); } else setCnt(k, G.cnt[k] - 1);
  sPick();
}
// the whole pile, as many as your hands hold
function takeAll(k) {
  const v = G.items[k];
  if (handFull()) return;
  const n = Math.min(G.cnt[k], cap() - G.hand.length);
  ytInto(G.yh, G.hand, v, G.yt[k]);
  for (let i = 0; i < n; i++) G.hand.push(v);
  if (G.cnt[k] <= n) { clearSpot(k); feel('emptied', k); } else setCnt(k, G.cnt[k] - n);
  sPick();
}
// from the box: one, or the whole pile (all), as many as your hands hold
function takeBox(i, all) {
  const pile = G.box[i]; if (!pile || pile[1] <= 0) return;
  if (handFull()) return;
  const n = all ? Math.min(pile[1], cap() - G.hand.length) : 1;
  ytInto(G.yh, G.hand, pile[0], pile[2]);
  for (let j = 0; j < n; j++) G.hand.push(pile[0]);
  pile[1] -= n; if (!boxLive()) G.box = []; sPick(); save();
}
// The front run down on an empty spot, as much as it holds: not a robot's or unload square; a tile never on the
// clearance rack or an applied spot; a table only what it takes. It glides there from your hands.
const putOk = k => { const v0 = G.hand[0]; return !!G.hand.length && canPlace(k) && !(isFix(v0) && (RACKM[k] || applied(k))) && tblOk(k, v0); };
function putAt(k) {
  if (!putOk(k)) { shakeSpot(k); return; }
  const v = G.hand[0], n = Math.min(runLen(), capAt(k)), rs = handRects().slice(0, n); G.hand.splice(0, n);
  setPile(k, v, n); G.yt[k] = G.yh[v] ? 1 : 0; tidyPut();
  if (!fxPut(k, Array(n).fill(v), rs)) POP.set(k, 0);
  sDrop(); feel('filled', k, 0);
}
// the front run onto its own pile, as much as fits
function addAt(k) {
  const v = G.items[k], room = capAt(k) - G.cnt[k];
  if (!G.hand.length || G.hand[0] !== v || room <= 0 || !tblOk(k, v)) { shakeSpot(k); return; }
  const n = Math.min(room, runLen()), rs = handRects().slice(0, n); G.hand.splice(0, n);
  setCnt(k, G.cnt[k] + n); if (G.yh[v]) G.yt[k] = 1; tidyPut();
  if (!fxPut(k, Array(n).fill(v), rs)) POP.set(k, 0.12);
  sDrop(); feel('filled', k, G.cnt[k] - n);
}

// ---------- shoving and pulling ----------
// A shove moves a line (a pile and every pile or applied spot right after it) one spot along into the first empty spot
// ahead; a pull draws in the line behind an empty spot. What moves takes its marks, ticket and walled-in time; an
// applied rack or table takes its pile; neither it nor a tile ever goes onto the clearance rack. Like piles pushed
// together merge: the one pushed into fills to its cap, the rest stays (a pile covered over never merges; a table only
// takes its line). Off the bottom of the clearance rack a pile goes into the box.
const likeRoom = (a, b) => a !== b && !applied(a) && G.items[a] >= 0 && G.items[a] === G.items[b] && tblOk(b, G.items[a]) && digFade(a) < 1 && digFade(b) < 1 ? capAt(b) - G.cnt[b] : 0;
const digOpen = j => j >= 0 && !digWall(j);
const fixBlocked = (line, d) => line.some(i => fixedHere(i) && RACKM[step(i, d)]);
// spot a's pile and what's applied there to the empty spot b
function digMove(a, b) {
  setPile(b, G.items[a], G.cnt[a]); G.hid[b] = G.hid[a]; G.bcn[b] = G.bcn[a]; G.hold[b] = G.hold[a]; G.yt[b] = G.yt[a]; clearSpot(a); G.hid[a] = -1;
  G.shelf[b] = G.shelf[a]; G.shelf[a] = 0; G.tbl[b] = G.tbl[a]; G.tbl[a] = -1; G.tblL[b] = G.tblL[a]; G.tblL[a] = -1;
  POP.set(b, 0.2); tidyMoved(G.items[b]);
}
// the pile on a pushed into the like pile on b; returns how many went
function pileInto(a, b) {
  const n = Math.min(G.cnt[a], likeRoom(a, b)); if (n <= 0) return 0;
  setCnt(b, G.cnt[b] + n); setCnt(a, G.cnt[a] - n); if (G.yt[a]) G.yt[b] = 1; tidyMoved(G.items[b]);
  if (G.cnt[a] <= 0) { clearSpot(a); G.hid[a] = -1; feel('emptied', a); }
  POP.set(b, 0.12); feel('filled', b, G.cnt[b] - n); return n;
}
// the piles on these spots, one spot along d (the far end first)
function digShift(line, d) { for (let i = line.length - 1; i >= 0; i--) { digMove(line[i], step(line[i], d)); feel('pushed', line[i], d); } }
function shoveLine(k, d) { const line = [k]; let n = step(k, d); while (digOpen(n) && occ(n)) { line.push(n); n = step(n, d); } return { line, n }; }
// Shove the line from k along d: true it moved; false it can't; 'merge' a pile merged into the like pile ahead; 'edge'
// it would go off the bottom but the drag isn't a whole spot past the edge yet (valve false). A line with nowhere to go
// squeezes its like piles together, nearest the finger first.
function digShove(k, d, valve = true) {
  if (!occ(k) || digWall(k)) return false;
  const { line, n } = shoveLine(k, d);
  if (line.length > 1 && pileInto(k, line[1])) return 'merge';
  if (digOpen(n)) { if (fixBlocked(line, d)) return false; digShift(line, d); return true; }
  for (let i = 1; i < line.length - 1; i++) if (pileInto(line[i], line[i + 1])) return 'merge';
  if (d[1] === 1 && n < 0 && !fixedHere(line[line.length - 1])) {
    if (fixBlocked(line.slice(0, -1), d)) return false;
    if (!valve) return 'edge'; digToBox(line.pop()); digShift(line, d); return true;
  }
  return false;
}
// off the bottom edge: the pile into the box as piles of 1–3, flying there from where it hung
function digToBox(k) {
  const v = G.items[k], n = G.cnt[k], y = G.yt[k] ? { [v]: 1 } : null; clearSpot(k); toBox(Array(n).fill(v), y);
  G.hid[k] = -1; panelDirty(); hangFly(k, v);
}
// the line behind the empty spot e, against d (nearest first)
function lineBehind(e, d) {
  const back = [-d[0], -d[1]], line = []; let b = step(e, back);
  while (digOpen(b) && occ(b)) { line.push(b); b = step(b, back); }
  return line;
}
// one straight pull of the line behind the empty spot e (against d) into it
function digPull(e, d) {
  if (occ(e) || digWall(e)) return false;
  const line = lineBehind(e, d).reverse(); if (!line.length || fixBlocked(line, d)) return false;
  digShift(line, d); return true;
}
// A pull is a snake: the first step draws in the line behind the empty spot under the finger (s.k), and each step
// moves every pile of it into the spot the one ahead left, the front one onto the finger's last spot. False: it
// can't go (nothing behind: s.type becomes 'done').
function snakeStep(s, d) {
  if (!s.body && !(s.body = lineBehind(s.k, d)).length) { shakeSpot(s.k); s.type = 'done'; return false; }
  const c = step(s.k, d);
  if (!digOpen(c) || occ(c) || (fixedHere(s.body[0]) && RACKM[s.k]) || s.body.some((a, i) => i && fixedHere(a) && RACKM[s.body[i - 1]])) return null;
  let to = s.k;
  for (const a of s.body) { digMove(a, to); to = a; }
  feel('pushed', to, d);
  s.body = [s.k, ...s.body.slice(0, -1)]; s.k = c;
  return true;
}
