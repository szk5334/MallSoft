// ---------- the floor by hand ----------
// tap a pile: take one; tap an empty spot: put the front run down; press and hold a pile: add to it or take it all;
// press and hold an empty spot: apply the fixture first in your hands, or pick up the one applied there (rules/fixtures.js);
// with ✦ armed, tap a pile: its beacon on or off
let gest = null;
cv.addEventListener('pointerdown', e => {
  e.preventDefault(); if (PHOTO) return; ensureAudio(); try { cv.setPointerCapture(e.pointerId); } catch (_) { } if (gest) { gest.type = 'done'; return; }
  gest = { id: e.pointerId, sx: e.clientX, sy: e.clientY, t: performance.now(), type: 'maybe' };
});
// a drag: a shove or a pull (rules/moves.js), or a sleeping robot moved (robots/robots.js)
cv.addEventListener('pointermove', e => {
  if (!gest || gest.id !== e.pointerId) return;
  gest.le = e; // the finger's last place (the wider floor's edge scroll, view/wide.js)
  const dist = Math.hypot(e.clientX - gest.sx, e.clientY - gest.sy);
  if (gest.type === 'maybe' && dist > 14) gest.type = ovOpen() ? 'done' : 'drag'; // a drag, not a tap
  if (gest.type === 'drag' && dist > Math.max(20, S / 2)) { if (!botDragStart(gest)) gest.type = digStart(gest, e); } // half a spot: a sleeping robot moves, or a shove or a pull
  if (gest.type === 'bot') botDragMove(gest, e);
  if (gest.type === 'dig') digDrag(gest, e);
});
cv.addEventListener('pointerup', e => {
  if (!gest || gest.id !== e.pointerId) return;
  hangSet(null); // a line hanging over the edge, not let go far enough: it stays
  if (gest.type === 'bot') botDragEnd(gest);
  else if (gest.type === 'maybe') { const at = spotAt(gest.sx, gest.sy); if (at) floorTap(...at); }
  gest = null;
});
cv.addEventListener('pointercancel', () => { hangSet(null); if (gest && gest.type === 'bot') botDragEnd(gest); gest = null; });
// the spot under a finger: [x, y] on the grid
function spotAt(sx, sy) { if (sx < OX || sx >= OX + BAY * S) return [-1, -1]; const [wx, wy] = s2w(sx, sy); return [Math.floor(wx), Math.floor(wy)]; }
cv.addEventListener('contextmenu', e => e.preventDefault());
// a press held long enough (checked every frame): floorHold
function holdCheck() { if (gest && gest.type === 'maybe' && performance.now() - gest.t >= HOLD) { gest.type = 'held'; const at = spotAt(gest.sx, gest.sy); if (at) floorHold(...at); } }

// ---------- a drag on the floor: shoving and pulling ----------
// Past 14 px it's a drag, not a tap; past half a spot (at least 20 px) what's under the finger moves: a shove from a
// pile, a pull from an empty spot. The first step goes the way the drag set off; after each, the finger is read again,
// each step toward it along the axis it's further off on once it's more than STEP_AT of a spot from the centre of what
// moves. A step that can't go shakes it once and the drag goes on.
const STEP_AT = 0.6;
const sScrape = n => { beep(85 + 8 * n, 0.1, 'sawtooth', 0.035, 0.6); beep(60, 0.08, 'sine', 0.05); };
function digStart(gs, e) {
  const [wx, wy] = s2w(gs.sx, gs.sy), x = Math.floor(wx), y = Math.floor(wy); if (!inF(x, y)) return 'done';
  const k = ix(x, y), dx = e.clientX - gs.sx, dy = e.clientY - gs.sy;
  if (has(k) && !reach(k)) { lockedSpot(k); return 'done'; }
  Object.assign(gs, { k, d: Math.abs(dx) > Math.abs(dy) ? [Math.sign(dx), 0] : [0, Math.sign(dy)], steps: 0, tried: false, pull: !occ(k), body: null, wait: null, blk: null, hb: null });
  return 'dig';
}
function digDrag(gs, e) {
  const [wx, wy] = s2w(e.clientX, e.clientY), at = Math.floor(wx) + ',' + Math.floor(wy);
  hangSet(null);
  if (gs.wait === at) return; // after a merge or a bump, the finger must reach another spot first
  gs.wait = null;
  for (let guard = 0; gs.type === 'dig' && guard < 16; guard++) {
    const ox = wx - (kx(gs.k) + 0.5), oy = wy - (ky(gs.k) + 0.5), ax = Math.abs(ox) > Math.abs(oy) || (Math.abs(ox) === Math.abs(oy) && gs.d[0]);
    const far = Math.max(Math.abs(ox), Math.abs(oy)) > STEP_AT;
    if (!far && gs.tried) break;
    const d = !far ? gs.d : ax ? [Math.sign(ox), 0] : [0, Math.sign(oy)];
    if (!d[0] && !d[1]) break;
    gs.d = d; gs.tried = true;
    if (gs.pull) {
      const r = snakeStep(gs, d);
      if (r === null) { bump(gs, d, null); gs.wait = null; }
      if (!r) break;
      gs.steps++; gs.blk = null; sScrape(gs.steps); continue;
    }
    let r = digShove(gs.k, d, false);
    if (r === 'edge') {
      // its last thing hangs over the edge as far as the finger has come down past the dragged pile's middle (or where
      // the finger was when the last one went); a whole spot and it goes
      const base = gs.hb != null ? gs.hb : ky(gs.k) + 0.5, f = clamp(wy - base, 0, 1);
      if (f < 1) { hangSet(shoveLine(gs.k, d).line, f); break; }
      r = digShove(gs.k, d, true); gs.hb = wy;
    } else gs.hb = null;
    if (!r) { bump(gs, d, at); break; }
    gs.steps++; gs.blk = null;
    if (r === 'merge') { feel('merged'); if (!has(gs.k)) gs.type = 'done'; gs.wait = at; break; }
    sScrape(gs.steps); gs.k = step(gs.k, d);
    if (gs.k < 0 || !occ(gs.k)) gs.type = 'done';
  }
  save();
}
function bump(gs, d, at) { const key = gs.k + ':' + d; if (gs.blk !== key) { shakeSpot(gs.k); gs.blk = key; } gs.wait = at; }
// HANG: the line being shoved off the bottom and how far (0–1 of a spot) it hangs; its last pile is drawn on a canvas of
// its own above everything (the tool row, the panel), the rest on the floor, all moved down by f
let HANG = null, hangEl = null;
function hangSet(line, f) {
  if (!line) { if (HANG) { HANG = null; if (hangEl) hangEl.style.display = 'none'; } return; }
  HANG = { ks: line, f };
  const last = line[line.length - 1], v = G.items[last]; if (v < 0) return;
  if (!hangEl) { hangEl = document.createElement('canvas'); hangEl.className = 'hang'; $('#fx').appendChild(hangEl); }
  const px = Math.ceil(S * DPR); if (hangEl.width !== px) { hangEl.width = hangEl.height = px; }
  const keep = ctx; ctx = hangEl.getContext('2d'); ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.clearRect(0, 0, S, S);
  drawPileAt(0, 0, v, G.cnt[last], G.cnt[last] >= capAt(last), null, null, null, ytAt(last)); ctx = keep;
  const [x, y] = spotXY(last);
  Object.assign(hangEl.style, { display: 'block', left: x + 'px', top: (y + f * S) + 'px', width: S + 'px', height: S + 'px' });
}
// the pile that went flies from where it hung to 📦, shrinking
function hangFly(k, v) {
  if (hangEl) hangEl.style.display = 'none'; HANG = null;
  const to = rectOf($('#boxB')); if (!to || calm()) return;
  const [x, y] = spotXY(k), im = document.createElement('img'); im.src = iconURL(v); im.className = 'fxtile';
  im.style.width = im.style.height = S + 'px';
  flyEl(im, [x + S / 2, y + S * 1.5], mid(to), 380, 0.45, () => replay($('#boxB'), 'bump'), true);
}
