// ---------- the app: installing it, and the file to keep ----------
// The game is built two ways (tools/build.py sets FILE): the website, an installable web app (stockroom.webmanifest;
// sw.js keeps a copy of everything the game needs, so once visited or installed it plays with no connection),
// and the single file (FILE), one self-contained Stockroom.html to save and open from your files, its flower papers built
// in. On the website ☰ shows:
// - Install as an app: where the browser offers to install it (Chrome on Android: its own prompt), and on an iPhone or
//   iPad, which has no prompt (a card says how: Share, then Add to Home Screen); never once it's installed.
// - Download the game: the single file, to play from a computer's or Chromebook's files with no connection; it keeps
//   its own save. Not on a phone (it can't open a saved page: there, installing is the way) nor in the installed app.
// BUILD names the website's offline copy, so a new build replaces the old one on every phone.
const FILE = false, BUILD = '2026-12-16.186', FILE_URL = 'Stockroom.html';
let installAsk = null; // the browser's install prompt, kept until it's used
if (!FILE) {
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); installAsk = e; });
  addEventListener('appinstalled', () => { installAsk = null; });
}
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const iOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const canInstall = () => !FILE && !standalone() && (!!installAsk || iOS());
const phone = () => /Android|iPhone|iPod/i.test(navigator.userAgent) || iOS();
const canDownload = () => !FILE && !standalone() && !phone();
function appStart() {
  if (!FILE && 'serviceWorker' in navigator) navigator.serviceWorker.register('sw.js', { scope: './' }).catch(() => { });
}
// Options → Keep all music offline (the installed app): every track the offline copy may keep (sw.js's TRACKS: the songs,
// the storm's files, the radio's clips), each fetched past the worker (an x-keep header) and put in its copy, three at a
// time, the ones already kept skipped; the browser is asked to keep the copy for good (storage.persist). Stop lets the
// ones under way finish. DL.force shows it outside the installed app (the tests).
const DL_CACHE = 'mallsort-music', DL_AT_ONCE = 3, DL = { on: false, all: 0, have: 0, fail: 0, force: false };
const dlShown = () => !FILE && 'caches' in window && (standalone() || DL.force);
const dlTracks = () => [...SONGS, ...STORM_FILES, ...[...new Set(ATC_X.flat().map(t => t[0]).filter(c => c))].sort((a, b) => a - b).map(c => `atc/${String(c).padStart(3, '0')}`), ...[...PA_LIVE].map((_, i) => `pa/${String(i + 1).padStart(3, '0')}`)];
const dlUrl = t => new URL(`music/${t}.webm`, location.href).href;
async function dlMissing() {
  const c = await caches.open(DL_CACHE), kept = new Set((await c.keys()).map(r => r.url.split('?')[0])), all = dlTracks();
  DL.all = all.length; const miss = all.filter(t => !kept.has(dlUrl(t))); DL.have = DL.all - miss.length;
  return { c, miss };
}
// about how big the ones left are, in MB (a song about 1 MB, the storm's two 5 MB, a clip 6 kB)
const dlSize = miss => Math.max(1, Math.round(miss.reduce((s, t) => s + (t.startsWith('atc/') ? 0.006 : t.startsWith('pa/') ? 0.008 : t.startsWith('storm/') ? 2.5 : 1.05), 0)));
let dlLeftMB = 0;
async function dlCheck() { if (!dlShown()) return; const { miss } = await dlMissing(); dlLeftMB = dlSize(miss); dlShow(); }
async function dlStart() {
  if (DL.on) return;
  DL.on = true; DL.fail = 0; dlShow();
  try { if (navigator.storage && navigator.storage.persist) await navigator.storage.persist(); } catch (e) { }
  const { c, miss } = await dlMissing(); dlShow();
  let i = 0;
  const one = async () => {
    while (DL.on && i < miss.length) {
      const t = miss[i++], url = dlUrl(t);
      try { const r = await fetch(url, { headers: { 'x-keep': '1' } }); if (!r.ok) throw new Error(r.status); await c.put(url, r); DL.have++; }
      catch (e) { DL.fail++; if (DL.fail >= 3) DL.on = false; }
      dlShow();
    }
  };
  await Promise.all(Array.from({ length: DL_AT_ONCE }, one));
  DL.on = false; const { miss: left } = await dlMissing(); dlLeftMB = dlSize(left); dlShow();
}
const dlStop = () => { DL.on = false; dlShow(); };
function dlHTML() {
  const left = DL.all - DL.have;
  if (DL.on) return `<button id="dlB">Stop</button><span class="omuted">Keeping music offline: ${DL.have} of ${DL.all}</span>`;
  if (DL.all && !left) return `<span class="omuted">All ${DL.all} tracks are kept on this phone, ready to play with no connection.</span>`;
  return `<button id="dlB">Keep all music offline</button><span class="omuted">${DL.all ? `${left} tracks left, about ${dlLeftMB} MB${DL.fail ? '. Some didn\'t come: check the connection and try again.' : ''}` : 'Checking…'}</span>`;
}
function dlShow() { const r = $('#dlRow'); if (!r) return; r.innerHTML = dlHTML(); const b = $('#dlB'); if (b) b.onclick = () => { sTick(); DL.on ? dlStop() : dlStart(); }; }
// ☰'s buttons for them, and their taps
const appButtons = () => (canInstall() ? `<button id="mI">${ic('install')} Install as an app</button>` : '') + (canDownload() ? `<button id="mD">${ic('disk')} Download the game</button>` : '');
function appTaps(tap) { tap('#mI', installApp); tap('#mD', downloadFile); }
function installApp() {
  if (installAsk) {
    const ask = installAsk; closeOv(); ask.prompt();
    ask.userChoice.then(r => { if (r && r.outcome === 'accepted') installAsk = null; }).catch(() => { });
    return;
  }
  ov(`<h2>${ic('install')} Install as an app</h2><p>In Safari, tap <b>Share</b> (the square with an arrow), then <b>Add to Home Screen</b>. Stockroom opens from there like an app and plays with no connection.</p><div class="row"><button class="big" id="iX">Back</button></div>`);
  $('#iX').onclick = showMenu;
}
function downloadFile() {
  const a = document.createElement('a'); a.href = FILE_URL; a.download = 'Stockroom.html'; document.body.appendChild(a); a.click(); a.remove();
  ov(`<h2>${ic('disk')} Stockroom.html</h2><p>Open it from your files to play with no connection. It keeps its own save.</p><div class="row"><button class="big" id="dX">Back</button></div>`);
  $('#dX').onclick = showMenu;
}
