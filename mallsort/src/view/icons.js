// ---------- the game's icons ----------
// The game shows its own icons (data/icons.js), never emoji. In the page an icon is an inline <svg> that uses a <symbol>
// from one hidden sprite (icSprite, put in at start-up); it takes the text's color, but for the four with colors of their
// own (IC_KEY: the flame orange, the medal gold, sparkles yellow). A fixture or a charge shows its silhouette as
// 'fx-' + its id. The tests find an icon by its data-i.
const IC_KEY = { flame: '#fab387', medal: '#ffd23f', sparkle: '#f9e2af' };
// an icon in the page's text; a fixture's silhouette (the rack, the unload square, a charge: 'fx-' + its id)
const ic = n => `<svg class="ic i-${n}" data-i="${n}" viewBox="0 0 100 100" aria-hidden="true"><use href="#ic-${n}"/></svg>`;
const icFx = id => ic('fx-' + id);
function icSprite() {
  if (document.getElementById('icSprite')) return;
  const sym = (n, d) => `<symbol id="ic-${n}" viewBox="0 0 100 100"><path fill-rule="evenodd" d="${d}"/></symbol>`;
  const d = document.createElement('div');
  d.innerHTML = `<svg id="icSprite" width="0" height="0" style="position:absolute" aria-hidden="true">${Object.entries(ICONS).map(([n, p]) => sym(n, p)).join('')}${sym('fx-rack', RACK_SVG)}${Object.entries(FIX_SVG).map(([n, p]) => sym('fx-' + n, p)).join('')}</svg>`;
  document.body.prepend(d.firstChild);
}
// for the canvas: the icons as Path2Ds, made when first drawn
const IC_P = {};
function drawIc(g, n, cx, cy, size, col) {
  const p = IC_P[n] || (IC_P[n] = new Path2D(ICONS[n]));
  g.save(); g.translate(cx - size / 2, cy - size / 2); g.scale(size / 100, size / 100); g.fillStyle = col || IC_KEY[n] || '#cdd6f4'; g.fill(p, 'evenodd'); g.restore();
}
