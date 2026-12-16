// ---------- the floor ----------
// Seven rows: rows 0–5 the storage floor, row 6 the clearance rack. The storage floor is W columns wide, 7 (one bay)
// to start, more as columns are bought, 7 on screen at once (the view). The clearance rack is always 7 spots, pinned on
// screen under whatever storage columns show. Spots: storage k = y × W + x (k < FN); the rack's FN + i (i 0–6).
const H = 7, FH = 6, BAY = 7, RACKN = 7;
let W = 7, N = 49, FN = 42;
// the view: the first storage column on screen (VIEW, a whole column, what the game reads; VIEWF where it's drawn,
// between columns while it glides)
let VIEW = 0, VIEWF = 0;
const DIRS = [[0, -1], [1, 0], [0, 1], [-1, 0]];
// the clearance rack's spots: RACKM by spot, RACKK in order
let RACKM = new Uint8Array(N), RACKK = [];
function setW(w) {
  W = w; FN = W * FH; N = FN + RACKN; RACKM = new Uint8Array(N); RACKK = [];
  for (let k = FN; k < N; k++) { RACKM[k] = 1; RACKK.push(k); }
  VIEW = clamp(VIEW, 0, W - BAY); VIEWF = clamp(VIEWF, 0, W - BAY);
}
setW(BAY);
// a spot's column and row; the spot at column x, row y (-1: none: row 6 holds only the 7 under the view)
const kx = k => k < FN ? k % W : VIEW + (k - FN), ky = k => k < FN ? (k / W) | 0 : FH;
const ix = (x, y) => y < FH ? y * W + x : x - VIEW >= 0 && x - VIEW < RACKN ? FN + x - VIEW : -1;
const inF = (x, y) => x >= 0 && y >= 0 && y < H && (y < FH ? x < W : x >= VIEW && x < VIEW + RACKN);
const step = (k, d) => { const x = kx(k) + d[0], y = ky(k) + d[1]; return inF(x, y) ? ix(x, y) : -1; };
const cheb = (a, b) => Math.max(Math.abs(kx(a) - kx(b)), Math.abs(ky(a) - ky(b)));
// The rack spot a bottom-row storage spot touches: the one under its column's place in its bay, whichever bay is on
// screen, so scrolling never walls anything in or frees it.
const rackUnder = x => FN + (x % BAY);
// Touching: up, down, left, right (a bottom-row storage spot and its rackUnder; a rack spot and the storage spot on
// screen above it). Worked out once for each width and view: callers only read the lists.
let NB = [], nbW = 0, nbV = -1;
function nbList(k) {
  const o = [];
  if (k >= FN) { const i = k - FN, x = VIEW + i; if (i > 0) o.push(k - 1); if (i < RACKN - 1) o.push(k + 1); if (x < W) o.push(ix(x, FH - 1)); return o; }
  const x = k % W, y = (k / W) | 0; if (x > 0) o.push(k - 1); if (x < W - 1) o.push(k + 1); if (y > 0) o.push(k - W); o.push(y < FH - 1 ? k + W : rackUnder(x)); return o;
}
const nbrs = k => { if (nbW !== W || nbV !== VIEW) { nbW = W; nbV = VIEW; NB = []; for (let j = 0; j < N; j++) NB.push(nbList(j)); } return NB[k]; };

// ---------- robot squares ----------
// Clunk's is the top-right spot of Bay 1 (sq unset); every other robot keeps its own in sq. Robot squares and unload
// squares are walls: nothing goes on them.
const sqOf = b => b.sq != null ? b.sq : BAY - 1;
const botSq = k => !!G && ((!!G.bot && k === sqOf(G.bot)) || (!!G.bot3 && k === sqOf(G.bot3)) || !!G.uld[k] || G.xbots.some(b => k === sqOf(b)));
// every robot and unload square at once, for a search that asks of every spot
function sqMask() { const m = new Uint8Array(N); for (let k = 0; k < FN; k++) if (G.uld[k]) m[k] = 1; for (const b of [G.bot, G.bot3, ...G.xbots]) if (b) m[sqOf(b)] = 1; return m; }
// a spot a new pile may start on by itself (a delivery, a robot), never a display table, which the robots fill on
// purpose; and one you may put down on
const free = k => G.items[k] === -1 && !RACKM[k] && !botSq(k) && !tblAt(k);
const canPlace = k => G.items[k] === -1 && !botSq(k);
const floorThings = () => { let n = 0; for (let k = 0; k < N; k++) if (G.items[k] >= 0 && !isFix(G.items[k])) n += G.cnt[k]; return n; };

// ---------- caps ----------
// a floor pile holds the stack size (Taller stacks); a shelf rack SHELF (Strong shelves: 2 more a level)
const SHELF = 10;
const rackCap = () => SHELF + 2 * lvl('shelves');
const capAt = k => G.shelf[k] ? rackCap() : UV('stack');

// ---------- reach and the fade ----------
// A pile on the storage floor needs a free side (an empty spot up, down, left or right; an empty applied rack or table
// counts) to be reached. Always in reach: the clearance rack, a pile on an applied rack or table, and the storage
// floor's bottom row (the clearance rack never walls a pile in). Only robot squares, unload squares and the floor's
// sides are walls.
const has = k => G.items[k] !== -1;
// what a shove or pull moves: a pile, or an applied rack or table with or without its pile
const occ = k => G.items[k] !== -1 || applied(k);
const digWall = k => botSq(k);
const aisle = j => G.items[j] === -1;
const freeSide = k => nbrs(k).some(aisle);
const reach = k => !!RACKM[k] || applied(k) || (k < FN && ky(k) === FH - 1) || freeSide(k);
const walledN = () => { let n = 0; for (let k = 0; k < N; k++) if (has(k) && !reach(k)) n++; return n; };
// Walled in, a thing fades over DIG_FADE s of the game's clock (G.ct): G.hid[k] is when the pile on k was walled in
// (-1: in reach). Ceiling lights: 1 the fade takes twice as long, 2 it stops at half, 3 none.
const DIG_FADE = 90;
function digLook() {
  const h = G.hid;
  for (let k = 0; k < N; k++) { if (!has(k) || reach(k)) h[k] = -1; else if (h[k] < 0) h[k] = G.ct; }
}
const fadeLen = () => lvl('lights') ? 2 * DIG_FADE : DIG_FADE;
const digFade = k => {
  if (G.hid[k] < 0) return 0; const l = lvl('lights'); if (l >= 3) return 0;
  const f = clamp((G.ct - G.hid[k]) / fadeLen(), 0, 1); return l >= 2 ? Math.min(0.5, f) : f;
};
// seconds until a walled-in pile's next shade (the fade shows in twentieths)
function digDue() {
  let t = Infinity; const l = lvl('lights'); if (l >= 3) return t;
  const D = fadeLen(), top = l >= 2 ? 0.5 : 1;
  for (let k = 0; k < G.hid.length; k++) {
    if (G.hid[k] < 0) continue; const f = (G.ct - G.hid[k]) / D; if (f >= top) continue;
    t = Math.min(t, ((Math.floor(f * 20 - 0.5) + 1.5) / 20 - f) * D);
  }
  return t;
}
