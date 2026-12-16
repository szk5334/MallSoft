// ---------- the screen's layout ----------
// The floor comes first: its 7 rows (6 of storage, the clearance rack) as wide as the screen allows, pinned to the top
// under the bar (view/bar.js). One tile size (--t) for the panel and the hand: as big as the floor's spots where the
// height left allows (3 tiles for the panel, 1 for the hand, under the tool row and the panel's header), else as big as
// fits. The dock stays at the bottom, so any room left over sits between the floor and the tool row. The floor is drawn
// on canvases (view/floor.js, view/bots.js); the rest is HTML.
const cv = $('#c'), SCR = cv.getContext('2d'), RB = $('#rb'), RBX = RB.getContext('2d'); // RB: the robots' canvas, over the bar
// what the drawing functions draw on: the screen, or (while the floor is painted afresh) the floor's own picture
let ctx = SCR;
// the screen's own canvas lost and back (view/tiles.js): its tiles are painted afresh too; and on coming back to the
// page the tiles are painted afresh anyway (a phone may have emptied them while it was away; it's a few dozen)
cv.addEventListener('contextrestored', tilesLost);
document.addEventListener('visibilitychange', () => { if (!document.hidden) tilesLost(); });
let DPR = 1, VW = 0, VH = 0, S = 40, OX = 0, OY = 0, TILE = 0, fitDirty = true, tileCut = 0;
// what's moving on the floor: piles popping in (POP) or squashing (SQ), floating words (FL), shaking spots (SHK); a
// shaking hand (shakeT); the regular save's clock (saveT)
let HUDB = 0; // the bar's bottom, in CSS px (fit)
let POP = new Map(), SQ = new Map(), FL = [], shakeT = 0, saveT = 0;
const SHK = new Map();
// cached HTML, redrawn only when what it shows changes
const UI = { dock: '', hand: '', act: '', chg: '' };
const refresh = () => { for (const k in UI) UI[k] = ''; floorDirty(); };
const panelDirty = () => { UI.dock = ''; }, handDirty = () => { UI.hand = ''; };
const handShake = () => { shakeT = 0.35; };
function layout() { tileCut = 0; DPR = Math.min(2, devicePixelRatio || 1); VW = innerWidth; VH = innerHeight; cv.width = Math.round(VW * DPR); cv.height = Math.round(VH * DPR); cfSize(); fitDirty = true; floorDirty(); }
function fit() {
  fitDirty = false;
  // the floor is laid out under the bar
  const hb = $('#hud').getBoundingClientRect().bottom, topH = Math.round(hb) + 2; HUDB = Math.round(hb);
  document.body.style.setProperty('--hudh', Math.round(hb) + 'px');
  // a wider floor (view/wide.js) keeps room for its scroll bar under it: where the screen is short the panel's tiles give
  // up a few pixels for it, never the floor's spots
  const fl = H, room = VH - topH - 50 - 26 - 46, sw = (VW - 8) / BAY, mm = W > BAY ? MM_MIN : 0;
  if (!mm) tileCut = 0;
  const t = Math.max(26, Math.floor(Math.min(sw, (room - fl * sw - 6) / 4)) - tileCut);
  if (t !== TILE) { TILE = t; document.body.style.setProperty('--t', t + 'px'); $('#pane').style.height = Math.round(3 * t + 46) + 'px'; UI.dock = UI.hand = ''; }
  $('#dock').style.bottom = $('#bot').offsetHeight + 'px';
  const ah = Math.max(120, $('#dock').getBoundingClientRect().top - topH);
  // the floor as big as it fits: its margins are only its bevel (2 px) and a pixel or two of air
  S = Math.max(12, Math.min(sw, (ah - 6 - mm) / fl));
  OX = (VW - BAY * S) / 2; OY = topH + BG_M; floorDirty(); bgKey = '';
  sizeLayers();
  // too little room under the floor for the scroll bar (MM_MIN: the bar and its 2 px of air each side), so the floor came
  // out smaller than the screen's width allows: the tiles give up what it lacks, a pixel for every 4 (fitted again next
  // frame), never the floor's spots
  const short = (sw - S) * fl;
  if (mm && short > 0.5 && t > 26) { tileCut += Math.ceil(short / 4); fitDirty = true; }
  mmPlace();
}
// The moving canvas and the robots' canvas (view/floor.js, view/bots.js) run from the screen's top, where a robot's antenna on the
// top row reaches over the bar, to LAYER_UNDER spots under the floor, where a glow or sparkle on the clearance rack
// ends: only that band is cleared and composited each frame they change.
const LAYER_UNDER = 1.5;
function sizeLayers() {
  const h = Math.min(VH, Math.ceil(OY + (H + LAYER_UNDER) * S)), w = Math.round(VW * DPR), hd = Math.round(h * DPR);
  for (const l of [MV, RB]) if (l.width !== w || l.height !== hd) { l.width = w; l.height = hd; l.style.height = h + 'px'; }
  rbBoxes = null; MVB = null;
}
// the rows round the floor can change height (the hand's size); fit again when they
// do
try { const ro = new ResizeObserver(() => { fitDirty = true; }); for (const s of ['#hud', '#bar', '#bot', '#dock']) ro.observe($(s), { box: 'border-box' }); } catch (e) { }
// the grid to the screen and back: the storage floor scrolls (VIEWF its first column on screen), the clearance rack
// stays put under it (VIEW)
const w2s = (x, y) => [OX + (x - (y >= FH ? VIEW : VIEWF)) * S, OY + y * S];
const s2w = (sx, sy) => { const wy = (sy - OY) / S; return [(sx - OX) / S + (wy >= FH ? VIEW : VIEWF), wy]; };
// a spot's top-left corner on screen
const spotXY = k => k >= FN ? [OX + (k - FN) * S, OY + FH * S] : [OX + (k % W - VIEWF) * S, OY + ((k / W) | 0) * S];
// on screen now (or partly, while the floor glides)
const onView = k => k >= FN || (k % W > VIEWF - 1 && k % W < VIEWF + BAY);
const visK = () => { const o = []; for (let y = 0; y < FH; y++) for (let x = Math.max(0, Math.floor(VIEWF)); x < Math.min(W, Math.ceil(VIEWF) + BAY); x++) o.push(y * W + x); for (const k of RACKK) o.push(k); return o; };
// clip what's drawn to the floor's window (and the bevel round it)
const clipFloor = (c = ctx) => { c.save(); c.beginPath(); c.rect(OX, 0, BAY * S, VH); c.clip(); };
const shakeSpot = k => { SHK.set(k, 0.32); sErr(); };
// a walled-in pile tapped: it shakes, and a padlock rises from it (Dig: it needs a free side first)
const lockedSpot = k => { shakeSpot(k); if (k < FN) FL.push({ x: k % W + 0.5, y: (k / W | 0) + 0.45, t: 0, lock: true }); };
// the floor's short-lived animations
function animStep(dt) {
  for (const [k, t] of POP) { const n = t + dt; if (n > 0.3) POP.delete(k); else POP.set(k, n); }
  for (const [k, t] of SQ) { const n = t + dt; if (n > SQ_S) SQ.delete(k); else SQ.set(k, n); }
  for (const f of FL) f.t += dt; FL = FL.filter(f => f.t < 1.4);
  if (shakeT > 0) shakeT -= dt;
  for (const [k, t] of SHK) { if (t - dt <= 0) SHK.delete(k); else SHK.set(k, t - dt); }
}

