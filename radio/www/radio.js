// The radio's screen: a remote control for the playback service, through the native Radio plugin.
'use strict';
// Calls go straight through Capacitor's native bridge, which the app injects into the page.
const cap = window.Capacitor;
const Radio = {
  getState: () => cap.nativePromise('Radio', 'getState', {}),
  play: () => cap.nativePromise('Radio', 'play', {}),
  pause: () => cap.nativePromise('Radio', 'pause', {}),
  next: () => cap.nativePromise('Radio', 'next', {}),
  setLevel: (layer, level) => cap.nativePromise('Radio', 'setLevel', { layer, level }),
  setScape: id => cap.nativePromise('Radio', 'setScape', { id }),
  appInfo: () => cap.nativePromise('Radio', 'appInfo', {}),
  getStats: () => cap.nativePromise('Radio', 'getStats', {}),
  resetStats: () => cap.nativePromise('Radio', 'resetStats', {}),
  openUrl: options => cap.nativePromise('Radio', 'openUrl', options),
  addListener: (event, fn) => cap.addListener('Radio', event, data => data && fn(data)),
};
const REPO = 'szk5334/MallSoft';
const $ = id => document.getElementById(id);

let playing = false;
const levels = { music: 5, rain: 0, noise: 0, atc: 3, pa: 3 };
// the soundscapes, in the game's order, and the one the music plays through
let scapes = [], scape = '';
// Rain and Noise step by halves below 3, where they live; above it, and Music throughout, by ones (as in the game)
const FINE = 3;
const stepUp = (layer, v) => Math.min(10, v + (layer !== 'music' && v < FINE ? 0.5 : 1));
const stepDown = (layer, v) => Math.max(0, v - (layer !== 'music' && v <= FINE ? 0.5 : 1));

function show(s) {
  playing = !!s.playing;
  $('title').textContent = s.title || ' ';
  $('artist').textContent = s.artist || ' ';
  const btn = $('play');
  btn.disabled = !s.ready;
  btn.textContent = playing ? '❚❚' : '▶';
  btn.setAttribute('aria-label', playing ? 'Pause' : 'Play');
  $('next').disabled = !s.ready;
  for (const row of document.querySelectorAll('.level')) {
    const k = row.dataset.layer;
    if (typeof s[k] === 'number') levels[k] = s[k];
    row.querySelector('.val').textContent = String(levels[k]);
  }
  if (Array.isArray(s.scapes) && s.scapes.length) scapes = s.scapes;
  if (s.scape) scape = s.scape;
  const sc = scapes.find(x => x.id === scape);
  $('scape').querySelector('.val').textContent = sc ? sc.name : '';
}

$('play').addEventListener('click', () => {
  (playing ? Radio.pause() : Radio.play()).then(show, () => {});
});

$('next').addEventListener('click', () => { Radio.next().then(show, () => {}); });
for (const row of document.querySelectorAll('.level')) {
  const k = row.dataset.layer;
  for (const b of row.querySelectorAll('.step')) {
    b.addEventListener('click', () => {
      const v = b.dataset.d === '1' ? stepUp(k, levels[k]) : stepDown(k, levels[k]);
      if (v === levels[k]) return;
      levels[k] = v; row.querySelector('.val').textContent = String(v);
      Radio.setLevel(k, v).then(show, () => {});
    });
  }
}

// the soundscape row steps through them, round and round
for (const b of $('scape').querySelectorAll('.step')) {
  b.addEventListener('click', () => {
    if (!scapes.length) return;
    const i = scapes.findIndex(x => x.id === scape), n = scapes.length;
    scape = scapes[(i + (b.dataset.d === '1' ? 1 : n - 1)) % n].id;
    $('scape').querySelector('.val').textContent = scapes.find(x => x.id === scape).name;
    Radio.setScape(scape).then(show, () => {});
  });
}

Radio.addListener('state', show);
Radio.getState().then(show);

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
    `Engine render: ${pct(s.engine)}`,
    `  music ${pct(s.music)}, soundscape ${pct(s.scapeCost)}`,
    `  rain ${pct(s.rain)}, noise ${pct(s.noise)}`,
    `  ATC and PA ${pct(s.speech)}, mix ${pct(s.mix)}`,
    `Callbacks: ${s.callbacks} of ${Math.round(s.framesPerCallback)} frames`,
    `Slowest: ${s.worstMs.toFixed(2)} ms of ${s.worstBudgetMs.toFixed(1)} ms`,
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
  if (open) { statsShow(); statsTimer = setInterval(statsShow, 2000); }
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
