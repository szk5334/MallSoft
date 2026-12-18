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
// - ☰ → Options (Android): Radio on start (stockroom.radiolaunch, off to start): the first tap starts the radio
//   without its screen (mallcoreradio://play). Pause radio when I leave (stockroom.radiopause, on to start).
// - The radio pauses for a player who leaves only playback the game started; one the player started in the radio plays
//   on. The game says hello, "here" every RADIO_BEAT ms while in front, and "away" as it goes out of sight; the radio
//   decides. Coming back to a radio it paused plays it again (after a long while away, on the next tap).
const RADIO_PORT = 47807, RADIO_BEAT = 2000, RADIO_DL = 'https://github.com/szk5334/MallSoft/releases/latest';
const RADIO_SEEN_KEY = 'stockroom.radioseen', RADIO_LAUNCH_KEY = 'stockroom.radiolaunch', RADIO_PAUSE_KEY = 'stockroom.radiopause';
const RADIO = { ws: null, linked: false, on: false, playing: false, title: '', artist: '', rating: 'none', music: 5, leftPause: false, canPlay: false, toRadio: false,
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
  ws.onmessage = e => { let m; try { m = JSON.parse(e.data); } catch (x) { return; } if (m.t === 'state') radioState(m); else if (m.t === 'pos') rmPos(m); };
  ws.onclose = () => { if (RADIO.ws !== ws) return; rmClose(); RADIO.ws = null; RADIO.linked = false; RADIO.playing = false; clearInterval(RADIO.beat); RADIO.beat = 0; radioTake(false); };
}
function radioBeat() { clearInterval(RADIO.beat); RADIO.beat = document.hidden ? 0 : setInterval(() => radioSend({ t: 'here' }), RADIO_BEAT); }
function radioState(m) {
  RADIO.playing = !!m.playing; RADIO.title = m.title || ''; RADIO.artist = m.artist || ''; RADIO.rating = m.rating || 'none'; RADIO.music = +m.music || 0; RADIO.leftPause = !!m.leftPause; RADIO.canPlay = !!m.canPlay;
  // the radio takes over once it plays; paused, it keeps the game quiet as a paused player would
  if (RADIO.playing) radioTake(true);
  if (RADIO.leftPause && !document.hidden) radioResume();
  menuRadioNow(); rmRefresh();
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
  RM.pos = +m.pos || 0; RM.dur = +m.dur || 0;
  if (!RM.open || RM.held) return; const sc = $('#rmS'); if (!sc) return;
  sc.value = RM.dur ? Math.round(RM.pos / RM.dur * 1000) : 0; $('#rmE').textContent = mmss(RM.pos); $('#rmD').textContent = mmss(RM.dur);
}
