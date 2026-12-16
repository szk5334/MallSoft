// ---------- drawing the floor ----------
// The floor is drawn in layers, and each is painted only where what it shows changed.
// - BG, the field: the floor's color over its flower papers, the grid, the clearance rack and the sunken bevel; painted
//   again only when the layout, the papers or the view change.
// - The screen's canvas (#c), the still floor: the page, BG, the empty spots' etching, every pile that isn't moving
//   (applied racks and tables under them, beacons and covers on them), the robots' and unload squares, the bays'
//   signs. A spot whose pile changed is painted again on its own, with its neighbors under a clip round it; the rest
//   (the patterns, the view, the robots' squares, a floorDirty) paints it all.
// - The moving canvas (#mv), over it: the moving piles, the soft hint, the tidy glows, floating words and a
//   press's ring, drawn every frame while there are any, each time cleared only where it drew the time before.
// - The robots' canvas (#rb, view/bots.js), over the bar: drawn when how the robots look changes, while one moves or
//   is bumped, and with the whole floor; each robot cleared from where it was drawn last.
// #mv and #rb are only as tall as what they can show (view/layout.js).
// Nothing changed and nothing moving: no canvas is touched.
let bgKey = '', drawN = 0, paintN = 0, scrN = 0; // drawings, full paintings, spot paintings (for measuring)
// the piles moving now: popping in, landing from your hands, shaking, squashing, hanging over the edge
const MOVING = new Set();
const moving = () => { const m = MOVING; m.clear(); for (const k of POP.keys()) m.add(k); if (HANG) for (const k of HANG.ks) m.add(k); for (const k of AIR.keys()) m.add(k); for (const k of SHK.keys()) m.add(k); for (const k of SQ.keys()) m.add(k); return m; };
// How often the screen needs drawing for what's moving, in seconds: every frame (0) for things popping, flying,
// glowing, the hint or a finger; 30 a second for a robot on the move or bumped; never (Infinity) when nothing moves.
function drawEvery() {
  if (HANG || POP.size || SQ.size || AIR.size || SHK.size || FL.length || TD.glow.length || TD.fx.length || TD.wash || TD.later.length || HINT || wideBusy() || (gest && (gest.type === 'maybe' || gest.type === 'bot'))) return 0;
  let e = Infinity;
  if (paused()) return e; // a paused game's robots don't move
  for (const [b, s] of robots()) if (botLv(b) && (s.bump > 0 || botMoving(s))) e = 1 / 30;
  return e;
}
// What the still floor shows, kept from its last painting and compared each drawing. Per spot: the pile, its count, what's
// applied under it (a table's line too), its beacon, hold, unload mark, yellow tag, its fade (in twentieths) and
// whether it's moving. For the whole floor: the patterns, the caps, the width, the view, the robots' squares.
// floorDirty: paint it all at the next drawing whatever it shows (it wakes the game for it).
const SPOT_F = ['items', 'cnt', 'shelf', 'bcn', 'hold', 'uld', 'tbl', 'tblL', 'yt'];
const FS = { misc: [], fade: [], mv: [] }, DIRTY = new Set();
for (const f of SPOT_F) FS[f] = [];
let floorForce = true;
const floorDirty = () => { floorForce = true; wake(); };
// the values in a against those kept in old, each spot that differs marked dirty (and kept); a change of length: all
function keepSpots(old, a, n = a.length) {
  if (old.length !== n) { old.length = n; for (let i = 0; i < n; i++) old[i] = a[i]; return true; }
  for (let i = 0; i < n; i++) if (old[i] !== a[i]) { old[i] = a[i]; DIRTY.add(i); }
  return false;
}
function keepDiff(old, a, n = a.length) {
  let ch = old.length !== n;
  if (!ch) for (let i = 0; i < n; i++) if (old[i] !== a[i]) { ch = true; break; }
  if (ch) { old.length = n; for (let i = 0; i < n; i++) old[i] = a[i]; }
  return ch;
}
const MISC = [];
// whether the whole floor needs painting; else DIRTY holds the spots that do
function floorChanged(mv) {
  let all = false;
  for (const f of SPOT_F) if (keepSpots(FS[f], G[f] || [])) all = true;
  // each spot's fade in twentieths (digFade's, with the lights and the fade's length read once) and whether it moves
  const n = G.items.length, l = lvl('lights'), D = fadeLen(), fd = FS.fade, mk = FS.mv;
  if (fd.length !== n || mk.length !== n) { fd.length = mk.length = n; all = true; }
  for (let k = 0; k < n; k++) {
    let f = 0;
    if (G.hid[k] >= 0) { if (l < 3) { f = clamp((G.ct - G.hid[k]) / D, 0, 1); if (l >= 2) f = Math.min(0.5, f); } f = 1 + Math.round(f * 20); }
    const m = mv.has(k);
    if (fd[k] !== f) { fd[k] = f; DIRTY.add(k); }
    if (mk[k] !== m) { mk[k] = m; DIRTY.add(k); }
  }
  MISC.length = 0; MISC.push(PATON, UV('stack'), lvl('shelves'), W, VIEWF, VIEW, NEWCOL && NEWCOL.t);
  for (const [b] of robots()) MISC.push(sqOf(b));
  if (keepDiff(FS.misc, MISC)) all = true;
  // a robot stepping off or onto its square: the square shows the robot's head only while he's away (bug B12)
  const home = FS.home || (FS.home = new Map());
  for (const [b] of robots()) { const q = sqOf(b), h = botCell(b) === q; if (home.get(b) !== h) { home.set(b, h); DIRTY.add(q); } }
  return all;
}
const spotRect = (k, inset) => { const [x, y] = spotXY(k); return [x + inset * S, y + inset * S, S * (1 - 2 * inset), S * (1 - 2 * inset)]; };
const centreText = (t, x, y) => { ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(t, x, y); };
// Windows 95 look: a two-line 3D edge (raised for piles, sunken for the floor's field), drawn just outside/inside
// x,y,w,h
function bevel(x, y, w, h, sunk) {
  const L = (c, pts) => { ctx.strokeStyle = c; ctx.beginPath(); ctx.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]); ctx.stroke(); };
  ctx.lineWidth = 1; const tl = (d, c) => L(c, [x + d + 0.5, y + h - d - 0.5, x + d + 0.5, y + d + 0.5, x + w - d - 0.5, y + d + 0.5]), br = (d, c) => L(c, [x + d + 0.5, y + h - d - 0.5, x + w - d - 0.5, y + h - d - 0.5, x + w - d - 0.5, y + d + 0.5]);
  if (sunk) { x -= 2; y -= 2; w += 4; h += 4; tl(0, TH.sh); br(0, TH.hi); tl(1, TH.dk); br(1, TH.lt); }
  else { tl(0, TH.hi); br(0, TH.dk); br(1, TH.sh); }
}
// the flower paper over x, y, w, h, scaled to cover it, then faded toward color c by fade
function drawPaper(x, y, w, h, c, fade, p = TH.paper) {
  if (!p || !p.naturalWidth) return;
  const sc = Math.max(w / p.naturalWidth, h / p.naturalHeight), dw = p.naturalWidth * sc, dh = p.naturalHeight * sc;
  ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
  ctx.drawImage(p, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
  ctx.globalAlpha = fade; ctx.fillStyle = c; ctx.fillRect(x, y, w, h); ctx.restore();
}
// BG: the field, its papers, grid, rack and bevel, on a canvas just the floor's size (and its bevel)
let BG = null;
const BG_M = 3; // the bevel round the field, in CSS px
function paintBG() {
  if (!BG) { BG = document.createElement('canvas'); BG.addEventListener('contextrestored', tilesLost); }
  const w = Math.ceil(BAY * S + 2 * BG_M), h = Math.ceil(H * S + 2 * BG_M);
  BG.width = Math.ceil(w * DPR) + 1; BG.height = Math.ceil(h * DPR) + 1;
  const keep = ctx; ctx = BG.getContext('2d');
  // drawn where it will sit on screen, shifted onto BG by whole pixels (copied back to the same pixels, unblurred)
  BG.bx = Math.floor((OX - BG_M) * DPR); BG.by = Math.floor((OY - BG_M) * DPR);
  ctx.setTransform(DPR, 0, 0, DPR, -BG.bx, -BG.by);
  fieldArt(true, true);
  ctx = keep;
}
// The field on ctx where the floor sits on screen, for the columns from VIEWF: the page round it, the floor's color, each
// bay on its own paper (a paper covers a bay's 7 × 7, the clearance rack's row included, so the rack's paper scrolls
// with the floor), the grid, then the clearance rack (rack) and the sunken bevel (edge). Without the rack its row is
// the papers alone (a photo's bays past the first, view/photo.js).
function fieldArt(rack, edge) {
  const w = Math.ceil(BAY * S + 2 * BG_M), h = Math.ceil(H * S + 2 * BG_M);
  ctx.fillStyle = TH.page; ctx.fillRect(OX - BG_M, OY - BG_M, w, h);
  ctx.fillStyle = TH.floor; ctx.fillRect(OX, OY, BAY * S, H * S);
  ctx.save(); ctx.beginPath(); ctx.rect(OX, OY, BAY * S, H * S); ctx.clip();
  for (let b = Math.floor(VIEWF / BAY); b * BAY < Math.min(W, VIEWF + BAY); b++) { const p = bayPaper(b); if (p) drawPaper(OX + (b * BAY - VIEWF) * S, OY, BAY * S, H * S, TH.paperTint, TH.paperFade, p); }
  ctx.restore();
  ctx.strokeStyle = TH.grid; ctx.lineWidth = 1; ctx.beginPath();
  for (let c = Math.ceil(VIEWF); c < VIEWF + BAY; c++) if (c > VIEWF) { const x = OX + (c - VIEWF) * S; ctx.moveTo(x, OY); ctx.lineTo(x, OY + FH * S); }
  if (rack) for (let x = 1; x < BAY; x++) { ctx.moveTo(OX + x * S, OY + FH * S); ctx.lineTo(OX + x * S, OY + H * S); }
  for (let y = 1; y < (rack ? H : FH + 1); y++) { ctx.moveTo(OX, OY + y * S); ctx.lineTo(OX + BAY * S, OY + y * S); }
  ctx.stroke();
  if (rack) drawRack();
  if (edge) { const o = Math.round; bevel(o(OX), o(OY), o(BAY * S), o(H * S), true); }
}
// the floor round the piles: the page, the field, each empty spot etched (so there's somewhere to aim: the shadow and
// highlight of a sunken slot, nearly filling the spot so the borders between are thin; an applied rack or button has its
// own background instead, drawn with its spot)
function drawField() {
  const bk = [cv.width, cv.height, S, OX, OY, DPR, W, VIEWF, papersKey()].join('|');
  if (bk !== bgKey) { bgKey = bk; paintBG(); }
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = TH.page; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.drawImage(BG, BG.bx, BG.by);
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  drawEtch(true);
}
function drawEtch(rack) {
  ctx.globalAlpha = 0.6; ctx.lineWidth = 1;
  clipFloor();
  for (const k of visK()) if (G.items[k] === -1 && !botSq(k) && !applied(k) && (rack || k < FN)) {
    const [sx, sy] = spotXY(k), m = Math.max(1, Math.round(S * 0.03)), x = Math.round(sx) + m, y = Math.round(sy) + m, w = Math.round(S) - 2 * m;
    ctx.strokeStyle = TH.sh; ctx.beginPath(); ctx.moveTo(x + 0.5, y + w - 0.5); ctx.lineTo(x + 0.5, y + 0.5); ctx.lineTo(x + w - 0.5, y + 0.5); ctx.stroke();
    ctx.strokeStyle = TH.hi; ctx.beginPath(); ctx.moveTo(x + w - 0.5, y + 0.5); ctx.lineTo(x + w - 0.5, y + w - 0.5); ctx.lineTo(x + 0.5, y + w - 0.5); ctx.stroke();
  }
  ctx.restore();
  ctx.globalAlpha = 1;
}
// The clearance rack, the bottom row: tinted and outlined orange, its sale ticket in its corner.
function drawRack() {
  const y = OY + FH * S, w = BAY * S;
  ctx.fillStyle = 'rgba(255,150,50,.26)'; ctx.fillRect(OX, y, w, S);
  ctx.strokeStyle = 'rgb(240,140,50)'; ctx.lineWidth = 2.5; ctx.strokeRect(OX + 1.25, y + 1.25, w - 2.5, S - 2.5);
  drawTag(ctx, OX + (BAY - 0.22) * S - S * 0.15, y + 0.22 * S - S * 0.1, S * 0.3, S * 0.2);
}
// What's on spot k: an applied rack's or button's background, a pile (at 80% on a rack, with its outline), its beacon,
// its cover if it's walled in. A line hanging over the bottom edge is drawn moved down by how far it hangs; its last
// thing, over the edge, is on a canvas of its own above everything (rules/moves.js).
function drawSpot(k) {
  if (HANG && !shotStill && HANG.ks.includes(k)) {
    if (k === HANG.ks[HANG.ks.length - 1]) return;
    ctx.save(); ctx.translate(0, HANG.f * S); drawSpotAt(k); ctx.restore(); return;
  }
  drawSpotAt(k);
}
const APPLIED_Z = 0.8;
// a display table's face: what it asks for, in full color; a new one (asking for nothing yet) and the badge on a pile
// on a table: the table's silhouette in white on Crust
function drawSpotAt(k) {
  const ap = k < FN && applied(k);
  if (ap) drawApplied(k);
  if (G.items[k] < 0) return;
  if (ap) {
    const [x, y] = spotXY(k), cx = x + S / 2, cy = y + S / 2;
    ctx.save(); ctx.translate(cx, cy); ctx.scale(APPLIED_Z, APPLIED_Z); ctx.translate(-cx, -cy); drawPile(k, G.items[k]); ctx.restore();
    drawAppliedEdge(k, G.items[k]);
    if (tblWrong(k)) { const [tx, ty, ts] = spotRect(k, (1 - APPLIED_Z) / 2); drawTag(ctx, tx + ts * 0.6, ty + ts * 0.05, ts * 0.36, ts * 0.22, TAG_COL.r, colOf(G.items[k])); }
  } else drawPile(k, G.items[k]);
  if (k < FN && bcnAt(k)) drawBcn(k);
  if (k < FN && holdAt(k)) drawHold(k);
  if (G.hid[k] >= 0) drawCover(k);
}
// a pile looks like its tile in the box: the tile's slot, the picture inset 2 px, the count in the corner (yellow when
// the pile is full); it pops in when put down and shakes on a wrong tap
function drawPile(k, v) {
  if (shotStill) { const [x, y] = spotXY(k); drawPileAt(x, y, v, G.cnt[k], G.cnt[k] >= capAt(k), null, null, null, ytAt(k)); return; }
  const n = G.cnt[k] - (AIR.get(k) || 0); if (n <= 0) return; // all of it still on its way from your hands
  const [x, y] = spotXY(k); drawPileAt(x, y, v, n, n >= capAt(k), POP.get(k), SHK.get(k), SQ.get(k), ytAt(k));
}
// a pile at x, y on screen: n things, full or not, popping in (pt) or shaking (sk); sq: a pile just filled to its cap
// squashes down and springs back (anchored at its foot), its outline flashing gold
function drawPileAt(x, y, v, n, full, pt, sk, sq, yt) {
  const dx = sk ? Math.sin(sk * 60) * S * 0.1 * (sk / 0.32) : 0;
  let r = [x + dx, y, S, S];
  if (pt != null) { const sc = 0.55 + 0.45 * Math.min(1, pt / 0.16) + Math.sin(Math.min(1, pt / 0.25) * Math.PI) * 0.08, cx = r[0] + S / 2, cy = r[1] + S / 2; r = [cx - S * sc / 2, cy - S * sc / 2, S * sc, S * sc]; }
  const u = sq != null ? Math.min(1, sq / SQ_S) : 1;
  if (u < 1) { const a = Math.sin(u * Math.PI * 2) * (1 - u) * 0.16, w = r[2] * (1 + a), h = r[3] * (1 - a); r = [r[0] + (r[2] - w) / 2, r[1] + r[3] - h, w, h]; }
  const img = tileImg(v, S * DPR, yt), z = r[2] / S, ins = 2 * z;
  ctx.fillStyle = TH.page; ctx.fillRect(r[0], r[1], r[2], r[3]); bevel(r[0], r[1], r[2], r[3], false);
  ctx.drawImage(img, r[0] + ins, r[1] + ins, r[2] - 2 * ins, r[3] - 2 * ins);
  if (n > 1) {
    const fs = Math.round(Math.max(11, S * 0.27) * z), t = String(n);
    ctx.font = `800 ${fs}px system-ui`; const w = Math.max(fs * 0.9, ctx.measureText(t).width + 6 * z), h = fs * 1.15, bx = r[0] + r[2] - w, by = r[1] + r[3] - h;
    ctx.fillStyle = full ? '#ffd23f' : TH.win; ctx.fillRect(bx, by, w, h);
    ctx.strokeStyle = TH.dk; ctx.lineWidth = 1; ctx.strokeRect(bx + 0.5, by + 0.5, w - 1, h - 1);
    ctx.fillStyle = full ? '#14161c' : TH.wtxt; centreText(t, bx + w / 2, by + h / 2 + 0.5);
  }
  if (u < 1) { ctx.globalAlpha = 1 - u; ctx.strokeStyle = '#ffd23f'; ctx.lineWidth = 3; ctx.strokeRect(r[0] + 1.5, r[1] + 1.5, r[2] - 3, r[3] - 3); ctx.globalAlpha = 1; }
}
// An applied rack or table's square, drawn under its pile: a shelf rack its silhouette on a flat face; a display
// table what it asks for (wantImg, its picture in the middle), showing as a frame round a pile on it (a pile it doesn't
// ask for carries a red ticket, drawn with the pile); a new table its silhouette.
const drawFixGL = (gl, cx, cy, z, ink) => { ctx.save(); ctx.translate(cx - z / 2, cy - z / 2); ctx.scale(z / 100, z / 100); ctx.fillStyle = ink; ctx.fill(gl, 'evenodd'); ctx.restore(); };
function drawApplied(k) {
  if (k >= FN || !applied(k)) return;
  const [x, y] = spotXY(k), e = S * 0.02;
  if (G.shelf[k]) {
    ctx.fillStyle = FIX_FACE; rr(ctx, x + e, y + e, S - 2 * e, S - 2 * e, S * 0.08); ctx.fill();
    drawFixGL(RACK_GL, x + S / 2, y + S / 2, S * 0.8, FIX_INK);
  }
  if (tblAt(k)) {
    // a fillable slot, the raised square a pile sits in. New, or not set yet: the slot with the table's mark (not set:
    // the season's first two colors, corner to corner); set to a line: the slot in that line's color (and pattern), its
    // picture in the middle. A pile on it sits in it at 80% with its outline (drawAppliedEdge).
    const l = tblLock(k), w = l >= 0 ? l : G.tbl[k], cy = y + S / 2;
    ctx.fillStyle = TH.page; ctx.fillRect(x, y, S, S);
    if (w !== TBL_NEW) {
      ctx.save(); ctx.beginPath(); ctx.rect(x, y, S, S); ctx.clip();
      if (w === TBL_FIT) {
        const s = seaFor(), P = s >= 0 ? seaS().pal[s] : null;
        if (P) { ctx.fillStyle = COLS[P[0]]; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + S, y); ctx.lineTo(x, y + S); ctx.fill();
          ctx.fillStyle = COLS[P[1]]; ctx.beginPath(); ctx.moveTo(x + S, y); ctx.lineTo(x + S, y + S); ctx.lineTo(x, y + S); ctx.fill(); }
      } else ctx.drawImage(wantImg(w, S * 1.3 * DPR), x - S * 0.15, y - S * 0.15, S * 1.3, S * 1.3); // the line's color (and pattern) past the square's corners
      ctx.restore();
    }
    bevel(x, y, S, S, false);
    if (w === TBL_NEW || w === TBL_FIT) { if (G.items[k] < 0) drawFixGL(FIX_GL.table, x + S / 2, cy, S * 0.7, FIX_INK); return; }
    const g = wantPic(w); if (g >= 0 && G.items[k] < 0) drawGlyph(ctx, g, wantInk(w), x + S / 2, cy, S * 0.62);
  }
}
// the outline round a pile on a rack or table, hugging the pile, in the darker shade of the pile's color: solid on a
// display table, dashed on a shelf rack, so the two never look alike, a prep day's tables (no green
// tickets yet) included
function drawAppliedEdge(k, v) {
  const [x, y, s] = spotRect(k, (1 - APPLIED_Z) / 2 - 0.012), c = COLS[colOf(v)] ? shade(COLS[colOf(v)]) : '#cdd6f4';
  ctx.strokeStyle = c; ctx.lineWidth = Math.max(1.5, S * 0.03);
  if (G.shelf[k]) { ctx.lineWidth = Math.max(2, S * 0.045); ctx.setLineDash([S * 0.1, S * 0.07]); }
  ctx.strokeRect(x, y, s, s); ctx.setLineDash([]);
}
// where a beacon's ✦ or a staying pile's ✕ goes: its pile's top-left corner (a pile on a table carries no badge of its
// own: the table's face round it says so)
const markAt = (k, r) => { const [x, y] = spotXY(k); return [x + r + S * 0.06, y + r + S * 0.06]; };
// a pile marked to stay: a ✕ in the tiles' red with a Crust edge
function drawHold(k) {
  const r = Math.max(5, S * 0.12), [cx, cy] = markAt(k, r), a = r * 0.72;
  ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(cx - a, cy - a); ctx.lineTo(cx + a, cy + a); ctx.moveTo(cx + a, cy - a); ctx.lineTo(cx - a, cy + a);
  ctx.strokeStyle = '#11111b'; ctx.lineWidth = Math.max(3, S * 0.11); ctx.stroke(); ctx.strokeStyle = TAG_COL.r; ctx.lineWidth = Math.max(1.6, S * 0.06); ctx.stroke(); ctx.lineCap = 'butt';
}
// a beacon's ✦: the stars' gold with a dark edge, in its pile's top-left corner
// a beacon's ✦: gold for yours, silver for one the robots set (Mocha's Subtext 1)
const BCN_SILVER = '#bac2de';
function drawBcn(k) {
  const r = Math.max(5, S * 0.13), [cx, cy] = markAt(k, r);
  ctx.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 - Math.PI / 2, q = i % 2 ? r * 0.42 : r; ctx.lineTo(cx + Math.cos(a) * q, cy + Math.sin(a) * q); } ctx.closePath();
  ctx.fillStyle = G.bcn[k] === 2 ? BCN_SILVER : '#ffd23f'; ctx.fill(); ctx.strokeStyle = '#11111b'; ctx.lineWidth = Math.max(1, S * 0.025); ctx.stroke();
}
// The soft hint's pulse (rules/hint.js): a light gold wash over the line's piles on screen, and one gold outline round
// each touching group of them, tracing its outside edge: a side of a pile is drawn only where the spot beside it on
// screen isn't one of them, so the frames never overlap.
function drawHint() {
  const u = 1 - HINT.t / HINT_SHOW, a = Math.abs(Math.sin(2 * Math.PI * u)), cells = new Map();
  for (let k = 0; k < N; k++) if (G.items[k] >= 0 && hintFits(HINT, G.items[k]) && onView(k)) { const [x, y] = spotXY(k); cells.set(Math.round(x / S) + ',' + Math.round(y / S), [x, y]); }
  if (!cells.size) return;
  ctx.fillStyle = `rgba(255,210,63,${0.16 * a})`;
  for (const [x, y] of cells.values()) { ctx.fillRect(x, y, S, S); mvAdd(x - 3, y - 3, S + 6, S + 6); }
  ctx.strokeStyle = `rgba(255,210,63,${0.9 * a})`; ctx.lineWidth = 4; ctx.lineCap = 'square'; ctx.beginPath();
  const has = (x, y, dx, dy) => cells.has((Math.round(x / S) + dx) + ',' + (Math.round(y / S) + dy));
  for (const [x, y] of cells.values()) {
    if (!has(x, y, 0, -1)) { ctx.moveTo(x, y); ctx.lineTo(x + S, y); }
    if (!has(x, y, 0, 1)) { ctx.moveTo(x, y + S); ctx.lineTo(x + S, y + S); }
    if (!has(x, y, -1, 0)) { ctx.moveTo(x, y); ctx.lineTo(x, y + S); }
    if (!has(x, y, 1, 0)) { ctx.moveTo(x + S, y); ctx.lineTo(x + S, y + S); }
  }
  ctx.stroke(); ctx.lineCap = 'butt';
}
// a walled-in thing (rules/moves.js): dimmed at once, then covered over as it fades
// (A walled-in pile never vanishes: covered over, it still shows faintly with a dashed edge, so it can't pass for an
// empty spot.)
function drawCover(k) {
  const f = digFade(k), [x, y, s] = spotRect(k, 0.03);
  ctx.globalAlpha = 0.3 + 0.58 * f; ctx.fillStyle = TH.sh; ctx.fillRect(x, y, s, s);
  if (f >= 1) { ctx.globalAlpha = 0.7; ctx.strokeStyle = '#a6adc8'; ctx.lineWidth = Math.max(1, S * 0.03); ctx.setLineDash([S * 0.12, S * 0.08]); ctx.strokeRect(x + S * 0.08, y + S * 0.08, s - S * 0.16, s - S * 0.16); ctx.setLineDash([]); }
  ctx.globalAlpha = 1;
}
// A robot's square and an unload square lie on a solid plate (Mantle, rounded like a rack's flat face), so their dashed
// edge and icon read on the bright flower paper; the icon at full strength
const SQ_PLATE = MOCHA.mantle, SQ_INK = '#cdd6f4';
function sqPlate(x, y, col) {
  const e = S * 0.03; ctx.fillStyle = SQ_PLATE; rr(ctx, x + e, y + e, S - 2 * e, S - 2 * e, S * 0.1); ctx.fill();
  ctx.strokeStyle = col; ctx.lineWidth = Math.max(2, S * 0.06); ctx.setLineDash([S * 0.18, S * 0.12]); ctx.strokeRect(x + 0.07 * S, y + 0.07 * S, S * 0.86, S * 0.86); ctx.setLineDash([]);
}
// an unload square: a plate dashed like Clunk's square, with the box on it
function drawUlds() {
  if (!G.uld) return;
  for (let k = 0; k < FN; k++) {
    if (!G.uld[k] || !onView(k)) continue;
    const [x, y] = spotXY(k);
    sqPlate(x, y, 'rgba(239,138,60,.95)'); drawIc(ctx, 'box', x + S / 2, y + S / 2, S * 0.46, SQ_INK);
  }
}
// on a wider floor (view/wide.js): each bay's sign, a small raised label at its first column's top left, see-through so
// the pile under it and its badges still show
const SIGN_FACE = 0.35, SIGN_TEXT = 0.7;
function drawSigns() {
  if (!wideOn()) return;
  const fs = Math.max(9, Math.round(S * 0.19)); ctx.font = `700 ${fs}px system-ui`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  for (let b = 0; b * BAY < W; b++) {
    const c = b * BAY; if (c >= VIEWF + BAY || c + 1 <= VIEWF - 1) continue;
    const t = `Bay ${b + 1}`, w = ctx.measureText(t).width + 8, h = fs + 5, x = OX + (c - VIEWF) * S + 3, y = OY + 2;
    ctx.globalAlpha = SIGN_FACE; ctx.fillStyle = TH.page; ctx.fillRect(x, y, w, h); bevel(x, y, w, h, false);
    ctx.globalAlpha = SIGN_TEXT; ctx.fillStyle = TH.btxt; ctx.fillText(t, x + 4, y + h / 2 + 0.5); ctx.globalAlpha = 1;
  }
}
// a new column fading in
function drawNewCol() {
  if (!NEWCOL || NEWCOL.x < VIEWF - 1 || NEWCOL.x >= VIEWF + BAY) return;
  ctx.globalAlpha = 1 - NEWCOL.t / NEWCOL_T; ctx.fillStyle = TH.page; ctx.fillRect(OX + (NEWCOL.x - VIEWF) * S, OY, S, FH * S); ctx.globalAlpha = 1;
}

// ---------- the tidy moments' glows and sparkles (rules/tidy.js) ----------
// Drawn from pictures painted once for each color and size (GLOWS): a canvas blur on every sparkle of every frame costs
// a phone dearly, and a big moment has dozens.
const GLOWS = new Map(), SPARK_R = 0.22; // a sparkle's biggest radius, in spots
function glowImg(kind, c) {
  const key = kind + c + S + '/' + DPR; let g = GLOWS.get(key); if (g) return g;
  if (GLOWS.size > 60) GLOWS.clear();
  g = document.createElement('canvas'); const x = g.getContext('2d');
  if (kind === 'ring') {
    // a spot's glowing outline: its side S - 6, the blur S × 0.45 round it (a blur is in the canvas's own pixels, not
    // scaled)
    const pad = Math.ceil(S * 0.45 * 1.5), sz = S - 6 + 2 * pad;
    g.width = g.height = Math.ceil(sz * DPR); g.pad = pad; g.sz = sz;
    x.scale(DPR, DPR); x.shadowColor = c; x.shadowBlur = S * 0.45; x.strokeStyle = c; x.lineWidth = Math.max(2, S * 0.08);
    x.strokeRect(pad, pad, S - 6, S - 6);
  } else {
    // a four-point star with a white core, at a sparkle's biggest radius r, its blur 2.5 r
    const r = S * SPARK_R, pad = Math.ceil(r * 3.5), sz = 2 * pad;
    g.width = g.height = Math.ceil(sz * DPR); g.r = r; g.sz = sz;
    x.scale(DPR, DPR); const X = pad, Y = pad;
    x.shadowColor = c; x.shadowBlur = r * 2.5; x.fillStyle = c; x.beginPath();
    x.moveTo(X, Y - r); x.quadraticCurveTo(X, Y, X + r, Y); x.quadraticCurveTo(X, Y, X, Y + r); x.quadraticCurveTo(X, Y, X - r, Y); x.quadraticCurveTo(X, Y, X, Y - r); x.fill();
    x.shadowBlur = 0; x.fillStyle = '#fff'; x.beginPath(); x.arc(X, Y, r * 0.22, 0, Math.PI * 2); x.fill();
  }
  GLOWS.set(key, g); return g;
}
// L: the moment's lists (TD's, or a moment kept for its GIF, view/photo.js)
function drawTidy(L = TD) {
  if (!L.glow.length && !L.fx.length && !L.wash) return;
  ctx.save();
  drawWash(L.wash);
  for (const g of L.glow) {
    if (g.t < 0 || !onView(g.k)) continue; // only the columns on screen
    const [x, y] = spotXY(g.k), im = glowImg('ring', g.c), a = Math.sin(Math.PI * g.t / g.max);
    mvAdd(x + 3 - im.pad, y + 3 - im.pad, im.sz, im.sz);
    // the connected floor's flood: the pile washed in its own color as well as ringed
    if (g.fill) { ctx.globalAlpha = a * 0.45; ctx.fillStyle = g.c; ctx.fillRect(x, y, S, S); }
    ctx.globalAlpha = a * (g.fill ? 1 : 0.9);
    ctx.drawImage(im, x + 3 - im.pad, y + 3 - im.pad, im.sz, im.sz);
  }
  for (const f of L.fx) {
    if (f.t < 0 || !onView(f.k)) continue;
    const p = f.t / f.max, [sx0, sy0] = spotXY(f.k), x = sx0 + (f.u + f.vx * f.t) * S, y = sy0 + (f.v + f.vy * f.t) * S, r = S * f.s * (1 - p * 0.6);
    const im = glowImg('spark', f.c), z = im.sz * r / im.r;
    ctx.globalAlpha = Math.sin(Math.PI * Math.min(1, p * 1.2));
    ctx.drawImage(im, x - z / 2, y - z / 2, z, z); mvAdd(x - z / 2, y - z / 2, z, z);
  }
  ctx.restore();
}

// The connected floor's rainbow wash (rules/tidy.js): every spot on screen, the clearance rack too, tinted by a band of
// the shimmer's colors that sweeps across the floor corner to corner as it swells and fades; strong on empty spots,
// lighter over piles so their pictures still read.
function drawWash(w) {
  if (!w || w.t < 0) return;
  const env = Math.sin(Math.PI * w.t / w.max), ph = w.t * 7, n = SHIMMER.length;
  mvAdd(OX, OY, BAY * S, H * S);
  for (const k of visK()) {
    const [x, y] = spotXY(k), i = ((Math.floor((kx(k) - VIEWF) + ky(k) - ph) % n) + n) % n;
    ctx.globalAlpha = (G.items[k] >= 0 ? 0.28 : 0.62) * env; ctx.fillStyle = colCss(SHIMMER[i]); ctx.fillRect(x, y, S, S);
  }
  ctx.globalAlpha = 1;
}
// robotsOut: the robots have stepped out of the picture (a photo, view/photo.js), so every square shows its head;
// shotStill: a photo's piles drawn as they rest (none popping, shaking, squashing or still in flight)
let robotsOut = false, shotStill = false;
// a robot's square: its plate, dashed in the robot's color, with his head while he's away from it
function drawSquare(b) {
  const q = sqOf(b), x = kx(q), y = ky(q), [qx0, qy0] = spotXY(q);
  sqPlate(qx0, qy0, b.clink ? 'rgba(170,120,235,.95)' : 'rgba(239,138,60,.95)');
  if (robotsOut || botCell(b) !== q) { const [qx, qy] = w2s(x + 0.5, y + 0.5); drawIc(ctx, 'robot', qx, qy, S * 0.46, SQ_INK); }
}
// floating words: a robot's, a bonus's
function drawFloats() {
  for (const f of FL) { const [sx, sy0] = w2s(f.x, f.y), sy = sy0 - f.t * S * 0.9; mvAdd(sx - S * (f.txt ? 0.45 * f.txt.length + 0.2 : 0.5), sy - S * 0.5, S * (f.txt ? 0.9 * f.txt.length + 0.4 : 1), S); ctx.globalAlpha = Math.max(0, 1 - f.t / 1.4); if (f.lock) drawLock(sx, sy, S * 0.62); else if (f.ticket) drawTicketAt(sx, sy, S * 0.5); else if (f.icn) drawIc(ctx, f.icn, sx, sy, S * 0.55); else { ctx.fillStyle = f.c; ctx.font = `800 ${Math.round(S * 0.5)}px system-ui`; ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 3; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.strokeText(f.txt, sx, sy); ctx.fillText(f.txt, sx, sy); } ctx.globalAlpha = 1; }
}

// a padlock (a walled-in pile tapped): its body in the text color, its shackle above, a Crust edge
function drawLock(cx, cy, z) {
  const w = z * 0.72, h = z * 0.52, top = cy - h * 0.1;
  ctx.lineJoin = 'round'; ctx.strokeStyle = '#11111b'; ctx.lineWidth = z * 0.26; ctx.beginPath(); ctx.arc(cx, top, w * 0.3, Math.PI, 0); ctx.stroke();
  ctx.strokeStyle = '#cdd6f4'; ctx.lineWidth = z * 0.12; ctx.beginPath(); ctx.arc(cx, top, w * 0.3, Math.PI, 0); ctx.stroke();
  ctx.fillStyle = '#11111b'; ctx.fillRect(cx - w / 2 - z * 0.06, top - z * 0.06, w + z * 0.12, h + z * 0.12);
  ctx.fillStyle = '#cdd6f4'; ctx.fillRect(cx - w / 2, top, w, h);
  ctx.fillStyle = '#11111b'; ctx.beginPath(); ctx.arc(cx, top + h * 0.45, z * 0.07, 0, 7); ctx.fill();
}

// a purple ticket on its own (a line just discontinued): the tiles' purple, a dark edge, its hole
function drawTicketAt(cx, cy, z) {
  const w = z, h = z * 0.6, x = cx - w / 2, y = cy - h / 2;
  ctx.beginPath(); ctx.moveTo(x, cy); ctx.lineTo(x + h * 0.5, y); ctx.lineTo(x + w, y); ctx.lineTo(x + w, y + h); ctx.lineTo(x + h * 0.5, y + h); ctx.closePath();
  ctx.fillStyle = '#c5a3fe'; ctx.fill(); ctx.lineWidth = Math.max(1.5, z * 0.08); ctx.strokeStyle = '#11111b'; ctx.stroke();
  ctx.fillStyle = '#11111b'; ctx.beginPath(); ctx.arc(x + h * 0.55, cy, z * 0.07, 0, 7); ctx.fill();
}

// ---------- a drawing ----------
const MV = $('#mv'), MVX = MV.getContext('2d');
let drawLast = 0, mvOn = false;
// a press's ring is drawn while it's held
const ringOn = () => !!(gest && gest.type === 'maybe');
function draw() {
  const mv = moving(), now = performance.now(), every = drawEvery();
  const all = floorChanged(mv) || floorForce, some = !all && DIRTY.size > 0;
  const extra = !!(mv.size || HINT || TD.glow.length || TD.fx.length || TD.wash || FL.length || ringOn());
  const due = lookChanged() || (botsAnimating() && (every === 0 || now - drawLast >= 1000 / 30 - 4));
  if (!all && !some && !extra && !mvOn && !due) return;
  drawN++;
  ctx = SCR;
  if (all) { floorForce = false; paintN++; paintFloor(mv); }
  else if (some) { scrN++; paintSpots(mv); }
  DIRTY.clear();
  mmDraw();
  if (extra || mvOn) drawMoving(mv, extra);
  if (due || all) { drawLast = now; drawBots(); }
  ctx = SCR;
}
// the whole still floor
function paintFloor(mv) {
  drawField();
  clipFloor(); for (const k of visK()) if (!mv.has(k)) drawSpot(k);
  bothBots(drawSquare); drawUlds(); drawSigns(); drawNewCol(); ctx.restore();
}
// the dirty spots, each with a margin, on whole device pixels: the field and every spot near them drawn again under the
// clip, in the floor's own order
const NEAR = 1.3;
function paintSpots(mv) {
  const m = 0.2 * S, rs = [];
  ctx.save(); ctx.beginPath();
  for (const k of DIRTY) {
    if (!onView(k)) continue;
    const [x, y] = spotXY(k), x0 = Math.floor((x - m) * DPR) / DPR, y0 = Math.floor((y - m) * DPR) / DPR;
    const x1 = Math.ceil((x + S + m) * DPR) / DPR, y1 = Math.ceil((y + S + m) * DPR) / DPR;
    ctx.rect(x0, y0, x1 - x0, y1 - y0); rs.push(x, y);
  }
  ctx.clip();
  drawField();
  clipFloor();
  for (const k of visK()) {
    if (mv.has(k)) continue;
    const [x, y] = spotXY(k);
    for (let i = 0; i < rs.length; i += 2) if (Math.abs(x - rs[i]) < NEAR * S && Math.abs(y - rs[i + 1]) < NEAR * S) { drawSpot(k); break; }
  }
  bothBots(drawSquare); drawUlds(); drawSigns(); drawNewCol(); ctx.restore();
  ctx.restore();
}
// What the moving canvas shows is cleared where its last drawing reached: MVB, a box in CSS px gathered as it's drawn
// (mvAdd, while ctx is the moving canvas); null clears it all.
let MVB = null;
const MVB_NOW = [0, 0, 0, 0];
function mvAdd(x, y, w, h) {
  if (ctx !== MVX) return;
  const b = MVB_NOW;
  if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x + w > b[2]) b[2] = x + w; if (y + h > b[3]) b[3] = y + h;
}
// over the still floor: the moving piles, the soft hint, the tidy glows, floating words, a press's ring
function drawMoving(mv, extra) {
  MVX.setTransform(1, 0, 0, 1, 0, 0);
  if (!MVB) MVX.clearRect(0, 0, MV.width, MV.height);
  else { const x = Math.floor(MVB[0] * DPR) - 1, y = Math.floor(MVB[1] * DPR) - 1; MVX.clearRect(x, y, Math.ceil(MVB[2] * DPR) + 1 - x, Math.ceil(MVB[3] * DPR) + 1 - y); }
  if (extra !== mvOn) { mvOn = extra; MV.style.visibility = extra ? 'visible' : 'hidden'; }
  MVB_NOW[0] = MVB_NOW[1] = Infinity; MVB_NOW[2] = MVB_NOW[3] = -Infinity;
  MVB = MVB_NOW;
  if (!extra) return;
  ctx = MVX; MVX.setTransform(DPR, 0, 0, DPR, 0, 0);
  clipFloor();
  const p = 0.2 * S;
  for (const k of mv) if (onView(k)) { const [x, y] = spotXY(k); mvAdd(x - p, y - p, S + 2 * p, S + 2 * p + (HANG && HANG.ks.includes(k) ? HANG.f * S : 0)); drawSpot(k); }
  // the soft hint (rules/hint.js): two soft gold pulses round each pile of the line on screen
  if (HINT) drawHint();
  drawTidy();
  ctx.restore();
  drawFloats();
  if (ringOn()) drawRing();
}
// press and hold: a ring fills up on the pile you're adding to or taking whole, or the spot you're applying a fixture
// to or picking one up from
function drawRing() {
  const el = performance.now() - gest.t, at = el > 110 && spotAt(gest.sx, gest.sy);
  if (!at || !inF(...at)) return;
  const [x, y] = at, hk = ix(x, y), hv = G.items[hk];
  if ((hv >= 0 && reach(hk) && (G.hand[0] === hv ? G.cnt[hk] < capAt(hk) && tblOk(hk, hv) : G.hand.length < cap())) || (holdEmpty(hk) === 'apply' || (holdEmpty(hk) === 'lift' && G.hand.length < cap()))) {
    const [sx, sy] = w2s(x + 0.5, y + 0.5); mvAdd(sx - S * 0.62 - 3, sy - S * 0.62 - 3, S * 1.24 + 6, S * 1.24 + 6); ctx.strokeStyle = '#7bd88f'; ctx.lineWidth = 4; ctx.beginPath();
    ctx.arc(sx, sy, S * 0.62, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * Math.min(1, (el - 110) / (HOLD - 110))); ctx.stroke();
  }
}
cv.addEventListener('contextrestored', tilesLost);
