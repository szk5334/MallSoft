// The radio's screen: a remote control for the playback service, through the native Radio plugin.
'use strict';
// Calls go straight through Capacitor's native bridge, which the app injects into the page.
const cap = window.Capacitor;
const Radio = {
  getState: () => cap.nativePromise('Radio', 'getState', {}),
  play: () => cap.nativePromise('Radio', 'play', {}),
  pause: () => cap.nativePromise('Radio', 'pause', {}),
  next: () => cap.nativePromise('Radio', 'next', {}),
  back: () => cap.nativePromise('Radio', 'back', {}),
  rate: value => cap.nativePromise('Radio', 'rate', { value }),
  setFilter: (filter, id, on) => cap.nativePromise('Radio', 'setFilter', { filter, id, on }),
  setLevel: (layer, level) => cap.nativePromise('Radio', 'setLevel', { layer, level }),
  setScape: id => cap.nativePromise('Radio', 'setScape', { id }),
  getDisplay: bars => cap.nativePromise('Radio', 'getDisplay', { bars }),
  showDisplay: box => cap.nativePromise('Radio', 'showDisplay', box),
  holdTime: sec => cap.nativePromise('Radio', 'holdTime', { sec }),
  seek: sec => cap.nativePromise('Radio', 'seek', { sec }),
  appInfo: () => cap.nativePromise('Radio', 'appInfo', {}),
  getStats: () => cap.nativePromise('Radio', 'getStats', {}),
  resetStats: () => cap.nativePromise('Radio', 'resetStats', {}),
  openUrl: options => cap.nativePromise('Radio', 'openUrl', options),
  addListener: (event, fn) => cap.addListener('Radio', event, data => data && fn(data)),
};
const REPO = 'szk5334/MallSoft';
const $ = id => document.getElementById(id);
// the controls' icons (the game's Media Player's), on a 100 × 100 box
const ICONS = {
  play: 'M30 16L84 50L30 84Z',
  pause: 'M22 16H42V84H22ZM58 16H78V84H58Z',
  next: 'M10 20L44 50L10 80ZM44 20L78 50L44 80ZM78 20H90V80H78Z',
  back: 'M90 20L56 50L90 80ZM56 20L22 50L56 80ZM10 20H22V80H10Z',
  up: 'M8 44H26V90H8ZM32 44L48 12C51 6 62 7 62 18V38H84C91 38 95 44 93 50L86 82C85 87 80 90 75 90H32Z',
  down: 'M92 56H74V10H92ZM68 56L52 88C49 94 38 93 38 82V62H16C9 62 5 56 7 50L14 18C15 13 20 10 25 10H68Z',
};
const icon = k => `<svg class="ic" viewBox="0 0 100 100" aria-hidden="true"><path d="${ICONS[k]}"/></svg>`;
for (const k of ['up', 'back', 'next', 'down']) $(k).innerHTML = icon(k);
$('play').innerHTML = icon('play');
let rating = 'none';

let playing = false;
const levels = { music: 5, rain: 0, noise: 0, fan: 0, hvac: 0, atc: 3, pa: 3 };
// the soundscapes, in the game's order, and the one the music plays through
let scapes = [], scape = '';
let song = { title: '', artist: '' };

function show(s) {
  playing = !!s.playing;
  document.body.classList.toggle('paused', !playing);
  $('glyph').textContent = playing ? '▶' : s.title ? '❚❚' : '■';
  if (s.title !== song.title || s.artist !== song.artist) { song = { title: s.title || '', artist: s.artist || '' }; marquee(); }
  const btn = $('play');
  btn.disabled = !s.ready;
  btn.innerHTML = icon(playing ? 'pause' : 'play');
  btn.setAttribute('aria-label', playing ? 'Pause' : 'Play');
  for (const k of ['back', 'next']) $(k).disabled = !s.ready;
  rating = s.rating || 'none';
  for (const k of ['up', 'down']) { $(k).disabled = !s.ready || !s.title; $(k).setAttribute('aria-pressed', String(rating === k)); }
  $('tag-liked').classList.toggle('on', rating === 'up');
  for (const f of ['playlists', 'tempos', 'rated']) if (Array.isArray(s[f])) chips(f, s[f]);
  for (const k of Object.keys(levels)) if (typeof s[k] === 'number' && !held.has(k)) { levels[k] = s[k]; fader(k); }
  $('tag-rain').classList.toggle('on', levels.rain > 0);
  if (Array.isArray(s.scapes) && s.scapes.length) scapes = s.scapes;
  if (s.scape) scape = s.scape;
  const sc = scapes.find(x => x.id === scape);
  $('scape').querySelector('.val').textContent = sc ? sc.name : '';
  $('tag-scape').textContent = sc ? sc.name.toUpperCase() : '';
  $('tag-list').textContent = song.artist.toUpperCase();
  marqueeRun();
  wake();
}

// The scrolling title: still when it fits, else stepping left a character at a time, four steps a second, round and
// round, only while a song plays and the screen shows (each step is one small repaint)
const MARQUEE_MS = 250;
let marqueeTimer = 0, marqueeStep = 0, marqueeSteps = 0, marqueeCh = 0;
function marquee() {
  const box = document.querySelector('.marquee'), el = $('marquee');
  const sc = scapes.find(x => x.id === scape);
  const text = song.title ? [song.title, song.artist, sc && sc.name].filter(Boolean).join('  ·  ') : 'MallCore Radio';
  el.textContent = text;
  el.style.transform = '';
  marqueeStep = 0; marqueeSteps = 0;
  if (el.scrollWidth > box.clientWidth && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const loop = text + '  ·  ';
    el.textContent = loop + loop;
    marqueeCh = el.scrollWidth / (2 * loop.length);
    marqueeSteps = loop.length;
  }
  marqueeRun();
}
function marqueeRun() {
  const on = marqueeSteps > 0 && playing && !document.hidden && !nativeDisplay;
  if (on && !marqueeTimer) marqueeTimer = setInterval(() => {
    marqueeStep = (marqueeStep + 1) % marqueeSteps;
    $('marquee').style.transform = `translateX(${-Math.round(marqueeStep * marqueeCh)}px)`;
  }, MARQUEE_MS);
  if (!on && marqueeTimer) { clearInterval(marqueeTimer); marqueeTimer = 0; }
}
document.addEventListener('visibilitychange', marqueeRun);

$('play').addEventListener('click', () => {
  (playing ? Radio.pause() : Radio.play()).then(show, () => {});
});

$('next').addEventListener('click', () => { Radio.next().then(show, () => {}); });
$('back').addEventListener('click', () => { Radio.back().then(show, () => {}); });
// a thumb again clears it; up or down, never both
$('up').addEventListener('click', () => { Radio.rate(rating === 'up' ? 0 : 1).then(show, () => {}); });
$('down').addEventListener('click', () => { Radio.rate(rating === 'down' ? 0 : -1).then(show, () => {}); });

// Playlists, Tempo and Rated: a chip for each, pressed in with a ✓ while it's on; the last one on stays on
function chips(f, list) {
  const row = $(f);
  let bs = row.querySelectorAll('.chip');
  if (bs.length !== list.length) {
    bs.forEach(b => b.remove());
    for (const c of list) {
      const b = document.createElement('button');
      b.className = 'btn chip'; b.dataset.id = c.id;
      b.addEventListener('click', () => { Radio.setFilter(f, c.id, b.getAttribute('aria-pressed') !== 'true').then(show, () => {}); });
      row.appendChild(b);
    }
    bs = row.querySelectorAll('.chip');
  }
  list.forEach((c, i) => {
    bs[i].textContent = (c.on ? '✓ ' : '') + c.name;
    bs[i].setAttribute('aria-pressed', String(!!c.on));
  });
}

// The faders: the number above follows the thumb at once, and the engine hears the newest value once a frame while
// it moves. A fader in the hand isn't moved by the radio's own state.
const held = new Set();
const pending = new Map();
let flushing = 0;
function fader(k) {
  const row = document.querySelector(`.fader[data-layer="${k}"]`);
  row.querySelector('.val').textContent = String(levels[k]);
  const input = row.querySelector('input');
  if (Number(input.value) !== levels[k]) input.value = levels[k];
  input.style.setProperty('--fill', levels[k] * 10 + '%');
}
function flush() {
  flushing = 0;
  for (const [k, v] of pending) Radio.setLevel(k, v).catch(() => {});
  pending.clear();
}
for (const row of document.querySelectorAll('.fader')) {
  const k = row.dataset.layer, input = row.querySelector('input');
  input.addEventListener('pointerdown', () => held.add(k));
  for (const ev of ['pointerup', 'pointercancel', 'change']) input.addEventListener(ev, () => held.delete(k));
  input.addEventListener('input', () => {
    levels[k] = Number(input.value);
    fader(k);
    if (k === 'rain') $('tag-rain').classList.toggle('on', levels.rain > 0);
    pending.set(k, levels[k]);
    if (!flushing) flushing = requestAnimationFrame(flush);
  });
}

// the soundscape row steps through them, round and round
for (const b of $('scape').querySelectorAll('.step')) {
  b.addEventListener('click', () => {
    if (!scapes.length) return;
    const i = scapes.findIndex(x => x.id === scape), n = scapes.length;
    scape = scapes[(i + (b.dataset.d === '1' ? 1 : n - 1)) % n].id;
    $('scape').querySelector('.val').textContent = scapes.find(x => x.id === scape).name;
    Radio.setScape(scape).then(s => { show(s); marquee(); }, () => {});
  });
}

// Mix and Shuffle roll up to their title bars, from their own ▲ or the player's toggles, and stay as they were left
function roll(id, open) {
  $(id).classList.toggle('rolled', !open);
  $(id).querySelector('.roll').textContent = open ? '▲' : '▼';
  $(id).querySelector('.roll').setAttribute('aria-label', (open ? 'Roll up ' : 'Open ') + (id === 'mix' ? 'Mix' : 'Shuffle'));
  for (const b of document.querySelectorAll(`.toggles [data-window="${id}"]`)) b.setAttribute('aria-pressed', String(open));
  try { localStorage.setItem('radio.' + id, open ? 'open' : 'rolled'); } catch (e) {}
}
for (const id of ['mix', 'shuffle']) {
  let open = true;
  try { open = localStorage.getItem('radio.' + id) !== 'rolled'; } catch (e) {}
  roll(id, open);
}
for (const b of document.querySelectorAll('[data-window]')) {
  b.addEventListener('click', () => { const id = b.dataset.window; roll(id, $(id).classList.contains('rolled')); });
}

// The display: while the song plays and the screen shows, the spectrum and the time are asked for 20 times a second
// (one request at a time) on a plain timer, not the screen's frame rate, and the canvas is redrawn only when a lit
// segment or a cap moved. Bars jump up and fall back slowly; each has a cap that holds a moment at its peak, then drops.
const BARS = 20, SEGS = 14, FRAME_MS = 50;
const cv = $('spectrum'), g = cv.getContext('2d');
const bar = new Float32Array(BARS), peakCap = new Float32Array(BARS), capHold = new Float32Array(BARS);
let looping = false, inFlight = false, lastAt = 0;
// what the canvas shows now, in segments: each bar's lit count, then each cap's place (−1 none)
const shown = new Int8Array(2 * BARS).fill(-2);
// every bar climbs the same ladder of the palette: green at the bottom through teal, sky, blue, lavender, mauve and pink
// to red at the top
const HUES = ['#a6e3a1', '#94e2d5', '#89dceb', '#89b4fa', '#b4befe', '#cba6f7', '#f5c2e7', '#f38ba8'];
const mix = (a, b, t) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.substr(i, 2), 16) * (1 - t) + parseInt(b.substr(i, 2), 16) * t)
  .toString(16).padStart(2, '0')).join('');
const SEG_COLOR = Array.from({ length: SEGS }, (_, k) => {
  const x = (k / (SEGS - 1)) * (HUES.length - 1), i = Math.min(HUES.length - 2, Math.floor(x));
  return mix(HUES[i], HUES[i + 1], x - i);
});
function sizeCanvas() {
  const r = window.devicePixelRatio || 1;
  cv.width = Math.round(cv.clientWidth * r); cv.height = Math.round(cv.clientHeight * r);
}
function draw() {
  let same = true;
  for (let b = 0; b < BARS; b++) {
    const lit = Math.round(bar[b] * SEGS), c = peakCap[b] > 0.02 ? Math.min(SEGS - 1, Math.round(peakCap[b] * SEGS)) : -1;
    if (shown[b] !== lit || shown[BARS + b] !== c) { shown[b] = lit; shown[BARS + b] = c; same = false; }
  }
  if (same) return;
  const w = cv.width, h = cv.height, bw = w / BARS, sh = h / SEGS;
  g.clearRect(0, 0, w, h);
  for (let b = 0; b < BARS; b++) {
    const x = Math.round(b * bw), xw = Math.max(1, Math.round(bw * 0.75));
    const lit = shown[b], c = shown[BARS + b];
    for (let i = 0; i < lit; i++) { g.fillStyle = SEG_COLOR[i]; g.fillRect(x, Math.round(h - (i + 1) * sh), xw, Math.max(1, Math.round(sh * 0.7))); }
    if (c >= 0) { g.fillStyle = '#cdd6f4'; g.fillRect(x, Math.round(h - (c + 1) * sh), xw, Math.max(1, Math.round(sh * 0.35))); }
  }
}
function fall(dt) {
  let any = false;
  for (let b = 0; b < BARS; b++) {
    bar[b] = Math.max(0, bar[b] - dt * 1.6);
    if (capHold[b] > 0) capHold[b] -= dt; else peakCap[b] = Math.max(0, peakCap[b] - dt * 0.9);
    any = any || bar[b] > 0 || peakCap[b] > 0;
  }
  return any;
}
function clockText(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  return String(Math.floor(sec / 60)).padStart(2, '0') + ':' + String(sec % 60).padStart(2, '0');
}
function onDisplay(d) {
  for (let b = 0; b < BARS && b < d.bars.length; b++) {
    const v = d.bars[b] / 255;
    if (v > bar[b]) bar[b] = v;
    if (bar[b] >= peakCap[b]) { peakCap[b] = bar[b]; capHold[b] = 0.4; }
  }
  onProgress(d);
}
function frame() {
  // drawn natively: only the scrubber's place, once a second
  if (nativeDisplay) {
    if (!inFlight) { inFlight = true; Radio.getDisplay(1).then(d => { inFlight = false; onProgress(d); }, () => { inFlight = false; }); }
    if (playing && !document.hidden) setTimeout(frame, 1000); else looping = false;
    return;
  }
  const t = performance.now(), dt = lastAt ? Math.min(0.2, (t - lastAt) / 1000) : 0;
  lastAt = t;
  const still = fall(dt);
  if (playing && !inFlight) {
    inFlight = true;
    Radio.getDisplay(BARS).then(d => { inFlight = false; onDisplay(d); }, () => { inFlight = false; });
  }
  draw();
  if ((playing || still) && !document.hidden) setTimeout(frame, FRAME_MS); else looping = false;
}
function wake() {
  if (looping || document.hidden) return;
  looping = true; lastAt = 0;
  // the time while paused, once
if (!playing) Radio.getDisplay(BARS).then(onProgress, () => {});
  frame();
}

// The scrubber: the song's place, and a drag to anywhere in it. While held it shows where it's pointing; let go, the
// song crossfades to there, and the bar waits for it (a few seconds at most) before following the song again.
const scrub = $('scrub');
let dur = 0, scrubbing = false, seekTo = -1, seekAt = 0;
// each written only when it changes, so a steady song costs a repaint a second, not one a frame
function setScrub(sec) {
  const f = dur > 0 ? Math.min(1, Math.max(0, sec / dur)) : 0, v = String(Math.round(f * 1000)), text = clockText(sec);
  if (scrub.value !== v) { scrub.value = v; scrub.style.setProperty('--fill', (f * 100).toFixed(1) + '%'); }
  if ($('elapsed').textContent !== text) $('elapsed').textContent = text;
}
function onProgress(d) {
  dur = d.dur || 0;
  scrub.disabled = !(dur > 0);
  if (scrubbing) return;
  if (seekTo >= 0) {
    if (Math.abs(d.pos - seekTo) > 2 && performance.now() - seekAt < 4000) return;
    seekTo = -1;
  }
  setScrub(d.pos);
}
scrub.addEventListener('pointerdown', () => { scrubbing = true; });
scrub.addEventListener('input', () => {
  scrubbing = true;
  const sec = (Number(scrub.value) / 1000) * dur;
  setScrub(sec);
  if (nativeDisplay) Radio.holdTime(sec).catch(() => {});
});
scrub.addEventListener('change', () => {
  scrubbing = false;
  seekTo = (Number(scrub.value) / 1000) * dur; seekAt = performance.now();
  setScrub(seekTo);
  Radio.seek(seekTo).then(show, () => { seekTo = -1; });
  if (nativeDisplay) setTimeout(() => Radio.holdTime(-1).catch(() => {}), 1500);
});
scrub.addEventListener('pointercancel', () => { scrubbing = false; if (nativeDisplay) Radio.holdTime(-1).catch(() => {}); });
document.addEventListener('visibilitychange', wake);
window.addEventListener('resize', () => { sizeCanvas(); draw(); marquee(); placeDisplay(); });
sizeCanvas();

// On the phone, Android draws the display (time, spectrum, title, tags) on a layer of its own laid over the page's
// box, so a frame of the spectrum costs the page nothing; the page keeps the box, and the player stays pinned at the
// top so the box never moves. Where there's no such layer, the page draws it.
let nativeDisplay = false, placing = 0;
function placeDisplay() {
  placing = 0;
  const r = document.querySelector('.display').getBoundingClientRect(), b = 2;
  Radio.showDisplay({ x: r.left + b, y: r.top + b, w: r.width - 2 * b, h: r.height - 2 * b, scale: window.devicePixelRatio || 1 })
    .then(() => {
      if (nativeDisplay) return;
      nativeDisplay = true;
      document.body.classList.add('native-display');
      marqueeRun();
    }, () => {});
}
window.addEventListener('scroll', () => { if (!placing) placing = requestAnimationFrame(placeDisplay); }, { passive: true });
(document.fonts ? document.fonts.ready : Promise.resolve()).then(placeDisplay);

// the clock in the title bar, set on the minute
function tick() {
  const d = new Date();
  $('clock').textContent = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  setTimeout(tick, 60000 - (d.getSeconds() * 1000 + d.getMilliseconds()) + 50);
}
tick();

Radio.addListener('state', show);
Radio.getState().then(show);
marquee();

// Stats: five taps on the version line open a panel of what the radio costs on this phone, refreshed every 2 s,
// with a report to copy and paste
let statsTimer = 0, taps = 0, tapAt = 0, version = '';
const pct = v => v.toFixed(2) + '%';
function statsReport(s) {
  const m = Math.floor(s.secs / 60), sec = Math.round(s.secs % 60);
  return [
    `MallCore Radio ${version} stats, over ${m} min ${sec} s`,
    s.device,
    `${s.playing ? 'Playing' : 'Paused'}: ${s.levels}; sound ${s.scape}`,
    '',
    `App CPU: ${pct(s.appCpu)} of one core`,
    ...(s.threads ? ['Busiest threads:', s.threads] : []),
    `Engine render: ${pct(s.engine)}`,
    `  music ${pct(s.music)}, soundscape ${pct(s.scapeCost)}`,
    `  rain ${pct(s.rain)}, noise ${pct(s.noise)}`,
    `  ATC and PA ${pct(s.speech)}, mix and fans ${pct(s.mix)}`,
    `Callbacks: ${s.callbacks} of ${Math.round(s.framesPerCallback)} frames`,
    `Slowest: ${s.worstMs.toFixed(2)} ms of ${s.worstBudgetMs.toFixed(1)} ms`,
    `Buffer: ${s.bufferMs.toFixed(0)} ms (the phone's own ${s.longBufferMs.toFixed(0)} ms), ${s.underruns} underruns`,
    '',
    `Battery: ${s.battery}%${s.charging ? ', charging' : ''}`,
    `Drain: ${s.drainPctPerHour.toFixed(1)}%/h` + (s.drainMahPerHour >= 0 ? `, ${s.drainMahPerHour.toFixed(0)} mAh/h` : ''),
    `Current now: ${s.currentMa.toFixed(0)} mA`,
  ].join('\n');
}
function statsShow() {
  Radio.getStats().then(s => { $('stats-text').textContent = statsReport(s); }, () => {});
}
function statsOpen(open) {
  $('stats').hidden = !open;
  clearInterval(statsTimer);
  if (open) { statsShow(); statsTimer = setInterval(statsShow, 2000); $('stats').scrollIntoView({ block: 'end' }); }
}
$('version').addEventListener('click', () => {
  const now = Date.now();
  taps = now - tapAt < 800 ? taps + 1 : 1;
  tapAt = now;
  if (taps >= 5) { taps = 0; statsOpen($('stats').hidden); }
});
$('stats-close').addEventListener('click', () => statsOpen(false));
$('stats-reset').addEventListener('click', () => { Radio.resetStats().then(statsShow, () => {}); });
$('stats-copy').addEventListener('click', () => {
  const text = $('stats-text').textContent, b = $('stats-copy');
  const done = () => { b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy report'; }, 1500); };
  navigator.clipboard.writeText(text).then(done, () => {
    const t = document.createElement('textarea');
    t.value = text; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); done();
  });
});

// Updates: each build is a GitHub release tagged radio-v<version> (test builds: radio-test-<build>, marked
// prerelease). A newer one shows a button that opens its APK in the browser, which downloads and installs it.
async function checkForUpdate() {
  const me = await Radio.appInfo();
  version = me.version;
  $('version').textContent = 'Version ' + me.version;
  const test = me.version.endsWith('-test');
  const res = await fetch(`https://api.github.com/repos/${REPO}/releases?per_page=30`);
  if (!res.ok) return;
  const newer = (await res.json())
    .filter(r => !r.draft && (test || !r.prerelease) && /^radio-(v|test-)/.test(r.tag_name))
    .map(r => ({ r, build: Number((r.body || '').match(/Build (\d+)/)?.[1] || 0),
                 apk: r.assets.find(a => a.name.endsWith('.apk')) }))
    .filter(x => x.apk && x.build > me.build)
    .sort((a, b) => b.build - a.build)[0];
  if (!newer) return;
  const btn = $('update');
  btn.textContent = 'Update to ' + newer.r.name.replace(/^MallCore Radio /, '');
  btn.hidden = false;
  btn.onclick = () => Radio.openUrl({ url: newer.apk.browser_download_url });
}
checkForUpdate().catch(() => {});
