// ---------- the soft hint ----------
// In a rush with orders waiting, after HINT_S of game time with no progress (nothing picked up into your hands, nothing
// handed over), and again every HINT_S while still stuck, it points at the first line wanted that your hands don't
// already cover and that's somewhere: those piles pulse for HINT_SHOW s (view/floor.js, view/panel.js). It never moves
// anything and says nothing. HINT: what it points at ({p}, or a wild line's {w, v, p: -1}), with t (s left), bay (the
// scroll bar's bay to light, -1: none) and box (only in the box).
const HINT_S = 8, HINT_SHOW = 2.4;
let hintT = 0, hintHand = 0, HINT = null;
const hintOn = () => G.phase === 'rush' && HS.some(h => h.open && h.cust);
// progress: the count starts again
function hintPoke() { hintT = 0; if (HINT) { HINT = null; floorDirty(); } }
const hintFits = (t, q) => t.w ? fitsWild(t, q) : q === t.p;
// where it is: the floor's piles that fit (the clearance rack's too), and whether the box holds some
function hintWhere(t) {
  if (typeof t === 'number') t = { p: t };
  const ks = []; for (let k = 0; k < N; k++) if (G.items[k] >= 0 && G.cnt[k] > 0 && hintFits(t, G.items[k])) ks.push(k);
  return { ks, box: G.box.some(b => b[1] > 0 && hintFits(t, b[0])) };
}
// the orders in the list's order, your hands set against each one's wants in turn (its plain lines, then its wild
// line); the first want your hands don't cover that's somewhere to be found (null: none)
function hintLine() {
  const hand = {}; for (const p of G.hand) hand[p] = (hand[p] || 0) + 1;
  for (const [hs] of byArrival()) {
    if (!hs.open) continue;
    const os = hs.cust.order;
    for (const o of [...os.filter(o => !o.w), ...os.filter(o => o.w)]) {
      const need = o.n - o.got; if (need <= 0) continue;
      let have = 0;
      for (const q in hand) if (have < need && hand[q] > 0 && fits(o, +q)) { const x = Math.min(need - have, hand[q]); have += x; hand[q] -= x; }
      if (have >= need) continue;
      const t = o.w ? { w: o.w, v: o.v, p: -1 } : { p: o.p };
      const w = hintWhere(t); if (w.ks.length || w.box) return t;
    }
  }
  return null;
}
// the bay holding the pile nearest the screen (-1: one is on screen, or none on the floor)
function hintBay(ks) {
  if (!ks.length || ks.some(onView)) return -1;
  let best = -1, bd = 1e9; for (const k of ks) { const x = k % W, d = x < VIEWF ? VIEWF - x : x - (VIEWF + BAY - 1); if (d < bd) { bd = d; best = x; } }
  return Math.floor(best / BAY);
}
function hintShow() {
  const tg = hintLine(); if (!tg) return;
  const w = hintWhere(tg);
  HINT = { ...tg, t: HINT_SHOW, bay: hintBay(w.ks), box: !w.ks.length && w.box };
  floorDirty(); hintSeen(w.box);
}
function hintStep(dt) {
  if (!hintOn()) { hintT = 0; HINT = null; hintHand = G.hand.length; return; }
  if (G.hand.length > hintHand) hintPoke(); hintHand = G.hand.length;
  if (HINT) { HINT.t -= dt; if (HINT.t <= 0) { HINT = null; floorDirty(); mmDirty(); } }
  hintT += dt; if (hintT >= HINT_S) { hintT = 0; hintShow(); }
}
const hintDue = () => hintOn() ? Math.max(0, HINT_S - hintT) : Infinity;
