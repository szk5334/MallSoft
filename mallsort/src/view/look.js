// ---------- the look: Windows 95 in Catppuccin Mocha's colors ----------
// The page's styles carry the scheme (style.css, :root); the floor's canvas draws with the same colors from here (TH).
// MOCHA: its 26 colors (catppuccin.com/palette), the tile palette (rules/catalogue.js), and the Windows 95 scheme in its
// colors: desktop, title bar and its text, button face, shadow, highlight, dark shadow, light, button text, window and
// its text, highlight and its text.
const MOCHA = (() => {
  const keys = ['base', 'mantle', 'crust', 'surface0', 'surface1', 'surface2', 'overlay0', 'overlay1', 'overlay2', 'subtext0', 'subtext1', 'text', 'rosewater', 'flamingo', 'pink', 'mauve', 'red', 'maroon', 'peach', 'yellow', 'green', 'teal', 'sky', 'sapphire', 'blue', 'lavender'];
  const v = '#1e1e2e #181825 #11111b #313244 #45475a #585b70 #6c7086 #7f849c #9399b2 #a6adc8 #bac2de #cdd6f4 #f5e0dc #f2cdcd #f5c2e7 #cba6f7 #f38ba8 #eba0ac #fab387 #f9e2af #a6e3a1 #94e2d5 #89dceb #74c7ec #89b4fa #b4befe'.split(' ');
  const o = { id: 'mocha', name: 'Mocha', pal: PAL };
  keys.forEach((k, i) => { o[k] = v[i]; });
  o.w = { dt: o.mantle, title: o.crust, ttxt: o.text, face: o.surface0, sh: o.mantle, hi: o.surface2, dk: o.crust, lt: o.surface1, btxt: o.text, win: o.base, wtxt: o.text, hl: o.mauve, hltxt: o.crust };
  return o;
})();
// what the floor's canvas draws with: the desktop under the floor, the button face around it, the bevels' colors, the
// window color of the orders list's field, and Bay 1's paper once it has loaded
// (the paper at full strength under a 30% cream tint; style.css --tint must match)
const PAPER_FADE = 0.3, PAPER_TINT = '#f3e7cf';
const TH = (s => ({ page: s.face, floor: s.dt, grid: 'rgba(255,255,255,.09)', hi: s.hi, dk: s.dk, sh: s.sh, lt: s.lt,
  win: s.win, wtxt: s.wtxt, btxt: s.btxt, paper: null, paperFade: PAPER_FADE, paperTint: PAPER_TINT }))(MOCHA.w);

// ---------- the flower papers ----------
// The Schnapsen deck's color papers lie under the floor at full strength, under a 30% cream tint. Left out: the diamonds' yellow and sepia
// papers, which turn muddy on Mocha's cool grays. Each place that shows one gets its own, drawn at random each time the
// page loads, none repeated: the bays (each paper runs down through the clearance rack under its bay, so the rack
// scrolls with the floor), then the orders list, the box and the power-up cards, then the album's 16 pages. Where they
// come from is the build's (tools/build.py): files beside the page (PAPER_SRC), or built into the page itself
// (PAPER_DATA, the single file).
const PAPER_SRC = 'prints/', PAPER_DATA = null;
const PAPERS = ['A', 'K', 'Q', 'J', '10', '9', '0', '2', '3', '4'].flatMap(r => ['S', 'H', 'D', 'C'].map(s => r + s));
const PAPER_OFF = ['2D', '9D', '10D', 'KD'];
const papersOK = () => PAPERS.filter(p => !PAPER_OFF.includes(p));
const paperSrc = name => PAPER_DATA ? PAPER_DATA[name] : `${PAPER_SRC}${name}.webp`;
const PAPER_AT = shuffle(papersOK()), PAPER_BAYS = 5, PAPER_PANELS = ['o', 'b', 'c'];
const bayName = b => PAPER_AT[b] || null;
const panelPaper = i => PAPER_AT[PAPER_BAYS + i];
const pagePaper = i => PAPER_AT[PAPER_BAYS + PAPER_PANELS.length + i];
const PIMG = new Map();
function paperImg(name) {
  if (!name) return null;
  let im = PIMG.get(name);
  if (!im) {
    im = new Image(); PIMG.set(name, im);
    im.onload = () => { floorDirty(); bgKey = ''; mmKey = ''; if (name === bayName(0)) TH.paper = im; };
    im.src = paperSrc(name);
  }
  return im.complete && im.naturalWidth ? im : null;
}
const bayPaper = b => paperImg(bayName(G ? b : 0));
const papersKey = () => Array.from({ length: G ? Math.ceil(W / BAY) : 1 }, (_, b) => b + (bayPaper(b) ? '+' : '-')).join(',');
// the bays' papers start loading; the panels' go on as CSS (--paper-o the orders list, --paper-b the box, --paper-c the
// power-up cards), once
let paperCSS = false;
function syncPapers() {
  for (let b = 0; b < (G ? Math.ceil(W / BAY) : 1); b++) paperImg(bayName(b));
  if (paperCSS) return; paperCSS = true;
  PAPER_PANELS.forEach((k, i) => document.documentElement.style.setProperty('--paper-' + k, `url("${paperSrc(panelPaper(i))}")`));
}
