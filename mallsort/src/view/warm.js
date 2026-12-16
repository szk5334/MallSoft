// ---------- getting ready ahead of time ----------
// Whatever the game would otherwise build the first time it's needed, in the middle of play, where the work could
// stall a frame or make a sound stutter, it builds in idle moments ahead of time instead, a little at a time, once:
// - the PA's chime, its room (the costly convolver) and the next announcement's clip, while the PA is on;
// - Storm's two thunder players, while Storm is on, before its first clap;
// - every bay's flower paper and the panels' papers, fetched and decoded before they're first drawn;
// - each line's tile at the floor's size and its picture at the size the box, hands and flights use: the lines known,
//   the draft's deal and the seasons' lines, so a delivery or a season's new lines draw at once.
// It runs when the game goes to sleep (main/loop.js), at most every WARM_GAP s, in idle callbacks of a few ms; with
// nothing left to make it does nothing. None of it draws on Math.random.
const WARM_GAP = 2, WARM_SLICE = 8, WARM_PX = 144;
const WARM = { at: -1e9, on: false, papers: false };
const idleCall = f => window.requestIdleCallback ? requestIdleCallback(f, { timeout: 3000 }) : setTimeout(() => f({ timeRemaining: () => WARM_SLICE }), 200);
// what's left to make, each a step: a function to run (or null when nothing is left)
function warmNext() {
  if (AC && PAV > 0 && paSrc(1)) {
    const C = paCache(AC);
    if (!C.chime) return () => paChime(AC);
    if (!C.room) return () => paRoom(AC);
    if (!C.conv) return () => paConv(AC, paBus());
    if (!PA.pre) return paPrepare;
  }
  if (AC && AMBV.storm > 0 && AMBG.storm && !THN.els.length) return thunderInit;
  if (!WARM.papers) return warmPapers;
  if (G) {
    const px = S * DPR, list = new Set(knownProds()); (G.dft || []).forEach(p => list.add(p)); if (G.sea) G.sea.spec.forEach(a => a.forEach(p => list.add(p)));
    for (const p of list) {
      if (!TILES.has(p + '@' + Math.max(8, Math.round(px)) + tagOf(p) + lineTier(p))) return () => tileImg(p, px);
      if (!ICON.has(p + '@' + WARM_PX + tagOf(p) + lineTier(p))) return () => iconURL(p, WARM_PX);
    }
  }
  return null;
}
// every bay's paper and the panels': fetched, then decoded off the main thread
function warmPapers() {
  WARM.papers = true;
  const names = [...Array(PAPER_BAYS).keys()].map(bayName).concat(PAPER_PANELS.map((_, i) => panelPaper(i))).filter(Boolean);
  for (const n of names) { const im = PIMG.get(n) || paperImg(n) || PIMG.get(n); if (im && im.decode) im.decode().catch(() => { }); }
}
function warmRun(dl) {
  for (let f = warmNext(); f; f = warmNext()) { f(); if (dl.timeRemaining() < 2) break; }
  WARM.on = false;
  if (warmNext()) warmSoon();
}
// the game going to sleep: make what's left, in idle time
function warmSoon() {
  const now = performance.now() / 1000;
  if (WARM.on || document.hidden || now - WARM.at < WARM_GAP) return;
  WARM.at = now; if (!warmNext()) return;
  WARM.on = true; idleCall(warmRun);
}
