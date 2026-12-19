// ---------- sound ----------
// Volumes 0–10 for the sound effects and the music, 5 to start, 0 off; each goes through a gain of level ÷ 5 × its
// base, so 10 is twice the middle. Kept per phone: stockroom.vsfx, stockroom.vmus.
const VOL_DEF = 5, VOL_MAX = 10, SFX_BASE = 0.6, MUS_BASE = 2;
// The music plays through a soundscape (data/scapes.js), then its volume (MUSG), then a gentle low-pass (12 dB an
// octave, −3 dB at MUS_TOP Hz) that softens its top end under every soundscape (MUSF).
const MUS_TOP = 9000, BUTTER_Q = 20 * Math.log10(Math.SQRT1_2); // the Butterworth Q, which Web Audio takes in dB
// The tape's warble (core/room.js): the delay's length swings by these sines, each [rate Hz, share of the swing,
// phase], at the soundscape's wow (the first four, under 1.5 Hz) and flutter (the last three, near 10 Hz): rates that
// never line up, so the drift never repeats in a way you'd hear. WARBLE_BASE: the delay it swings about.
const WARBLE_BASE = 0.006;
const WARBLE = [[[0.23, 0.35, 0.4], [0.47, 0.3, 2.1], [0.83, 0.2, 4.0], [1.37, 0.15, 5.3]], [[7.1, 0.5, 1.2], [9.8, 0.3, 3.3], [12.3, 0.2, 0.7]]];
// ☰ → Options → Soundscape (kept per phone, Mall to start). SCAPE_LEVEL: a song's level in the game ÷ its file level
// (its own gain, about 0.2, × MUS_VOL, 0.18): the drive works on the song at its file level.
const SCAPE_DEF = 'mall', SCAPE_LEVEL = 0.036;
const scapeOf = id => SCAPES.find(s => s.id === id);
let SCAPE = (v => scapeOf(v) ? v : SCAPE_DEF)(store.get('stockroom.scape'));
const volRead = (k, d = VOL_DEF) => { const v = store.get(k), n = parseInt(v, 10); return String(n) === v && n >= 0 && n <= VOL_MAX ? n : d; };
// Storm, ATC and Noise step by halves below VOL_FINE (0, ½, 1, 1½ … 3, then 4 … 10): their low end is where they live
const VOL_FINE = 3;
const volOK = n => n >= 0 && n <= VOL_MAX && (Number.isInteger(n) || (n < VOL_FINE && Number.isInteger(n * 2)));
const volReadF = (k, d) => { const v = store.get(k), n = parseFloat(v); return v !== null && String(n) === v && volOK(n) ? n : d; };
const volStep = (v, up) => up ? v + (v < VOL_FINE ? 0.5 : 1) : v - (v <= VOL_FINE ? 0.5 : 1);
// MUSI: the music's bus, into the soundscape's chain; MUSO: out of every chain, into the volume; SCAPE_N: the chains
// built so far, by soundscape; SCAPE_AT: the one the music goes through now ('' straight to MUSO, null not yet routed)
let MUSI = null, MUSO = null, SCAPE_N = {}, SCAPE_AT = null;
let AC = null, SC = null, SFXG = null, MUSG = null, MUSF = null, SNDV = volRead('stockroom.vsfx'), MUSV = volRead('stockroom.vmus');
// the sound effects on SFX_BASE; the music and the ambience (view/music.js) on MUS_BASE
const volLevel = (g, n) => n / VOL_DEF * (g === SFXG ? SFX_BASE : MUS_BASE);
const volGain = (g, n) => { if (g) { g.gain.cancelScheduledValues(g.context.currentTime); g.gain.value = volLevel(g, n); } };

// Two contexts, made at the first touch (phones play sound only after one): SC for the sound effects, asking for the
// shortest delay the phone allows; AC for the music, Storm, ATC, the PA and Noise, asking for the roomier buffers made for
// playback, which are kinder to the battery. Everything in both is native nodes, never an AudioWorklet (core/room.js
// says why). Each runs only while it has something to play: suspended AUDIO_QUIET s after its last sound ends (AC: with
// no music or ambience playing), and while the page is out of sight (AC plays on while the Media Player is open). A
// touch starts them again before their sound is due.
const AUDIO_QUIET = 2;
let sndEnd = 0, sfxEnd = 0; // AC's time its last sound (the radio's) ends; SC's, the effects'
const newCtx = hint => { try { const A = window.AudioContext || window.webkitAudioContext; try { return new A({ latencyHint: hint }); } catch (e) { return new A(); } } catch (e) { return null; } };
function ensureAudio() {
  if (!SC) SC = newCtx('interactive');
  if (!AC) AC = newCtx('playback');
  if (SC && !SFXG) { SFXG = SC.createGain(); SFXG.gain.value = volLevel(SFXG, SNDV); SFXG.connect(SC.destination); }
  if (AC && !MUSG) { MUSG = AC.createGain(); MUSG.gain.value = volLevel(MUSG, MUSV);
    MUSF = AC.createBiquadFilter(); MUSF.type = 'lowpass'; MUSF.frequency.value = MUS_TOP; MUSF.Q.value = BUTTER_Q;
    MUSI = AC.createGain(); MUSO = AC.createGain(); MUSO.connect(MUSG).connect(MUSF).connect(AC.destination);
    scapeRoute(); }
  audioOn();
}
// the music into the chosen soundscape's chain, built the first time; until its room sounds, the music stays where it
// was (straight through, at the start); a chain left behind rings out and rests
function scapeRoute() {
  if (!MUSI) return;
  const id = SCAPE, C = SCAPE_N[id] || (SCAPE_N[id] = scapeChain(scapeOf(id)));
  if (!C.ok) { if (SCAPE_AT === null) { MUSI.connect(MUSO); SCAPE_AT = ''; } C.ready.then(() => { if (SCAPE === id) scapeRoute(); }); return; }
  if (SCAPE_AT === id) return;
  MUSI.disconnect(); MUSI.connect(C.input); SCAPE_AT = id;
}
// tanh(d·x) / tanh(d) over x from −2 to 2 (the input is halved on its way in, so peaks past full scale still bend)
const driveCurve = d => Float32Array.from({ length: 4097 }, (_, i) => Math.tanh(d * (i / 1024 - 2)) / Math.tanh(d));
// a soundscape's chain in context ctx: its stages in order, then straight on and into its room, both through its own
// gain to dest (MUSO). { input, out, ready: a promise kept once its room sounds, ok once it has }
function scapeChain(S, ctx = AC, dest = MUSO) {
  const g = (v = 1) => { const n = ctx.createGain(); n.gain.value = v; return n; };
  const out = g(S.gain), input = g(); let at = input;
  const to = n => { at.connect(n); at = n; };
  const filt = (type, f, q, db) => { const n = ctx.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; if (db) n.gain.value = db; return n; };
  for (const [k, a, b, c] of S.chain) {
    if (k === 'mono') {
      // each ear: 1 − a/2 of itself and a/2 of the other (a of it from the middle)
      const sp = ctx.createChannelSplitter(2), mg = ctx.createChannelMerger(2);
      at.connect(sp); [[0, 0, 1 - a / 2], [1, 0, a / 2], [0, 1, a / 2], [1, 1, 1 - a / 2]].forEach(([i, o, v]) => sp.connect(g(v), i).connect(mg, 0, o)); at = mg;
    } else if (k === 'hp' || k === 'lp') to(filt(k === 'hp' ? 'highpass' : 'lowpass', a, BUTTER_Q));
    else if (k === 'peak') to(filt('peaking', a, c, b));
    else if (k === 'drive') { to(g(1 / (2 * SCAPE_LEVEL))); const w = ctx.createWaveShaper(); w.curve = driveCurve(a); to(w); to(g(SCAPE_LEVEL)); }
    else if (k === 'tape') { const t = tapeNode(ctx, a, b, c || null); at.connect(t.input); at = t.out; }
  }
  at.connect(out);
  const room = S.room ? roomNodeOf(ctx, S) : null, C = { input, out, ok: !room, ready: room ? room.ready : Promise.resolve() };
  if (room) { at.connect(room).connect(g(10 ** (S.roomDb / 20))).connect(out); C.ready.then(() => { C.ok = true; }); }
  out.connect(dest);
  return C;
}
// a soundscape picked in Options: the music goes through it at once, at its speed
function setScape(id) { if (!scapeOf(id)) return; SCAPE = id; store.set('stockroom.scape', id); scapeRoute(); musRate(); }
const audioOn = () => { if (document.hidden) return; [SC, AC].forEach(c => { if (c && c.state === 'suspended') c.resume().catch(() => { }); }); };
// seconds until each context can be suspended (Infinity while it has to run), and the sooner of the two
const sfxQuietIn = () => !SC || SC.state !== 'running' ? Infinity : Math.max(0, sfxEnd + AUDIO_QUIET - SC.currentTime);
const musQuietIn = () => !AC || AC.state !== 'running' || lpBusy() ? Infinity : Math.max(0, sndEnd + AUDIO_QUIET - AC.currentTime);
const audioQuietIn = () => Math.min(sfxQuietIn(), musQuietIn());
function audioIdle() { if (sfxQuietIn() <= 0) SC.suspend().catch(() => { }); if (musQuietIn() <= 0) AC.suspend().catch(() => { }); }
function setSfxVol(n) { SNDV = n; store.set('stockroom.vsfx', String(n)); volGain(SFXG, n); }
document.addEventListener('visibilitychange', () => { if (!document.hidden) return; if (SC) SC.suspend().catch(() => { }); if (AC && !MPL.open) AC.suspend().catch(() => { }); });
addEventListener('pointerdown', audioOn, true);
function beep(f, d = 0.08, type = 'sine', v = 0.07, slide = 0, delay = 0) {
  if (!SNDV || !SC || !SFXG) return;
  audioOn();
  const t = SC.currentTime + delay, o = SC.createOscillator(), g = SC.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); if (slide) o.frequency.exponentialRampToValueAtTime(f * slide, t + d);
  g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d); o.connect(g).connect(SFXG); o.start(t); o.stop(t + d + 0.02);
  sfxEnd = Math.max(sfxEnd, t + d + 0.02);
}
// one muted put-down sound for every put-down (floor, piles, racks), as loud as the pick-up
// (both in the key of the song playing: rules/tidy.js's keyStep)
const sPick = () => { beep(keyStep(2 + G.hand.length), 0.07, 'triangle', 0.07, 1.5); }, sDrop = () => { beep(keyStep(3), 0.08, 'triangle', 0.08, 0.7); },
  sErr = () => beep(140, 0.14, 'square', 0.04), sTick = () => beep(900, 0.03, 'sine', 0.03),
  sGive = n => { for (let i = 0; i < n; i++) beep(700 + i * 90, 0.08, 'sine', 0.06, 1.3, i * 0.07); },
  sChime = () => { const r = keyRoot(); beep(keyStep(5, r), 0.15, 'sine', 0.07); beep(keyStep(7, r), 0.15, 'sine', 0.07, 1, 0.09); beep(keyStep(10, r), 0.25, 'sine', 0.06, 1, 0.18); },
  // a big level: a rising arpeggio and a held chord
  sFanfare = () => { [523, 659, 784, 1046].forEach((f, i) => beep(f, 0.14, 'triangle', 0.07, 1, i * 0.1)); beep(1318, 0.5, 'sine', 0.05, 1, 0.42); beep(1046, 0.6, 'sine', 0.05, 1, 0.42); },
  sBell = () => { beep(1046, 0.5, 'sine', 0.06); beep(1568, 0.4, 'sine', 0.04, 1, 0.02); },
  sThud = () => { beep(90, 0.25, 'sine', 0.12, 0.5); beep(60, 0.3, 'triangle', 0.08, 0.6, 0.05); };
// the clearance rack sells; a till; the store's drawer (a wooden slide, lower going out, higher coming back)
const sRackSold = () => { beep(1175, 0.05, 'triangle', 0.025); beep(1568, 0.07, 'sine', 0.02, 1, 0.05); };
const sKaching = () => { beep(1568, 0.06, 'triangle', 0.06); beep(2093, 0.16, 'sine', 0.06, 1, 0.07); beep(1046, 0.12, 'sine', 0.04, 1, 0.07); };
