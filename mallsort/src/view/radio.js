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
// - ☰ → Options (Android): Radio on start (stockroom.radiolaunch, off to start): the first tap starts the radio
//   without its screen (mallcoreradio://play). Pause radio when I leave (stockroom.radiopause, on to start).
// - The radio pauses for a player who leaves only playback the game started; one the player started in the radio plays
//   on. The game says hello, "here" every RADIO_BEAT ms while in front, and "away" as it goes out of sight; the radio
//   decides. Coming back to a radio it paused plays it again (after a long while away, on the next tap).
const RADIO_PORT = 47807, RADIO_BEAT = 2000, RADIO_DL = 'https://github.com/szk5334/MallSoft/releases/latest';
const RADIO_SEEN_KEY = 'stockroom.radioseen', RADIO_LAUNCH_KEY = 'stockroom.radiolaunch', RADIO_PAUSE_KEY = 'stockroom.radiopause';
const RADIO = { ws: null, linked: false, on: false, playing: false, title: '', leftPause: false, canPlay: false, toRadio: false,
  beat: 0, launched: false, tapPlay: false, seen: store.get(RADIO_SEEN_KEY) === '1',
  launch: store.get(RADIO_LAUNCH_KEY) === '1', pauseOnLeave: store.get(RADIO_PAUSE_KEY) !== '0' };
const radioPhone = () => !FILE && /Android/i.test(navigator.userAgent);
const radioSend = m => { if (RADIO.ws && RADIO.ws.readyState === 1) RADIO.ws.send(JSON.stringify(m)); };
const radioIntent = host => `intent://${host}#Intent;scheme=mallcoreradio;package=com.mallsoft.radio;end`;
function radioConnect() {
  if (!radioPhone() || !RADIO.seen || RADIO.ws) return;
  let ws; try { ws = new WebSocket(`ws://127.0.0.1:${RADIO_PORT}`); } catch (e) { return; }
  RADIO.ws = ws;
  ws.onopen = () => { RADIO.linked = true; radioSend({ t: 'hello', pauseOnLeave: RADIO.pauseOnLeave }); if (document.hidden) radioSend({ t: 'away', toRadio: RADIO.toRadio }); radioBeat(); };
  ws.onmessage = e => { let m; try { m = JSON.parse(e.data); } catch (x) { return; } if (m.t === 'state') radioState(m); };
  ws.onclose = () => { if (RADIO.ws !== ws) return; RADIO.ws = null; RADIO.linked = false; RADIO.playing = false; clearInterval(RADIO.beat); RADIO.beat = 0; radioTake(false); };
}
function radioBeat() { clearInterval(RADIO.beat); RADIO.beat = document.hidden ? 0 : setInterval(() => radioSend({ t: 'here' }), RADIO_BEAT); }
function radioState(m) {
  RADIO.playing = !!m.playing; RADIO.title = m.title || ''; RADIO.leftPause = !!m.leftPause; RADIO.canPlay = !!m.canPlay;
  // the radio takes over once it plays; paused, it keeps the game quiet as a paused player would
  if (RADIO.playing) radioTake(true);
  if (RADIO.leftPause && !document.hidden) radioResume();
  menuRadioNow();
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
// ☰ → MallCore Radio
function radioOpen() {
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
  const go = (RADIO.launch && !RADIO.launched && !RADIO.playing) || (RADIO.tapPlay && !RADIO.playing);
  RADIO.launched = true; RADIO.tapPlay = false;
  if (go) { location.href = radioIntent('play'); setTimeout(radioConnect, 1500); }
}, true);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { radioSend({ t: 'away', toRadio: RADIO.toRadio }); radioBeat(); return; }
  RADIO.toRadio = false; radioSend({ t: 'here' }); radioBeat(); radioConnect();
  if (RADIO.leftPause) radioResume();
});
function setRadioLaunch(on) { RADIO.launch = on; store.set(RADIO_LAUNCH_KEY, on ? '1' : '0'); }
function setRadioPause(on) { RADIO.pauseOnLeave = on; store.set(RADIO_PAUSE_KEY, on ? '1' : '0'); radioSend({ t: 'pauseOnLeave', on }); }
// the song the radio plays, under ☰ → MallCore Radio while the menu shows
const radioNowHTML = () => RADIO.on && RADIO.title ? `<small class="rnow">${RADIO.playing ? '♪' : '❚❚'} ${escHTML(RADIO.title)}</small>` : '';
function menuRadioNow() { const b = $('#mRd'); if (b) b.innerHTML = `${ic('play')} MallCore Radio${radioNowHTML()}`; }
