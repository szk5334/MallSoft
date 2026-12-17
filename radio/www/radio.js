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
  setRainMotion: on => cap.nativePromise('Radio', 'setRainMotion', { on }),
  appInfo: () => cap.nativePromise('Radio', 'appInfo', {}),
  openUrl: options => cap.nativePromise('Radio', 'openUrl', options),
  addListener: (event, fn) => cap.addListener('Radio', event, data => data && fn(data)),
};
const REPO = 'szk5334/MallSoft';
const $ = id => document.getElementById(id);

let playing = false;
const levels = { music: 5, rain: 0, noise: 0 };
let motion = true;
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
  if (typeof s.rainMotion === 'boolean') motion = s.rainMotion;
  showMotion();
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

// Rain motion: on or off, pressed in when on
function showMotion() {
  const b = $('motion');
  b.textContent = motion ? 'On' : 'Off';
  b.setAttribute('aria-pressed', String(motion));
}
$('motion').addEventListener('click', () => {
  motion = !motion; showMotion();
  Radio.setRainMotion(motion).then(show, () => {});
});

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

// Updates: each build is a GitHub release tagged radio-v<version> (test builds: radio-test-<build>, marked
// prerelease). A newer one shows a button that opens its APK in the browser, which downloads and installs it.
async function checkForUpdate() {
  const me = await Radio.appInfo();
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
