// ---------- MallCore Radio ----------
// On an Android phone, the game hands its music to MallCore Radio, the native radio app, the way a built-in media
// player would. ☰ → MallCore Radio opens the radio's screen (mallcoreradio://open), which plays if it wasn't already;
// ◄ MallSort there, or the phone's Back, comes back to the game as it was. A phone without the radio gets its download
// page in a new tab.
// The game talks to the radio over a WebSocket on the phone itself (ws://127.0.0.1:RADIO_PORT; Chrome asks the player
// once before the first connect). It connects on its own once the radio has been opened from here (stockroom.radioseen),
// at the start and on every return to the game, so a radio already playing takes over the music at once.
// - While the radio plays for the game (RADIO.on), the game's music and ambience fade out and stay quiet; the radio's
//   song shows under ☰ → MallCore Radio. The link dropping (the radio stopped or closed) brings the game's own back.
// - Once linked, ☰ → MallCore Radio opens the radio's remote in the Media Player's window (rmOpen): the song, a scrubber
//   that seeks, 👍 ⏮ ⏯ ⏭ 👎, a Music volume slider (the radio's own Music fader), and Open MallCore Radio.
// - The fallback (radioFall): while the radio plays for the game, the game keeps what it needs to carry on alone, as
//   the design asks: the radio's song (its file fetched once, so it's at hand) and where it is, and the last 15 s of the
//   radio's ambience (Rain, Noise and the fans; a binary message every 20 s, 16-bit stereo at 24 kHz). If the link
//   drops while the game is in front, the game plays that song on from the same spot (its own shuffle follows), and the
//   ambience copy fades out over its 15 s. A drop found on coming back to the game (the link times out while the game
//   is out of sight) has nothing fresh to carry on with, so the game's own music simply comes back.
// - While the game is played it steers the radio's music: the radio's breathing swell is on, and the game's warmth
//   (RADIO.warm, 0 to 1) rides each "here": steady play (a tap within RADIO_STEADY s) raises it over RADIO_RISE s, and
//   after RADIO_IDLE s with no tap it eases back over RADIO_FALL s, so stopping and settling arrive together.
// - ☰ → Options (Android): Radio on start (stockroom.radiolaunch, off to start): the first tap starts the radio
//   without its screen (mallcoreradio://play). Pause radio when I leave (stockroom.radiopause, on to start).
// - The radio pauses for a player who leaves only playback the game started; one the player started in the radio plays
//   on. The game says hello, "here" every RADIO_BEAT ms while in front, and "away" as it goes out of sight; the radio
//   decides. Coming back to a radio it paused plays it again (after a long while away, on the next tap).
const RADIO_PORT = 47807, RADIO_BEAT = 2000, RADIO_DL = 'https://github.com/szk5334/MallSoft/releases/latest';
const RADIO_STEADY = 3, RADIO_RISE = 40, RADIO_IDLE = 10, RADIO_FALL = 20;
const RADIO_SEEN_KEY = 'stockroom.radioseen', RADIO_LAUNCH_KEY = 'stockroom.radiolaunch', RADIO_PAUSE_KEY = 'stockroom.radiopause';
const RADIO = { ws: null, linked: false, on: false, playing: false, title: '', artist: '', rating: 'none', music: 5, song: '', pos: 0, posAt: 0, amb: null, away: false, wait: false, waitT: 0, warm: 0, tapAt: -1e9, warmAt: 0, leftPause: false, canPlay: false, toRadio: false,
  beat: 0, launched: false, tapPlay: false, seen: store.get(RADIO_SEEN_KEY) === '1',
  launch: store.get(RADIO_LAUNCH_KEY) === '1', pauseOnLeave: store.get(RADIO_PAUSE_KEY) !== '0' };
// the game's own sound waits while the radio has it, and for a moment while a connect is under way (so a radio already
// playing isn't met by the game's music first)
const radioHas = () => RADIO.on || RADIO.wait;
function radioWaitDone() { if (!RADIO.wait) return; RADIO.wait = false; clearTimeout(RADIO.waitT); if (!RADIO.on && !document.hidden) { ALL_LP().forEach(lpKick); noiseKick(); atcKick(false); paKick(false); } }
const radioPhone = () => !FILE && /Android/i.test(navigator.userAgent);
const radioSend = m => { if (RADIO.ws && RADIO.ws.readyState === 1) RADIO.ws.send(JSON.stringify(m)); };
const radioIntent = host => `intent://${host}#Intent;scheme=mallcoreradio;package=com.mallsoft.radio;end`;
function radioConnect() {
  if (!radioPhone() || !RADIO.seen || RADIO.ws) return;
  let ws; try { ws = new WebSocket(`ws://127.0.0.1:${RADIO_PORT}`); } catch (e) { return; }
  RADIO.ws = ws; ws.binaryType = 'arraybuffer'; RADIO.wait = true; clearTimeout(RADIO.waitT); RADIO.waitT = setTimeout(radioWaitDone, 1500);
  ws.onopen = () => { RADIO.linked = true; RADIO.away = false; radioSend({ t: 'hello', pauseOnLeave: RADIO.pauseOnLeave }); if (document.hidden) radioSend({ t: 'away', toRadio: RADIO.toRadio }); radioBeat(); };
  ws.onmessage = e => { if (e.data instanceof ArrayBuffer) { radioTapIn(e.data); return; } let m; try { m = JSON.parse(e.data); } catch (x) { return; } if (m.t === 'state') radioState(m); else if (m.t === 'pos') rmPos(m); };
  ws.onclose = () => {
    if (RADIO.ws !== ws) return; rmClose(); RADIO.ws = null; RADIO.linked = false; clearInterval(RADIO.beat); RADIO.beat = 0;
    // out of sight, the radio may well play on: the return reconnects and finds out
    if (document.hidden) { RADIO.away = true; return; }
    radioFall(); RADIO.playing = false; radioWaitDone();
  };
}
function radioBeat() { clearInterval(RADIO.beat); RADIO.warmAt = performance.now(); RADIO.beat = document.hidden ? 0 : setInterval(() => radioSend({ t: 'here', warmth: radioWarmth() }), RADIO_BEAT); }
// the warmth, brought up to now
function radioWarmth() {
  const now = performance.now(), dt = (now - RADIO.warmAt) / 1000, gap = (now - RADIO.tapAt) / 1000; RADIO.warmAt = now;
  if (gap < RADIO_STEADY) RADIO.warm = Math.min(1, RADIO.warm + dt / RADIO_RISE);
  else if (gap > RADIO_IDLE) RADIO.warm = Math.max(0, RADIO.warm - dt / RADIO_FALL);
  return Math.round(RADIO.warm * 100) / 100;
}
function radioState(m) {
  if (m.song !== undefined) { RADIO.pos = +m.pos || 0; RADIO.posAt = performance.now(); if (m.song !== RADIO.song) { RADIO.song = m.song; radioWarm(); } }
  RADIO.playing = !!m.playing; RADIO.title = m.title || ''; RADIO.artist = m.artist || ''; RADIO.rating = m.rating || 'none'; RADIO.music = +m.music || 0; RADIO.scape = m.scape || 'clean'; RADIO.leftPause = !!m.leftPause; RADIO.canPlay = !!m.canPlay;
  // the radio takes over once it plays; paused, it keeps the game quiet as a paused player would
  if (RADIO.playing) radioTake(true);
  radioWaitDone();
  if (RADIO.leftPause && !document.hidden) radioResume();
  menuRadioNow(); rmRefresh();
}
// the radio's song, fetched once while it plays so the game has the file at hand to carry it on
function radioWarm() { if (RADIO.song && SONGS.includes(RADIO.song) && !document.hidden) fetch(musicSrc(RADIO.song)).then(r => r.blob()).catch(() => { }); }
// the radio's ambience copy, as an AudioBuffer ready to play
function radioTapIn(ab) {
  if (!AC) return; const v = new Int16Array(ab), n = v.length >> 1; if (n < 24000) return;
  const b = AC.createBuffer(2, n, 24000), L = b.getChannelData(0), R = b.getChannelData(1);
  for (let i = 0; i < n; i++) { L[i] = v[2 * i] / 32768; R[i] = v[2 * i + 1] / 32768; }
  RADIO.amb = b;
}
// the link dropped with the game in front: the radio's song carries on from its spot in the game, and its ambience
// fades out over its copy's length; then the game's own sound is back
function radioFall() {
  const fresh = RADIO.on && RADIO.playing && !RADIO.away;
  if (fresh && AC) {
    if (RADIO.amb) {
      const s = AC.createBufferSource(), g = AC.createGain(), t = AC.currentTime, d = RADIO.amb.duration, c = new Float32Array(64);
      for (let i = 0; i < 64; i++) c[i] = Math.cos(i / 63 * Math.PI / 2) ** 2;
      s.buffer = RADIO.amb; g.gain.setValueCurveAtTime(c, t, d); s.connect(g).connect(AC.destination); s.start(t); s.onended = () => g.disconnect();
    }
    if (RADIO.song && SONGS.includes(RADIO.song) && MUSV > 0) {
      lpInit(MP); const a = MP.els[MP.cur];
      if (a && !MP.playing) { a.dataset.song = RADIO.song; a.src = musicSrc(RADIO.song); lpSeek(a, RADIO.pos + (performance.now() - RADIO.posAt) / 1000); MP.last = RADIO.song; }
    }
  }
  RADIO.amb = null; RADIO.away = false; radioTake(false);
}
// the radio over the game's music (true), or the game's own back (false)
function radioTake(on) {
  if (RADIO.on === on) return; RADIO.on = on;
  if (on) {
    ALL_LP().forEach(P => { if (!P.playing || !AC) return; const t = AC.currentTime; P.g.forEach(g => { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 2); }); setTimeout(() => { if (RADIO.on) lpStop(P); }, 2100); });
    noiseStop(); thunderStop(); atcStop(); paStop();
  } else if (!document.hidden) { ALL_LP().forEach(lpKick); noiseKick(); atcKick(false); paKick(false); }
  menuRadioNow();
}
// back in the game with the radio paused for leaving: play it again (after a long while away, on the next tap)
function radioResume() { if (RADIO.canPlay) radioSend({ t: 'play' }); else RADIO.tapPlay = true; }
// ☰ → MallCore Radio: the remote once linked, else the radio itself
function radioOpen() { if (RADIO.linked) rmOpen(); else radioLaunch(); }
function radioLaunch() {
  RADIO.seen = true; store.set(RADIO_SEEN_KEY, '1'); RADIO.toRadio = true; closeOv();
  location.href = radioIntent('open');
  // no radio on this phone: the page is still in front after a moment, so a card offers its download page
  setTimeout(() => { if (!document.hidden && !RADIO.linked) radioGet(); else radioConnect(); }, 2500);
}
function radioGet() {
  ov(`<h2>${ic('play')} MallCore Radio</h2><p>Not on this phone yet.</p><div class="row"><button id="rgX">Back</button><button class="big" id="rgY">Get MallCore Radio</button></div>`);
  $('#rgX').onclick = closeOv; $('#rgY').onclick = () => { window.open(RADIO_DL, '_blank', 'noopener'); closeOv(); };
}
// the first tap with Radio on start, or a tap after a long while away: the radio plays without its screen
document.addEventListener('pointerdown', () => {
  if (!radioPhone() || !RADIO.seen) return;
  // the sound wakes with the first tap even while the radio has the music: the fallback plays through it
  ensureAudio(); RADIO.tapAt = performance.now();
  const go = (RADIO.launch && !RADIO.launched && !RADIO.playing) || (RADIO.tapPlay && !RADIO.playing);
  RADIO.launched = true; RADIO.tapPlay = false;
  if (go) { location.href = radioIntent('play'); setTimeout(radioConnect, 1500); }
}, true);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { radioSend({ t: 'away', toRadio: RADIO.toRadio }); radioBeat(); return; }
  RADIO.toRadio = false; radioSend({ t: 'here' }); radioBeat(); radioConnect();
  if (RADIO.on) radioWarm();
  if (RADIO.leftPause) radioResume();
});
function setRadioLaunch(on) { RADIO.launch = on; store.set(RADIO_LAUNCH_KEY, on ? '1' : '0'); }
function setRadioPause(on) { RADIO.pauseOnLeave = on; store.set(RADIO_PAUSE_KEY, on ? '1' : '0'); radioSend({ t: 'pauseOnLeave', on }); }
// the song the radio plays, under ☰ → MallCore Radio while the menu shows
const radioNowHTML = () => RADIO.on && RADIO.title ? `<small class="rnow">${RADIO.playing ? '♪' : '❚❚'} ${escHTML(RADIO.title)}</small>` : '';
function menuRadioNow() { const b = $('#mRd'); if (b) b.innerHTML = `${ic('play')} MallCore Radio${radioNowHTML()}`; }

// ---- the remote: the Media Player's window, playing the radio
const RM = { open: false, tick: 0, pos: 0, dur: 0, held: false, volT: 0 };
function rmOpen() {
  ov(`<div id="rml">${rmNowHTML()}</div>
<div class="rmvol"><i>Music</i><input id="rmV" type="range" min="0" max="10" step="0.5" value="${RADIO.music}" aria-label="Music volume"><b id="rmVn">${RADIO.music}</b></div>
<div class="row"><button id="rmGo">${ic('play')} Open MallCore Radio</button></div>
<div class="row"><button class="big" id="rmX">Back</button></div>`);
  menuUp = true; RM.open = true; $('#ovc').classList.add('mpl'); mpBar(true); $('#mpTitle').textContent = '♪ MallCore Radio';
  rmWire();
  const v = $('#rmV'); v.oninput = () => { $('#rmVn').textContent = v.value; clearTimeout(RM.volT); RM.volT = setTimeout(() => radioSend({ t: 'music', level: +v.value }), 60); };
  $('#rmGo').onclick = () => radioLaunch();
  $('#rmX').onclick = () => showMenu();
  clearInterval(RM.tick); RM.tick = setInterval(() => { if (!document.hidden) radioSend({ t: 'pos' }); }, 1000); radioSend({ t: 'pos' });
}
// leaving the remote (Back, ☰, another card, the link dropping)
function rmLeave() {
  if (!RM.open) return; RM.open = false; RM.held = false; clearInterval(RM.tick); mpBar(false);
  const t = $('#mpTitle'); if (t) t.textContent = '♪ Media Player';
}
function rmClose() { if (RM.open) closeOv(); }
function rmNowHTML() {
  const r = RADIO.rating, t = escHTML(RADIO.title ? `${RADIO.title} — ${RADIO.artist}` : 'Nothing playing');
  return `<div class="mpnow"><div class="mpmq" id="mpMq"><span style="--mqd:${Math.max(8, t.length * 0.32)}s">${t}&emsp;•&emsp;${t}&emsp;•&emsp;</span></div>
<div class="mpsub"><span>${escHTML(RADIO.artist)}</span><span></span></div>
<input id="rmS" class="rmscrub" type="range" min="0" max="1000" step="1" value="${RM.dur ? Math.round(RM.pos / RM.dur * 1000) : 0}" aria-label="Position in the song">
<div class="mptm"><span id="rmE">${mmss(RM.pos)}</span><span id="rmD">${mmss(RM.dur)}</span></div></div>
<div class="mpctl"><button id="mpUp" class="mpth${r === 'up' ? ' on' : ''}" aria-pressed="${r === 'up'}" aria-label="Thumbs up">${ic('thumbup')}</button><button id="mpPrev" aria-label="Back">${ic('prev')}</button><button id="mpPlay" class="mppl" aria-label="${RADIO.playing ? 'Pause' : 'Play'}">${ic(RADIO.playing ? 'pause' : 'play')}</button><button id="mpNext" aria-label="Skip">${ic('next')}</button><button id="mpDn" class="mpth${r === 'down' ? ' on' : ''}" aria-pressed="${r === 'down'}" aria-label="Thumbs down">${ic('thumbdown')}</button></div>`;
}
function rmWire() {
  const tap = (id, f) => optTap(id, () => { sTick(); f(); });
  tap('#mpPlay', () => { if (RADIO.playing) radioSend({ t: 'pause' }); else if (RADIO.canPlay) radioSend({ t: 'play' }); else { location.href = radioIntent('play'); } });
  tap('#mpNext', () => radioSend({ t: 'next' }));
  tap('#mpPrev', () => radioSend({ t: 'back' }));
  tap('#mpUp', () => radioSend({ t: 'rate', value: RADIO.rating === 'up' ? 0 : 1 }));
  tap('#mpDn', () => radioSend({ t: 'rate', value: RADIO.rating === 'down' ? 0 : -1 }));
  // the scrubber: dragging shows the time it points to; letting go seeks there
  const sc = $('#rmS'); if (!sc) return;
  sc.oninput = () => { RM.held = true; $('#rmE').textContent = mmss(sc.value / 1000 * RM.dur); };
  sc.onchange = () => { RM.held = false; if (RM.dur) radioSend({ t: 'seek', sec: sc.value / 1000 * RM.dur }); };
}
// what's playing, redrawn in place (the volume slider keeps its place)
function rmRefresh() {
  if (!RM.open || !$('#rml') || RM.held) return;
  $('#rml').innerHTML = rmNowHTML(); rmWire();
  const v = $('#rmV'); if (v && document.activeElement !== v) { v.value = RADIO.music; $('#rmVn').textContent = RADIO.music; }
}
function rmPos(m) {
  RM.pos = +m.pos || 0; RM.dur = +m.dur || 0; RADIO.pos = RM.pos; RADIO.posAt = performance.now();
  if (!RM.open || RM.held) return; const sc = $('#rmS'); if (!sc) return;
  sc.value = RM.dur ? Math.round(RM.pos / RM.dur * 1000) : 0; $('#rmE').textContent = mmss(RM.pos); $('#rmD').textContent = mmss(RM.dur);
}
