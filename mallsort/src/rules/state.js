// ---------- the game state ----------
// G is the whole saved shop; HS the counter's spots and their customers; RS the rush that's on. The rush is saved with
// the shop (rushSave): a reload mid-rush comes back to the same moment, paused.
const SAVE_V = 57;
let G = null, HS = [], RS = null;
function fresh() {
  setW(BAY); VIEW = VIEWF = 0;
  const spots = v => new Array(N).fill(v);
  G = {
    v: SAVE_V, seed: (Math.random() * 2147483647) | 0, shop: 0,
    // the floor: its width and view; each spot's pile (items: its thing, -1 none; cnt), when it was walled in (hid),
    // what's applied there (shelf: a shelf rack; tbl: a display table, what it takes; tblL: the line it's set to; uld:
    // an unload square) and its marks (bcn: a beacon, 1 yours, 2 the robots'; hold: ✕; yt: the Grapevine's ticket)
    W: BAY, view: 0, items: spots(-1), cnt: spots(0), hid: spots(-1),
    shelf: spots(0), tbl: spots(-1), tblL: spots(-1), uld: spots(0), bcn: spots(0), hold: spots(0), yt: spots(0),
    // your hands (and the lines in them carrying the Grapevine's ticket), the box ([thing, how many, ticket]), the robots
    hand: [], yh: {}, box: [], bot: null, bot3: null, xbots: [],
    // the day: its phase and clock, rushes finished, deliveries, the play clock, how to play still to close, the last
    // rush (for its summary), customers served in all
    phase: 'stock', phaseT: Infinity, rounds: 0, dn: 0, ct: 0, help: true, lastRS: null, served: 0,
    // stars to spend and earned in all (G.life: what sets level costs); the level bar; quiet levels counted for
    // Promotions; the pressures behind smart dealing; the cards' levels, timers and Freeze; a Promotion's openings left;
    // the store's multiplier and the capacity it's held at
    stars: 0, life: 0, xp: 0, level: 0, need: 30, pending: 0, qn: 0, press: { floor: 0, hurry: 0 },
    cards: {}, timed: {}, freezeT: 0, promo: 0, pxm: 1, capHi: 0,
    // the lines: batches out (G.bord their order) and lines brought in since (xl); new this delivery; discontinued (and
    // the rush each went); the trending line and color; the market (dm demand, dd its drift, sup supply in crates, ord
    // the truck's crates); things sold since the last truck; an early truck's things and the rush it came; Fire sale's
    // doubling; the clearance rack's fraction of a star
    batch: 0, bord: [], xl: [], newLines: [], gone: [], goneAt: {}, hot: null, hotD: null, dm: {}, dd: {}, sup: {}, ord: {},
    sold: 0, early: 0, earlyAt: -9, extra: 0, rackFrac: 0,
    // the draft's deal, the leaving card's lines, the delivery waiting on them; pictures a draft has dealt; lines
    // reissued, waiting for the truck; each line's earnings this shop
    dft: null, lvo: null, oo: null, dOff: [], rei: [], ern: {},
    // seasons: their colors, pictures and lines; the calendar's place; lines seen on the floor; tables and unload
    // squares bought; lifted tables; the Grapevine's guess
    sea: null, seaK: '', seen: {}, tblBought: 0, tblUp: [], grape: null, uldBought: 0,
    // the museum: each line's market, its card shown, lines sold to it this shop
    cm: {}, musSeen: false, musS: [],
    // the tidy floor: its score, the live stars shown while putting away, the round last banked
    tidy: { score: 0, live: 0, at: -1 },
    // the day the Night Crew last worked; Rehome a color's and Repack a bay's uses today
    ncDay: null, rehD: null, rehN: 0, rpD: null, rpN: 0,
  };
}
// the counter: 5 spots, as many open as openN
function makeHS() { HS = [0, 1, 2, 3, 4].map(i => ({ open: i < openN(), cust: null, cd: 0 })); }
const reopenCounters = () => HS.forEach((h, i) => { if (i < openN()) h.open = true; });
function newRush() { RS = { stars: 0, k: {}, served: 0, perfect: 0, total: 0, surprises: [] }; }

// ---------- writing a spot ----------
// Every pile on the floor is written through these.
const setPile = (k, v, n) => { G.items[k] = v; G.cnt[k] = n; };
const setCnt = (k, n) => { G.cnt[k] = n; };
// a spot emptied: its pile, its marks and its ticket go
const clearSpot = k => { G.items[k] = -1; G.cnt[k] = 0; G.bcn[k] = 0; G.hold[k] = 0; G.yt[k] = 0; };

// ---------- stock ----------
// what you have: the floor (the clearance rack too), your hands, the box and what the robots carry (tiles aren't stock)
function eachStock(f) {
  for (let k = 0; k < N; k++) if (G.items[k] >= 0 && !isFix(G.items[k])) f(G.items[k], G.cnt[k]);
  for (const v of G.hand) if (!isFix(v)) f(v, 1);
  for (const [p, m] of G.box) if (m > 0 && p >= 0 && !isFix(p)) f(p, m);
  for (const b of [G.bot, G.bot3, ...G.xbots]) if (b) for (const v of b.carry) f(v, 1);
}
function stockCounts() { const c = {}; eachStock((v, n) => { c[v] = (c[v] || 0) + n; }); return c; }
function totalStock() { let n = 0; eachStock((v, m) => { n += m; }); return n; }

// ---------- saves ----------
// One save on this phone (KEY); during a rush the rush (rs: its clocks, surprises, early truck, the rack's next sale)
// and the counter (hs: each spot's customer and countdown) ride beside G in the same write, so what was sold and earned
// always matches the rush it comes back to. The robots' plans, glides and effects aren't saved: they're rebuilt.
const KEY = 'stockroom.v14';
for (const k of [KEY + '.run', KEY + '.records', KEY + '.records2', KEY + '.best', KEY + '.best2', KEY + '.daily', KEY + '.daily2',
  'stockroom.a30', 'stockroom.mus', 'stockroom.museum']) store.del(k);
const rushSave = () => G.phase === 'rush' && RS && HS;
let savedAs = null;
function save() {
  wake(); savedAs = null;
  store.set(KEY, JSON.stringify(rushSave() ? { ...G, rs: RS, hs: HS } : G));
}
// the regular save: written only when the shop changed since the last one (its clocks aside)
function saveChanged() {
  const { ct, phaseT } = G; G.ct = 0; G.phaseT = 0;
  const j = JSON.stringify(G); G.ct = ct; G.phaseT = phaseT;
  if (j === savedAs) return;
  save(); savedAs = j;
}
// a save of this version (any other starts a new shop); JSON writes Infinity as null
let rushBack = null;
function load() {
  const o = store.json(KEY, null); if (!o || o.v !== SAVE_V) return false;
  if (o.phaseT == null) o.phaseT = Infinity;
  rushBack = o.phase === 'rush' && o.rs && o.hs ? { rs: o.rs, hs: o.hs } : null; delete o.rs; delete o.hs;
  if (rushBack && rushBack.rs.len == null) rushBack.rs.len = Infinity;
  G = o; syncW(); return true;
}
