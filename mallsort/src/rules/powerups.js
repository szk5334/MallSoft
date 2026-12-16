// ---------- cards: everything you hold a level of ----------
// Each card has a kind: boost, score, tool (dealt as power-ups, or bought as upgrades), charge, instant, timed (bought
// in the store, acting at once), deal (dealt once a shop: something good with a catch) or gift (the Promotion). Dealt
// cards have a rarity (rar) and a top level (max); lv(l) is what level l does, in the player's words; ok() whether it
// can be dealt now; clock: only against a clock (left out with Timers off). The store's items are cards too (their
// level, their words); so are the robots the Robots path hires and teaches, their words its steps' (robots/path.js).
// Early bird's seconds a star (level 0: the plain 15), Gift wrap's least things, Long put-away's seconds a level, Robot
// oil's speed a level, Combo's top by level
const EARLY_EVERY = [15, 12, 9, 6], GIFT_MIN = 3, PUT_PLUS = 10, OIL = 0.15, COMBO_MAX = [0, 3, 5, 8];
// what the upgrades come to, by level
const LADDERS = {
  carry: [6, 7, 8, 9, 10, 12], // Bigger arms
  stack: [4, 5, 6, 7, 8, 10], // Taller stacks
  patience: [1, 1.15, 1.3, 1.45, 1.6, 1.8], // Patient customers
};
const upVal = (k, l) => { const v = LADDERS[k]; return v[Math.min(l, v.length - 1)]; };
// what an upgrade comes to now: hands, floor stacks, patience (with the customers' tier), extra rush time
const UV = k => k === 'carry' ? upVal('carry', lvl('arms')) : k === 'stack' ? upVal('stack', lvl('stacks'))
  : k === 'patience' ? upVal('patience', lvl('patient')) * tierPatience() : k === 'clock' ? 12 * lvl('shifts') : 0;
const PROMO_N = 3;
const CARDS = [
  { id: 'arms', kind: 'boost', name: 'Bigger arms', icon: 'arm', max: 5, lv: l => `Hold ${upVal('carry', l)} things` },
  { id: 'stacks', kind: 'boost', name: 'Taller stacks', icon: 'pancakes', max: 5, lv: l => `Floor piles hold ${upVal('stack', l)}` },
  { id: 'patient', kind: 'boost', name: 'Patient customers', icon: 'chair', rar: 'common', max: 5, clock: true, lv: l => `Customers wait ${Math.round((upVal('patience', l) - 1) * 100)}% longer` },
  { id: 'shifts', kind: 'boost', name: 'Longer shifts', icon: 'timecard', rar: 'common', max: 5, clock: true, lv: l => `Every rush is ${12 * l} s longer` },
  { id: 'shelves', kind: 'boost', name: 'Strong shelves', icon: 'bracket', rar: 'uncommon', max: 3, lv: l => `Shelf racks hold ${SHELF + 2 * l}` },
  { id: 'tip', kind: 'score', name: 'Tip jar', icon: 'tipjar', rar: 'common', max: 3, lv: l => `+${l}★ for every perfect service` },
  { id: 'combo', kind: 'score', name: 'Combo', icon: 'chain', rar: 'uncommon', max: 3, lv: l => `Each perfect service in a row: +1★ more on the next, up to +${COMBO_MAX[l]}` },
  { id: 'earlybird', kind: 'score', name: 'Early bird', icon: 'rooster', rar: 'common', max: 3, clock: true, lv: l => `Opening early pays 1★ for every ${EARLY_EVERY[l]} s left` },
  { id: 'gift', kind: 'score', name: 'Gift wrap', icon: 'giftbox', rar: 'common', max: 3, lv: l => `+${l}★ for a perfect service of ${GIFT_MIN} or more things` },
  { id: 'lunch', kind: 'score', name: 'Lunch crowd', icon: 'sandwich', rar: 'uncommon', max: 3, lv: l => `+${l}★ for every service in the lunch peak` },
  { id: 'putaway', kind: 'boost', name: 'Long put-away', icon: 'dolly', rar: 'common', max: 3, clock: true, lv: l => `The put-away clock runs ${PUT_PLUS * l} s longer` },
  { id: 'clunk', kind: 'tool', name: 'Clunk', icon: 'clunk', max: 5, lv: l => rbWords('clunk', l) },
  { id: 'orders', kind: 'tool', name: 'More orders', icon: 'spike', rar: 'uncommon', max: 3, lv: l => `${2 + l} customers at the counter at once` },
  { id: 'bargain', kind: 'tool', name: 'Bargain hunters', icon: 'magnifier', rar: 'uncommon', max: 3,
    lv: l => ['', 'Customers pick from the clearance rack twice as often', 'Rack customers take 3–5 at a time', 'Rack things pay full price'][l] },
  { id: 'oil', kind: 'tool', name: 'Robot oil', icon: 'oilcan', rar: 'uncommon', max: 3, ok: () => !!(G.bot || G.bot3 || G.xbots.length), lv: l => `Clunk and Clink walk ${Math.round(OIL * l * 100)}% faster` },
  { id: 'sorter', kind: 'tool', name: 'Box condenser', icon: 'funnel', rar: 'uncommon', max: 1, lv: () => `Matching piles in the ${ic('box')} box merge (up to 10), and the box closes its gaps as things land` },
  { id: 'clink', kind: 'tool', name: 'Clink', icon: 'clink', max: 5, lv: l => rbWords('clink', l) },
  { id: 'clank', kind: 'tool', name: 'Clank', icon: 'clank', max: 4, lv: l => rbWords('clank', l) },
  { id: 'lights', kind: 'tool', name: 'Ceiling lights', icon: 'bulb', max: 3,
    lv: l => ['', 'Walled-in things fade from view over 3 minutes instead of 90 s', 'Walled-in things never fade past half', 'Walled-in things never fade'][l] },
  { id: 'rack', kind: 'tool', name: 'Shelf rack', lv: () => `A shelf rack: it holds ${rackCap()} of one thing, always in reach` },
  { id: 'flash', kind: 'charge', name: 'Flash sale', lv: () => 'Everything on the clearance rack sells at once' },
  { id: 'freeze', kind: 'charge', name: 'Freeze', clock: true, lv: () => "Every customer's patience stops for 15 s" },
  { id: 'sweep', kind: 'charge', name: 'Sweep', lv: () => 'Every stray pile joins its kind' },
  { id: 'night', kind: 'charge', name: 'Night Crew', lv: () => 'Between rushes, the robots rebuild your floor from scratch: racks at the back, tables in front, everything in rainbow order with aisles, ✕ piles at the far right (no tidy stars that day)' },
  { id: 'rushdel', kind: 'charge', name: 'Rush delivery', lv: () => 'Up to 6 things your customers want, free' },
  { id: 'table', kind: 'tool', name: 'Display table', lv: () => 'A display table: set any thing of the season on it, and that thing is in season' },
  { id: 'uld', kind: 'tool', name: 'Unload square', lv: () => 'Another square the robots unpack the box at, each at the nearest' },
  { id: 'grape', kind: 'tool', name: 'Grapevine', icon: 'grape', max: 5, lv: l => `A yellow ticket on one pile of each line it hears the next season will bring: ${Math.round(GRAPE_ACC[l] * 100)}% right` },
  { id: 'head', kind: 'tool', name: 'Head start', icon: 'head', max: 1, lv: () => 'On the prep day, a crate of each of the coming season\'s things comes with the first delivery' },
  { id: 'lifts', kind: 'tool', name: 'Robot lifts', icon: 'lift', max: 1, lv: () => 'The robots step into any robot square and out of any other' },
  { id: 'floor', kind: 'instant', name: 'Floor column', icon: 'column', lv: () => 'One more column of storage on the right of the floor; every 7 make a bay, up to 5 bays' },
  { id: 'clearout', kind: 'instant', name: 'Clearout', lv: () => 'The three lines you have most of sell at half price' },
  { id: 'happy', kind: 'timed', name: 'Happy hour', dur: 60, lv: () => 'For 60 s, customers pay double' },
  { id: 'overtime', kind: 'deal', name: 'Overtime pay', icon: 'alarm', rar: 'rare', max: 1, lv: () => '+50% stars · deliveries 25% bigger' },
  { id: 'fire', kind: 'deal', name: 'Fire sale', icon: 'flame', rar: 'rare', max: 1, lv: () => 'Every floor pile over 4 sells its extra at half price · the next delivery is doubled' },
  { id: 'promo', kind: 'gift', name: 'Promotion', lv: () => `The display tables pay double for the next ${PROMO_N} openings they pay at` },
  { id: 'rehome', kind: 'charge', name: 'Rehome a color', icon: 'rehome', lv: () => 'Buy it, then tap a pile: every pile of its color comes together in one block beside it, at once. Each one bought in a day costs half as much again.' },
  { id: 'repack', kind: 'charge', name: 'Repack a bay', icon: 'repack', lv: () => 'Between rushes: buy it, then tap a bay, and the robots lay that bay out the Night Crew\'s way. Each one bought in a day costs half as much again.' },
  { id: 'reissue', kind: 'charge', name: 'Reissue', icon: 'reissue', lv: () => 'Brings back a line whose last ones sold before the museum got them: you pick which. It costs every star that line earned this shop, and comes on the next delivery.' },
  { id: 'robots', kind: 'tool', name: 'Robots', icon: 'robot', lv: () => rbNext() >= 0 ? RB_STEPS[rbNext()][4] : 'All robots' },
  { id: 'bcnbot', kind: 'tool', name: 'Robots: manage beacons', icon: 'bcnbot', max: 1, lv: l => rbWords('bcnbot', l) },
];
const CARD = Object.fromEntries(CARDS.map(c => [c.id, c]));
// in this shop at all: not what Timers off makes pointless
const cardHere = c => !(c.clock && timersOff());
// a card's level, as dealt or bought
const lvl = id => (G && G.cards[id]) || 0;
// The robots each full bay brings (Clunk 2, Clink 2, …), on the Robots path: cards made as the bay fills.
function ensureBayCards() {
  for (let b = 2; b * BAY <= W; b++) for (const kind of ['clunk', 'clink']) {
    const id = kind + b; if (CARD[id]) continue;
    CARD[id] = { id, kind: 'tool', name: `${CARD[kind].name} ${b}`, icon: CARD[kind].icon, max: 1, lv: l => rbWords(id, l) };
    TAKE[id] = l => { if (l === 1) hireBayBot(id); };
  }
}

// ---------- taking a card ----------
// What taking a card does at once (the rest is read where it matters, through lvl).
const TAKE = {
  fire: () => { fireSale(); G.extra = 2; },
  clunk: l => { if (l === 1) hireBot(); },
  clink: l => { if (l === 1) hireClink(); },
  orders: () => reopenCounters(),
  grape: () => grapeDraw(),
};
function takeCard(id) {
  const l = lvl(id) + 1;
  G.cards[id] = l; wake();
  if (TAKE[id]) TAKE[id](l);
  refresh();
}
// a timed card's clock (Happy hour): another adds its time
const startTimed = id => { G.timed[id] = (G.timed[id] || 0) + CARD[id].dur; };
const timedOn = id => !!(G && G.timed[id] > 0);

// ---------- levels ----------
// Stars are experience: each level is a power-up. Level 1 costs 30★; then each costs what you've been earning in
// LV_PACE s of play (G.life over the ⏱ clock, at least a minute), at least LV_MIN, × (1 + the share of the deck's card
// levels already taken), so levels slow up to twice as the deck empties.
const RAR = { common: 10, uncommon: 6, rare: 3 };
const LV_MIN = 25, LV_PACE = 300;
// the deck: the cards a level deals (a rarity, a top level below 99, here in this shop); dealt by rarity × 1.5 if
// held × the need it answers, never at its top
const dealt = c => !!c.rar && cardHere(c);
const isNew = c => (c.kind === 'boost' || c.kind === 'score' || c.kind === 'tool') && !lvl(c.id);
function cardPool() {
  return CARDS.filter(c => dealt(c) && lvl(c.id) < c.max && (!c.ok || c.ok())).map(c => ({ c, w: RAR[c.rar] * (lvl(c.id) ? 1.5 : 1) * needOf(c.id) }));
}
function dealCard() { const pool = cardPool(), x = wpickBy(pool, x => x.w); return x ? x.c.id : null; }
const deckTaken = () => { let a = 0, t = 0; for (const c of CARDS) if (dealt(c)) { t += c.max; a += Math.min(c.max, lvl(c.id)); } return t ? a / t : 0; };
const levelCost = () => Math.max(LV_MIN, Math.round(G.life / Math.max(60, G.ct) * LV_PACE * (1 + deckTaken())));
const levelDue = () => G.pending > 0;
// Stars earned fill the bar one level at a time: what's past the next level waits just short of the one after.
// A power-up comes every POWER_EVERY levels (levels 1, 3, 5…); a level between brings nothing and shows nothing. A
// power-up level with nothing left to deal is quiet (no card), unless it brings pictures (picsLv) or a Promotion.
const POWER_EVERY = 2;
const powerLv = l => (l - 1) % POWER_EVERY === 0;
function gainXP(n) {
  G.xp += n;
  if (G.xp >= G.need && !G.pending) {
    G.xp -= G.need; G.level++; G.need = levelCost();
    const pw = powerLv(G.level);
    if (pw && !cardPool().length && seaOn()) G.qn++;
    if (pw && (cardPool().length || promoDue() || picsLv(G.level))) G.pending++;
  }
  G.xp = Math.min(G.xp, G.need - 1);
}
// Once seasons are on, every other quiet power-up level (the 1st, 3rd, 5th… counted from then) brings a Promotion, unless more
// than PROMO_MAX Promotions' worth of openings are still to run.
const PROMO_MAX = 3;
const promoDue = () => seaOn() && !cardPool().length && G.qn % 2 === 1 && Math.ceil(G.promo / PROMO_N) < PROMO_MAX;
// A power-up: 1 card (2 one level in LV_TWO_P), every BIG_LV-th power-up 2, each dealt and taken at once; a card dealt
// twice counts once with its levels. With nothing to deal, a Promotion starts at once if one is due. Returns what the
// power-up card shows: {big, tier (its new pictures, 0: none), got: [{id, fresh, ups}], promo}.
const BIG_LV = 5, LV_BIG_CARDS = 2, LV_TWO_P = 0.25;
const lvCards = big => big ? LV_BIG_CARDS : Math.random() < LV_TWO_P ? 2 : 1;
function levelUp() {
  const n = G.level - G.pending + 1, big = ((n - 1) / POWER_EVERY + 1) % BIG_LV === 0, got = [], by = new Map();
  for (let i = 0, m = lvCards(big); i < m; i++) {
    const id = dealCard(); if (!id) break;
    const was = by.get(id);
    if (was) was.ups++; else { const g = { id, fresh: isNew(CARD[id]), ups: 1 }; by.set(id, g); got.push(g); }
    takeCard(id);
  }
  let promo = false;
  if (!got.length && promoDue()) { promo = true; G.promo += PROMO_N; }
  G.pending--;
  return { big, tier: picsLv(n), got, promo };
}

// ---------- smart dealing ----------
// What's been hurting lately makes the cards that help with it likelier, up to ×(1 + NEED_MAX). Two pressures, each
// 0 → 1, held at their worst and easing off by 1 every PRESS_EASE s: the floor (how full the storage floor is) and hurry
// (how close a customer has come to WALK times their quick-service time).
const HELPS = {
  floor: ['stacks', 'shelves', 'rack', 'sweep', 'clink', 'flash', 'clearout', 'fire', 'bargain', 'lights'],
  hurry: ['patient', 'orders', 'freeze', 'shifts'],
};
const NEED_MAX = 3, PRESS_EASE = 120, WALK = 3;
const needOf = id => { let m = 0; for (const k in HELPS) if (HELPS[k].includes(id)) m = Math.max(m, G.press[k]); return 1 + NEED_MAX * m; };
// how full the storage floor is (robot squares left out)
function floorFill() { let n = 0, of = 0; for (let k = 0; k < FN; k++) { if (botSq(k)) continue; of++; if (G.items[k] !== -1) n++; } return of ? n / of : 0; }
function pressStep(dt) {
  let hurry = 0; for (const h of HS) if (h.open && h.cust && h.cust.t3) hurry = Math.max(hurry, Math.min(1, h.cust.t / (WALK * h.cust.t3)));
  const now = { floor: floorFill(), hurry };
  for (const k in now) G.press[k] = Math.max(now[k], G.press[k] - dt / PRESS_EASE);
}
// the cards' clocks, every step (Freeze runs only in a rush); the Box condenser; the pressures
function cardStep(dt) {
  for (const id in G.timed) if (G.timed[id] > 0) { G.timed[id] -= dt; if (G.timed[id] <= 0) G.timed[id] = 0; }
  if (G.freezeT > 0 && G.phase === 'rush') G.freezeT -= dt;
  if (lvl('sorter')) sortDock();
  pressStep(dt);
}
