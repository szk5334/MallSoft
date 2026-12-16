// ---------- the robots' beacons ----------
// Once the robots manage beacons (a step on the Robots path), while any robot works (looked at every half second) they
// keep one beacon (G.bcn 2, a silver ✦) on each color with none of yours: on the heart of its biggest touching group
// (by things), the pile with the most of its color within one spot (ties: the first), staying put while that pile is
// still in the biggest group. One to a color and a picture: the biggest colors choose first, and a pile whose picture
// already has a beacon is passed over. ✕ piles never carry one; a beacon of yours is never moved. Switched off, theirs
// stay where they are.
let BT_T = 0;
const bcnBots = () => lvl('bcnbot') > 0;
function bcnTend(dt) {
  if (!bcnBots() || (BT_T -= dt) > 0) return;
  BT_T = 0.5;
  if (robots().some(([b]) => botLv(b) && botWorks(b))) bcnTendNow();
}
function bcnTendNow() {
  if (!bcnBots()) return;
  const mine = new Set(), want = new Map(), tc = new Set(), tp = new Set();
  for (let k = 0; k < FN; k++) if (G.bcn[k] === 1 && G.items[k] >= 0 && !isFix(G.items[k])) { tc.add(colOf(G.items[k])); tp.add(picOf(G.items[k])); mine.add(k); }
  const pile = k => k < FN && G.items[k] >= 0 && !isFix(G.items[k]) && !G.hold[k];
  // each color's biggest group: its spots, and how many things
  const groups = [], seen = new Uint8Array(FN);
  for (let k = 0; k < FN; k++) {
    if (seen[k] || !pile(k)) continue;
    const c = colOf(G.items[k]), g = [], q = [k]; seen[k] = 1; let n = 0;
    while (q.length) { const j = q.pop(); g.push(j); n += G.cnt[j]; for (const i of nbrs(j)) if (!seen[i] && pile(i) && colOf(G.items[i]) === c) { seen[i] = 1; q.push(i); } }
    if (!tc.has(c)) { const o = groups[c]; if (!o || n > o.n) groups[c] = { c, g, n }; }
  }
  for (const gr of groups.filter(Boolean).sort((a, b) => b.n - a.n)) {
    const ok = k => !tp.has(picOf(G.items[k]));
    let best = gr.g.find(k => G.bcn[k] === 2 && ok(k)) ?? -1;
    if (best < 0) {
      let bs = -1;
      for (const k of gr.g) {
        if (!ok(k)) continue;
        let sc = 0; for (const j of gr.g) if (cheb(j, k) <= 1) sc += G.cnt[j];
        if (sc > bs || (sc === bs && k < best)) { bs = sc; best = k; }
      }
    }
    if (best >= 0) { want.set(best, 1); tp.add(picOf(G.items[best])); }
  }
  let ch = false;
  for (let k = 0; k < FN; k++) {
    const to = mine.has(k) ? 1 : want.has(k) ? 2 : 0;
    if ((G.bcn[k] === 2 || to === 2) && G.bcn[k] !== to && G.bcn[k] !== 1) { G.bcn[k] = to; ch = true; }
  }
  if (ch) floorDirty();
}
