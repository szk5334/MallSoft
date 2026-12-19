// ---------- the radio: air traffic control ----------
// ☰ → Options → ATC plays air-traffic-control chatter (data/atc.js): an exchange (a call and its readback, a
// say-again, a double mic click, an airport's information) every ATC_WAIT s, behind the music or alone, the exchanges
// shuffled afresh each time through. Each clip
// (music/atc/<nnn>.webm) is clean speech; every transmission is put on a VHF radio here, afresh each time
// it plays, at a quality q from 0 (the clearest) to 1 (unreadable): the voice into hiss with a key-up burst and click,
// fading in and out (flutter) above ATC_R.flutter_from_q, with dropouts and crackle above ATC_R.dropouts_from_q, a
// heterodyne whine when another station steps on it; then a highpass, two lowpasses and a soft clip; then a key-off
// click and squelch tail through the same chain. Every value is tools/atc/presets.json's and the arithmetic is
// tools/atc/atc.py's Radio.transmission, at its 24 kHz: given the same random numbers the two give the same samples
// (tests/music.py). The website keeps each clip for offline the first time it plays (sw.js); the single file has
// none.
// ATC_VOL: the chatter's gain at full, so that at 5 it plays as loud as the music at 5: MUS_VOL × 10^((ATC_TO −
// ATC_LUFS) / 20), ATC_LUFS its loudness on the radio as tools/atc/bank.py measured it, ATC_TO the music's (−30 LUFS).
const ATC_SR = 24000, ATC_TO = -30, ATC_VOL = MUS_VOL * 10 ** ((ATC_TO - ATC_LUFS) / 20);
// the first exchange: this many s after sound starts; turned up from 0, at once
const ATC_FIRST = [4, 12], ATC_SOON = 0.6;
const atcLerp = (p, q) => p[0] + (p[1] - p[0]) * q;
// random draws in the order atc.py makes them: u() in [0, 1); uni(a, b); norm(m, s) by Box–Muller (a spare kept);
// int(a, b) in [a, b)
function atcRng(u = Math.random) {
  let spare = null;
  return {
    u, uni: (a, b) => a + (b - a) * u(), int: (a, b) => a + Math.floor(u() * (b - a)),
    norm: (m, s) => {
      if (spare !== null) { const z = spare; spare = null; return m + s * z; }
      const r = Math.sqrt(-2 * Math.log(1 - u())), t = 2 * Math.PI * u(); spare = r * Math.sin(t); return m + s * r * Math.cos(t);
    },
  };
}
// a click: a 1.5 ms half sine
const atcClick = (x, at, amp) => { const m = Math.floor(0.0015 * ATC_SR); for (let i = 0; i < m && at + i < x.length; i++) x[at + i] += amp * Math.sin(Math.PI * i / (m - 1)); };
// One transmission, before the chain: sp the clean speech at ATC_SR (none for a mic click), q its quality, het
// whether it's stepped on, g the random draws. Returns the keyed signal x and the key-off tail, each for atcChain.
function atcTx(sp, q, het, g, R = ATC_R) {
  const SR = ATC_SR, L = sp ? sp.length : 0, pre = Math.floor(g.uni(R.carrier_lead_s[0], R.carrier_lead_s[1]) * SR), post = Math.floor(0.03 * SR), n = pre + L + post;
  const v = new Float64Array(n), x = new Float64Array(n);
  if (L) {
    let e = 0; for (let i = 0; i < L; i++) e += sp[i] * sp[i];
    const k = 0.14 / (Math.sqrt(e / L) + 1e-9), vo = atcLerp(R.voice, q);
    for (let i = 0; i < L; i++) v[pre + i] = Math.min(0.95, Math.max(-0.95, sp[i] * k)) * vo;
  }
  const hiss = R.hiss[0] + (R.hiss[1] - R.hiss[0]) * q ** 1.5, burst = hiss * R.burst, a = Math.floor(0.006 * SR), b = Math.floor(0.022 * SR);
  // key-up: the static rises to the burst, then settles to the hiss
  const noise = new Float64Array(n);
  for (let i = 0; i < n; i++) noise[i] = g.uni(-1, 1) * (i < a ? burst * i / (a - 1) : i < b ? burst + (hiss - burst) * (i - a) / (b - a - 1) : hiss);
  // the signal fading in and out
  const d = R.flutter_depth * Math.max(0, q - R.flutter_from_q) / (1 - R.flutter_from_q);
  if (d) {
    let rate = g.uni(4, 13), ph = 0;
    for (let i = 0; i < n; i++) { rate += g.norm(0, 0.02); ph += rate; const s = 0.5 + 0.5 * Math.sin(2 * Math.PI * ph / SR); v[i] *= 1 - d * s * s; }
  }
  if (q > R.dropouts_from_q) {
    for (let j = 0, J = Math.floor((q - R.dropouts_from_q) * 12); j < J; j++) {
      const s0 = g.int(pre, Math.max(pre + 1, n - post)), w = Math.floor(g.uni(0.04, 0.14) * SR);
      for (let i = s0; i < Math.min(n, s0 + w); i++) { v[i] *= 0.05; noise[i] *= 1.8; }
    }
  }
  const cr = R.crackle_per_s * q * q / SR, hit = new Uint8Array(n);
  for (let i = 0; i < n; i++) hit[i] = g.u() < cr ? 1 : 0;
  for (let i = 0; i < n; i++) { const c = g.uni(-0.9, 0.9); x[i] = v[i] + noise[i] + (hit[i] ? c : 0); }
  // stepped on: a second carrier beating against this one, a whine that wobbles
  if (het) {
    const H = R.heterodyne, s0 = Math.floor(n * 0.35), s1 = Math.floor(n * 0.75), N = s1 - s0; let ph = 0;
    for (let i = 0; i < N; i++) {
      ph += H.hz + H.wobble_hz * Math.sin(2 * Math.PI * 0.7 * (s0 + i) / SR);
      x[s0 + i] += H.level * Math.sin(2 * Math.PI * ph / SR) * (0.5 - 0.5 * Math.cos(2 * Math.PI * i / (N - 1))) ** 0.3;
    }
  }
  atcClick(x, 0, R.click);
  // key-off: a click, then the squelch tail, also just above the hiss
  const tl = Math.floor(g.uni(R.tail_s[0], R.tail_s[1]) * SR), tail = new Float64Array(tl);
  for (let i = 0; i < tl; i++) tail[i] = g.uni(-1, 1) * burst * (1 - 0.3 * i / (tl - 1));
  atcClick(tail, 0, -R.click);
  return { x, tail };
}
// the soft clip's curve for drive d: tanh(d·x) ÷ tanh(d), × the master level, for x from −ATC_SPAN to ATC_SPAN (a
// WaveShaper holds its curve's ends past ±1, so its input comes in ÷ ATC_SPAN: peaks past 1 still come out as
// atc.py's do)
const ATC_CURVES = {}, ATC_SPAN = 4;
function atcCurve(d, R = ATC_R) {
  const k = d.toFixed(4); if (ATC_CURVES[k]) return ATC_CURVES[k];
  const N = 16385, c = new Float32Array(N), td = Math.tanh(d);
  for (let i = 0; i < N; i++) c[i] = Math.tanh(d * ATC_SPAN * (2 * i / (N - 1) - 1)) / td * R.master;
  return (ATC_CURVES[k] = c);
}
// samples x (ATC_SR) through the radio's chain at quality q into node out, from context time t; fade: s over which
// its end fades out (the tail's). Its output stops where x ends, as atc.py's does (the filters would ring on into
// what comes next). Returns its source node.
function atcChain(ac, x, q, out, t, fade = 0, R = ATC_R) {
  const buf = ac.createBuffer(1, x.length, ATC_SR); buf.getChannelData(0).set(x);
  const src = ac.createBufferSource(); src.buffer = buf;
  const f = (type, hz, Q) => { const n = ac.createBiquadFilter(); n.type = type; n.frequency.value = hz; n.Q.value = Q; return n; };
  const cut = R.cutoff_hz[0] * (R.cutoff_hz[1] / R.cutoff_hz[0]) ** q, sh = ac.createWaveShaper();
  sh.curve = atcCurve(atcLerp(R.drive, q));
  const g = ac.createGain(), n = Math.floor(fade * ATC_SR), t1 = t + (x.length - n) / ATC_SR, t2 = t + x.length / ATC_SR, pg = ac.createGain();
  if (n) { g.gain.setValueAtTime(1, t1); g.gain.linearRampToValueAtTime(0, t1 + (n - 1) / ATC_SR); }
  // shut a quarter sample early, so a time that rounds up still shuts on x's last sample
  g.gain.setValueAtTime(0, t2 - 0.25 / ATC_SR); pg.gain.value = 1 / ATC_SPAN;
  src.connect(f('highpass', atcLerp(R.highpass_hz, q), 0.85)).connect(f('lowpass', cut, 1)).connect(f('lowpass', cut + 180, 0.75)).connect(pg).connect(sh).connect(g).connect(out);
  src.start(t); src.stop(t2);
  return src;
}
// One transmission on the radio from time t: its sources; .end, when it's over
function atcPlayTx(ac, sp, q, het, g, out, t) {
  const { x, tail } = atcTx(sp, q, het, g), t2 = t + x.length / ATC_SR;
  const s = [atcChain(ac, x, q, out, t), atcChain(ac, tail, q, out, t2, 0.004)]; s.end = t2 + tail.length / ATC_SR;
  return s;
}
// a quality drawn from ATC_MIX: a range by its weight, then a value in it, to two places
function atcQ(u = Math.random) {
  let r = u() * ATC_MIX.reduce((s, m) => s + m[0], 0), m = ATC_MIX[ATC_MIX.length - 1];
  for (const k of ATC_MIX) { r -= k[0]; if (r <= 0) { m = k; break; } }
  return Math.round((m[1] + (m[2] - m[1]) * u()) * 100) / 100;
}

// ---------- playing it ----------
// ATCV: the ATC volume, 0–10 (stockroom.vradio, 3 to start). The exchanges come from a shuffled bag (each once
// before any again). The sound sleeps between exchanges unless something else plays (core/sound.js).
let ATCV = volReadF('stockroom.vradio', 3), ATCG = null;
const ATC = { bag: [], timer: 0, at: 0, src: [], end: 0, n: 0, dec: null, g: atcRng() };
const atcSrc = c => FILE ? null : `music/atc/${String(c).padStart(3, '0')}.webm`;
const atcOn = () => ATCV > 0 && !!atcSrc(1) && !MPL.hold && !radioHas() && (!document.hidden || MPL.open);
function atcBus() {
  if (!ATCG && AC) { ATCG = AC.createGain(); ATCG.gain.value = volLevel(ATCG, ATCV) * ATC_VOL; ATCG.connect(AC.destination); }
  return ATCG;
}
// a clip as speech at ATC_SR (the decoding context resamples it)
async function atcClip(c) {
  const r = await fetch(atcSrc(c)); if (!r.ok) throw new Error('clip ' + c);
  const ab = await r.arrayBuffer(), OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!ATC.dec) ATC.dec = new OAC(1, 1, ATC_SR);
  // the callback form too, for browsers whose decodeAudioData returns no promise
  const b = await new Promise((ok, no) => { const p = ATC.dec.decodeAudioData(ab, ok, no); if (p && p.catch) p.catch(no); });
  return b.getChannelData(0);
}
function atcNext() {
  if (!ATC.bag.length) {
    const b = ATC_X.map((_, i) => i); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; }
    if (b.length > 1 && b[b.length - 1] === ATC.last) [b[0], b[b.length - 1]] = [b[b.length - 1], b[0]];
    ATC.bag = b;
  }
  return (ATC.last = ATC.bag.pop());
}
// the next exchange in s seconds
function atcDue(s) { clearTimeout(ATC.timer); ATC.at = performance.now() + Math.max(0, s) * 1000; ATC.timer = atcOn() ? setTimeout(atcPlay, Math.max(0, s) * 1000) : 0; }
// one exchange: its clips fetched and decoded, then each transmission on the radio, ATC_GAP apart (a double click's
// two keyings ATC_CLICK_GAP apart), each at a quality drawn now; at ATC_HET one spoken call, any, is stepped on. The
// next is due ATC_WAIT after it ends.
async function atcPlay() {
  ATC.timer = 0; if (!atcOn()) return;
  ensureAudio(); if (!AC || !atcBus()) return;
  const ex = ATC_X[atcNext()], n = ++ATC.n, g = ATC.g;
  let sp;
  try { sp = await Promise.all(ex.map(([c]) => c ? atcClip(c) : null)); } catch (e) { if (n === ATC.n) atcDue(g.uni(ATC_WAIT[0], ATC_WAIT[1])); return; }
  if (n !== ATC.n || !atcOn() || !AC) return;
  if (AC.state !== 'running') { try { await AC.resume(); } catch (e) { } if (n !== ATC.n || !atcOn()) return; }
  let t = AC.currentTime + 0.05; const src = [], said = ex.map((x, i) => i).filter(i => ex[i][0]);
  const het = said.length && Math.random() < ATC_HET ? said[Math.floor(Math.random() * said.length)] : -1;
  ex.forEach(([c, lo, hi], i) => {
    const q = lo < 0 ? atcQ() : Math.round(g.uni(lo, hi) * 100) / 100;
    if (i) t += g.uni(ATC_GAP[0], ATC_GAP[1]);
    for (let k = 0; k < (c ? 1 : 2); k++) { const s = atcPlayTx(AC, sp[i], q, i === het, g, ATCG, t); src.push(...s); t = s.end + (c ? 0 : ATC_CLICK_GAP); }
  });
  ATC.src = src; ATC.end = t; sndEnd = Math.max(sndEnd, t);
  // the sound may sleep once it's quiet again
  setTimeout(audioIdle, (t - AC.currentTime + AUDIO_QUIET) * 1000 + 50);
  atcDue(t - AC.currentTime + g.uni(ATC_WAIT[0], ATC_WAIT[1]));
}
function atcStop() { clearTimeout(ATC.timer); ATC.timer = 0; ATC.n++; ATC.src.forEach(s => { try { s.stop(); } catch (e) { } }); ATC.src = []; }
// the first tap, and every tap after: start the exchanges coming if they should and aren't
function atcKick(soon) {
  if (!atcOn() || ATC.timer || (AC && AC.currentTime < ATC.end && ATC.src.length)) return;
  atcDue(soon ? ATC_SOON : ATC.g.uni(ATC_FIRST[0], ATC_FIRST[1]));
}
// the ATC volume: 0 stops it; up from 0, an exchange comes at once
function setAtcVol(n) {
  const was = ATCV; ATCV = n; store.set('stockroom.vradio', String(n));
  if (ATCG && AC) { ATCG.gain.cancelScheduledValues(AC.currentTime); ATCG.gain.value = volLevel(ATCG, n) * ATC_VOL; }
  if (!n) atcStop(); else if (!was) { ensureAudio(); atcKick(true); }
}
document.addEventListener('pointerdown', () => atcKick(false), true);
document.addEventListener('visibilitychange', () => { if (MPL.open) return; if (document.hidden) { clearTimeout(ATC.timer); ATC.timer = 0; } else atcKick(false); });
