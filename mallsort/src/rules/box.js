// ---------- the box ----------
// Every delivery, return and free extra lands in the box as shuffled piles of 1–3, in delivery order, never sorted; what
// you buy lands as piles of its own, up to BOX_CAP. A pile is [thing, how many, the Grapevine's ticket]. Taking a pile
// leaves a hole (how many 0) where it was; the box starts afresh once it's completely empty. No limit.
const BOX_CAP = 10;
const boxCount = () => sum(G.box, b => Math.max(0, b[1]));
// the things in the box (tiles left out)
const boxThings = () => sum(G.box, b => b[1] > 0 && b[0] >= 0 && !isFix(b[0]) ? b[1] : 0);
const boxLive = () => G.box.some(b => b[1] > 0);
// things into the box as shuffled piles of 1–3 (y: the lines whose things carry the yellow ticket)
function toBox(list, y) {
  const cn = {}; for (const p of list) cn[p] = (cn[p] || 0) + 1;
  const piles = [];
  for (const p in cn) for (let n = cn[p]; n > 0;) { const m = Math.min(n, 1 + ((Math.random() * 3) | 0)); piles.push(y && y[p] ? [+p, m, 1] : [+p, m]); n -= m; }
  shuffle(piles);
  if (!boxLive()) G.box = [];
  G.box.push(...piles); boxLand();
}
// what's bought: straight into the box, in piles of up to BOX_CAP
function toBoxNow(list) {
  const cn = {}; for (const p of list) cn[p] = (cn[p] || 0) + 1;
  if (!boxLive()) G.box = [];
  for (const p in cn) for (let n = cn[p]; n > 0; n -= BOX_CAP) G.box.push([+p, Math.min(BOX_CAP, n)]);
  boxLand(); panelDirty();
}
// The Box condenser: matching piles merge into the first of them, up to BOX_CAP a pile, every step; whenever things
// land the piles also slide left in order, the holes trimmed (taking a pile still leaves a hole until the next landing).
function boxLand() { if (!lvl('sorter')) return; sortDock(); G.box = G.box.filter(b => b[1] > 0); panelDirty(); }
function sortDock() {
  const seen = new Map(); let ch = false;
  for (const pile of G.box) {
    if (pile[1] <= 0) continue; const o = seen.get(pile[0]);
    if (o && o[1] < BOX_CAP) { const n = Math.min(pile[1], BOX_CAP - o[1]); o[1] += n; pile[1] -= n; if (pile[2]) o[2] = 1; ch = true; if (pile[1] > 0) seen.set(pile[0], pile); }
    else seen.set(pile[0], pile);
  }
  if (ch) panelDirty();
}
