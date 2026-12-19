// ---------- the music ----------
// The playlists' songs (data/music.js), shuffled together under the sound effects, one file a song:
// music/<playlist>/<nn>.webm. ☰ → Options → Music: its volume (0 stops it), and which playlists play, kept per
// phone. It starts with the
// first tap (phones only play sound after one), pauses while the page is out of sight, and after a pause carries on
// where it was. The website keeps each song for offline the first time it's heard (sw.js); the single file has none
// (too big to build in), and no Music in Options.
// Storm, the ambience (below), and Noise play behind the music or alone, each with its own volume (0 to start). ATC,
// the air-traffic chatter, is view/atc.js.
// All are loop players (LP): two <audio> copies through their own gains into a bus (MUSG for the music, one of AMBG's for
// an ambience; level ÷ 5 × MUS_BASE, core/sound.js). An ambience loops the whole file, the start coming in under the end
// MUS_X s before it ends; the music crosses from song to song.
const MUS_X = 8, MUS_VOL = 0.18;
// every song, as playlist/number ('muzak/07'), and each one's gain, tempo (BPM) and key
// (and its title, where the playlist has them; a song not yet in, null, is left out)
const SONGS = [], SONG_GAIN = {}, SONG_BPM = {}, SONG_TITLE = {}, SONG_KEY = {};
PLAYLISTS.forEach(p => p.gain.forEach((g, i) => { if (g === null) return; const k = `${p.id}/${String(i + 1).padStart(2, '0')}`; SONGS.push(k); SONG_GAIN[k] = g; SONG_BPM[k] = p.bpm[i]; if (p.keys) SONG_KEY[k] = p.keys[i]; if (p.titles && p.titles[i]) SONG_TITLE[k] = p.titles[i]; }));
const songGain = a => SONG_GAIN[a.dataset.song] || 1;
// ☰ → Options → Playlists: the playlists turned off, kept per phone (so a playlist added later starts on); at least one
// stays on. The music shuffles the songs of every playlist that's on.
const MUS_OFF_KEY = 'stockroom.musoff';
const MUS_OFF = new Set((store.get(MUS_OFF_KEY) || '').split(',').filter(id => PLAYLISTS.some(p => p.id === id)));
if (MUS_OFF.size >= PLAYLISTS.length) MUS_OFF.clear();
const listOf = k => String(k || '').split('/')[0];
// ☰ → Options → Tempo: each song's group, by its measured tempo (the playlist's tiers in data/music.js: slow about 85
// BPM, mid about 92, upbeat about 104); a song past its playlist's tiers is upbeat. The tempos turned off are kept per
// phone like the playlists (stockroom.tempooff); at least one stays on.
const TEMPOS = [['slow', 'Slow'], ['mid', 'Mid'], ['up', 'Upbeat']], TIER_OF = { s: 'slow', m: 'mid', u: 'up' };
const tempoOf = k => { const [id, nn] = String(k).split('/'), p = PLAYLISTS.find(x => x.id === id), c = p && p.tiers && p.tiers[parseInt(nn, 10) - 1]; return TIER_OF[c] || 'up'; };
const TEMPO_OFF_KEY = 'stockroom.tempooff';
const TEMPO_OFF = new Set((store.get(TEMPO_OFF_KEY) || '').split(',').filter(id => TEMPOS.some(t => t[0] === id)));
if (TEMPO_OFF.size >= TEMPOS.length) TEMPO_OFF.clear();
// ☰ → Media Player's thumbs (view/player.js): a song liked (1) or disliked (−1), kept per phone (stockroom.rate). Options →
// Rated, like the tempos: which of Liked, Undecided and Disliked play (stockroom.rateoff; Disliked off to start). A liked
// song comes twice in the bag, so it plays about twice as often.
const RATES = [['up', 'Liked'], ['none', 'Undecided'], ['down', 'Disliked']], RATE_KEY = 'stockroom.rate', RATE_OFF_KEY = 'stockroom.rateoff';
// Songs were renumbered on 16 Dec 2026 when each block got its sixth song (old n, blocks of five, → blocks of six). Thumbs given
// before then (no stockroom.ratev) are moved to the songs' new numbers once.
const RATE_V_KEY = 'stockroom.ratev', RATE_V = '6';
const rateRenum = r => Object.fromEntries(Object.entries(r).map(([k, v]) => {
  const [id, nn] = k.split('/'), n = parseInt(nn, 10);
  return [n >= 1 && n <= 45 ? `${id}/${String(6 * Math.floor((n - 1) / 5) + (n - 1) % 5 + 1).padStart(2, '0')}` : k, v];
}));
const RATE = (() => { try { let r = JSON.parse(store.get(RATE_KEY) || '{}');
  if (store.get(RATE_V_KEY) !== RATE_V) { r = rateRenum(r); store.set(RATE_KEY, JSON.stringify(r)); store.set(RATE_V_KEY, RATE_V); } return Object.fromEntries(Object.entries(r).filter(([k, v]) => SONGS.includes(k) && (v === 1 || v === -1))); } catch (e) { return {}; } })();
const rateOf = k => RATE[k] === 1 ? 'up' : RATE[k] === -1 ? 'down' : 'none';
const RATE_OFF = new Set(store.get(RATE_OFF_KEY) === null ? ['down'] : store.get(RATE_OFF_KEY).split(',').filter(id => RATES.some(t => t[0] === id)));
if (RATE_OFF.size >= RATES.length) RATE_OFF.clear();
// the Media Player: open, and held (paused by its ⏯ or the phone's controls)
const MPL = { open: false, hold: false };
// the music's own volume in the Media Player (its Mix), kept apart from the game's Music (stockroom.vmusp, 5 to start)
let MUSVP = volRead('stockroom.vmusp', VOL_DEF);
const songOnBut = k => !MUS_OFF.has(listOf(k)) && !TEMPO_OFF.has(tempoOf(k));
const songOn = k => songOnBut(k) && !RATE_OFF.has(rateOf(k));
// the songs that may play: by playlist, tempo and rating; with none rated that way, the ratings are let be
const songsOn = () => { const s = SONGS.filter(songOn); return s.length ? s : SONGS.filter(songOnBut); };
const songIn = k => songsOn().includes(k);
// a track's file, by its id: a song's ('muzak/07') or the storm's ('storm/bed')
const musicSrc = id => FILE ? null : `music/${id}.webm`;
// start element a at s seconds (before its metadata is in, the browser keeps it as where to begin; a cue made since wins)
function lpSeek(a, s) {
  a.dataset.cue = s; try { a.currentTime = s; } catch (e) { }
  if (a.readyState < 1) a.addEventListener('loadedmetadata', () => { if (+a.dataset.cue === s && Math.abs(a.currentTime - s) > 1) a.currentTime = s; }, { once: true });
}
// Shuffled: a copy plays one song from its top; MUS_SONG_X before its end the other copy, already loaded with the next
// song, takes over with a crossfade. The bag holds every song not yet heard, so each is heard once before any comes
// again; a new bag leaves out the song just played, so it sits out the whole next time through. The next song is drawn at random from those in the bag within BPM_NEAR of the song
// before's tempo; with none that close, the nearest in tempo. Half and double time count as the same tempo, so a
// 172 BPM song sits beside an 86.
const MUS_SONG_X = 0.5, BPM_NEAR = Math.log2(1.06);
// how far apart two tempos are, in octaves, half and double time folded together (0 to ½)
const bpmGap = (a, b) => { const r = Math.abs(Math.log2(a / b)) % 1; return Math.min(r, 1 - r); };
const musPick = xs => xs[Math.floor(Math.random() * xs.length)];
// the song to follow song `last` from `bag`: any close enough in tempo, else the nearest (no last: any)
function musicNext(bag, last) {
  const b = SONG_BPM[last]; if (!b) return musPick(bag);
  const near = bag.filter(k => bpmGap(SONG_BPM[k], b) <= BPM_NEAR);
  if (near.length) return musPick(near);
  const g = bag.map(k => bpmGap(SONG_BPM[k], b)), lo = Math.min(...g);
  return musPick(bag.filter((k, i) => g[i] === lo));
}
// the music: the next song from the bag, a.dataset.song its id
function musicCue(a) {
  if (!MP.bag.length) { const b = songsOn(), b2 = b.concat(b.filter(k => RATE[k] === 1)); MP.bag = b.length > 1 ? b2.filter(k => k !== MP.last) : b2; }
  const nb = MP.bag.filter(k => k !== MP.last), k = musicNext(nb.length ? nb : MP.bag, MP.last); MP.bag.splice(MP.bag.indexOf(k), 1);
  MP.last = k; a.dataset.song = k; a.src = musicSrc(k); lpSeek(a, 0);
}
// where element a's song hands over to the next
const musicEnd = a => isFinite(a.duration) && a.duration ? a.duration - MUS_SONG_X : Infinity;
// our own pauses, told apart from the phone's
const lpPause = a => { if (!a.paused) { a.ours = true; a.pause(); } };
// a loop player: src(), its file (the music's cue(a) loads each song's); vol, each copy's gain at full; fade, its
// fade-in in s; bus(), the gain it goes into; on(), whether it should play; cue(a), where a copy starts; with end(a)
// (the music, the storm's bed) it plays piece by piece: at end(a) the other copy, cued already, takes over (lpNext) over
// x s (MUS_SONG_X if none); without, it loops the whole file (lpCross); tick(a), if any, runs on each of the playing
// copy's timeupdates
const LP = o => ({ els: [], g: [], cur: 0, cross: false, playing: false, ...o });
// a copy's gain at full: vol, or vol(a) for the music (its song's own)
const lpVol = (P, a) => typeof P.vol === 'function' ? P.vol(a) : P.vol;
const lpCurve = (P, up, a) => { const v = lpVol(P, a), c = new Float32Array(32); for (let i = 0; i < 32; i++) { const u = i / 31; c[i] = v * (up ? Math.sin(u * Math.PI / 2) : Math.cos(u * Math.PI / 2)); } return c; };
function lpInit(P) {
  if (P.els.length || !AC || !P.bus()) return;
  for (let i = 0; i < 2; i++) {
    const a = new Audio(); a.preload = i ? 'none' : 'auto'; if (!P.end) a.src = P.src(); a.dataset.t = P.track();
    const g = AC.createGain(); g.gain.value = 0;
    try { AC.createMediaElementSource(a).connect(g).connect(P.bus()); } catch (e) { return; }
    a.addEventListener('timeupdate', () => { if (i === P.cur) lpTick(P); });
    a.addEventListener('ended', () => { if (i === P.cur && !P.cross) (P.end ? lpNext(P) : lpCross(P)); });
    // paused by the phone (another app's sound, the media notification): the next tap or return starts it again
    a.addEventListener('pause', () => { if (a.ours) { a.ours = false; return; } if (i === P.cur && !P.cross && P.playing) P.playing = false; });
    // a copy that fails to load is loaded afresh at a new spot (the one playing carries on there)
    a.addEventListener('error', () => { const was = i === P.cur && P.playing; if (i === P.cur) P.playing = false; if (!P.end) a.src = P.src(); P.cue(a); if (was) lpKick(P); });
    P.els.push(a); P.g.push(g);
  }
  P.cue(P.els[P.cur]); if (P.end) { P.els[1 - P.cur].preload = 'auto'; P.cue(P.els[1 - P.cur]); }
  if (P === MP) musRate();
}
// the first tap, and every tap after: start it if it should be playing and isn't
function lpKick(P) {
  if (!P.on() || !P.src() || (document.hidden && !MPL.open) || P.playing) return;
  ensureAudio(); if (!AC || !MUSG) return; lpInit(P); if (!P.els.length) return;
  // the fade-in starts once sound does (a far-off spot can take a moment to fetch)
  let done = false;
  const a = P.els[P.cur], g = P.g[P.cur].gain, fade = () => { if (done || !P.playing || P.els[P.cur] !== a) return; done = true; const t = AC.currentTime; g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(lpVol(P, a), t + P.fade); };
  if (a.readyState >= 3) fade(); else { g.cancelScheduledValues(AC.currentTime); g.setValueAtTime(g.value, AC.currentTime); a.addEventListener('playing', fade, { once: true }); a.addEventListener('timeupdate', fade, { once: true }); }
  P.playing = true; const p = a.play(); if (p && p.catch) p.catch(() => { if (a.paused) P.playing = false; });
  if (P === MP) musNow();
}
function lpStop(P) {
  P.playing = false; P.cross = false;
  P.els.forEach((a, i) => { lpPause(a); const g = P.g[i].gain; if (AC) { g.cancelScheduledValues(AC.currentTime); g.setValueAtTime(0, AC.currentTime); } });
}
// MUS_X seconds before the end: the other starts from the top and they cross over
function lpTick(P) {
  const a = P.els[P.cur]; if (!P.playing || P.cross || !isFinite(a.duration) || !a.duration) return;
  if (P.tick) P.tick(a);
  if (P.end) { if (a.currentTime >= P.end(a)) lpNext(P); } else if (a.currentTime >= a.duration - MUS_X) lpCross(P);
}
// the next song: the other copy, already at its song's start, comes in over MUS_SONG_X (or the player's x); the one that played is then
// paused and cued to the song after
function lpNext(P) {
  if (!AC || P.cross) return;
  const i = P.cur, j = 1 - i, out = P.els[i], inn = P.els[j], t = AC.currentTime, d = P.x || MUS_SONG_X;
  P.cross = true; if (inn.dataset.t !== out.dataset.t || inn.dataset.song === undefined) P.cue(inn);
  const p = inn.play(); if (p && p.catch) p.catch(() => {});
  const gi = P.g[j].gain, go = P.g[i].gain;
  gi.cancelScheduledValues(t); go.cancelScheduledValues(t);
  gi.setValueCurveAtTime(lpCurve(P, true, inn), t, d); go.setValueCurveAtTime(lpCurve(P, false, out), t, d);
  P.cur = j; if (P === MP) musNow();
  setTimeout(() => { lpPause(out); P.cross = false; out.preload = 'auto'; P.cue(out); }, d * 1000 + 300);
}
function lpCross(P) {
  if (!AC || P.cross) return;
  const i = P.cur, j = 1 - i, out = P.els[i], inn = P.els[j], t = AC.currentTime, left = isFinite(out.duration) ? Math.max(0.5, out.duration - out.currentTime) : MUS_X, d = Math.min(MUS_X, left);
  P.cross = true; inn.preload = 'auto'; inn.currentTime = 0;
  const p = inn.play(); if (p && p.catch) p.catch(() => {});
  const gi = P.g[j].gain, go = P.g[i].gain;
  gi.cancelScheduledValues(t); go.cancelScheduledValues(t);
  gi.setValueCurveAtTime(lpCurve(P, true, inn), t, d); go.setValueCurveAtTime(lpCurve(P, false, out), t, d);
  P.cur = j;
  setTimeout(() => { lpPause(out); P.cross = false; }, d * 1000 + 300);
}
const MP = LP({ src: () => SONGS.length ? musicSrc(SONGS[0]) : null, track: () => 'music', vol: a => MUS_VOL * songGain(a), fade: 1.5, bus: () => MUSI, on: () => !MPL.hold && !radioHas() && (MPL.open ? MUSVP > 0 : MUSV > 0), cue: a => musicCue(a), end: a => musicEnd(a), bag: [], last: -1, hist: [] });
const musicKick = () => lpKick(MP), musicStop = () => lpStop(MP);
// the songs' speed under the soundscape: Vapor plays them slower and lower, pitch and all (the shuffle's tempos all move
// together, so it still pairs them)
function musRate() { const r = scapeOf(SCAPE).rate || 1; MP.els.forEach(a => { a.preservesPitch = a.mozPreservesPitch = a.webkitPreservesPitch = r === 1; a.defaultPlaybackRate = a.playbackRate = r; }); }
// a playlist on or off (false, and nothing changed, for the last one on): the bag starts afresh, the waiting copy takes
// its song from it, and a song playing that's now off hands over to the next at once
function setPlaylist(id, on) {
  if (!on && PLAYLISTS.every(p => p.id === id || MUS_OFF.has(p.id))) return false;
  if (on) MUS_OFF.delete(id); else MUS_OFF.add(id);
  store.set(MUS_OFF_KEY, [...MUS_OFF].join(','));
  musReshuffle(); return true;
}
// a song's thumb: 1 liked, −1 disliked, 0 neither; a song playing that's now off hands over at once
function setRating(k, v) {
  if (v) RATE[k] = v; else delete RATE[k];
  store.set(RATE_KEY, JSON.stringify(RATE)); musReshuffle();
}
// a rating on or off in Rated, the same way as a tempo
function setRated(id, on) {
  if (!on && RATES.every(t => t[0] === id || RATE_OFF.has(t[0]))) return false;
  if (on) RATE_OFF.delete(id); else RATE_OFF.add(id);
  store.set(RATE_OFF_KEY, [...RATE_OFF].join(','));
  musReshuffle(); return true;
}
// a tempo on or off, the same way (false, and nothing changed, for the last one on)
function setTempo(id, on) {
  if (!on && TEMPOS.every(t => t[0] === id || TEMPO_OFF.has(t[0]))) return false;
  if (on) TEMPO_OFF.delete(id); else TEMPO_OFF.add(id);
  store.set(TEMPO_OFF_KEY, [...TEMPO_OFF].join(','));
  musReshuffle(); return true;
}
// what the shuffle draws from changed: a new bag, the waiting copy re-cued, a song now off handed over at once
function musReshuffle() {
  MP.bag = [];
  if (!MP.els.length || MP.cross) return;
  const cur = MP.els[MP.cur];
  musicCue(MP.els[1 - MP.cur]);
  if (!songIn(cur.dataset.song)) { if (MP.playing) lpNext(MP); else musicCue(cur); }
}
// the Music volume: 0 stops it; up from 0 starts it again (with the fade-in)
function setMusicVol(n) { const was = MUSV; MUSV = n; store.set('stockroom.vmus', String(n)); volGain(MUSG, n); if (!n) musicStop(); else if (!was) musicKick(); }

// ---------- the storm ----------
// Storm (☰ → Options), the ambience: a rain bed and a pool of thunder claps from two field recordings (data/storm.js,
// made by tools/storm.py), shuffled so it never repeats. Its mood (stormMood, 0 calm to 1 wild) drifts on two slow waves,
// 7 and 17 min long, from random starting points drawn when it first plays.
// - The bed (music/storm/bed.webm, its stretches quietest rain to heaviest) is a loop player whose copies take turns:
//   one plays STORM_HOP s from a spot, then the other takes over from a new spot over STORM_X s. The spot follows the
//   mood, so the rain is heavier when it's wild.
// - The claps (music/storm/thunder.webm, a second of silence between them): drawn from a bag (each heard before any
//   comes again), the gaps between them drawn around STORM_GAP (110 s calm, 30 s wild; never under STORM_GAP_MIN). Each
//   comes at a random distance, nearer when it's wild: far ones 12 dB down and dulled to 700 Hz, near ones at full,
//   bright to 8 kHz and off to one side; each at a speed from STORM_RATE (pitch and all). Two <audio> copies of the file
//   play them (a clap that comes while both are busy is skipped). The bed's own clock (timeupdate) sets them off, so
//   they stop with it.
// AMB_VOL: the bed's gain at full, so that at 5 the storm plays about as loud as the music at 5: MUS_VOL ×
// 10^((−28.9 − its LUFS) / 20). A phone that had a Rain volume keeps it for Storm.
const AMBS = [['storm', 'Storm']], STORM_FILES = ['storm/bed', 'storm/thunder'], AMB_FADE = 4;
const AMB_VOL = { storm: Math.round(MUS_VOL * 10 ** ((-28.9 - STORM.lufs) / 20) * 1e4) / 1e4 };
const STORM_HOP = [50, 110], STORM_X = 8, STORM_GAP = [110, 30], STORM_GAP_MIN = 12, STORM_RATE = [0.82, 1.06];
const rndIn = (a, b) => a + Math.random() * (b - a);
let STORM_PH = null;
function stormMood(t = performance.now() / 1000) {
  if (!STORM_PH) STORM_PH = [rndIn(0, 2 * Math.PI), rndIn(0, 2 * Math.PI)];
  return Math.min(1, Math.max(0, 0.5 + 0.3 * Math.sin(2 * Math.PI * t / 420 + STORM_PH[0]) + 0.25 * Math.sin(2 * Math.PI * t / 1020 + STORM_PH[1])));
}
// a bed copy's next spot, and where it hands over (a.dataset.until)
function stormCue(a) {
  const B = STORM.bed, at = Math.round(Math.min(B - 125, Math.max(0, stormMood() * (B - 130) + rndIn(-40, 40))));
  const src = musicSrc(STORM_FILES[0]); if (a.dataset.src !== src || a.error) { a.dataset.src = src; a.src = src; }
  a.dataset.song = 'storm'; a.dataset.until = at + rndIn(...STORM_HOP); lpSeek(a, at);
}
const AMBV = { storm: volReadF('stockroom.vstorm', volReadF('stockroom.vrain', 0)) }, AMBG = {}, AP = {};
AMBS.forEach(([id]) => {
  AP[id] = LP({ src: () => musicSrc(STORM_FILES[0]), track: () => id, vol: AMB_VOL[id], fade: AMB_FADE, x: STORM_X, on: () => AMBV[id] > 0 && !MPL.hold && !radioHas(),
    bus: () => { if (!AMBG[id] && AC) { AMBG[id] = AC.createGain(); AMBG[id].gain.value = volLevel(AMBG[id], AMBV[id]); AMBG[id].connect(AC.destination); } return AMBG[id]; },
    cue: stormCue, end: a => +a.dataset.until, tick: stormTick });
});
// the claps' two copies: each through its gain (the distance), a low-pass (the dulling) and a panner
const THN = { els: [], g: [], f: [], p: [], from: [], end: [], in: [], bag: [], last: -1, next: 0, seen: 0 };
function thunderInit() {
  if (THN.els.length || !AC || !AMBG.storm) return;
  for (let i = 0; i < 2; i++) {
    const a = new Audio(); a.preload = 'auto'; a.src = musicSrc(STORM_FILES[1]);
    const g = AC.createGain(), f = AC.createBiquadFilter(), pn = AC.createStereoPanner(); g.gain.value = 0; f.type = 'lowpass'; f.Q.value = BUTTER_Q;
    try { AC.createMediaElementSource(a).connect(g).connect(f).connect(pn).connect(AMBG.storm); } catch (e) { THN.els = []; return; }
    // (a copy reused reports where its last clap left off until the seek lands, so it counts only once inside its clap)
    a.addEventListener('timeupdate', () => { const t = a.currentTime; if (a.paused || a.seeking) return; if (t >= THN.from[i] && t < THN.end[i]) THN.in[i] = true; else if (THN.in[i] && t >= THN.end[i]) thunderHush(i, 0.3); });
    THN.els.push(a); THN.g.push(g); THN.f.push(f); THN.p.push(pn); THN.from.push(0); THN.end.push(0); THN.in.push(false);
  }
}
// a clap faded out over d s, then paused
function thunderHush(i, d) {
  const a = THN.els[i]; if (a.hushing || a.paused) return; a.hushing = true;
  if (AC) { const g = THN.g[i].gain, t = AC.currentTime; g.cancelScheduledValues(t); g.setValueAtTime(g.value, t); g.linearRampToValueAtTime(0, t + d); }
  setTimeout(() => { a.hushing = false; lpPause(a); }, d * 1000 + 50);
}
const thunderStop = () => THN.els.forEach((a, i) => thunderHush(i, 0.3));
// the next clap: from the bag, at a random distance and speed
function stormClap() {
  thunderInit(); const i = THN.els.findIndex(a => a.paused && !a.hushing); if (i < 0) return false;
  if (!THN.bag.length) THN.bag = STORM.claps.map((c, k) => k).filter(k => k !== THN.last || STORM.claps.length < 2);
  const k = THN.bag.splice(Math.floor(Math.random() * THN.bag.length), 1)[0], [s, d] = STORM.claps[k]; THN.last = k;
  const a = THN.els[i], near = Math.random() ** (2.5 - 2 * stormMood()), r = rndIn(...STORM_RATE), t = AC.currentTime;
  a.preservesPitch = a.mozPreservesPitch = a.webkitPreservesPitch = false; a.defaultPlaybackRate = a.playbackRate = r;
  THN.f[i].frequency.setValueAtTime(700 * (8000 / 700) ** near, t); THN.p[i].pan.setValueAtTime(rndIn(-0.5, 0.5) * near, t);
  const g = THN.g[i].gain; g.cancelScheduledValues(t); g.setValueAtTime(AMB_VOL.storm * STORM.clapGain * 10 ** (-12 * (1 - near) / 20), t);
  THN.from[i] = s; THN.end[i] = s + d; THN.in[i] = false; lpSeek(a, s); const p = a.play(); if (p && p.catch) p.catch(() => {});
  return true;
}
// each tick of the bed: a clap when one's due, and the time to the next (after a pause, the first a little way in)
function stormTick() {
  const now = performance.now() / 1000;
  if (now - THN.seen > 3) THN.next = Math.max(THN.next, now + rndIn(4, 15));
  THN.seen = now; if (now < THN.next) return;
  if (!stormClap()) { THN.next = now + 3; return; }
  const m = stormMood(now), mean = STORM_GAP[0] + (STORM_GAP[1] - STORM_GAP[0]) * m;
  THN.next = now + Math.max(STORM_GAP_MIN, -mean * Math.log(1 - Math.random()));
}
// the storm's volume: 0 stops it; up from 0 it fades in at a new spot
function setAmbVol(id, n) {
  const was = AMBV[id], P = AP[id]; AMBV[id] = n; store.set('stockroom.v' + id, String(n)); volGain(AMBG[id], n);
  if (!n) { lpStop(P); thunderStop(); } else if (!was) { if (P.els.length) P.cue(P.els[P.cur]); lpKick(P); }
}

// ---------- the noise ----------
// Noise (☰ → Options): warm noise, each ear its own loop (core/room.js's noiseLoop, made in the worker once a context:
// NZ_SECS long, lengths that never line up, so the two ears' pattern doesn't come round in step), played on native
// nodes, through a high-pass at 20 Hz and the music's low-pass at MUS_TOP, into its own volume. It starts with an
// AMB_FADE s fade-in; at 0, or with the page out of sight, its players stop and are let go (at 0 the loops too).
// NOISE_VOL: its gain at full, so that at 5 it's about as loud as the music at 5 (tools/noise-fit.py: the noise's
// loudness, −38.45 LUFS). NZ_R: the loops' seeds, from the clock, so the noise draws nothing from Math.random.
const NOISE_VOL = 0.5403, NZ_SECS = [19.7, 23.3], NZ_R = rng((Date.now() ^ 0x5bd1e995) >>> 0);
const NZ = { on: false, node: null, g: null, src: null, bus: null, bufs: null, loading: null };
let NOISEV = volReadF('stockroom.vnoise', 0);
// the two ears' loops in context ctx (a promise of two one-ear buffers)
function noiseBufs(ctx) {
  const fs = ctx.sampleRate, seeds = NZ_SECS.map(() => (NZ_R() * 4294967295) >>> 0 || 1);
  return Promise.all(NZ_SECS.map((t, i) => audioJob('noise', [fs, t, seeds[i]]))).then(L => L.map(([a]) => { const b = ctx.createBuffer(1, a.length, fs); b.copyToChannel(a, 0); return b; }));
}
// the noise playing from bufs in ctx into dest: each ear's loop into its side, then its fade (from 0 to vol)
function noisePlay(ctx, bufs, dest, fade = AMB_FADE, vol = NOISE_VOL) {
  const m = ctx.createChannelMerger(2), g = ctx.createGain(), t = ctx.currentTime;
  const src = bufs.map((b, i) => { const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(m, 0, i); s.start(t); return s; });
  g.gain.setValueAtTime(fade ? 0 : vol, t); if (fade) g.gain.linearRampToValueAtTime(vol, t + fade); m.connect(g).connect(dest);
  return { node: m, g, src };
}
function noiseKick() {
  if (!NOISEV || NZ.on || MPL.hold || radioHas() || (document.hidden && !MPL.open)) return;
  ensureAudio(); if (!AC) return;
  if (!NZ.bus) {
    NZ.bus = AC.createGain(); NZ.bus.gain.value = volLevel(NZ.bus, NOISEV);
    const hp = AC.createBiquadFilter(), lp = AC.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 20; lp.type = 'lowpass'; lp.frequency.value = MUS_TOP;
    hp.Q.value = lp.Q.value = BUTTER_Q; hp.connect(lp).connect(NZ.bus).connect(AC.destination); NZ.in = hp;
  }
  NZ.on = true;
  const go = bufs => { if (!NZ.on || NZ.node) return; NZ.bufs = bufs; Object.assign(NZ, noisePlay(AC, bufs, NZ.in)); };
  if (NZ.bufs) go(NZ.bufs);
  else (NZ.loading || (NZ.loading = noiseBufs(AC))).then(b => { NZ.loading = null; if (NOISEV) go(b); }).catch(() => { NZ.loading = null; NZ.on = false; });
}
function noiseStop() {
  NZ.on = false; const n = NZ.node, g = NZ.g, src = NZ.src; if (!n) return; NZ.node = NZ.g = NZ.src = null;
  const t = AC.currentTime; g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 0.3);
  src.forEach(s => s.stop(t + 0.35)); setTimeout(() => { n.disconnect(); g.disconnect(); }, 400);
}
// the noise's volume: 0 stops it; up from 0 it fades in
function setNoiseVol(n) { const was = NOISEV; NOISEV = n; store.set('stockroom.vnoise', String(n)); volGain(NZ.bus, n); if (!n) { noiseStop(); NZ.bufs = null; } else if (!was) noiseKick(); }
const ALL_LP = () => [MP, ...Object.values(AP)];
// whether any music or ambience is playing (the sound stays awake for it)
const lpBusy = () => ALL_LP().some(P => P.playing) || NZ.on;
document.addEventListener('pointerdown', () => { ALL_LP().forEach(lpKick); noiseKick(); }, true);
// the Media Player open, the sound plays on out of sight (the phone's lock screen and Bluetooth controls run it)
document.addEventListener('visibilitychange', () => {
  if (MPL.open) return;
  ALL_LP().forEach(P => { if (!P.els.length) return; if (document.hidden) { if (P.playing) { P.els.forEach(lpPause); P.playing = false; } } else lpKick(P); });
  if (document.hidden) { thunderStop(); noiseStop(); } else noiseKick();
});
