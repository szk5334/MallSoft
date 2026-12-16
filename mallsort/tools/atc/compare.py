#!/usr/bin/env python3
"""The game's radio (view/atc.js) against this tool's (atc.py), on the game's page:

  SR_URL=http://localhost:8765/index.html python3 compare.py [OUT]

1. Exact: each case played by both on one shared stream of random numbers (mulberry32, normals by Box–Muller), from
   the same decoded clip, in a 24 kHz offline context (the tool's rate): the samples must match.
2. Measured: the same lines put on the radio many times by each with its own random numbers, the game's at 48 kHz (a
   phone's rate), compared by quality: loudness, the hiss between words, the key-up burst over the hiss, the tail,
   the spectrum by octave.
3. By ear (with OUT): OUT/tool.mp3 and OUT/game.mp3, the same exchanges at the same qualities, ATC alone at the
   tool's -28 LUFS; OUT/game-over-music.mp3 at the game's balance (the chatter even with the music).
"""
import asyncio, base64, json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import atc
STOCK = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(STOCK, 'tests'))
from lib import open_game

class Shared:
    """numpy's Generator calls atc.Radio makes, drawn from mulberry32 in the order view/atc.js draws them"""
    def __init__(self, seed): self.a = seed & 0xffffffff; self.spare = None
    def u(self):
        M = 0xffffffff; self.a = (self.a + 0x6D2B79F5) & M; a = self.a
        imul = lambda x, y: (x * y) & M
        t = imul(a ^ (a >> 15), 1 | a); t = ((t + imul(t ^ (t >> 7), 61 | t)) & M) ^ t
        return ((t ^ (t >> 14)) & M) / 4294967296
    def _n(self, f, size): return f() if size is None else np.array([f() for _ in range(size)])
    def uniform(self, a=0.0, b=1.0, size=None): return self._n(lambda: a + (b - a) * self.u(), size)
    def random(self, size=None): return self._n(self.u, size)
    def integers(self, a, b): return a + int(np.floor(self.u() * (b - a)))
    def normal(self, m, s, size=None):
        def one():
            if self.spare is not None: z = self.spare; self.spare = None; return m + s * z
            r = np.sqrt(-2 * np.log(1 - self.u())); t = 2 * np.pi * self.u(); self.spare = r * np.sin(t); return m + s * r * np.cos(t)
        return self._n(one, size)

def decode(webm, sr=atc.SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', webm, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype='<f4')
b64 = lambda x: base64.b64encode(np.asarray(x, dtype='<f4').tobytes()).decode()
unb64 = lambda s: np.frombuffer(base64.b64decode(s), dtype='<f4').astype(np.float64)

# in the page: render transmissions offline. spec: {sr, items: [{sp (b64 or null), q, het, seed (or null: Math.random), at}], len}
RENDER = """async spec => {
  const w = __wh, dec = s => s ? new Float32Array(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer) : null;
  const ctx = new OfflineAudioContext(1, Math.ceil(spec.len * spec.sr), spec.sr), ends = [];
  for (const it of spec.items) { const g = w.atcRng(it.seed == null ? Math.random : (() => { const R = %s; return R(it.seed); })()); ends.push(w.atcPlayTx(ctx, dec(it.sp), it.q, it.het, g, ctx.destination, it.at).end); }
  const y = (await ctx.startRendering()).getChannelData(0), b = new Uint8Array(y.buffer); let s = '';
  for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768));
  return { y: btoa(s), ends };
}""" % "seed => { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }"

def py_tx(P, sp, q, het, seed=None, rng=None):
    r = atc.Radio(P); r.rng = Shared(seed) if seed is not None else (rng or np.random.default_rng())
    return r.transmission(np.zeros(0) if sp is None else np.asarray(sp, dtype=np.float64), q, het)

def lufs_of(x, sr):
    p = '/tmp/atc-cmp.wav'; atc.write_wav(p, x, sr); return atc.lufs(p)
def bands(x, sr):
    X = np.abs(np.fft.rfft(x)) ** 2 / len(x) ** 2; f = np.fft.rfftfreq(len(x), 1 / sr); o = []   # power, by Parseval
    for c in (250, 500, 1000, 2000, 4000):
        m = (f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5); o.append(10 * np.log10(X[m].sum() + 1e-20))
    return np.array(o)

async def main(out=None):
    P = atc.load_presets(); D = os.path.join(STOCK, 'music', 'atc')
    clip = lambda c: decode(os.path.join(D, f'{c:03d}.webm'))
    p, b, pg = await open_game_ctx()
    ok = True
    # ---- 1. exact, at the tool's 24 kHz, on one stream of random numbers
    cases = [(1, 0.0, False), (2, 0.2, False), (3, 0.35, False), (4, 0.5, False), (5, 0.7, False), (6, 0.85, False),
             (7, 1.0, False), (8, 0.3, True), (9, 0.9, True), (None, 0.1, False), (None, 0.95, False)]
    print('1. exact (24 kHz, shared random numbers): case, samples, largest difference, difference below the signal')
    worst = 0
    for k, (c, q, het) in enumerate(cases):
        sp = clip(c) if c else None; seed = 1000 + k
        y = py_tx(P, sp, q, het, seed)
        r = await pg.evaluate(RENDER, {'sr': atc.SR, 'len': len(y) / atc.SR + 0.01, 'items': [{'sp': b64(sp) if sp is not None else None, 'q': q, 'het': het, 'seed': seed, 'at': 0}]})
        j = unb64(r['y'])[:len(y)]; n_js = round(r['ends'][0] * atc.SR)
        dmax = float(np.max(np.abs(j - y))); snr = 10 * np.log10(np.sum(y ** 2) / max(1e-30, np.sum((j - y) ** 2)))
        worst = max(worst, dmax); good = n_js == len(y) and snr > 60
        ok &= good
        print(f'   {"clip %03d" % c if c else "clicks  "} q {q:.2f}{" het" if het else "    "}  {len(y):6d} = {n_js:6d}  {dmax:.2e}  {snr:5.1f} dB  {"ok" if good else "DIFFERS"}')
    # ---- 2. measured, each with its own random numbers, the game at 48 kHz
    print('\n2. measured: 24 transmissions a quality, each its own random numbers; the tool at 24 kHz, the game at 48 kHz')
    print('   q     loudness (LUFS)       hiss (dB)       burst over hiss   octaves 250-4k Hz, game - tool (dB)')
    print('         tool   game  diff     tool   game     tool  game')
    clips = [clip(c) for c in range(1, 25)]; rng = np.random.default_rng(7)
    for q in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        T = [py_tx(P, s, q, False, rng=rng) for s in clips]
        items, at = [], 0.0
        for s, t in zip(clips, T): items.append({'sp': b64(s), 'q': q, 'het': False, 'seed': None, 'at': at}); at += len(t) / atc.SR + 1.0
        r = await pg.evaluate(RENDER, {'sr': 48000, 'len': at + 1, 'items': items}); J = unb64(r['y'])
        ty = np.concatenate([np.concatenate([t, np.zeros(atc.SR)]) for t in T])
        # hiss: the steady static after the key-up burst, before the voice comes in (the first 25-35 ms); burst: its first 20 ms
        def parts(x, sr, starts):
            h, bu = [], []
            for s0 in starts:
                i = int(s0 * sr); h.append(np.sqrt(np.mean(x[i + int(0.025 * sr):i + int(0.035 * sr)] ** 2))); bu.append(np.sqrt(np.mean(x[i + int(0.004 * sr):i + int(0.014 * sr)] ** 2)))
            return 20 * np.log10(np.mean(h)), 20 * np.log10(np.mean(bu) / np.mean(h))
        st_t, a = [], 0.0
        for t in T: st_t.append(a); a += len(t) / atc.SR + 1.0
        th, tb = parts(ty, atc.SR, st_t); jh, jb = parts(J, 48000, [it['at'] for it in items])
        lt, lj = lufs_of(ty, atc.SR), lufs_of(J, 48000)
        bd = bands(J, 48000) - bands(ty, atc.SR) + 10 * np.log10(len(J) / len(ty) * atc.SR / 48000)
        good = abs(lt - lj) < 0.5 and abs(th - jh) < 1.0 and np.all(np.abs(bd[:4]) < 1.5)
        ok &= good
        print(f'   {q:.1f}  {lt:6.1f} {lj:6.1f}  {lj - lt:+.2f}   {th:6.1f} {jh:6.1f}   {tb:+5.1f} {jb:+5.1f}      '
              f'{"  ".join(f"{d:+.1f}" for d in bd)}  {"ok" if good else "DIFFERS"}')
    # ---- 3. by ear
    if out:
        os.makedirs(out, exist_ok=True)
        await by_ear(pg, P, out)
    await b.close(); await p.stop()
    print('\nall ok' if ok else '\nSOMETHING DIFFERS'); return ok

AB = 12   # exchanges for the ear: the bank's first twelve

async def by_ear(pg, P, out):
    """the same exchanges at the same qualities and spacing, the tool's radio then the game's (48 kHz)"""
    import random, re
    X = json.loads(re.search(r'const ATC_X = (\[.*?\]);\n', open(os.path.join(STOCK, 'src', 'data', 'atc.js')).read()).group(1))
    r = random.Random(5); T = P['timing']; cur = 1.0; plan = []; D = os.path.join(STOCK, 'music', 'atc')
    for e, x in enumerate(X[:AB]):
        said = [j for j, t in enumerate(x) if t[0]]
        # stepped on as the game draws it (every third exchange here, so the ear hears a few)
        het = said[r.randrange(len(said))] if said and e % 3 == 1 else -1
        for j, (c, lo, hi) in enumerate(x):
            cur += r.uniform(*T['wait']) if j == 0 else r.uniform(*T['gap'])
            q = round(r.uniform(lo, hi), 2) if lo >= 0 else atc.pick_q(r, P['quality_mixes']['default'])
            sp = decode(os.path.join(D, f'{c:03d}.webm')) if c else None
            for _ in range(1 if c else 2):
                y = py_tx(P, sp, q, j == het, rng=np.random.default_rng(len(plan)))
                plan.append((cur, sp, q, j == het, y)); cur += len(y) / atc.SR + (0 if c else 0.09)
    tool = np.zeros(int((cur + 1.5) * atc.SR))
    for s, _, _, _, y in plan: i = int(s * atc.SR); tool[i:i + len(y)] += y
    rr = await pg.evaluate(RENDER, {'sr': 48000, 'len': cur + 1.5, 'items': [{'sp': b64(sp) if sp is not None else None, 'q': q, 'het': h, 'seed': None, 'at': s} for s, sp, q, h, _ in plan]})
    game = unb64(rr['y'])
    tw = os.path.join(out, 'tool.wav'); gw = os.path.join(out, 'game.wav'); atc.write_wav(tw, tool); atc.write_wav(gw, game, 48000)
    for w, m in ((tw, 'tool.mp3'), (gw, 'game.mp3')):
        g = P['mix']['atc'] - atc.lufs(w); atc.ff('-i', w, '-af', f'volume={g}dB', os.path.join(out, m))
    mus = os.path.join(STOCK, 'music', 'muzak', '07.webm')
    if os.path.exists(mus):
        P2 = json.loads(json.dumps(P)); P2['mix']['atc'] = P2['mix']['music']
        y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', gw, '-ar', str(atc.SR), '-f', 'f32le', '-'], capture_output=True).stdout, dtype='<f4').astype(np.float64)
        atc.finish(y, os.path.join(out, 'game-over-music.mp3'), P2, mus)
    os.remove(tw); os.remove(gw)
    print(f'\n3. by ear: {out}/tool.mp3, {out}/game.mp3, {out}/game-over-music.mp3 ({cur:.0f} s, {len(plan)} transmissions)')

async def open_game_ctx():
    from playwright.async_api import async_playwright
    p = await async_playwright().start(); b, pg, _ = await open_game(p)
    return p, b, pg

if __name__ == '__main__':
    sys.exit(0 if asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else None)) else 1)
