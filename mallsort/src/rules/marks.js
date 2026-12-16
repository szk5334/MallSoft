// ---------- marks: beacons and ✕ ----------
// A beacon (G.bcn[k]: 1 yours, 2 the robots') stands for its pile's color and its picture, one to a color and one to a
// picture: a new one sharing either takes over. Clink pulls toward it, Clunk starts a new line beside its color's,
// Clink 5 shoves racks to it, Sweep keeps it as the home; no robot lifts its pile. ✕ (G.hold[k]) marks a pile to stay:
// no robot lifts, swaps, shoves or relocates it, Sweep and Rehome leave it, and it isn't for sale to new customers. A
// pile is a beacon or ✕, never both; marks belong to their pile, moving and going with it.
const bcnAt = k => !!(G && G.bcn[k]);
const holdAt = k => !!(G && G.hold[k]);
// a pile no robot lifts
const keepPut = k => bcnAt(k) || holdAt(k);
// a pile that can carry a mark: on the storage floor, not a tile's
const markable = k => k < FN && G.items[k] >= 0 && !isFix(G.items[k]);
function holdToggle(k) { return markable(k) && holdSet(k, !G.hold[k]); }
function holdSet(k, on, pop = true) {
  G.hold[k] = on ? 1 : 0; if (on) G.bcn[k] = 0;
  if (pop) POP.set(k, 0.12); sTick(); floorDirty(); save(); return true;
}
// ✦ on one of the robots' beacons makes it yours
function bcnToggle(k) { return markable(k) && bcnSet(k, G.bcn[k] !== 1); }
function bcnSet(k, on, pop = true) {
  const v = G.items[k];
  if (!on) G.bcn[k] = 0;
  else { for (let j = 0; j < FN; j++) if (j !== k && G.bcn[j] && G.items[j] >= 0 && (colOf(G.items[j]) === colOf(v) || picOf(G.items[j]) === picOf(v))) G.bcn[j] = 0; G.bcn[k] = 1; G.hold[k] = 0; }
  if (pop) POP.set(k, 0.12); sTick(); floorDirty(); save(); return true;
}
// the beacons by color and by picture: the spot of each
function bcnMaps(items = G.items, bcn = G.bcn) {
  const col = {}, pic = {};
  for (let k = 0; k < FN; k++) { const v = items[k]; if (bcn[k] && v >= 0 && !isFix(v)) { col[colOf(v)] = k; pic[picOf(v)] = k; } }
  return { col, pic };
}
// the beacon of v's color, and the one v answers to (its color's, else its picture's); -1: none
const bcnColFor = v => { const k = bcnMaps().col[colOf(v)]; return k == null ? -1 : k; };
function bcnFor(v, items = G.items, bcn = G.bcn) { const m = bcnMaps(items, bcn), c = m.col[colOf(v)]; return c != null ? c : m.pic[picOf(v)] ?? -1; }
// Clink's pull toward the beacons: each pile minus its distance to its color's beacon, else half its distance to its
// picture's
function bcnGather() {
  const m = bcnMaps(); let a = 0;
  for (let k = 0; k < FN; k++) {
    const v = G.items[k]; if (v < 0 || isFix(v) || G.bcn[k]) continue;
    const c = m.col[colOf(v)]; if (c != null) { a -= cheb(k, c); continue; }
    const p = m.pic[picOf(v)]; if (p != null) a -= cheb(k, p) / 2;
  }
  return a;
}

// ---------- the armed tool ----------
// One tool at a time is armed, and the next tap on the floor is its: ✦ (bcn) or ✕ (hold), shown in the tool row once a
// robot is hired; or Rehome a color or Repack a bay (rehome, repack, armed by buying them, with what they'll cost).
// Arming one lets go of the other; a card, the store or photo mode opening lets go of any.
let ARM = null;
const armed = id => !!ARM && ARM.id === id;
const bcnShown = () => robots().some(([b]) => botLv(b));
function arm(id, price) { ARM = id ? { id, price } : null; bcnBtn(); sTick(); }
function disarm() { if (!ARM) return; ARM = null; bcnBtn(); }
// A tap with ✦ or ✕ armed. The thing in front in your hands, tapped onto its own pile or an empty storage spot, goes
// down there (as much as fits; none on a full or walled-in pile) and the pile is marked. Any other pile on the storage
// floor is marked, or unmarked, with nothing taken. Empty hands on an empty spot: nothing, still armed. Anything else
// shakes and stays armed. A mark made or unmade lets the tool go.
function armTap(k) {
  const v = G.items[k], h = G.hand.length ? G.hand[0] : -1, bcn = armed('bcn'), mark = (on, pop) => bcn ? bcnSet(k, on, pop) : holdSet(k, on, pop);
  if (v === -1 && h === -1) return;
  if (h >= 0 && !isFix(h) && k < FN && (v === -1 || v === h)) {
    if (v === -1) { if (!putOk(k)) { shakeSpot(k); return; } putAt(k); mark(true, false); }
    else { if (reach(k) && G.cnt[k] < capAt(k) && tblOk(k, h)) addAt(k); mark(true, false); }
    ARM = null; bcnBtn(); return;
  }
  if (markable(k)) { mark(bcn ? G.bcn[k] !== 1 : !G.hold[k], true); ARM = null; bcnBtn(); } else shakeSpot(k);
}
// A tap with Rehome a color or Repack a bay armed: Rehome takes a pile on the storage floor (its color); Repack any spot
// of a bay with things in it. The stars go then; anything else shakes and it stays armed.
function relayTap(k) {
  const rp = ARM.id === 'repack';
  const ok = k < FN && (rp ? repackBay(Math.floor(kx(k) / BAY)) : G.items[k] >= 0 && !isFix(G.items[k]) && rehome(k).length > 0);
  if (!ok) { shakeSpot(k); sErr(); return; }
  spend(ARM.price); starDip();
  const day = ncDay();
  if (rp) { if (G.rpD !== day) { G.rpD = day; G.rpN = 0; } G.rpN++; }
  else { if (G.rehD !== day) { G.rehD = day; G.rehN = 0; } G.rehN++; }
  ARM = null; bcnBtn(); feel('bought'); sThud(); save();
}
