// The game's ATC and PA code (mallsort/src/view/atc.js and pa.js), run as the game runs it: the pure parts in node, the
// Web Audio parts in Chromium's OfflineAudioContext (through Playwright). Usage: node game.mjs <repo> <jobs.json>; each
// job writes its output as raw floats. run.py writes the jobs.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const [repo, jobPath] = process.argv.slice(2);
const G = repo + '/mallsort/src/';
const cut = (f, mark) => { const s = readFileSync(G + f, 'utf8'); const i = s.indexOf(mark); return i < 0 ? s : s.slice(0, i); };
const src = [
  'const MUS_VOL = 0.18, BUTTER_Q = 20 * Math.log10(Math.SQRT1_2);',
  readFileSync(G + 'core/rng.js', 'utf8'), readFileSync(G + 'data/atc.js', 'utf8'), readFileSync(G + 'data/pa.js', 'utf8'),
  cut('view/atc.js', '// ---------- playing it'), cut('view/pa.js', '// ---------- playing it'),
].join('\n');
const jobs = JSON.parse(readFileSync(jobPath, 'utf8'));
const f32 = p => new Float32Array(readFileSync(p).buffer.slice(0));
// the pure parts, in node
const pure = new Function('jobs', 'f32', 'writeFileSync', src + `
  for (const j of jobs) {
    const sp = j.sp ? f32(j.sp) : null, g = atcRng(rng(j.seed));
    if (j.kind === 'atckeyed') { const { x, tail } = atcTx(sp, j.q, j.het, g); writeFileSync(j.out, Buffer.from(Float32Array.from(x).buffer)); writeFileSync(j.out2, Buffer.from(Float32Array.from(tail).buffer)); }
    if (j.kind === 'paline') { PA_FEED = j.feed; const { x } = paLine(sp, g); writeFileSync(j.out, Buffer.from(Float32Array.from(x).buffer)); }
  }`);
pure(jobs, f32, writeFileSync);
// the Web Audio parts, in Chromium
const web = jobs.filter(j => j.kind === 'atctx' || j.kind === 'pa');
if (web.length) {
  const { chromium } = require('playwright');
  const b = await chromium.launch();
  const p = await b.newPage();
  for (const j of web) {
    const sp = j.sp ? Array.from(f32(j.sp)) : null;
    const out = await p.evaluate(async ([src, j, sp]) => {
      const run = new Function('j', 'sp', src + `
        return (async () => {
          const g = atcRng(rng(j.seed)), ctx = new OfflineAudioContext(2, Math.ceil(j.secs * 48000), 48000);
          const s = sp && Float32Array.from(sp);
          if (j.kind === 'atctx') atcPlayTx(ctx, s, j.q, j.het, g, ctx.destination, 0);
          else { PA_FEED = j.feed; paSched(ctx, ctx.destination, s, j.live, 0, g); }
          const r = await ctx.startRendering(), L = r.getChannelData(0), R = r.getChannelData(1), o = new Float32Array(L.length * 2);
          for (let i = 0; i < L.length; i++) { o[2 * i] = L[i]; o[2 * i + 1] = R[i]; }
          let bin = ''; const u = new Uint8Array(o.buffer); for (let i = 0; i < u.length; i += 32768) bin += String.fromCharCode.apply(null, u.subarray(i, i + 32768));
          return btoa(bin);
        })();`);
      return run(j, sp);
    }, [src, j, sp]);
    writeFileSync(j.out, Buffer.from(out, 'base64'));
  }
  await b.close();
}
