// ---------- the wider floor ----------
// The storage floor grows a column at a time, bought from 🛒 (Floor column: 40★, then 15 more for each one after,
// × the store's multiplier), each added on the right; every 7 make a bay, each on its own flower paper (view/look.js) with its
// sign. 7 columns show at once; the clearance rack stays 7 spots, pinned under whatever storage columns are above it.
// Until the first column is bought nothing changes: no scrolling, no scroll bar.
// Scrolling is one-thumb and never shrinks the floor's spots: a Windows 95 scroll bar under the floor (below); a shove,
// pull or sleeping robot dragged to the floor's side edge scrolls a column at a time. The view is saved with the shop
// (G.view).
// the scroll bar is 36 px thick (MM_BAR: an easy thumb to grab), with 2 px of air above and below it
const MM_BAR = 36, MM_MIN = MM_BAR + 4, GLIDE_T = 0.25, EDGE_EVERY = 0.4, NEWCOL_T = 0.6;
let NEWCOL = null, GLIDE = null, syncedG = null;
const wideOn = () => W > BAY;

// ---- the floor's width follows the shop's (G.W)
function syncW() {
  if (!G) return;
  const w = (G.W || BAY);
  if (G === syncedG && w === W) return;
  const fresh = G !== syncedG; syncedG = G;
  if (w !== W) setW(w);
  if (fresh) { GLIDE = null; NEWCOL = null; VIEW = VIEWF = clamp(G.view || 0, 0, W - BAY); }
  syncPapers(); ensureBayCards(); fitDirty = true; floorDirty(); bgKey = ''; mmKey = '';
}
// one more column on the right: every spot keeps its column and row (the per-spot arrays are laid out again for the
// new width), the robots their squares; their plans start over
function growFloor() {
  if (floorFull()) return;
  const ow = W, nw = W + 1, oF = ow * FH, nF = nw * FH;
  const mk = k => k >= oF ? nF + (k - oF) : ((k / ow) | 0) * nw + k % ow;
  const lay = (a, fill) => { const o = new Array(nF + RACKN).fill(fill); a.forEach((v, k) => { o[mk(k)] = v; }); return o; };
  G.items = lay(G.items, -1); G.cnt = lay(G.cnt, 0); G.shelf = lay(G.shelf, 0); G.bcn = lay(G.bcn, 0); G.hold = lay(G.hold, 0); G.yt = lay(G.yt, 0); G.hid = lay(G.hid, -1);
  G.uld = lay(G.uld || [], 0); G.tbl = lay(G.tbl || [], -1); G.tblL = lay(G.tblL || [], -1);
  for (const [b] of robots()) { if (b.sq != null) b.sq = mk(b.sq); const m = {}; for (const k in b.made) m[mk(+k)] = b.made[k]; b.made = m; }
  resetBots(); B3.plan = []; B3.dirs = [];
  POP.clear(); SQ.clear(); SHK.clear(); AIR.clear(); tidyReset();
  G.W = nw; setW(nw); syncedG = G; syncPapers(); ensureBayCards();
  NEWCOL = { x: nw - 1, t: 0 }; glideTo(nw - BAY);
  fitDirty = true; floorDirty(); bgKey = ''; mmKey = ''; save();
}
// the floor's widest: 5 bays of 7 columns (Clink's search grows with the floor's square; 5 bays keeps it quick)
const BAYS_MAX = 5, floorFull = () => W >= BAYS_MAX * BAY;

// ---- the view
function setViewF(v) { VIEWF = clamp(v, 0, W - BAY); VIEW = Math.round(VIEWF); if (G) G.view = VIEW; wake(); }
function glideTo(c, d = GLIDE_T) { c = clamp(c, 0, W - BAY); if (c === VIEWF) { GLIDE = null; setViewF(c); return; } GLIDE = { a: VIEWF, b: c, t: 0, d }; wake(); }
function wideStep(dt) {
  if (GLIDE) {
    GLIDE.t += dt; const u = Math.min(1, GLIDE.t / GLIDE.d), e = 1 - Math.pow(1 - u, 3);
    setViewF(GLIDE.a + (GLIDE.b - GLIDE.a) * e); if (u >= 1) { GLIDE = null; setViewF(Math.round(VIEWF)); save(); }
  }
  if (NEWCOL) { NEWCOL.t += dt; if (NEWCOL.t >= NEWCOL_T) NEWCOL = null; }
  // edge scroll: a shove, a pull or a sleeping robot dragged with the thumb in the outer half spot at a side of the floor
  if (wideOn() && gest && (gest.type === 'dig' || gest.type === 'bot') && gest.le) {
    const x = gest.le.clientX, dir = x < OX + S / 2 ? -1 : x > OX + (BAY - 0.5) * S ? 1 : 0;
    if (dir && VIEW + dir >= 0 && VIEW + dir <= W - BAY) {
      gest.et = (gest.et || 0) + dt;
      if (gest.et >= EDGE_EVERY) { gest.et = 0; glideTo(VIEW + dir, 0.15); }
      if (gest.type === 'dig') digDrag(gest, gest.le); else botDragMove(gest, gest.le);
    } else gest.et = 0;
  }
}
const wideBusy = () => !!(GLIDE || NEWCOL || mmG);

// ---- the scroll bar: under the floor, a sunken track with a raised thumb as wide as the part of the floor on screen,
// notches and each bay's name along the track, an arrow button at each end. Drag the thumb (let go, the floor eases to
// the nearest column), tap the track to jump there, tap an arrow for a column. Drawn again only when the view or the
// floor's width changes. The thumb carries the name of the bay most on screen.
const MM = $('#mm'), MMX = MM.getContext('2d');
let mmKey = '', mmG = null, MMPAT = null;
MM.addEventListener('contextlost', tilesLost); MM.addEventListener('contextrestored', tilesLost);
function mmPlace() {
  const on = !!G && wideOn(); MM.style.display = on ? 'block' : 'none'; mmKey = '';
  if (!on) return;
  const top = Math.round(OY + H * S + BG_M + 2), bot = Math.round($('#dock').getBoundingClientRect().top - 2);
  const left = Math.round(OX - BG_M), w = Math.round(BAY * S + 2 * BG_M), h = Math.max(MM_BAR, bot - top);
  Object.assign(MM.style, { left: left + 'px', top: top + 'px', width: w + 'px', height: h + 'px' });
  MM.width = Math.round(w * DPR); MM.height = Math.round(h * DPR); MM.cw = w; MM.ch = h;
}
// the bar's parts across the strip: its height and top, the arrows' width, the track, the thumb
const mmLay = () => {
  const h = MM_BAR, y0 = Math.round((MM.ch - h) / 2), aw = h, tx = aw, tw = MM.cw - 2 * aw;
  const thw = Math.max(h, tw * BAY / W), thx = tx + (tw - thw) * (W > BAY ? VIEWF / (W - BAY) : 0);
  return { h, y0, aw, tx, tw, thw, thx };
};
// the view that puts the thumb's middle at px
const mmViewAt = px => { const L = mmLay(); return clamp((px - L.tx - L.thw / 2) / Math.max(1, L.tw - L.thw) * (W - BAY), 0, W - BAY); };
function mmBtn(g, x, y, w, h, down) {
  g.fillStyle = TH.page; g.fillRect(x, y, w, h);
  const L = (c, pts) => { g.strokeStyle = c; g.beginPath(); g.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) g.lineTo(pts[i], pts[i + 1]); g.stroke(); };
  g.lineWidth = 1;
  if (down) { L(TH.sh, [x + 0.5, y + h - 0.5, x + 0.5, y + 0.5, x + w - 0.5, y + 0.5]); return; }
  L(TH.hi, [x + 0.5, y + h - 1.5, x + 0.5, y + 0.5, x + w - 1.5, y + 0.5]); L(TH.dk, [x + 0.5, y + h - 0.5, x + w - 0.5, y + h - 0.5, x + w - 0.5, y + 0.5]);
  L(TH.sh, [x + 1.5, y + h - 1.5, x + w - 1.5, y + h - 1.5, x + w - 1.5, y + 1.5]);
}
function mmDraw() {
  if (MM.style.display === 'none') return;
  if (MMX.isContextLost?.()) { mmKey = ''; return; }
  const hb = HINT && HINT.bay >= 0 ? HINT.bay + ':' + Math.round(HINT.t * 30) : '';
  const press = mmG && mmG.part, sig = [VIEWF, W, MM.width, MM.height, press, hb].join('|'); if (sig === mmKey) return; mmKey = sig;
  const L = mmLay(), g = MMX; g.setTransform(DPR, 0, 0, DPR, 0, 0); g.clearRect(0, 0, MM.cw, MM.ch);
  // the track, dithered as Windows 95's is
  if (!MMPAT) { const c = document.createElement('canvas'); c.width = c.height = 2; const p = c.getContext('2d'); p.fillStyle = TH.page; p.fillRect(0, 0, 2, 2); p.fillStyle = TH.lt; p.fillRect(0, 0, 1, 1); p.fillRect(1, 1, 1, 1); MMPAT = g.createPattern(c, 'repeat'); }
  g.fillStyle = MMPAT; g.fillRect(L.tx, L.y0, L.tw, L.h);
  // each bay's notch and name
  const fs = Math.max(9, Math.round(L.h * 0.38)); g.font = `700 ${fs}px system-ui`; g.textBaseline = 'middle'; g.textAlign = 'center';
  for (let b = 0; b * BAY < W; b++) {
    const x0 = L.tx + L.tw * (b * BAY) / W, x1 = L.tx + L.tw * Math.min(W, (b + 1) * BAY) / W;
    if (b) { g.fillStyle = TH.dk; g.fillRect(Math.round(x0) - 1, L.y0 + 2, 2, L.h - 4); }
    const t = `Bay ${b + 1}`; if (g.measureText(t).width < x1 - x0 - 4) { g.fillStyle = TH.btxt; g.fillText(t, (x0 + x1) / 2, L.y0 + L.h / 2 + 0.5); }
  }
  // the thumb, raised, over them; the arrows at the ends
  mmBtn(g, L.thx, L.y0, L.thw, L.h, false);
  { const t = `Bay ${Math.floor((VIEWF + BAY / 2) / BAY) + 1}`; if (g.measureText(t).width < L.thw - 6) { g.fillStyle = TH.btxt; g.fillText(t, L.thx + L.thw / 2, L.y0 + L.h / 2 + 0.5); } }
  for (const [x, d, part] of [[0, -1, 'l'], [MM.cw - L.aw, 1, 'r']]) {
    mmBtn(g, x, L.y0, L.aw, L.h, press === part);
    const cx = x + L.aw / 2 + (press === part ? 1 : 0), cy = L.y0 + L.h / 2 + (press === part ? 1 : 0), a = L.h * 0.18, off = (d < 0 ? VIEW <= 0 : VIEW >= W - BAY);
    g.fillStyle = off ? TH.sh : TH.btxt; g.beginPath(); g.moveTo(cx + d * a, cy); g.lineTo(cx - d * a, cy - a * 1.6); g.lineTo(cx - d * a, cy + a * 1.6); g.closePath(); g.fill();
  }
  // the soft hint pointing at a bay off screen (rules/hint.js): that bay's stretch of the track glows gold twice
  if (hb) { const b = HINT.bay, x0 = L.tx + L.tw * (b * BAY) / W, x1 = L.tx + L.tw * Math.min(W, (b + 1) * BAY) / W, a = Math.abs(Math.sin(2 * Math.PI * (1 - HINT.t / HINT_SHOW)));
    g.fillStyle = `rgba(255,210,63,${0.55 * a})`; g.fillRect(x0 + 1, L.y0 + 1, x1 - x0 - 2, L.h - 2); g.strokeStyle = `rgba(255,210,63,${a})`; g.lineWidth = 2; g.strokeRect(x0 + 1, L.y0 + 1, x1 - x0 - 2, L.h - 2); }
}
MM.addEventListener('pointerdown', e => {
  e.preventDefault(); ensureAudio(); try { MM.setPointerCapture(e.pointerId); } catch (_) { }
  if (ovOpen()) return;
  const px = e.clientX - MM.getBoundingClientRect().left, L = mmLay();
  const part = px < L.aw ? 'l' : px > MM.cw - L.aw ? 'r' : px >= L.thx && px <= L.thx + L.thw ? 'thumb' : 'track';
  mmG = { id: e.pointerId, x0: e.clientX, v0: VIEWF, part }; GLIDE = null; mmKey = ''; wake();
  if (part === 'track') { glideTo(Math.round(mmViewAt(px))); mmG = null; }
});
MM.addEventListener('pointermove', e => {
  if (!mmG || mmG.id !== e.pointerId || mmG.part !== 'thumb') return;
  const L = mmLay(); setViewF(mmG.v0 + (e.clientX - mmG.x0) / Math.max(1, L.tw - L.thw) * (W - BAY));
});
const mmUp = e => {
  if (!mmG || mmG.id !== e.pointerId) return;
  const part = mmG.part; mmG = null; mmKey = '';
  if (part === 'thumb') glideTo(Math.round(VIEWF));
  else if (part === 'l' || part === 'r') { const px = e.clientX - MM.getBoundingClientRect().left; if (part === 'l' ? px < mmLay().aw + 8 : px > MM.cw - mmLay().aw - 8) glideTo(VIEW + (part === 'l' ? -1 : 1), 0.18); }
  wake();
};
MM.addEventListener('pointerup', mmUp);
MM.addEventListener('pointercancel', () => { if (mmG && mmG.part === 'thumb') glideTo(Math.round(VIEWF)); mmG = null; mmKey = ''; });
MM.addEventListener('contextmenu', e => e.preventDefault());

const mmDirty = () => { mmKey = ''; };
