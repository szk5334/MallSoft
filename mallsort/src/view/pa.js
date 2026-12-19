// ---------- the PA: the store's announcements ----------
// ☰ → Options → PA plays the store's overhead announcements (data/pa.js) now and then, behind the music or alone. Each
// clip (music/pa/<nnn>.webm) is clean speech; it's put through the store's paging system here, afresh each
// time it plays, so the rhythm of a voice comes through and the words don't:
// - the pre-announce chime, a ding-dong, always the same (the paging interface's);
// - a live page is a phone call: the talker's handset (their level, the store behind them, now and then feedback from
//   a ceiling speaker nearby), the 8 kHz phone line with its μ-law grit and hiss, 300–3400 Hz, and the hang-up's clunk
//   as the line drops; a recorded message skips the phone (150 Hz–7 kHz);
// - the paging limiter, which brings the line's noise up between words, and the amplifier's hum;
// - the ceiling speakers within earshot (3 to 5, a 70V grid), each at its own distance, so its own delay, level, tap,
//   cone and side;
// - the store's room, far stronger than the speakers themselves.
// The chime, the room and the next announcement's clip are made ahead of time (view/warm.js); everything else is
// made for the announcement and let go after it: nothing runs between announcements.
const PA_FIRST = [30, 90], PA_WAIT = [120, 300], PA_SOON = 0.6, PA_TO = -30, PA_VOL = MUS_VOL * 10 ** ((PA_TO - PA_LUFS) / 20);
const PA_PHONE = 8000, PA_REC_SR = 24000, PA_MU = 255;
let PA_FEED = 1 / 15; // the chance a live page feeds back (tools/pa/sample.py sets it for a sample)
// the store: its ceiling above the ears (m) and the speakers' spacing as a share of it; the room's ring (s) in the
// lows and the highs, the speakers' own sound under it, and the line's hum (60 Hz and its harmonics)
const PA_CEIL = [4, 6.5], PA_SPACE = [2, 2.5], PA_RT = [1.9, 0.8], PA_DRY = [0.18, 0.4], PA_HUM = 0.0025, PA_HUM_H = [0, 1, 0.55, 0.3, 0.12, 0.06];
// the chime, the same every time: a ding-dong, two struck tones [Hz, s from its start, loudness], each a soft mallet's
// partials [× Hz, loudness, decay s] dying away; a talker starts once it has rung PA_CHIME_TALK s
const PA_CHIME = [[659.26, 0, 0.5], [523.25, 0.55, 0.5]], PA_CHIME_TALK = 1.45;
const PA_PARTIALS = [[1, 1, 1.15], [2, 0.22, 0.5], [3.94, 0.06, 0.18], [5.4, 0.025, 0.09]];
const paCaches = new WeakMap();
const paCache = ctx => paCaches.get(ctx) || (paCaches.set(ctx, {}), paCaches.get(ctx));
// the chime at ctx's rate, made once
function paChime(ctx) {
  const C = paCache(ctx); if (C.chime) return C.chime;
  const sr = ctx.sampleRate, len = Math.ceil((PA_CHIME[PA_CHIME.length - 1][1] + 2.4) * sr), b = ctx.createBuffer(1, len, sr), x = b.getChannelData(0);
  for (const [f, at, amp] of PA_CHIME) {
    const i0 = Math.round(at * sr);
    for (const [m, a, tau] of PA_PARTIALS) for (let i = 0; i0 + i < len; i++) {
      const t = i / sr; x[i0 + i] += amp * a * Math.sin(2 * Math.PI * f * m * t) * Math.exp(-t / tau) * Math.min(1, t / 0.004);
    }
  }
  return (C.chime = b);
}
// the store's room at ctx's rate, made once: two ears of noise, a few early reflections, ringing PA_RT[0] s in the
// lows and dying to PA_RT[1] s in the highs; scaled to unit energy, so what comes out is as loud as what goes in. Its
// own seeded draws (PA_ROOM_SEED): the same store every time, and none of the game's chance spent on it.
const PA_ROOM_SEED = 136;
function paRoom(ctx) {
  const C = paCache(ctx); if (C.room) return C.room;
  const sr = ctx.sampleRate, len = Math.round(3.2 * sr), b = ctx.createBuffer(2, len, sr), r = atcRng(rng(PA_ROOM_SEED));
  for (let ch = 0; ch < 2; ch++) {
    const x = b.getChannelData(ch); let lp = 0, e = 0;
    for (let i = Math.round(0.012 * sr); i < len; i++) {
      const t = i / sr, fc = 7000 * Math.pow(1200 / 7000, Math.min(1, t / 2)), a = 1 - Math.exp(-2 * Math.PI * fc / sr);
      lp += a * (r.uni(-1, 1) - lp); x[i] = lp * Math.exp(-6.91 * t / PA_RT[0]) * (1 + 1.5 * Math.exp(-t / 0.08));
    }
    for (let k = 0; k < 8; k++) { const i = Math.round(r.uni(0.008, 0.07) * sr); x[i] += r.uni(-1, 1) * 0.6 * Math.exp(-i / sr / 0.05); }
    for (let i = 0; i < len; i++) e += x[i] * x[i];
    const s = 1 / Math.sqrt(e); for (let i = 0; i < len; i++) x[i] *= s;
  }
  return (C.room = b);
}
// the room's convolver in ctx, made once (setting its buffer is the costly part) and kept, its output into dest
function paConv(ctx, dest) {
  const C = paCache(ctx); if (C.conv) return C.conv;
  const c = ctx.createConvolver(), g = ctx.createGain(); c.normalize = false; c.buffer = paRoom(ctx); g.gain.value = 1.4;
  c.connect(g).connect(dest);
  return (C.conv = c);
}
const muEnc = x => Math.sign(x) * Math.log1p(PA_MU * Math.abs(x)) / Math.log1p(PA_MU);
const muDec = y => Math.sign(y) * (Math.pow(1 + PA_MU, Math.abs(y)) - 1) / PA_MU;
// A live page on the phone line at PA_PHONE: sp, the clean speech at PA_PHONE; g, the random draws. The line opens as
// the chime ends: the store behind the talker and the line's hiss, the talker after a beat, at their own level (a
// loud one overloads the handset), now and then a ceiling speaker feeding back into the handset; a beat after the last
// word, the hang-up's clunk, and the line drops. Through μ-law (8 bits a sample). Returns the line's samples.
function paLine(sp, g) {
  const SR = PA_PHONE, pre = Math.round(g.uni(0.25, 0.9) * SR), post = Math.round(g.uni(0.25, 0.7) * SR), cl = Math.round(0.09 * SR), n = pre + sp.length + post + cl;
  const x = new Float64Array(n); let e = 0;
  for (let i = 0; i < sp.length; i++) e += sp[i] * sp[i];
  const k = 10 ** (g.uni(-27, -13) / 20) / (Math.sqrt(e / sp.length) + 1e-9);
  for (let i = 0; i < sp.length; i++) x[pre + i] = sp[i] * k;
  // the store behind the talker (a soft rumble), and the line's hiss
  const room = 10 ** (g.uni(-50, -40) / 20), hiss = 10 ** (-58 / 20); let lp = 0;
  for (let i = 0; i < n - cl; i++) { lp += 0.06 * (g.uni(-1, 1) - lp); x[i] += lp * room * 4 + g.uni(-1, 1) * hiss; }
  // feedback: a ring that swells while the talker talks, until they turn away from the speaker
  if (g.u() < PA_FEED) {
    const f = g.uni(1100, 2900), s0 = pre + Math.round(sp.length * g.uni(0.2, 0.6)), up = Math.round(g.uni(0.2, 0.5) * SR), hold = Math.round(g.uni(0.2, 0.6) * SR), dn = Math.round(0.08 * SR), A = g.uni(0.5, 0.9);
    for (let i = 0; i < up + hold + dn && s0 + i < n - cl; i++) x[s0 + i] += A * Math.sin(2 * Math.PI * f * i / SR) * (i < up ? (i / up) ** 2 : i < up + hold ? 1 : 1 - (i - up - hold) / dn);
  }
  // the hang-up: a knock and a rattle, then nothing
  const c0 = n - cl;
  for (let i = 0; i < cl; i++) { const t = i / SR; x[c0 + i] = 0.8 * Math.exp(-t / 0.012) * (Math.sin(2 * Math.PI * 140 * t) + 0.6 * g.uni(-1, 1)) + 0.15 * Math.exp(-t / 0.03) * g.uni(-1, 1); }
  for (let i = 0; i < n; i++) x[i] = muDec(Math.round(muEnc(Math.max(-1, Math.min(1, x[i]))) * 127) / 127);
  return { x, pre };
}
// One announcement into dest from context time t: c the clip's speech (decoded at PA_PHONE for a live page, PA_REC_SR
// for a recorded message), live which. Returns its sources; .end, when its room has rung out
function paSched(ctx, dest, sp, live, t, g = atcRng()) {
  const N = [], node = n => (N.push(n), n), gain = v => { const n = node(ctx.createGain()); n.gain.value = v; return n; };
  const filt = (type, f, q, db) => { const n = node(ctx.createBiquadFilter()); n.type = type; n.frequency.value = f; n.Q.value = q; if (db) n.gain.value = db; return n; };
  const ch = paChime(ctx), src = [];
  // the amplifier: the chime and the voice into the limiter, then the hum
  const amp = gain(1), lim = node(ctx.createDynamicsCompressor());
  lim.threshold.value = -34; lim.knee.value = 4; lim.ratio.value = 16; lim.attack.value = 0.003; lim.release.value = 0.3;
  const cs = node(ctx.createBufferSource()); cs.buffer = ch; cs.connect(gain(0.45)).connect(amp); cs.start(t); src.push(cs);
  const t0 = t + PA_CHIME_TALK;
  let vEnd;
  if (live) {
    const { x, pre } = paLine(sp, g), b = ctx.createBuffer(1, x.length, PA_PHONE); b.getChannelData(0).set(x);
    const s = node(ctx.createBufferSource()); s.buffer = b;
    s.connect(filt('highpass', 300, BUTTER_Q)).connect(filt('highpass', 300, BUTTER_Q)).connect(filt('peaking', 2500, 0.8, 4))
      .connect(filt('lowpass', 3400, BUTTER_Q)).connect(filt('lowpass', 3400, BUTTER_Q)).connect(gain(1.6)).connect(amp);
    s.start(t0); src.push(s); vEnd = t0 + x.length / PA_PHONE;
  } else {
    const b = ctx.createBuffer(1, sp.length, PA_REC_SR); b.getChannelData(0).set(sp);
    let e = 0; for (let i = 0; i < sp.length; i++) e += sp[i] * sp[i];
    const s = node(ctx.createBufferSource()); s.buffer = b; const at = t0 + g.uni(0.2, 0.5);
    s.connect(gain(0.1 / (Math.sqrt(e / sp.length) + 1e-9))).connect(filt('highpass', 150, BUTTER_Q)).connect(filt('lowpass', 7000, BUTTER_Q)).connect(amp);
    s.start(at); src.push(s); vEnd = at + sp.length / PA_REC_SR;
  }
  amp.connect(lim); const out = gain(1); lim.connect(out);
  // the hum, while the page zone is open
  const hum = node(ctx.createOscillator()), hg = gain(0), H = PA_HUM_H;
  hum.setPeriodicWave(ctx.createPeriodicWave(Float32Array.from(H, () => 0), Float32Array.from(H)));
  hum.frequency.value = 60; hum.connect(hg).connect(out);
  hg.gain.setValueAtTime(0, t); hg.gain.linearRampToValueAtTime(PA_HUM, t + 0.05); hg.gain.setValueAtTime(PA_HUM, vEnd); hg.gain.linearRampToValueAtTime(0, vEnd + 0.04);
  hum.start(t); hum.stop(vEnd + 0.06); src.push(hum);
  // the ceiling speakers within earshot: the nearest grid points to where you stand
  const h = g.uni(PA_CEIL[0], PA_CEIL[1]), sp_ = h * g.uni(PA_SPACE[0], PA_SPACE[1]), ox = g.uni(0, sp_), oy = g.uni(0, sp_), pts = [];
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) { const dx = i * sp_ - ox, dy = j * sp_ - oy; pts.push([dx, Math.hypot(h, dx, dy)]); }
  pts.sort((a, b) => a[1] - b[1]);
  const n = g.int(3, 6), d0 = pts[0][1], dry = gain(g.uni(PA_DRY[0], PA_DRY[1])), wet = gain(1);
  for (const [dx, d] of pts.slice(0, n)) {
    const dl = node(ctx.createDelay(1)); dl.delayTime.value = (d - d0) / 343;
    const lv = (d0 / d) * 10 ** (g.uni(-3, 3) / 20), pan = node(ctx.createStereoPanner()); pan.pan.value = Math.max(-0.8, Math.min(0.8, 1.2 * dx / d));
    const cone = out.connect(dl).connect(filt('peaking', g.uni(800, 1600), 1.2, g.uni(3, 7))).connect(filt('lowpass', 1500 + 6500 * (h / d) ** 1.5, BUTTER_Q)).connect(filt('highpass', 140, BUTTER_Q)).connect(gain(lv));
    cone.connect(pan).connect(dry); cone.connect(wet);
  }
  wet.connect(paConv(ctx, dest)); dry.connect(dest);
  src.end = vEnd + PA_RT[0] + 0.3; src.nodes = N;
  return src;
}

// ---------- playing it ----------
// PAV: the PA volume, 0–10 (stockroom.vpa, 3 to start). The announcements come from a shuffled bag (each once before
// any again). The sound sleeps between announcements unless something else plays (core/sound.js).
let PAV = volReadF('stockroom.vpa', 3), PAG = null;
// PA.pre: the next announcement, drawn and decoded ahead ({ c, live, sp: a promise of its speech }). PA_R: the PA's
// own chance (seeded from the clock), so drawing an announcement ahead of time spends none of the game's.
const PA_R = rng(Date.now() >>> 0);
const PA = { bag: [], timer: 0, at: 0, src: [], end: 0, n: 0, dec: {}, g: atcRng(PA_R), pre: null };
const paSrc = c => FILE ? null : `music/pa/${String(c).padStart(3, '0')}.webm`;
const paOn = () => PAV > 0 && !!paSrc(1) && !MPL.hold && !radioHas() && (!document.hidden || MPL.open);
function paBus() {
  if (!PAG && AC) { PAG = AC.createGain(); PAG.gain.value = volLevel(PAG, PAV) * PA_VOL; PAG.connect(AC.destination); }
  return PAG;
}
// a clip as speech at rate sr (the decoding context resamples it)
async function paClip(c, sr) {
  const r = await fetch(paSrc(c)); if (!r.ok) throw new Error('clip ' + c);
  const ab = await r.arrayBuffer(), OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!PA.dec[sr]) PA.dec[sr] = new OAC(1, 1, sr);
  const b = await new Promise((ok, no) => { const p = PA.dec[sr].decodeAudioData(ab, ok, no); if (p && p.catch) p.catch(no); });
  return b.getChannelData(0);
}
function paNext() {
  if (!PA.bag.length) {
    const b = [...PA_LIVE].map((_, i) => i + 1); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(PA_R() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; }
    if (b.length > 1 && b[b.length - 1] === PA.last) [b[0], b[b.length - 1]] = [b[b.length - 1], b[0]];
    PA.bag = b;
  }
  return (PA.last = PA.bag.pop());
}
// the next announcement in s seconds
function paDue(s) { clearTimeout(PA.timer); PA.at = performance.now() + Math.max(0, s) * 1000; PA.timer = paOn() ? setTimeout(paPlay, Math.max(0, s) * 1000) : 0; }
// the next announcement drawn from the bag and its clip decoded, ahead of time
function paPrepare() {
  if (PA.pre) return PA.pre;
  const c = paNext(), live = PA_LIVE[c - 1] === '1', sp = paClip(c, live ? PA_PHONE : PA_REC_SR);
  sp.catch(() => { }); return (PA.pre = { c, live, sp });
}
// one announcement: the one prepared (or drawn now), through the paging system; the next is due PA_WAIT after it
async function paPlay() {
  PA.timer = 0; if (!paOn()) return;
  ensureAudio(); if (!AC || !paBus()) return;
  const { live, sp: got } = paPrepare(), n = ++PA.n, g = PA.g; PA.pre = null;
  let sp;
  try { sp = await got; } catch (e) { if (n === PA.n) paDue(g.uni(PA_WAIT[0], PA_WAIT[1])); return; }
  if (n !== PA.n || !paOn() || !AC) return;
  if (AC.state !== 'running') { try { await AC.resume(); } catch (e) { } if (n !== PA.n || !paOn()) return; }
  const s = paSched(AC, PAG, sp, live, AC.currentTime + 0.05, g);
  PA.src = s; PA.end = s.end; sndEnd = Math.max(sndEnd, s.end);
  // let it all go once the room has rung out; the sound may sleep once it's quiet again
  setTimeout(() => { s.nodes.forEach(x => { try { x.disconnect(); } catch (e) { } }); if (PA.src === s) PA.src = []; audioIdle(); }, (s.end - AC.currentTime + AUDIO_QUIET) * 1000 + 50);
  paDue(s.end - AC.currentTime + g.uni(PA_WAIT[0], PA_WAIT[1])); paPrepare();
}
function paStop() { clearTimeout(PA.timer); PA.timer = 0; PA.n++; [...PA.src].forEach(s => { try { s.stop(); } catch (e) { } }); PA.src = []; }
// the first tap, and every tap after: start the announcements coming if they should and aren't
function paKick(soon) {
  if (!paOn() || PA.timer || (AC && AC.currentTime < PA.end && PA.src.length)) return;
  paDue(soon ? PA_SOON : PA.g.uni(PA_FIRST[0], PA_FIRST[1]));
}
// the PA volume: 0 stops it; up from 0, an announcement comes at once
function setPaVol(n) {
  const was = PAV; PAV = n; store.set('stockroom.vpa', String(n));
  if (PAG && AC) { PAG.gain.cancelScheduledValues(AC.currentTime); PAG.gain.value = volLevel(PAG, n) * PA_VOL; }
  if (!n) paStop(); else if (!was) { ensureAudio(); paKick(true); }
}
document.addEventListener('pointerdown', () => paKick(false), true);
document.addEventListener('visibilitychange', () => { if (MPL.open) return; if (document.hidden) { clearTimeout(PA.timer); PA.timer = 0; } else paKick(false); });
