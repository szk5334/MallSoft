// ---------- things: colors, pictures, piece codes, the catalogue ----------
// A thing is a color and a picture; a line is one color × picture the supplier sells.

// ---------- colors ----------
// 11 colors: each tile color, its picture's color, and which tiles are light. Every color is Catppuccin Mocha's own
// accent at its own brightness (purple, red and teal nudged in hue and colorfulness only), each pair at least ΔE2000
// 16.0 apart and every picture readable (contrast 2.36), which tests/look.py checks. Cream is a cool white, far from
// yellow and pink; the pictures on gray and black are a brighter white than Mocha's text.
const NCOL = 11, BLACK_B = 9, CREAM_B = 10;
const COLOR_NAMES = ['red', 'orange', 'yellow', 'green', 'teal', 'blue', 'purple', 'pink', 'gray', 'black', 'cream'];
const PAL = {
  cols: ['#f287a3', '#fab387', '#f9e2af', '#a6e3a1', '#94e1d6', '#89b4fa', '#c5a3fe', '#f5c2e7', '#585b70', '#11111b', '#eef2f6'],
  fg: ['#11111b', '#11111b', '#11111b', '#11111b', '#11111b', '#11111b', '#11111b', '#11111b', '#e6ebfa', '#e6ebfa', '#11111b'],
  light: [0, 1, 2, 3, 4, 5, 6, 7, 10],
};
const COLS = PAL.cols, LIGHT = new Set(PAL.light);
const FG = b => PAL.fg[b];
// color patterns (an option): one per color, so colors that color blindness merges still differ
const PATS = ['', 'h', 'dots', 'd1', 'v', 'grid', 'zig', 'd2', 'ring', 'xh', 'tri'];
// the rainbow's colors in order (gray, black and cream aren't in it)
const RAINBOW = [0, 1, 2, 3, 4, 5, 6, 7];

// ---------- pictures ----------
// The pictures (data/pictures.js) are drawn as a 4 × 4 grid, 6 to a cell (GLC). At a 36-px tile blurred 1.2 px every
// picture differs by at least 20% from every other on every color (tests/pictures.py).
const NPIC = GL.length;
const CELLS = [...Array(16)].map((_, c) => GLC.flatMap((x, g) => x === c ? [g] : []));
// Unlock tiers, seeded per shop (makeCat): each cell's first picture from the start, then 8 more a tier, two in each
// row and column of the grid (the cells of a checkerboard's one color on odd tiers, the other's on even), so the kinds
// of picture grow evenly. One tier more every UNLOCK_EVERY levels, at levels 3, 7, 11… (each with a power-up, which
// come on odd levels: rules/powerups.js): all 96 by level 39.
const UNLOCK_EVERY = 4, PTIER = new Int8Array(128);
const TIERS = 2 * (Math.max(...CELLS.map(a => a.length)) - 1);
const picTierAt = l => Math.min(TIERS, Math.floor((l + 1) / UNLOCK_EVERY));
// the level that opens a tier of pictures: its tier, else 0
const picsLv = l => (l + 1) % UNLOCK_EVERY === 0 && (l + 1) / UNLOCK_EVERY <= TIERS ? (l + 1) / UNLOCK_EVERY : 0;
const tierOpen = () => G ? picTierAt(G.level || 0) : TIERS;
const picOpen = g => PTIER[g] <= tierOpen();
// the pictures a tier brings in (the power-up card shows them)
const picsAt = tier => { const o = []; for (let g = 0; g < NPIC; g++) if (PTIER[g] === tier) o.push(g); return o; };

// ---------- piece codes ----------
// A thing's key is b × 128 + g. Its code:
//   0 … 9999       the catalogue's lines, by number
//   10000 + key    any other thing (only ever painted: the power-up card's new pictures, the tests)
//   20000 and up   what's bought as tiles (rules/fixtures.js), never stock
const FIX0 = 20000, isFix = v => v >= FIX0;
const keyOf = (b, g) => b * 128 + g;
let CAT = [], BATCH = [];
const CAT_KEY = new Map();
function wholeId(b, g) { const c = CAT_KEY.get(keyOf(b, g)); return c != null ? c : 10000 + keyOf(b, g); }
// a thing's parts, {b, g} (null: not a thing)
function dec(id) {
  if (id == null || id < 0 || id >= FIX0) return null;
  if (id < 10000) { const p = CAT[id]; return p ? { b: p.b, g: p.g } : null; }
  const k = id - 10000; return { b: (k / 128) | 0, g: k % 128 };
}
// a thing's color and picture (the catalogue's lines read from tables made with it)
let CAT_B = new Int8Array(0), CAT_G = new Int8Array(0);
const colOf = p => p >= 0 && p < CAT_B.length ? CAT_B[p] : (d => d ? d.b : -1)(dec(p));
const picOf = p => p >= 0 && p < CAT_G.length ? CAT_G[p] : (d => d ? d.g : -1)(dec(p));

// ---------- the catalogue ----------
// From the shop's seed: the unlock tiers, then the supplier's lines in batches: 4 lines first (tier-0 pictures, all
// different colors), then batches of 2–4 by one color (38%), by one picture (34%) or mixed, never a line twice, until
// there are CAT_PER_PIC lines a picture.
const CAT_PER_PIC = 5;
function makeCat(seed) {
  const R = rng(seed), used = new Set(); CAT = []; BATCH = [];
  for (let c = 0; c < 16; c++) {
    const o = shuffleBy(R, CELLS[c].slice()), even = ((c >> 2) + (c & 3)) % 2 === 0;
    o.forEach((g, i) => { PTIER[g] = i ? 2 * i - (even ? 1 : 0) : 0; });
  }
  const pool = []; for (let g = 0; g < NPIC; g++) pool.push(g);
  const add = (b, g, arr) => { const k = keyOf(b, g); if (used.has(k)) return; used.add(k); arr.push(CAT.length); CAT.push({ b, g }); };
  const col = () => (R() * NCOL) | 0, pic = () => pool[(R() * pool.length) | 0];
  const pic0 = () => { let g; do g = pic(); while (PTIER[g] > 0); return g; };
  const first = []; let tries = 0;
  while (first.length < 4 && tries++ < 99) { const b = col(), g = pic0(); if (first.some(p => CAT[p].b === b)) continue; add(b, g, first); }
  BATCH.push(first);
  for (let guard = 0; CAT.length < CAT_PER_PIC * pool.length && guard < 6000; guard++) {
    const arr = [], n = 2 + ((R() * 3) | 0), k = R(); let t = 0;
    if (k < 0.38) { const b = col(); while (arr.length < n && t++ < 40) add(b, pic(), arr); }
    else if (k < 0.72) { const g = pic(); while (arr.length < n && t++ < 40) add(col(), g, arr); }
    else while (arr.length < n && t++ < 40) add(col(), pic(), arr);
    if (arr.length) BATCH.push(arr);
  }
  CAT_KEY.clear(); CAT.forEach((p, i) => CAT_KEY.set(keyOf(p.b, p.g), i));
  CAT_B = Int8Array.from(CAT, p => p.b); CAT_G = Int8Array.from(CAT, p => p.g);
  repaint(); // a number may stand for another thing now
}

// ---------- the lines known ----------
// G.batch of the catalogue's batches, in the order the shop brought them out (G.bord), then the lines brought in since,
// in the order they came (G.xl: drafted, the seasons' new lines).
function knownProds() {
  syncBord(); const o = []; for (let i = 0; i < G.batch; i++) { const b = BATCH[G.bord[i]]; if (b) o.push(...b); }
  for (const p of G.xl) if (!o.includes(p)) o.push(p);
  return o;
}
// the next batch to bring out: one whose pictures are all unlocked (any: or not), the first that brings in a picture no
// line has yet, else the earliest; -1 if none
function nextBatch(any) {
  const out = new Set(G.bord.slice(0, G.batch)), seen = new Set(); let first = -1, fresh = -1;
  for (const i of out) for (const p of BATCH[i] || []) seen.add(CAT[p].g);
  for (let i = 0; i < BATCH.length; i++) {
    if (out.has(i) || !BATCH[i].every(p => any || picOpen(CAT[p].g))) continue;
    if (first < 0) first = i;
    if (BATCH[i].some(p => !seen.has(CAT[p].g))) { fresh = i; break; }
  }
  return fresh >= 0 ? fresh : first;
}
// G.batch set straight (a new shop, the tests): the order catches up
function syncBord() { while (G.bord.length < G.batch) { const i = nextBatch(false); G.bord.push(i >= 0 ? i : nextBatch(true)); } }
// the next batch out: its lines are new (false: none left to bring)
function revealBatch() {
  syncBord(); const i = nextBatch(false); if (i < 0) return false;
  G.bord.length = G.batch; G.bord.push(i); G.batch++; G.newLines = BATCH[i].slice(); return true;
}
