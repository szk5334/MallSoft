// ---------- the museum ----------
// The museum buys last ones (a discontinued line's things), any time but over the summary, in the store's Museum
// section. Selling takes every last one of the line you have. A line's worth: PRICE × its tier's pay × min(COL_TOP,
// MUSEUM_X0 + rushes since it went ÷ MUS_DAY). Its offer is the worth × a swing that moves a step at the end of each
// rush by the line's pattern (G.cm[p]: {pat, n: steps left in it, sw: the swing, r: the rush it was last moved to}).
// It pays exactly the offer: no Overtime pay, and it neither counts in the earning average nor fills the level bar.
const COL_TOP = 20, COL_LO = 0.5, COL_HI = 1.5, COL_SPIKE = 2, MUSEUM_X0 = 1, MUS_DAY = 3;
const musValue = (p, r = G.rounds) => PRICE * tierPay(p) * Math.min(COL_TOP, MUSEUM_X0 + Math.max(0, r - (G.goneAt[p] ?? r)) / MUS_DAY);
// a pattern, at even odds, for 2–4 steps: drift, falling (from a high start) or a spike (low, then up to double)
function colPat(c) {
  c.pat = rnd(['drift', 'fall', 'spike']); c.n = 2 + ((Math.random() * 3) | 0);
  if (c.pat === 'fall') c.sw = 1.4 + Math.random() * 0.1;
}
function colStep(c) {
  if (!(c.n > 0)) colPat(c);
  if (c.pat === 'drift') c.sw += (Math.random() * 2 - 1) * 0.2;
  else if (c.pat === 'fall') c.sw -= 0.1 + Math.random() * 0.05;
  else c.sw = c.n > 1 ? 0.6 + Math.random() * 0.25 : 1.6 + Math.random() * 0.4;
  c.sw = clamp(c.sw, COL_LO, c.pat === 'spike' ? COL_SPIKE : COL_HI); c.n--;
}
// a line's market, made as it's discontinued
function colNew(p) {
  G.goneAt[p] = G.rounds;
  const c = { sw: 0.9 + Math.random() * 0.2, r: G.rounds }; colPat(c);
  G.cm[p] = c;
}
// every market moves a step for each rush since it last moved; the panel is redrawn only when an offer moved
function musSync() {
  let moved = false;
  for (const p of G.gone) { const c = G.cm[p]; if (!c) continue; if (c.r == null) c.r = G.rounds; while (c.r < G.rounds) { colStep(c); c.r++; moved = true; } }
  if (moved) panelDirty();
}
const colSw = p => { const c = G.cm[p]; return c ? c.sw : 1; };
const colBid = p => Math.max(1, Math.round(musValue(p) * colSw(p)));
function colSigns(p) {
  const r = colSw(p);
  return r >= 1.5 ? '+++' : r >= 1.2 ? '++' : r >= 1 ? '+' : r > 0.8 ? '−' : r > 0.5 ? '−−' : '−−−';
}
// the last ones you hold, dearest offer first
function colLines() {
  musSync();
  const st = stockCounts(); return G.gone.filter(p => (st[p] || 0) > 0 && G.cm[p]).sort((a, b) => colBid(b) - colBid(a));
}
const colOn = () => G.phase !== 'sum' && colLines().length > 0;
// 🛒's purple ticket: a +++ offer on something you hold
function colBadge() {
  if (G.phase === 'sum') return false;
  musSync();
  let st = null;
  for (const p of G.gone) if (G.cm[p] && colSigns(p) === '+++' && ((st || (st = stockCounts()))[p] || 0) > 0) return true;
  return false;
}
// how many of line p you have to sell: the floor (✕ piles too), the box, your hands
function colHave(p) {
  let n = 0; for (let k = 0; k < N; k++) if (G.items[k] === p) n += G.cnt[k];
  for (const b of G.box) if (b[0] === p && b[1] > 0) n += b[1];
  return n + G.hand.filter(q => q === p).length;
}
// every last one of line p you have goes at its offer; the stars fly from its tile, its sticker goes in the album.
// False when there's nothing to sell.
function colSell(p, el) {
  if (!colOn() || !colLines().includes(p)) return false;
  const bid = colBid(p); let n = 0;
  for (let k = 0; k < N; k++) if (G.items[k] === p) { n += G.cnt[k]; fxRise(k, p); clearSpot(k); POP.set(k, 0); }
  for (const b of G.box) if (b[0] === p && b[1] > 0) { n += b[1]; b[1] = 0; }
  if (!boxLive()) G.box = [];
  const h = G.hand.length; G.hand = G.hand.filter(q => q !== p); n += h - G.hand.length; delete G.yh[p];
  if (!n) return false;
  const s0 = G.stars; colEarn(n * bid); floorDirty(); panelDirty(); handDirty();
  fxStars(G.stars - s0, el || $('#stoB')); sChime();
  G.musS.push(p); albIn(p, musNote(p, n, n * bid), el || $('#stoB'));
  save();
  return true;
}
function colEarn(n) {
  G.stars += n;
  if (G.phase === 'rush' && RS) { RS.stars += n; RS.k.museum = (RS.k.museum || 0) + n; }
}

// ---------- the album's record ----------
// A sticker for each color × picture, put in when that line's last ones sell to the museum, kept on this phone apart
// from the shop (ALB_KEY). Each shop it's sold in raises its tier (plain, silver, gold, rainbow); a line with a silver
// sticker or better pays TIER_PAY. Pages: the picture grid's 16 cells, PAGE_N stickers each.
// The record: n the shops started on this phone, q the stickers numbered as they first went in, s each sticker by key:
// sh the shops it sold in, q its number, its latest sale (at: the shop, d: the day, c: how many, st: the stars).
const ALB_KEY = 'stockroom.album', TIER_PAY = [1, 1.5, 2, 3], TIER_NAME = ['Plain', 'Silver', 'Gold', 'Rainbow'];
const PAGE_N = NCOL * 6;
const PAGE_PLACE = ['Kitchen', 'Garden', 'Woods', 'Sea'], PAGE_ROW = ['food', 'creatures', 'tools', 'gear'];
const pageName = i => `${PAGE_PLACE[i % 4]} ${PAGE_ROW[i >> 2]}`;
let ALB = null;
const alb = () => ALB || (ALB = Object.assign({ n: 0, q: 0, s: {} }, store.json(ALB_KEY, null) || {}));
const albSave = () => store.set(ALB_KEY, JSON.stringify(alb()));
const musKey = p => { const d = isFix(p) ? null : dec(p); return d ? keyOf(d.b, d.g) : -1; };
const keyB = k => k >> 7, keyG = k => k & 127, pageOfKey = k => GLC[keyG(k)];
const musNew = p => !alb().s[musKey(p)];
// a sticker's tier (-1: none yet); a line's in play (plain without one)
const keyTier = k => { const s = alb().s[k]; return s ? Math.min(3, s.sh.length - 1) : -1; };
const lineTier = p => G && p >= 0 && !isFix(p) ? Math.max(0, keyTier(musKey(p))) : 0;
const tierPay = p => TIER_PAY[lineTier(p)];
// this shop's number on this phone, given as it starts
function shopId() { if (!G.shop) { const a = alb(); G.shop = ++a.n; albSave(); } return G.shop; }
const dayNo = () => Math.floor(G.rounds / 3) + 1;
const pageCount = i => { let n = 0; for (const k in alb().s) if (pageOfKey(+k) === i) n++; return n; };
const pageDone = i => pageCount(i) >= PAGE_N;
// a sale to the museum: n things of line p for st stars. Returns the sticker's key, whether it's new, whether its tier
// went up, and a page it finished (-1: none)
function musNote(p, n, st) {
  const a = alb(), k = musKey(p); if (k < 0) return null;
  const t0 = keyTier(k), pg = pageOfKey(k), done0 = pageDone(pg);
  const s = a.s[k] || (a.s[k] = { sh: [], q: ++a.q }), id = shopId();
  if (!s.sh.includes(id)) s.sh.push(id);
  Object.assign(s, { at: id, d: dayNo(), c: n, st });
  albSave();
  const up = keyTier(k) !== t0;
  if (up) { floorDirty(); panelDirty(); handDirty(); }
  return { k, first: t0 < 0, up: up && t0 >= 0, page: !done0 && pageDone(pg) ? pg : -1 };
}
