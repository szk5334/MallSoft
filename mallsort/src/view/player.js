// ---------- the Media Player ----------
// ☰ → Media Player (where there's music): the game waits behind a window filling the screen under the top bar, which
// keeps only ☰ and shows the player's name (body.mpopen); it plays the music, Storm, ATC, the PA and Noise as a music player. At the top, what's playing: its name and playlist scrolling by as a marquee, its tempo,
// how far through it is; then 👍 ⏮ ⏯ ⏭ 👎. Below, two tabs: Tracks (every song, a tap plays it now; the shuffle carries
// on after it) and Mix (Options' sound rows, and the clock's style). Thumbs up or down, never both (setRating); a song
// thumbed down while Disliked is off hands over at once.
// - The music plays at the player's own Music volume (MUSVP, in Mix; 5 to start), whatever the game's Music setting, so
//   with Storm, ATC, the PA and Noise each part's share can be set and the phone's volume sets them all. Closing gives the music
//   back the game's setting (at 0 it stops).
// - ⏯ holds everything (MPL.hold): the music where it is, Storm, ATC, the PA and Noise. ⏮ within the first MP_BACK s of a song
//   goes to the song before (MP.hist), else back to its start.
// - Out of sight the sound plays on, only while the player is open; the phone's media controls (lock screen, notification, Bluetooth) get the song's
//   name, its playlist, the app's icon, and play, pause, next and previous (navigator.mediaSession).
// - The screen stays on (a wake lock) while it's open; MP_DIM s with no touch, the page goes dark but for a clock
//   (MPC_STYLES: a digital display or cream numerals; 12 or 24 hours as the phone writes them) and the song's
//   name, still; the marquee stops. A tap wakes it (and does nothing else).

// the player's icons, drawn by Claude on the icons' 100 × 100 box
Object.assign(ICONS, {
  play: 'M30 16L84 50L30 84Z',
  pause: 'M22 16H42V84H22ZM58 16H78V84H58Z',
  next: 'M10 20L44 50L10 80ZM44 20L78 50L44 80ZM78 20H90V80H78Z',
  prev: 'M90 20L56 50L90 80ZM56 20L22 50L56 80ZM10 20H22V80H10Z',
  thumbup: 'M8 44H26V90H8ZM32 44L48 12C51 6 62 7 62 18V38H84C91 38 95 44 93 50L86 82C85 87 80 90 75 90H32Z',
  thumbdown: 'M92 56H74V10H92ZM68 56L52 88C49 94 38 93 38 82V62H16C9 62 5 56 7 50L14 18C15 13 20 10 25 10H68Z',
});
const MP_DIM = 30, MP_BACK = 3, MPC_KEY = 'stockroom.clock';
const MPC_STYLES = [['digital', 'Digital'], ['cream', 'Cream']];
let MPC = MPC_STYLES.some(c => c[0] === store.get(MPC_KEY)) ? store.get(MPC_KEY) : 'digital';
const MPV = { tab: 'tracks', dim: false, dimT: 0, tick: 0, clockT: 0, lock: null };
// a song's name: its title, or else its block and its place in it (blocks of six)
function songName(k) {
  if (SONG_TITLE[k]) return SONG_TITLE[k];
  const n = parseInt(String(k).split('/')[1], 10), b = Math.ceil(n / 6), i = (n - 1) % 6 + 1;
  return `Block ${b} · Song ${i}`;
}
// for markup: a title may hold & ("Walnut & Brass Clock")
const escHTML = t => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const songList = k => (PLAYLISTS.find(p => p.id === listOf(k)) || { name: '' }).name;
const TEMPO_NAME = Object.fromEntries(TEMPOS);
const mpCur = () => MP.els.length ? MP.els[MP.cur].dataset.song : MP.last !== -1 ? MP.last : null;
const mmss = t => isFinite(t) ? `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}` : '0:00';

function mpOpen() {
  if (!MP.src()) return;
  menuUp = true; ensureAudio(); mpBar(true);
  if (MUSG) volGain(MUSG, MUSVP);
  mpRender(); MPL.open = true; MPV.tab = MPV.tab || 'tracks';
  mpSession(true); lpKick(MP); musNow(); mpWakeLock(); mpTouch();
  MPV.tick = setInterval(mpProgress, 500);
  const li = $('#mpList .mptr.on'); if (li) li.scrollIntoView({ block: 'center' });
}
// leaving (Back, ☰, another card): the music gives back to the Music setting
function mpLeave() {
  if (!MPL.open) return;
  MPL.open = false; mpSession(false); mpBar(false); clearInterval(MPV.tick); clearTimeout(MPV.dimT); mpUndim();
  if (MPV.lock) { MPV.lock.release().catch(() => { }); MPV.lock = null; }
  if (MPL.hold) { MPL.hold = false; }
  if (MUSG) volGain(MUSG, MUSV);
  if (!MUSV) musicStop(); else lpKick(MP);
  lpKick(AP.storm); noiseKick(); atcKick(false); paKick(false);
}
// the whole screen: the game's top bar keeps only ☰ (which shuts the player) and takes the player's name
function mpBar(on) {
  let t = $('#mpTitle');
  if (!t) { t = document.createElement('div'); t.id = 'mpTitle'; t.className = 'pill'; t.textContent = '♪ Media Player'; $('#bar').prepend(t); }
  document.body.classList.toggle('mpopen', on);
}
function mpRender() {
  const k = mpCur();
  ov(`<div id="mpl">${mpNowHTML(k)}</div>
<div class="seg mptab" id="mpTab"><button data-t="tracks"${MPV.tab === 'tracks' ? ' class="on"' : ''}>Tracks</button><button data-t="mix"${MPV.tab === 'mix' ? ' class="on"' : ''}>Mix</button></div>
<div class="mpbody" id="mpBody">${MPV.tab === 'tracks' ? mpListHTML(k) : mpMixHTML()}</div>
<div class="row"><button class="big" id="mpX">Back</button></div>`);
  $('#ovc').classList.add('mpl');
  mpWire();
}
function mpNowHTML(k) {
  const r = k ? rateOf(k) : 'none', t = escHTML(k ? `${songName(k)} — ${songList(k)}` : 'Nothing playing');
  return `<div class="mpnow"><div class="mpmq" id="mpMq"><span style="--mqd:${Math.max(8, t.length * 0.32)}s">${t}&emsp;•&emsp;${t}&emsp;•&emsp;</span></div>
<div class="mpsub"><span id="mpG">${k ? songList(k) : ''}</span><span id="mpTp">${k ? TEMPO_NAME[tempoOf(k)] : ''}</span></div>
<div class="mpbar"><i id="mpP"></i></div><div class="mptm"><span id="mpE">0:00</span><span id="mpD">0:00</span></div></div>
<div class="mpctl"><button id="mpUp" class="mpth${r === 'up' ? ' on' : ''}" aria-pressed="${r === 'up'}" aria-label="Thumbs up">${ic('thumbup')}</button><button id="mpPrev" aria-label="Back">${ic('prev')}</button><button id="mpPlay" class="mppl" aria-label="${MPL.hold ? 'Play' : 'Pause'}">${ic(MPL.hold ? 'play' : 'pause')}</button><button id="mpNext" aria-label="Skip">${ic('next')}</button><button id="mpDn" class="mpth${r === 'down' ? ' on' : ''}" aria-pressed="${r === 'down'}" aria-label="Thumbs down">${ic('thumbdown')}</button></div>`;
}
function mpListHTML(k) {
  return `<div class="mplist" id="mpList">${PLAYLISTS.map(p => `<h4>${p.name}</h4>` + SONGS.filter(s => listOf(s) === p.id).map(s => {
    const r = rateOf(s); return `<button class="mptr${s === k ? ' on' : ''}${songIn(s) ? '' : ' off'}" data-k="${s}"><b>${s.split('/')[1]}</b><span>${escHTML(songName(s))}</span><i>${TEMPO_NAME[tempoOf(s)]}</i>${r === 'up' ? ic('thumbup') : r === 'down' ? ic('thumbdown') : '<u></u>'}</button>`;
  }).join('')).join('')}</div>`;
}
function mpMixHTML() {
  return `<p class="omuted">The phone's volume sets them all; these set each one's share.</p>${optRow(volCtl('vMp', 'Music', MUSVP))}${soundRows()}${chipRow('Clock', MPC_STYLES.map(([id, n]) => `<button id="ck${id}" class="opl${id === MPC ? ' on' : ''}" aria-pressed="${id === MPC}">${n}</button>`).join(''))}`;
}
function mpWire() {
  optTap('#mpX', () => { mpLeave(); showMenu(); });
  optTap('#mpPlay', () => { sTick(); if (MPL.hold) mpResume(); else mpHold(); });
  optTap('#mpNext', () => { sTick(); mpSkip(); });
  optTap('#mpPrev', () => { sTick(); mpBack(); });
  optTap('#mpUp', () => { const k = mpCur(); if (!k) return; sTick(); setRating(k, RATE[k] === 1 ? 0 : 1); mpNowRefresh(); });
  optTap('#mpDn', () => { const k = mpCur(); if (!k) return; sTick(); setRating(k, RATE[k] === -1 ? 0 : -1); mpNowRefresh(); });
  $('#mpTab').onclick = e => { const b = e.target.closest('[data-t]'); if (!b || b.dataset.t === MPV.tab) return; sTick(); MPV.tab = b.dataset.t; mpBody(); $('#mpTab').querySelectorAll('button').forEach(x => x.classList.toggle('on', x.dataset.t === MPV.tab)); };
  mpBodyWire();
}
function mpBody() { $('#mpBody').innerHTML = MPV.tab === 'tracks' ? mpListHTML(mpCur()) : mpMixHTML(); mpBodyWire(); }
function mpBodyWire() {
  if (MPV.tab === 'tracks') { const L = $('#mpList'); if (L) L.onclick = e => { const b = e.target.closest('.mptr'); if (b) { sTick(); mpPick(b.dataset.k); } }; return; }
  const again = () => { const y = $('#mpBody').scrollTop; mpBody(); $('#mpBody').scrollTop = y; mpNowRefresh(); };
  soundWire(again); optVol('vMp', () => MUSVP, setPlayerMusicVol, false);
  MPC_STYLES.forEach(([id]) => optTap('#ck' + id, () => { MPC = id; store.set(MPC_KEY, id); again(); }));
}
// what's playing, redrawn in place (the tabs and the list keep their scroll)
function mpNowRefresh() {
  if (!MPL.open || !$('#mpl')) return;
  const k = mpCur(); $('#mpl').innerHTML = mpNowHTML(k); mpWire(); mpProgress();
  const L = $('#mpList'); if (L) L.querySelectorAll('.mptr').forEach(b => { const s = b.dataset.k, r = rateOf(s); b.classList.toggle('on', s === k); b.classList.toggle('off', !songIn(s)); b.lastElementChild.outerHTML = r === 'up' ? ic('thumbup') : r === 'down' ? ic('thumbdown') : '<u></u>'; });
  if (MPV.dim) mpDimText();
}
function mpProgress() {
  if (!MPL.open || MPV.dim || !MP.els.length) return;
  const a = MP.els[MP.cur], d = a.duration, t = a.currentTime, p = $('#mpP');
  if (!p) return;
  p.style.width = (isFinite(d) && d ? Math.min(100, t / d * 100) : 0) + '%';
  $('#mpE').textContent = mmss(t); $('#mpD').textContent = mmss(d);
}
// a song comes in (a handover, or the music starting): the history, the phone's media controls, the player
function musNow() {
  const k = MP.els.length ? MP.els[MP.cur].dataset.song : null; if (!k) return;
  if (MP.hist[MP.hist.length - 1] !== k) { MP.hist.push(k); if (MP.hist.length > 60) MP.hist.shift(); }
  if (MPL.open && 'mediaSession' in navigator) {
    try { navigator.mediaSession.metadata = new MediaMetadata({ title: songName(k), artist: songList(k), album: 'Stockroom', artwork: [{ src: 'app/icon-512.png', sizes: '512x512', type: 'image/png' }] }); } catch (e) { }
    navigator.mediaSession.playbackState = MPL.hold ? 'paused' : 'playing';
  }
  mpNowRefresh();
}
// the player's Music volume: 0 stops the music; up from 0 starts it again
function setPlayerMusicVol(n) {
  const was = MUSVP; MUSVP = n; store.set('stockroom.vmusp', String(n));
  if (!MPL.open) return;
  volGain(MUSG, n); if (!n) musicStop(); else if (!was) lpKick(MP);
  mpNowRefresh();
}
function mpHold() {
  MPL.hold = true;
  MP.els.forEach(lpPause); MP.playing = false;
  const P = AP.storm; P.els.forEach(lpPause); P.playing = false; thunderStop(); noiseStop(); atcStop(); paStop();
  if (MPL.open && 'mediaSession' in navigator) navigator.mediaSession.playbackState = 'paused';
  mpNowRefresh();
}
function mpResume() {
  MPL.hold = false; ensureAudio(); if (AC && AC.state !== 'running') AC.resume().catch(() => { });
  lpKick(MP); lpKick(AP.storm); noiseKick(); atcKick(true); paKick(false);
  if (MPL.open && 'mediaSession' in navigator) navigator.mediaSession.playbackState = 'playing';
  mpNowRefresh();
}
function mpSkip() { if (MPL.hold) mpResume(); if (MP.els.length && MP.playing) lpNext(MP); }
function mpBack() {
  if (!MP.els.length) return;
  const a = MP.els[MP.cur];
  if (a.currentTime > MP_BACK || MP.hist.length < 2) { try { a.currentTime = 0; } catch (e) { } mpProgress(); return; }
  MP.hist.pop(); mpPick(MP.hist.pop());
}
// play song k now: the waiting copy takes it and comes in; the shuffle carries on after it
function mpPick(k) {
  if (MPL.hold) mpResume();
  if (!MP.els.length) { lpKick(MP); if (!MP.els.length) return; }
  if (MP.cross) return;
  if (!MP.playing) { const a = MP.els[MP.cur]; a.dataset.song = k; a.src = musicSrc(k); lpSeek(a, 0); lpKick(MP); return; }
  const b = MP.els[1 - MP.cur]; b.dataset.song = k; b.src = musicSrc(k); lpSeek(b, 0); lpNext(MP);
}
// the phone's media controls: only while the player is open (in the game the sound stops out of sight, as ever)
function mpSession(on) {
  if (!('mediaSession' in navigator)) return;
  const h = (a, f) => { try { navigator.mediaSession.setActionHandler(a, on ? f : null); } catch (e) { } };
  h('play', () => mpResume()); h('pause', () => mpHold()); h('nexttrack', () => mpSkip()); h('previoustrack', () => mpBack());
  if (!on) { navigator.mediaSession.metadata = null; navigator.mediaSession.playbackState = 'none'; }
}

// ---- keeping the screen on, and dimming it to a clock
async function mpWakeLock() {
  if (!MPL.open || document.hidden || MPV.lock || !navigator.wakeLock) return;
  try { MPV.lock = await navigator.wakeLock.request('screen'); MPV.lock.addEventListener('release', () => { MPV.lock = null; }); } catch (e) { }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) mpWakeLock(); });
function mpTouch() { clearTimeout(MPV.dimT); if (MPL.open) MPV.dimT = setTimeout(mpDim, MP_DIM * 1000); }
document.addEventListener('pointerdown', () => { if (MPL.open && !MPV.dim) mpTouch(); }, true);
function mpDim() {
  if (!MPL.open || MPV.dim) return;
  let d = $('#mpDim');
  if (!d) {
    d = document.createElement('div'); d.id = 'mpDim'; d.innerHTML = '<div class="mpclk" id="mpClk"></div><div class="mpdt" id="mpDt"></div>';
    d.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); });
    d.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); mpUndim(); mpTouch(); mpProgress(); });
    document.body.appendChild(d);
  }
  MPV.dim = true; document.body.classList.add('mpdim'); d.className = 'mpc-' + MPC;
  mpClock(); mpDimText();
  requestAnimationFrame(() => d.classList.add('on'));
}
function mpUndim() {
  MPV.dim = false; clearTimeout(MPV.clockT); document.body.classList.remove('mpdim');
  const d = $('#mpDim'); if (d) d.classList.remove('on');
}
function mpDimText() { const t = $('#mpDt'), k = mpCur(); if (t) t.textContent = k ? `${songName(k)} — ${songList(k)}` : ''; }
const H12 = (() => { try { return !!new Intl.DateTimeFormat(undefined, { hour: 'numeric' }).resolvedOptions().hour12; } catch (e) { return false; } })();
// the clock's face, redrawn each minute
function mpClock() {
  if (!MPV.dim) return;
  const now = new Date(), h24 = now.getHours(), m = now.getMinutes();
  const h = H12 ? (h24 % 12 || 12) : h24, hh = H12 ? String(h) : String(h).padStart(2, '0'), mm = String(m).padStart(2, '0'), ap = H12 ? (h24 < 12 ? 'AM' : 'PM') : '';
  const c = $('#mpClk');
  if (MPC === 'digital') c.innerHTML = `${[...hh].map(segDigit).join('')}<i class="col"></i>${[...mm].map(segDigit).join('')}${ap ? `<small>${ap}</small>` : ''}`;
  else c.innerHTML = `<b>${hh}:${mm}</b>${ap ? `<small>${ap}</small>` : ''}`;
  MPV.clockT = setTimeout(mpClock, (60 - now.getSeconds()) * 1000 - now.getMilliseconds() + 30);
}
// a seven-segment digit: each segment lit or faint
const SEG = { a: 'M14 4H46L40 10H20Z', b: 'M48 6V46L42 42V12Z', c: 'M48 54V94L42 88V58Z', d: 'M14 96H46L40 90H20Z', e: 'M12 54V94L18 88V58Z', f: 'M12 6V46L18 42V12Z', g: 'M14 50L20 46H40L46 50L40 54H20Z' };
const SEG_ON = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'];
const segDigit = ch => `<svg viewBox="0 0 60 100" class="sd">${Object.entries(SEG).map(([s, d]) => `<path d="${d}"${SEG_ON[+ch].includes(s) ? ' class="on"' : ''}/>`).join('')}</svg>`;
