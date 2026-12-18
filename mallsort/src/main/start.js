// ---------- starting ----------
// a new shop, with its starter delivery and how to play
function newGame() {
  fresh(); tidyReset(); shopId();
  makeCat(G.seed); makeHS(); resetBots();
  starterDelivery(); G.phase = 'stock'; G.phaseT = Infinity; panel = 'tray'; refresh();
  save(); showHelp();
}
// the page opens: the saved shop or a new one. A rush saved with it comes back at the same moment, paused under the
// Back to the rush card (one saved without its rush goes back to its put-away).
function init() {
  icSprite(); syncPapers(); layout();
  if (load()) {
    makeCat(G.seed); makeHS(); seaTurn();
    if (G.phase === 'rush' && rushBack) { RS = rushBack.rs; rushBack.hs.forEach((h, i) => { if (HS[i]) Object.assign(HS[i], h); }); rushBack = null; showPanel('board'); }
    else if (G.phase === 'rush') { G.phase = 'stock'; G.phaseT = clockOr(5); }
    if (G.help) showHelp(); else if (G.phase === 'sum') showSummary(); else if (G.phase === 'rush') rushCard();
  } else newGame();
  appStart(); radioConnect();
  last = performance.now(); wake();
}
// back in a rush after the app was closed: the game waits under this card until you're ready
function rushCard() {
  const left = HS.filter(h => h.cust).length;
  ov(`<h2>${ic('shop')} Back to the rush</h2><p>${left ? `${plural(left, 'customer')} waiting.` : 'The shop is open.'} Everything is as you left it.</p>
<div class="row"><button class="big" id="rbX">Back to work</button></div>`);
  $('#rbX').onclick = () => closeOv();
}
addEventListener('resize', () => { layout(); wake(); });
addEventListener('keydown', e => { if (ovOpen() && e.key === 'Escape') closeOv(); });
