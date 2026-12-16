// ---------- what the store sells ----------
// sec: u Upgrades (by level, taking effect at once; the shelf rack, unload square and display table come as tiles),
// c Charges, o One-time, t Timed (all acting at once). cost: a list price, or one for each level; costF: a price worked
// out; show: whether it's offered now (also its card's cardHere).
const STORE = [
  { id: 'sweep', sec: 'c', cost: 15 }, { id: 'flash', sec: 'c', cost: 15 },
  { id: 'freeze', sec: 'c', cost: 20 }, { id: 'rushdel', sec: 'c', cost: 25 },
  { id: 'night', sec: 'c', cost: 80 },
  { id: 'rehome', sec: 'c', costF: () => rehCost() },
  { id: 'repack', sec: 'c', costF: () => rpCost() },
  { id: 'reissue', sec: 'c', costF: () => reissueFrom() },
  { id: 'clearout', sec: 'o', cost: 25 },
  { id: 'happy', sec: 't', cost: 30 },
  { id: 'lights', sec: 'u', cost: [30, 50, 80] },
  { id: 'arms', sec: 'u', cost: [15, 25, 35, 50, 70] }, { id: 'stacks', sec: 'u', cost: [20, 40, 70, 110, 160] },
  { id: 'robots', sec: 'u', costF: () => rbCost(Math.max(0, rbNext())) },
  { id: 'rack', sec: 'u', cost: 15 },
  { id: 'table', sec: 'u', costF: () => 25 + 10 * G.tblBought, show: () => seaOn() },
  { id: 'grape', sec: 'u', cost: [60, 90, 130, 180, 240], show: () => seaOn() },
  { id: 'head', sec: 'u', cost: [60], show: () => seaOn() },
  { id: 'uld', sec: 'u', costF: () => 40 + 30 * G.uldBought, show: () => W > BAY },
  { id: 'floor', sec: 'u', costF: () => floorColPrice() },
];
// a Floor column: 40★, 15 more for each bought
const floorColPrice = () => 40 + 15 * (G.W - BAY);
const stoE = id => STORE.find(e => e.id === id);
const stoLeveled = e => Array.isArray(e.cost);
const isTileItem = e => fixCodeOf(e.id) >= 0;
// a list price × the store's multiplier, rounded to 5 (at least 5); Reissue's is its own, as earned
const round5 = v => Math.max(5, Math.round(v / 5) * 5);
function stoPrice(id) {
  if (id === 'reissue') return reissueFrom();
  const e = stoE(id), base = e.costF ? e.costF() : stoLeveled(e) ? e.cost[Math.min(lvl(id), e.cost.length - 1)] : e.cost;
  return round5(base * G.pxm);
}
// in this shop now (worked out as the store opens, so nothing comes or goes under a finger)
const stoShown = e => cardHere(CARD[e.id]) && (!e.show || e.show());
// What acts at once when bought; one that can't act now is dimmed with why (nowWhy) and can't be bought.
const NOW_IDS = new Set(['sweep', 'flash', 'freeze', 'rushdel', 'night', 'clearout', 'happy', 'rehome', 'repack', 'reissue']);
const stoNow = e => !!e && NOW_IDS.has(e.id);
function nowWhy(id) {
  const rush = G.phase === 'rush';
  if (id === 'freeze' || id === 'happy') return rush ? '' : 'In a rush';
  if (id === 'rushdel') return !rush ? 'In a rush' : HS.some(h => h.cust && h.cust.order.some(o => !o.clr && o.got < o.n)) ? '' : 'No orders';
  if (id === 'night') return rush || G.phase === 'sum' ? 'Between rushes' : '';
  if (id === 'repack') { if (rush || G.phase === 'sum') return 'Between rushes'; for (let k = 0; k < FN; k++) if (G.items[k] >= 0 && !isFix(G.items[k])) return ''; return 'Floor empty'; }
  if (id === 'flash') return RACKK.some(k => G.items[k] >= 0) ? '' : 'Rack empty';
  if (id === 'clearout') { for (let k = 0; k < N; k++) if (G.items[k] >= 0 && !isFix(G.items[k]) && !holdAt(k)) return ''; return 'Floor empty'; }
  if (id === 'sweep') return sweepable() ? '' : 'All gathered';
  if (id === 'rehome') return rehomeable() ? '' : 'All gathered';
  if (id === 'reissue') return missedLines().length ? '' : 'None missed';
  return '';
}
// ok, dear (not enough stars), max (no more levels), full (as many as you can have) or no (nothing to do now)
function stoState(e) {
  if (e.id === 'robots') { if (!rbLeft()) return 'max'; if (rbNext() < 0) return 'no'; }
  if (stoNow(e)) return nowWhy(e.id) ? 'no' : stoPrice(e.id) > G.stars ? 'dear' : 'ok';
  if ((stoLeveled(e) && lvl(e.id) >= e.cost.length) || (e.id === 'floor' && floorFull())) return 'max';
  if (e.id === 'uld' ? fixCount('uld') >= Math.ceil(W / BAY) : e.id === 'table' && fixCount('table') >= tblMax()) return 'full';
  return stoPrice(e.id) > G.stars ? 'dear' : 'ok';
}
// What a buy does (its price is spent after): a tile into the box; a charge acts (false: nothing to do, nothing
// spent); the Robots tile takes its step; an upgrade by level goes up; the Floor column adds its column.
function buyItem(e) {
  const id = e.id;
  if (isTileItem(e)) { toBoxNow([fixCodeOf(id)]); if (id === 'uld') G.uldBought++; if (id === 'table') G.tblBought++; }
  else if (stoNow(e)) return chargeDo(id) !== false;
  else if (id === 'robots') rbBuy();
  else if (stoLeveled(e)) takeCard(id);
  else if (id === 'floor') growFloor();
  return true;
}

// ---------- prices follow capacity ----------
// Capacity: what a steady, decent player would earn in 100 s with the shop as it stands, from the game's own numbers
// (never from what you earned, so playing well never makes the store dearer): a rush's customers, each order its things
// at 2★, 2★ for speed and the pay cards held (the perfect-service ones at CAP_PERF), and everyone served; the tidy pay
// for a floor CAP_FILL full and CAP_SORTED sorted; Overtime pay; all over the rush and a typical put-away. As each rush
// opens the multiplier is set from capacity at its highest (STORE_REF a new shop's), × CAP_MULT, never below 1.
const CAP_PERF = 0.3, CAP_SPEED = 2, CAP_FILL = 0.5, CAP_SORTED = 0.6, CAP_LUNCH = 0.5, CAP_GROW = 10, STORE_REF = 60, CAP_MULT = 2;
function capacity() {
  const r = G.rounds;
  const cust = Math.min(10, 3 + Math.floor(r * 0.6)) + moreCounters(), n = eItemsAt(r), cl = lvl('combo');
  const order = n * PRICE + CAP_SPEED + CAP_PERF * (lvl('tip') + (cl ? Math.min(2, COMBO_MAX[cl]) : 0) + (n >= GIFT_MIN ? lvl('gift') : 0)) + CAP_LUNCH * lvl('lunch');
  const rush = cust * order + 2;
  let spots = 0; for (let k = 0; k < FN; k++) if (!botSq(k)) spots++;
  const tidy = Math.min(spots * UV('stack') * CAP_FILL, SLOPPY + CAP_GROW * r) * CAP_SORTED;
  const truck = cust * n + MARGIN0 + MARGIN1 * ramp();
  return (rush + tidy) * (lvl('overtime') ? 1.5 : 1) / (rushLen() + putLen(truck)) * 100;
}
function storeReprice() { G.capHi = Math.max(G.capHi, capacity()); G.pxm = Math.max(1, G.capHi / STORE_REF * CAP_MULT); }
