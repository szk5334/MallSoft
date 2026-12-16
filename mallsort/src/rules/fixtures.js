// ---------- fixtures: what's bought as tiles ----------
// A shelf rack, an unload square or a display table lands in the box as a tile. A tile goes in your hands, the box and
// on the floor as a pile like anything else, but it's never stock: customers never ask for one, the supplier never
// counts one, tidiness ignores it, the robots leave it in the box, and it never goes on the clearance rack. Press and
// hold an empty storage spot with one first in your hands to apply it (G.shelf, G.uld, G.tbl); press and hold an empty
// applied one to lift it back up as its tile.
// - A shelf rack holds a bigger pile of any one thing, always in reach. Applied, it shoves and pulls with its line, its
//   pile with it; empty, it's a free side.
// - An unload square is one more place the Clunks unpack the box; a robot square, a wall.
// - A display table takes only what the season lets it (rules/seasons.js); it moves and frees a side as a rack does.
const RACK_T = FIX0, ULD_T = FIX0 + 2, TBL_T = FIX0 + 3;
const isRackT = v => v === RACK_T, isUldT = v => v === ULD_T, isTblT = v => v === TBL_T;
const FIX_CODE = { rack: RACK_T, uld: ULD_T, table: TBL_T };
const fixCodeOf = id => FIX_CODE[id] ?? -1;
const fixName = v => isRackT(v) ? 'shelf rack' : isUldT(v) ? 'unload square' : isTblT(v) ? 'display table' : 'it';
// a rack or a table applied to spot k
const applied = k => !!(G.shelf[k] || tblAt(k));
// what never goes onto the clearance rack: an applied rack or table, or a tile
const fixedHere = k => applied(k) || isFix(G.items[k]);
// the tiles of a kind you have: on the floor, in your hands, in the box
function tileCount(is) {
  let n = 0;
  for (let k = 0; k < N; k++) if (is(G.items[k])) n += G.cnt[k];
  for (const v of G.hand) if (is(v)) n++;
  for (const [p, m] of G.box) if (m > 0 && is(p)) n += m;
  return n;
}
// every one you have, applied or as a tile
const rackCount = () => G.shelf.reduce((a, s) => a + (s ? 1 : 0), 0) + tileCount(isRackT);
const uldCount = () => G.uld.reduce((a, s) => a + (s ? 1 : 0), 0) + tileCount(isUldT);
const tblCount = () => tblSpots().length + tileCount(isTblT);
const fixCount = id => id === 'rack' ? rackCount() : id === 'uld' ? uldCount() : tblCount();
// where one can be applied: an empty storage spot with nothing applied, not a robot's square
const canApply = k => !RACKM[k] && !botSq(k) && G.items[k] === -1 && !applied(k);
function applyAt(k) {
  const v = G.hand[0];
  if (!isFix(v) || !canApply(k)) { shakeSpot(k); return false; }
  G.hand.shift();
  if (isRackT(v)) G.shelf[k] = 1; else if (isUldT(v)) { G.uld[k] = 1; resetBots(); } else tblDown(k);
  POP.set(k, 0); sDrop(); save(); return true;
}
// an empty applied rack, table or unload square back into your hands as its tile
const appliedCode = k => G.shelf[k] ? RACK_T : tblAt(k) ? TBL_T : -1;
const unapply = k => { if (tblAt(k)) tblUp(k); G.shelf[k] = 0; G.tbl[k] = -1; };
function liftAt(k) {
  if (G.uld[k] && G.items[k] === -1) { if (handFull()) return false; G.hand.push(ULD_T); G.uld[k] = 0; resetBots(); sPick(); save(); return true; }
  if (!applied(k) || G.items[k] !== -1 || botSq(k)) { shakeSpot(k); return false; }
  if (handFull()) return false;
  G.hand.push(appliedCode(k)); unapply(k); sPick(); save(); return true;
}
// a robot hired onto an applied spot: it goes back in the box as its tile
function fixToBox(k) { if (!applied(k)) return; const v = appliedCode(k); unapply(k); toBoxNow([v]); }
// a tile thrown away from its card (a table's forgets the table last lifted)
function fixTrash(v) { const i = G.hand.indexOf(v); if (i >= 0) G.hand.splice(i, 1); if (isTblT(v)) G.tblUp.pop(); save(); }
