// ---------- the tape and the rooms ----------
// The soundscapes (data/scapes.js) on native nodes only. No AudioWorklets anywhere: once a context loads one, Chrome
// renders all of it on the worklet's thread, which isn't real-time, and on a phone the sound fell behind and pumped on
// a steady beat.
// - the tape: the music through a delay whose length wanders, so its pitch drifts like a worn tape: a DelayNode whose
//   delay is WARBLE_BASE plus the sines of WARBLE, at the soundscape's wow and flutter, each an oscillator. With a chorus,
//   a second reading of it, its delay swung slowly by another, is added with the ears crossed.
// - a room: a ConvolverNode playing a feedback delay network's echo of a click (roomIR, made in the worker once a
//   context, then handed to the convolver in an idle moment). The network matches tools/soundscapes.py to float
//   rounding: the input (both ears mixed, the convolver's mono input) waits a pre-delay, then goes two ways: early
//   reflections, each to one side with a softer echo in the other ear (dulled where the room says); and four allpasses
//   that smear its onset into eight delay lines mixed back into each other by a Hadamard matrix, each losing what the
//   room's tail loses over its length, a one-pole low-pass in each so 8 kHz dies sooner. Each ear hears the lines'
//   inputs with its own pattern of signs. The echo ends ROOM_END × the room's time after the pre-delay.
const TAPE_MAX = 0.05, ROOM_END = 1.3;
// a sine of f Hz starting at phase ph, A high, added to param
function sineInto(ctx, f, ph, A, param) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.setPeriodicWave(ctx.createPeriodicWave(new Float32Array([0, Math.sin(ph)]), new Float32Array([0, Math.cos(ph)]), { disableNormalization: true }));
  o.frequency.value = f; g.gain.value = A; o.connect(g).connect(param); o.start(); return o;
}
// the tape in context ctx: { input, out }. Each sine of WARBLE is [Hz, share of the swing, phase]: a swing of A s at
// f Hz bends the pitch by at most 2πfA, so A is the bend over 2πf. chorus: [delay s, swing s, Hz, dB].
function tapeNode(ctx, wow, flut, chorus) {
  const input = ctx.createGain(), out = ctx.createGain(), d = ctx.createDelay(TAPE_MAX);
  d.delayTime.value = WARBLE_BASE;
  WARBLE.forEach((set, k) => { const bend = 2 ** ([wow, flut][k] / 1200) - 1; set.forEach(([f, w, ph]) => sineInto(ctx, f, ph, bend * w / (2 * Math.PI * f), d.delayTime)); });
  input.connect(d).connect(out);
  if (chorus) {
    const [cd, sw, hz, db] = chorus, sp = ctx.createChannelSplitter(2), mg = ctx.createChannelMerger(2), cdl = ctx.createDelay(TAPE_MAX), cg = ctx.createGain();
    cdl.delayTime.value = cd; sineInto(ctx, hz, 0, sw, cdl.delayTime); cg.gain.value = 10 ** (db / 20);
    d.connect(sp); sp.connect(mg, 0, 1); sp.connect(mg, 1, 0); mg.connect(cdl).connect(cg).connect(out);
  }
  return { input, out };
}
// the room's echo of a click, each ear (Float32Arrays at fs). Self-contained: it runs in the worker.
function roomIR(R, fs, end) {
  const LINES = [37.1, 43.7, 51.3, 59.9, 67.1, 73.7, 83.3, 93.1], APS = [4.7, 6.3, 9.1, 13.3],
    SL = [1, 1, -1, -1, 1, -1, 1, -1], SR = [1, -1, 1, -1, -1, 1, 1, -1], w8 = 2 * Math.PI * 8000 / fs;
  const L = Int32Array.from(LINES, m => Math.max(16, Math.round(m * R.scale * fs / 1000)));
  const lb = Array.from(L, n => new Float32Array(n)), lw = new Int32Array(8);
  const g = Float32Array.from(L, n => 10 ** (-3 * n / (R.rt * fs)));
  // the one-pole whose loss at 8 kHz over a line's length makes the tail there last hf × rt
  const a = Float32Array.from(L, n => { const e = 10 ** (-3 * n / (R.rt * fs) * (1 / R.hf - 1)), e2 = e * e, A = 1 - e2, B = -2 * (1 - e2 * Math.cos(w8)); return (-B - Math.sqrt(B * B - 4 * A * A)) / (2 * A); });
  const b = Float32Array.from(a, x => 1 - x), lp = new Float32Array(8), h = new Float32Array(8);
  const apl = Int32Array.from(APS, m => Math.max(8, Math.round(m * R.apScale * fs / 1000))), apb = Array.from(apl, n => new Float32Array(n)), apw = new Int32Array(4), apg = R.apG;
  const ed = Int32Array.from(R.er, e => Math.round(e[0] * fs)), eg = Float32Array.from(R.er, e => e[1]);
  const es = Uint8Array.from(R.er, e => e[2]), eo = Int32Array.from(R.er, e => Math.round(e[3] * fs)), ego = Float32Array.from(R.er, e => e[4]);
  const pre = Math.round(R.pre * fs), P = pre + Math.max(16, ...Array.from(ed, (d, k) => d + eo[k] + 2)), pb = new Float32Array(P);
  const elp = R.erLp ? 1 - Math.exp(-2 * Math.PI * R.erLp / fs) : 0, tail = R.tail, ke = R.tail * R.erGain, r8 = 1 / Math.sqrt(8), ne = ed.length;
  const N = Math.round((R.pre + R.rt * end) * fs), oL = new Float32Array(N), oR = new Float32Array(N);
  let pw = 0, e0l = 0, e1l = 0;
  for (let t = 0; t < N; t++) {
    pb[pw] = t === 0 ? 1 : 0;
    let q0 = pw - pre; if (q0 < 0) q0 += P;
    let u = pb[q0], e0 = 0, e1 = 0;
    for (let k = 0; k < ne; k++) {
      let i1 = q0 - ed[k]; if (i1 < 0) i1 += P; let i2 = i1 - eo[k]; if (i2 < 0) i2 += P;
      const s1 = pb[i1] * eg[k], s2 = pb[i2] * eg[k] * ego[k];
      if (es[k]) { e1 += s1; e0 += s2; } else { e0 += s1; e1 += s2; }
    }
    if (elp) { e0l += elp * (e0 - e0l); e1l += elp * (e1 - e1l); } else { e0l = e0; e1l = e1; }
    if (++pw === P) pw = 0;
    for (let j = 0; j < 4; j++) { const bf = apb[j], i = apw[j], d = bf[i], v = u + apg * d; u = d - apg * v; bf[i] = v; apw[j] = i + 1 === apl[j] ? 0 : i + 1; }
    for (let i = 0; i < 8; i++) { const y = lb[i][lw[i]]; lp[i] = b[i] * y + a[i] * lp[i]; h[i] = lp[i] * g[i]; }
    const a0 = h[0] + h[1], a1 = h[0] - h[1], a2 = h[2] + h[3], a3 = h[2] - h[3], a4 = h[4] + h[5], a5 = h[4] - h[5], a6 = h[6] + h[7], a7 = h[6] - h[7];
    const c0 = a0 + a2, c2 = a0 - a2, c1 = a1 + a3, c3 = a1 - a3, c4 = a4 + a6, c6 = a4 - a6, c5 = a5 + a7, c7 = a5 - a7;
    h[0] = c0 + c4; h[4] = c0 - c4; h[1] = c1 + c5; h[5] = c1 - c5; h[2] = c2 + c6; h[6] = c2 - c6; h[3] = c3 + c7; h[7] = c3 - c7;
    let l = 0, r = 0;
    for (let i = 0; i < 8; i++) { const z = h[i] * r8 + u; lb[i][lw[i]] = z; lw[i] = lw[i] + 1 === L[i] ? 0 : lw[i] + 1; l += SL[i] * z; r += SR[i] * z; }
    oL[t] = tail * l + ke * e0l; oR[t] = tail * r + ke * e1l;
  }
  return [oL, oR];
}
// a soundscape's room echo in context ctx, made once (a promise of a two-ear AudioBuffer)
const ROOM_BUF = new WeakMap();
function roomBuf(ctx, S) {
  if (!ROOM_BUF.has(ctx)) ROOM_BUF.set(ctx, {});
  const M = ROOM_BUF.get(ctx);
  return M[S.id] || (M[S.id] = audioJob('room', [S.room, ctx.sampleRate, ROOM_END]).then(([l, r]) => { const b = ctx.createBuffer(2, l.length, ctx.sampleRate); b.copyToChannel(l, 0); b.copyToChannel(r, 1); return b; }));
}
// a soundscape's room in context ctx: a convolver taking both ears mixed, its echo handed over in an idle moment
// (setting it is the costly part). ready: a promise, kept once it sounds.
function roomNodeOf(ctx, S) {
  const n = ctx.createConvolver(); n.normalize = false; n.channelCount = 1; n.channelCountMode = 'explicit';
  n.ready = roomBuf(ctx, S).then(b => new Promise(res => idleCall(() => { n.buffer = b; res(); })));
  return n;
}
// each alone (the tests)
const warbleNode = (ctx, id = 'mall') => tapeNode(ctx, ...scapeOf(id).chain.find(s => s[0] === 'tape').slice(1));
const roomNode = (ctx, id = 'mall') => { const n = roomNodeOf(ctx, scapeOf(id)); return n.ready.then(() => n); };

// ---------- the noise's loops, made off the main thread ----------
// The noise (Noise in Options) plays from loops made once: white noise (xorshift, from seed) through six one-pole
// low-passes summed with weights that tilt it −4.5 dB an octave from 20 Hz to 9 kHz, to within 0.05 dB
// (tools/noise-fit.py). The filters settle for NZ_SETTLE s before the loop starts; its first NZ_SEAM s fade, at equal
// power, from what the noise made next after its end into its own start, so the loop has no seam. Self-contained: it
// also runs in the worker.
function noiseLoop(fs, secs, seed) {
  const F = [8, 32, 128, 512, 2048, 8192], W = [1, 0.10207, 0.04078, 0.01337, 0.00524, 0.00175], SETTLE = 1, SEAM = 0.5;
  const p = F.map(f => Math.exp(-2 * Math.PI * f / fs)), q = p.map(v => 1 - v), y = new Float64Array(6);
  const n = Math.round(secs * fs), x = Math.round(SEAM * fs), w = Math.round(SETTLE * fs), a = new Float32Array(n + x);
  let s = seed | 0 || 1;
  for (let t = -w; t < n + x; t++) {
    s ^= s << 13; s ^= s >>> 17; s ^= s << 5; const u = s / 2147483648;
    let v = 0; for (let k = 0; k < 6; k++) { y[k] = q[k] * u + p[k] * y[k]; v += W[k] * y[k]; }
    if (t >= 0) a[t] = v;
  }
  for (let t = 0; t < x; t++) { const r = Math.PI / 2 * t / x; a[t] = a[n + t] * Math.cos(r) + a[t] * Math.sin(r); }
  return [a.slice(0, n)];
}
// Long jobs run in a worker so a frame never waits on them; where there's no worker (or it fails), in the page after
// a moment. audioJob(name, args) resolves to the job's arrays.
const AUDIO_JOBS = { noise: noiseLoop, room: roomIR };
const AW = { w: undefined, n: 0, wait: new Map() };
const jobHere = (fn, args) => new Promise(res => setTimeout(() => res(AUDIO_JOBS[fn](...args)), 0));
function audioJob(fn, args) {
  if (AW.w === undefined) {
    try {
      const src = 'const J={' + Object.entries(AUDIO_JOBS).map(([k, f]) => k + ':' + f).join(',') + '};onmessage=e=>{const{id,fn,args}=e.data,out=J[fn](...args);postMessage({id,out},out.map(a=>a.buffer))};';
      AW.w = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
      AW.w.onmessage = e => { const j = AW.wait.get(e.data.id); if (j) { AW.wait.delete(e.data.id); j.res(e.data.out); } };
      AW.w.onerror = () => { AW.w = null; for (const j of AW.wait.values()) jobHere(j.fn, j.args).then(j.res); AW.wait.clear(); };
    } catch (e) { AW.w = null; }
  }
  if (!AW.w) return jobHere(fn, args);
  return new Promise(res => { const id = ++AW.n; AW.wait.set(id, { fn, args, res }); AW.w.postMessage({ id, fn, args }); });
}
