// ---------- painting pieces ----------
// Pieces are painted once per size into cached canvases (the floor) and data URLs (everything else), badges included.
let PATON = store.get('stockroom.pat') === '1';
const GLP = GL.map(g => new Path2D(g.p));
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
// a color's darker shade (a pile's outline on a rack): the same hue and colorfulness at 60% of the lightness, so a pale
// yellow darkens to amber, not tan
function shade(hex) {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) / 255, g = (n >> 8 & 255) / 255, b = (n & 255) / 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
  const s = d ? d / (1 - Math.abs(2 * l - 1)) : 0, h = !d ? 0 : mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return `hsl(${Math.round(h * 60)},${Math.round(s * 100)}%,${Math.round(l * 60)}%)`;
}
function mix(hex, t, to = 0) { const n = parseInt(hex.slice(1), 16); const f = c => Math.round(c + (to - c) * t); return `rgb(${f(n >> 16)},${f(n >> 8 & 255)},${f(n & 255)})`; }
// a picture's path at size, centered on cx, cy (z: a picture drawn a little smaller, to keep it apart at a small size)
function glyphAt(g, gi, cx, cy, size) { const z = GL[gi].z || 1; size *= z; g.translate(cx - size / 2, cy - size / 2); g.scale(size / 100, size / 100); return GLP[gi]; }
function drawGlyph(g, gi, fg, cx, cy, size) {
  g.save(); const d = glyphAt(g, gi, cx, cy, size);
  g.fillStyle = fg; g.fill(d, 'evenodd');
  g.restore();
}
// with color patterns on, a plain margin round the picture keeps the stripes off its edges
function drawHalo(g, gi, bg, cx, cy, size, w) {
  g.save(); const d = glyphAt(g, gi, cx, cy, size);
  g.fillStyle = g.strokeStyle = bg; g.lineJoin = 'round'; g.lineCap = 'round'; g.lineWidth = w;
  g.fill(d, 'evenodd'); g.stroke(d);
  g.restore();
}
function drawPattern(g, b, bg, m, s, px) {
  const k = PATS[b], u = s / 4.2, lw = Math.max(1.6, u * 0.42);
  g.save(); rr(g, m, m, s, s - px * 0.06, s * 0.2); g.clip();
  g.fillStyle = g.strokeStyle = b === BLACK_B || LIGHT.has(b) ? mix(bg, 0.3, 255) : mix(bg, 0.34);
  g.lineWidth = lw; g.beginPath();
  // patterns drawn as strokes go out at once; the rest are filled together at the end
  const stroke = (w = lw) => { g.lineWidth = w; g.stroke(); g.beginPath(); g.lineWidth = lw; };
  if (k === 'h') { for (let y = m + u * 0.5; y < m + s; y += u) g.rect(m, y, s, lw); }
  else if (k === 'v') { for (let x = m + u * 0.5; x < m + s; x += u) g.rect(x, m, lw, s); }
  else if (k === 'd1' || k === 'd2') { for (let t = -s; t < s * 2; t += u * 1.05) { g.moveTo(m + t, m); g.lineTo(m + t + (k === 'd1' ? -s : s), m + s); } stroke(); }
  else if (k === 'dots') { for (let y = m + u * 0.55; y < m + s; y += u) for (let x = m + u * 0.55; x < m + s; x += u) { g.moveTo(x + lw * 0.75, y); g.arc(x, y, lw * 0.75, 0, 7); } }
  else if (k === 'grid') { for (let y = m + u * 0.5; y < m + s; y += u) g.rect(m, y, s, lw * 0.7); for (let x = m + u * 0.5; x < m + s; x += u) g.rect(x, m, lw * 0.7, s); }
  else if (k === 'zig') { for (let y = m + u * 0.6; y < m + s; y += u * 1.3) { g.moveTo(m, y); for (let x = m, i = 0; x <= m + s + u; x += u * 0.6, i++) g.lineTo(x, y + (i % 2 ? u * 0.5 : 0)); } stroke(); }
  else if (k === 'ring') { for (let y = m + u * 0.6; y < m + s; y += u * 1.2) for (let x = m + u * 0.6; x < m + s; x += u * 1.2) { g.moveTo(x + u * 0.4, y); g.arc(x, y, u * 0.4, 0, 7); } stroke(lw * 0.7); }
  else if (k === 'xh') { for (let t = -s; t < s * 2; t += u * 1.3) { g.moveTo(m + t, m); g.lineTo(m + t - s, m + s); g.moveTo(m + t, m); g.lineTo(m + t + s, m + s); } stroke(lw * 0.7); }
  else if (k === 'tri') { for (let y = 0; y * u < s; y++) for (let x = 0; x * u < s; x++) { const X = m + x * u, Y = m + y * u; g.moveTo(X, Y + u); g.lineTo(X + u / 2, Y); g.lineTo(X + u, Y + u); g.closePath(); } }
  g.fill(); g.restore();
}
// a thing: its tile in its color (with its pattern, if color patterns are on) and its picture in the middle at 86%, in
// its sticker's tier (rules/museum.js); a fixture's tile is its own (rules/fixtures.js)
function paintItem(g, id, px) {
  if (isFix(id)) { paintFix(g, id, px); return; }
  const d = dec(id); if (d) paintFace(g, d.b, d.g, px, lineTier(id));
}
function paintFace(g, b, gi, px, tier = 0) {
  const m = px * 0.06, s = px - 2 * m, r = s * 0.2, bg = COLS[b], fg = FG(b);
  g.save();
  g.fillStyle = mix(bg, 0.35); rr(g, m, m + px * 0.05, s, s - px * 0.05, r); g.fill();
  g.fillStyle = bg; rr(g, m, m, s, s - px * 0.06, r); g.fill();
  const pat = PATON && PATS[b];
  if (pat) drawPattern(g, b, bg, m, s, px);
  g.fillStyle = 'rgba(255,255,255,.14)'; rr(g, m + s * 0.08, m + s * 0.06, s * 0.84, s * 0.16, s * 0.08); g.fill();
  const gx = px / 2, gy = px / 2 - px * 0.01, sz = s * 0.86;
  if (pat) drawHalo(g, gi, bg, gx, gy, sz, 12);
  if (tier > 0) drawTier(g, gi, b, tier, gx, gy, sz); else drawGlyph(g, gi, fg, gx, gy, sz);
  g.restore();
}
// A sticker's tier on its picture: the picture itself silver, gold or rainbow, with a dark edge; on
// gray and black a light keyline outside that edge keeps the outline as sharp as on the light tiles. Still: the album
// alone makes gold and rainbow shine (view/album.js).
const TIER_STOPS = [null, [['#ffffff', 0], ['#b9c0cc', 0.35], ['#f2f4f8', 0.55], ['#8a93a4', 1]],
  [['#fff4b8', 0], ['#ffd23f', 0.4], ['#d59a12', 0.7], ['#ffe98a', 1]],
  [['#f287a3', 0], ['#fab387', 0.17], ['#f9e2af', 0.33], ['#a6e3a1', 0.5], ['#89b4fa', 0.67], ['#c5a3fe', 0.83], ['#f287a3', 1]]];
function drawTier(g, gi, b, tier, cx, cy, size) {
  g.save(); const d = glyphAt(g, gi, cx, cy, size), gr = g.createLinearGradient(0, 0, 100, 100);
  for (const [c, at] of TIER_STOPS[tier]) gr.addColorStop(at, c);
  g.lineJoin = 'round';
  if (!LIGHT.has(b)) { g.strokeStyle = '#e6ebfa'; g.lineWidth = 10; g.stroke(d); }
  g.strokeStyle = '#11111b'; g.lineWidth = 5; g.stroke(d);
  g.fillStyle = gr; g.fill(d, 'evenodd');
  g.restore();
}
// Tickets, top right, in the tiles' own colors, one at a time: purple on a discontinued line's last ones, green on a line
// in season, yellow on the Grapevine's guess for the coming season (rules/seasons.js); the floor draws a red one, over the
// rest, on a pile a display table doesn't ask for (view/floor.js). On a tile of its own color a ticket's edge is that
// color's darker shade, so it still reads.
const TAG_COL = { p: '#c5a3fe', g: '#a6e3a1', y: '#f9e2af', r: '#f287a3' };
// y: these things carry the Grapevine's yellow ticket (it sits on things, not lines: rules/seasons.js)
const tagOf = (v, y) => isFix(v) ? '' : isGone(v) ? 'p' : inSeason(v) ? 'g' : y && grapeOn(v) ? 'y' : '';
function drawTag(g, x, y, w, h, col = '#f38ba8', b = -1) {
  const own = b >= 0 && COLS[b] === col;
  g.save(); g.fillStyle = col; g.strokeStyle = own ? shade(col) : 'rgba(20,22,28,.85)'; g.lineWidth = Math.max(1, h * (own ? 0.14 : 0.1)); g.beginPath();
  g.moveTo(x, y + h / 2); g.lineTo(x + w * 0.3, y); g.lineTo(x + w, y); g.lineTo(x + w, y + h); g.lineTo(x + w * 0.3, y + h); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = 'rgba(20,22,28,.9)'; g.beginPath(); g.arc(x + w * 0.28, y + h / 2, h * 0.14, 0, 7); g.fill(); g.restore();
}
function badges(g, v, w, y) {
  const t = tagOf(v, y); if (t) drawTag(g, w * 0.6, w * 0.05, w * 0.36, w * 0.22, TAG_COL[t], colOf(v));
}
// A phone can drop a canvas's pixels when it's short of memory (Chrome on Android: the "context lost" of a 2D
// canvas): the canvas comes back blank. The floor redraws itself, but the cached tiles don't, so a lost tile empties
// the cache and the floor paints afresh. The cache holds each size a tile is drawn at (the floor's, a robot's load),
// so they don't push each other out.
function paintTile(p, px, y) {
  const c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d');
  c.addEventListener('contextlost', tilesLost); c.addEventListener('contextrestored', tilesLost);
  paintItem(g, p, px); badges(g, p, px, y); return c;
}
const TILES = new Map(), ICON = new Map();
// a canvas's drawing can be lost (the phone takes back a hidden page's memory, a GPU reset): every cached picture is
// painted again, and so is everything drawn only when it changes (the floor, its field, the scroll bar)
function tilesLost() { TILES.clear(); floorDirty(); bgKey = ''; mmKey = ''; }
function tileImg(p, px, y) {
  px = Math.max(8, Math.round(px)); if (TILES.size > 600) TILES.clear();
  const key = p + '@' + px + tagOf(p, y) + lineTier(p);
  let c = TILES.get(key);
  if (c && c.getContext('2d').isContextLost?.()) { tilesLost(); c = null; }
  if (!c) TILES.set(key, c = paintTile(p, px, y));
  return c;
}
function iconURL(p, px = 144, y) {
  const key = p + '@' + px + tagOf(p, y) + lineTier(p);
  let u = ICON.get(key); if (!u) ICON.set(key, u = paintTile(p, px, y).toDataURL());
  return u;
}
const repaint = () => { ICON.clear(); TILES.clear(); };
// A wild order's want (rules/orders.js): "any red" as a swatch, the color's tile with no picture; "any fish" as
// the picture alone on a fixture's face, as the season card shows its pictures
function wildURL(o, px = 144) {
  if (o.w === 'p') return wildPicURL(o.v, px);
  const key = 'wc' + o.v + '@' + px + (PATON ? 'p' : ''); let u = ICON.get(key);
  if (!u) {
    const c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d'), m = px * 0.06, s = px - 2 * m, r = s * 0.2, bg = COLS[o.v];
    g.fillStyle = mix(bg, 0.35); rr(g, m, m + px * 0.05, s, s - px * 0.05, r); g.fill();
    g.fillStyle = bg; rr(g, m, m, s, s - px * 0.06, r); g.fill();
    if (PATON && PATS[o.v]) drawPattern(g, o.v, bg, m, s, px);
    g.fillStyle = 'rgba(255,255,255,.14)'; rr(g, m + s * 0.08, m + s * 0.06, s * 0.84, s * 0.16, s * 0.08); g.fill();
    ICON.set(key, u = c.toDataURL());
  }
  return u;
}
// "Any color of a picture": the picture on a blank tile, a colorless face with a gray dashed edge (a fixture tile's),
// so it doesn't read as a gray or black line's tile
function wildPicURL(v, px = 144) {
  const key = 'wp' + v + '@' + px; let u = ICON.get(key);
  if (!u) {
    const c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d'), m = px * 0.06, s = px - 2 * m, r = s * 0.2;
    g.fillStyle = mix(FIX_FACE, 0.35); rr(g, m, m + px * 0.05, s, s - px * 0.05, r); g.fill();
    g.fillStyle = FIX_FACE; rr(g, m, m, s, s - px * 0.06, r); g.fill();
    g.fillStyle = 'rgba(255,255,255,.14)'; rr(g, m + s * 0.08, m + s * 0.06, s * 0.84, s * 0.16, s * 0.08); g.fill();
    g.setLineDash([px * 0.06, px * 0.045]); g.strokeStyle = FIX_EDGE; g.lineWidth = Math.max(1, px * 0.025);
    rr(g, m + px * 0.05, m + px * 0.05, s - px * 0.1, s - px * 0.16, r * 0.7); g.stroke(); g.setLineDash([]);
    drawGlyph(g, v, FIX_INK, px / 2, px / 2 - px * 0.02, s * 0.7);
    ICON.set(key, u = c.toDataURL());
  }
  return u;
}
// A table set to a line, as the table's face (rules/seasons.js): flat, filling the spot (no bevel or shine), the line's
// color (and pattern); the picture itself the floor draws at full strength over the face. Cached with the tiles.
function wantImg(w, px) {
  px = Math.max(8, Math.round(px)); const key = 'w' + w + '@' + px + (PATON ? 'p' : '');
  let c = TILES.get(key); if (c) return c;
  c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d'), m = px * 0.04, s = px - 2 * m, b = colOf(w);
  g.fillStyle = COLS[b]; rr(g, m, m, s, s, s * 0.12); g.fill(); if (PATON && PATS[b]) drawPattern(g, b, COLS[b], m, s, px);
  TILES.set(key, c); return c;
}
// the picture of a table's line and its ink
const wantPic = w => picOf(w);
const wantInk = w => FG(colOf(w));
// A fixture's tile (rules/fixtures.js): a colorless tile with a dashed edge and its silhouette (data/icons.js), the same
// silhouette that stands for it everywhere in the page. tests/pictures.py holds them apart from the 48 and each other.
const RACK_GL = new Path2D(RACK_SVG);
const FIX_FACE = '#313244', FIX_INK = '#cdd6f4', FIX_EDGE = '#7f849c';
const FIX_GL = Object.fromEntries(Object.entries(FIX_SVG).map(([k, d]) => [k, new Path2D(d)]));
const fixGL = v => isRackT(v) ? RACK_GL : isUldT(v) ? FIX_GL.uld : FIX_GL.table;
function paintFix(g, v, px) {
  const m = px * 0.06, s = px - 2 * m, r = s * 0.2;
  g.save();
  g.fillStyle = mix(FIX_FACE, 0.35); rr(g, m, m + px * 0.05, s, s - px * 0.05, r); g.fill();
  g.fillStyle = FIX_FACE; rr(g, m, m, s, s - px * 0.06, r); g.fill();
  g.fillStyle = 'rgba(255,255,255,.14)'; rr(g, m + s * 0.08, m + s * 0.06, s * 0.84, s * 0.16, s * 0.08); g.fill();
  g.setLineDash([px * 0.06, px * 0.045]); g.strokeStyle = FIX_EDGE; g.lineWidth = Math.max(1, px * 0.025);
  rr(g, m + px * 0.05, m + px * 0.05, s - px * 0.1, s - px * 0.16, r * 0.7); g.stroke(); g.setLineDash([]);
  const cx = px / 2, cy = px / 2 - px * 0.02, sz = s * 0.74;
  const gl = fixGL(v); if (gl) { g.translate(cx - sz / 2, cy - sz / 2); g.scale(sz / 100, sz / 100); g.fillStyle = FIX_INK; g.fill(gl, 'evenodd'); }
  g.restore();
}
