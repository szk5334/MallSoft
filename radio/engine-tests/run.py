#!/usr/bin/env python3
"""MallCore Radio's engine tests, on Linux. Builds the engine with its test driver, then checks each piece against
what it models: the biquads against scipy's Butterworth, the noise and the rng against the game's own JS (run in
node), the panner and the crossfade against the Web Audio spec, the soundscapes (each room against the game's roomIR,
each whole chain against a model of the game's Web Audio graph), ATC and the PA (against the game's own code, its Web
Audio parts rendered in Chromium, on the same draws; and their schedule), the made rain (its level and spectrum against
the design's; its placement in each soundscape against a model, and its slowing), the fan beds (their loudness against
Noise, their spectra against the clips picked, their loops), and the whole mix (song handovers, Rain, Noise, pausing)
on real files. Ends with the render's CPU cost.

    python3 radio/engine-tests/run.py      (needs cmake, a C++17 compiler, ffmpeg, node, Playwright's Chromium, numpy, scipy)
"""
import json, math, os, re, subprocess, sys, tempfile

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
GAME = os.path.join(REPO, 'mallsort')
FS = 48000
fails = []


def check(name, ok, detail):
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        fails.append(name)


def db(err, ref):
    return 20 * math.log10(max(err, 1e-300) / max(ref, 1e-300))


def build(tmp):
    b = os.path.join(tmp, 'build')
    subprocess.run(['cmake', '-S', HERE, '-B', b, '-DCMAKE_BUILD_TYPE=Release'], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['cmake', '--build', b, '-j4'], check=True, stdout=subprocess.DEVNULL)
    return os.path.join(b, 'engine_test')


def js_fn(path, name):
    src = open(path).read()
    m = re.search(r'^function ' + name + r'\(.*?^}\n', src, re.S | re.M)
    return m.group(0)


def node(code):
    return subprocess.run(['node', '-e', code], check=True, capture_output=True, text=True).stdout


def scape_model(S, x, ir):
    """The game's soundscape graph (core/sound.js scapeChain), sample by sample in numpy: x is (n, 2); ir the room's
    echo of a click from the game's roomIR, each ear."""
    y = x.astype(np.float64).copy()
    n = len(y)
    t = np.arange(n) / FS
    L = 0.036
    for st in S['chain']:
        k = st[0]
        if k == 'mono':
            a = st[1]
            y = np.stack([(1 - a / 2) * y[:, 0] + a / 2 * y[:, 1], a / 2 * y[:, 0] + (1 - a / 2) * y[:, 1]], 1)
        elif k in ('hp', 'lp'):
            b, a = signal.butter(2, st[1], 'highpass' if k == 'hp' else 'lowpass', fs=FS)
            y = signal.lfilter(b, a, y, axis=0)
        elif k == 'peak':
            hz, gdb, Q = st[1], st[2], st[3]
            w0 = 2 * math.pi * hz / FS; A = 10 ** (gdb / 40); al = math.sin(w0) / (2 * Q); c = math.cos(w0)
            b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
            y = signal.lfilter(b, a, y, axis=0)
        elif k == 'drive':
            d = st[1]
            curve = np.tanh(d * (np.arange(4097) / 1024 - 2)) / np.tanh(d)
            y = np.interp(y / (2 * L), np.linspace(-1, 1, 4097), curve) * L
        elif k == 'tape':
            wow, flut = st[1], st[2]
            chorus = st[3] if len(st) > 3 else None
            WARBLE = [[[0.23, 0.35, 0.4], [0.47, 0.3, 2.1], [0.83, 0.2, 4.0], [1.37, 0.15, 5.3]], [[7.1, 0.5, 1.2], [9.8, 0.3, 3.3], [12.3, 0.2, 0.7]]]
            dt = np.full(n, 0.006)
            for kk, sets in enumerate(WARBLE):
                bend = 2 ** ([wow, flut][kk] / 1200) - 1
                for f, w, ph in sets:
                    dt += bend * w / (2 * math.pi * f) * np.sin(2 * math.pi * f * t + ph)
            def delay(sig, secs):
                pos = np.arange(n) - secs * FS
                i = np.floor(pos).astype(int); fr = pos - i
                pad = lambda j: np.where(j >= 0, sig[np.clip(j, 0, n - 1)], 0)
                return pad(i) + (pad(i + 1) - pad(i)) * fr
            d = np.stack([delay(y[:, 0], dt), delay(y[:, 1], dt)], 1)
            if chorus:
                cd, sw, hz, cdb = chorus
                ct = cd + sw * np.sin(2 * math.pi * hz * t)
                g = 10 ** (cdb / 20)
                d = d + g * np.stack([delay(d[:, 1], ct), delay(d[:, 0], ct)], 1)
            y = d
    out = y
    if ir is not None:
        m = 0.5 * (y[:, 0] + y[:, 1])
        wet = np.stack([signal.fftconvolve(m, ir[0])[:n], signal.fftconvolve(m, ir[1])[:n]], 1)
        out = y + wet * 10 ** (S['roomDb'] / 20)
    return out * S['gain']


def main():
    tmp = tempfile.mkdtemp(prefix='mcr-engine-')
    exe = build(tmp)
    run = lambda *a: subprocess.run([exe, *map(str, a)], check=True, capture_output=True, text=True).stdout
    f32 = lambda p: np.fromfile(p, dtype=np.float32)

    # the biquads: Web Audio's low- and high-pass at the Butterworth's Q are scipy's second-order Butterworth
    x = np.random.default_rng(1).standard_normal(FS).astype(np.float32)
    x.tofile(os.path.join(tmp, 'x.f32'))
    for kind, hz in [('lp', 9000), ('hp', 20), ('lp', 700), ('lp', 8000)]:
        run('biquad', kind, hz, os.path.join(tmp, 'x.f32'), os.path.join(tmp, 'y.f32'))
        y = f32(os.path.join(tmp, 'y.f32'))
        b, a = signal.butter(2, hz, 'lowpass' if kind == 'lp' else 'highpass', fs=FS)
        ref = signal.lfilter(b, a, x.astype(np.float64))
        e = db(np.sqrt(np.mean((y - ref) ** 2)), np.sqrt(np.mean(ref ** 2)))
        check(f'biquad {kind} {hz} Hz', e < -100, f'{e:.1f} dB from scipy')

    # Noise: the C++ loop against the game's noiseLoop (core/room.js) in node
    room = js_fn(os.path.join(GAME, 'src/core/room.js'), 'noiseLoop')
    for secs, seed in [(19.7, 123456789), (23.3, 42)]:
        run('noise', secs, seed, os.path.join(tmp, 'n.f32'))
        c = f32(os.path.join(tmp, 'n.f32'))
        out = os.path.join(tmp, 'nj.f32')
        node(room + f";const a=noiseLoop({FS},{secs},{seed})[0];require('fs').writeFileSync('{out}',Buffer.from(a.buffer));")
        j = f32(out)
        same = len(c) == len(j)
        e = float(np.max(np.abs(c - j))) if same else float('inf')
        check(f'noise {secs} s', same and e == 0, f'{len(c)} samples, largest difference {e:g}')

    # the fan beds: as loud as Noise at the same level (BS.1770 K-weighted, ungated: both are steady), each band's share
    # of the power as in the clips Seth picked (radio-clips/tone-beds: box-2-more-hum, fan-4-hvac), and seamless loops
    def lufs(x):
        y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
        y = signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y)
        return -0.691 + 10 * math.log10(np.mean(y[FS:] ** 2))
    run('noise', 23.3, 42, os.path.join(tmp, 'n.f32'))
    n = f32(os.path.join(tmp, 'n.f32')).astype(np.float64) * 0.5403
    for kind, hz in [('highpass', 20), ('lowpass', 9000)]:
        n = signal.lfilter(*signal.butter(2, hz, kind, fs=FS), n)
    ln = lufs(n)
    edges = [0, 100, 300, 1000, 3000, FS / 2]
    picked = {'fan': [-6.4, -3.8, -5.5, -11.7, -21.6], 'hvac': [-2.2, -4.7, -13.0, -27.1, -39.0]}
    for kind, want in picked.items():
        run('bed', kind, 7, os.path.join(tmp, 'b.f32'))
        b = f32(os.path.join(tmp, 'b.f32')).astype(np.float64)
        lb = lufs(np.concatenate([b, b]))
        check(f'{kind} as loud as Noise', abs(lb - ln) < 0.3, f'{lb - ln:+.2f} LU')
        p = np.abs(np.fft.rfft(b)) ** 2
        f = np.fft.rfftfreq(len(b), 1 / FS)
        got = [10 * math.log10(p[(f >= lo) & (f < hi)].sum() / p.sum()) for lo, hi in zip(edges, edges[1:])]
        err = max(abs(g - w) for g, w in zip(got, want))
        check(f'{kind} spectrum', err < 0.6, 'bands ' + ' '.join(f'{g:.1f}' for g in got) + f' dB, off by {err:.2f} at most')
        seam = abs(b[0] - b[-1]) / np.std(np.diff(b))
        check(f'{kind} loops without a seam', seam < 4, f'the turn-over step is {seam:.2f}× a typical step')

    # the rng: mulberry32 against core/rng.js
    rngjs = js_fn(os.path.join(GAME, 'src/core/rng.js'), 'rng')
    j = node(rngjs + ";const r=rng(987654321);for(let i=0;i<20;i++)console.log(r());").split()
    c = run('rng', 987654321, 20).split()
    check('rng', [float(v) for v in j] == [float(v) for v in c], '20 draws')

    # the panner: Web Audio's StereoPannerNode on stereo input
    worst = 0
    for p in [-1, -0.5, -0.2, 0, 0.3, 0.5, 1]:
        for l, r in [(1, 0), (0, 1), (0.5, -0.25)]:
            got = [float(v) for v in run('pan', p, l, r).split()]
            if p <= 0:
                x = (p + 1) * math.pi / 2
                want = [l + r * math.cos(x), r * math.sin(x)]
            else:
                x = p * math.pi / 2
                want = [l * math.cos(x), r + l * math.sin(x)]
            worst = max(worst, max(abs(a - b) for a, b in zip(got, want)))
    check('panner', worst < 1e-6, f'largest difference {worst:g}')

    # the crossfade: the game's lpCurve (32 points of v·sin or v·cos) read as setValueCurveAtTime reads it
    for way in ['in', 'out']:
        frames = 24000
        got = np.array([float(v) for v in run('env', way, 0.036, frames).split()])
        pts = [0.036 * (math.sin if way == 'in' else math.cos)(i / 31 * math.pi / 2) for i in range(32)]
        u = np.arange(frames + 1) / frames * 31
        k = np.minimum(u.astype(int), 30)
        want = np.array(pts)[k] + (np.array(pts)[k + 1] - np.array(pts)[k]) * (u - k)
        e = float(np.max(np.abs(got - want)))
        check(f'crossfade {way}', e < 1e-8, f'largest difference {e:g}')

    # the soundscapes: each room, fed a click, is the game's roomIR (run in node) to its end; each whole chain, on a
    # song, is the model of the game's graph
    data = json.load(open(os.path.join(REPO, 'radio', 'android', 'app', 'src', 'main', 'assets', 'radio-data.json')))
    stxt = os.path.join(tmp, 'scapes.txt')
    open(stxt, 'w').write(data['scapeText'])
    SC = json.loads(node(open(os.path.join(GAME, 'src', 'data', 'scapes.js')).read() + '\nprocess.stdout.write(JSON.stringify(SCAPES));'))
    roomir = js_fn(os.path.join(GAME, 'src', 'core', 'room.js'), 'roomIR')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, 'music/doppler/01.webm'), '-ss', '30', '-t', '4',
                    '-f', 'f32le', '-ac', '2', '-ar', str(FS), os.path.join(tmp, 'song.f32')], check=True)
    song = f32(os.path.join(tmp, 'song.f32')).reshape(-1, 2) * (0.18 * 0.2)
    song.astype(np.float32).tofile(os.path.join(tmp, 'song.f32'))
    print('soundscape cost, share of one core here:')
    irs = {}
    for S in SC:
        ir = None
        if S.get('room'):
            js = json.loads(node(roomir + f'\nconst [l, r] = roomIR({json.dumps(S["room"])}, {FS}, 1.3);'
                                 '\nprocess.stdout.write(JSON.stringify([Array.from(l), Array.from(r)]));'))
            ir = np.array(js, dtype=np.float64)
            irs[S['id']] = ir
            run('room', stxt, S['id'], ir.shape[1], os.path.join(tmp, 'room.f32'))
            c = f32(os.path.join(tmp, 'room.f32')).reshape(-1, 2).T
            e = db(float(np.max(np.abs(c - ir))), float(np.max(np.abs(ir))))
            check(f'room {S["id"]}', e < -100, f'{e:.1f} dB from the game\'s roomIR over {ir.shape[1] / FS:.2f} s')
        cpu = float(run('scape', stxt, S['id'], os.path.join(tmp, 'song.f32'), os.path.join(tmp, 'scaped.f32')).split()[1])
        got = f32(os.path.join(tmp, 'scaped.f32')).reshape(-1, 2)
        want = scape_model(S, song, ir)
        e = db(float(np.sqrt(np.mean((got - want) ** 2))), float(np.sqrt(np.mean(want ** 2))))
        check(f'soundscape {S["id"]}', e < -80, ('exact' if e < -300 else f'{e:.1f} dB') + ' from the model of the game\'s graph')
        print(f'  {S["id"]:9s} {100 * cpu:.3f}%')

    # the made rain: as loud as the game's storm bed was (−28.9 LUFS × MUS_VOL, which is −43.8 LUFS: about −44.7 dBFS
    # RMS for its spectrum), within 1 dB; its octave bands, against 1 kHz, within 2 dB of the design's v6 render
    # (docs/mallcore-rain-thunder-design.md)
    want = {125: 5.6, 250: 2.7, 500: 0.4, 1000: 0.0, 2000: 1.2, 4000: -1.9}
    for mmh in (8,):
        cpu = float(run('rain', 60, mmh, os.path.join(tmp, 'rain.f32')))
        r = f32(os.path.join(tmp, 'rain.f32')).reshape(-1, 2)
        ok = bool(np.isfinite(r).all())
        lvl = db(float(np.sqrt(np.mean(r ** 2))), 1.0)
        f, P = signal.welch(r.mean(1), FS, nperseg=8192)
        band = lambda c: 10 * math.log10(float(P[(f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)].sum()))
        got = {c: band(c) - band(1000) for c in want}
        off = max(abs(got[c] - want[c]) for c in want)
        name = f'{mmh} mm/h'
        check(f'rain {name}: level', ok and abs(lvl + 44.7) <= 1, f'{lvl:.1f} dBFS RMS')
        check(f'rain {name}: spectrum', off <= 2, 'octaves ' + ' '.join(f'{got[c]:+.1f}' for c in want) + f' (off by {off:.1f} dB at most)')
        print(f'  rain {name}: {100 * cpu:.3f}% of a core')

    # the rain placed in each soundscape (the placements Seth chose from clips, Dec 17): through its walls (Butterworth,
    # scipy's), near mono in Forecast, its room's echo (the game's roomIR), back to the dry rain's level
    PLACE = {'clean': (9000, 2, 0, 0, 0, 0), 'mall': (2500, 4, 0, 0, -8, -2.2), 'forecast': (1200, 4, 0, 0.85, 0, 1.4),
             'lobby': (3000, 4, 150, 0, -11, 5), 'vapor': (6000, 4, 0, 0, -7, -1.6)}
    rain = f32(os.path.join(tmp, 'rain.f32')).reshape(-1, 2)[:10 * FS].astype(np.float64)
    rain.astype(np.float32).tofile(os.path.join(tmp, 'rain10.f32'))
    print('rain placement cost, share of one core here:')
    for sid, (lp, order, hp, mono, room_db, gain_db) in PLACE.items():
        rate, cpu = map(float, run('place', stxt, sid, os.path.join(tmp, 'rain10.f32'), os.path.join(tmp, 'placed.f32')).split())
        got = f32(os.path.join(tmp, 'placed.f32')).reshape(-1, 2)
        y = signal.sosfilt(signal.butter(order, lp, 'low', fs=FS, output='sos'), rain, axis=0)
        if hp: y = signal.sosfilt(signal.butter(2, hp, 'high', fs=FS, output='sos'), y, axis=0)
        if mono: y = np.stack([(1 - mono / 2) * y[:, 0] + mono / 2 * y[:, 1], mono / 2 * y[:, 0] + (1 - mono / 2) * y[:, 1]], 1)
        if room_db:
            m = 0.5 * (y[:, 0] + y[:, 1])
            y = y + np.stack([signal.fftconvolve(m, irs[sid][c])[:len(m)] for c in (0, 1)], 1) * 10 ** (room_db / 20)
        want = y * 10 ** (gain_db / 20)
        e = db(float(np.sqrt(np.mean((got - want) ** 2))), float(np.sqrt(np.mean(want ** 2))))
        lvl = db(float(np.sqrt(np.mean(want[FS:] ** 2))), float(np.sqrt(np.mean(rain[FS:] ** 2))))
        check(f'rain in {sid}', e < -80 and rate == (0.85 if sid == 'vapor' else 1) and abs(lvl) < 1,
              f'{e:.1f} dB from the model, {lvl:+.1f} dB against the dry rain, speed {rate:g}')
        print(f'  {sid:9s} {100 * cpu:.3f}%')
    # Vapor's slowed rain: read in uneven pieces, it's the stream between its frames in a straight line
    x = np.random.default_rng(3).standard_normal((2 * FS, 2)).astype(np.float32)
    x.tofile(os.path.join(tmp, 'x2.f32'))
    run('slowed', 0.85, os.path.join(tmp, 'x2.f32'), os.path.join(tmp, 'slow.f32'))
    got = f32(os.path.join(tmp, 'slow.f32')).reshape(-1, 2)
    p = np.arange(len(got)) * 0.85
    want = np.stack([np.interp(p, np.arange(len(x)), x[:, c].astype(np.float64)) for c in (0, 1)], 1)
    e = float(np.max(np.abs(got - want)))
    check('rain slowed', len(got) > FS and e < 1e-5, f'{len(got)} frames, largest difference {e:g}')

    # ATC and the PA against the game's own code (game.mjs: mallsort/src/view/atc.js and pa.js, the Web Audio parts in
    # Chromium), on the same draws: a transmission before its radio chain and the PA's phone line exactly; a whole
    # transmission, a lone mic click and a whole announcement (a live page, a recorded message) as Chromium renders them
    stx = os.path.join(tmp, 'speech.txt')
    open(stx, 'w').write(data['speechText'])
    live = data['speechText'].split('\npa ')[1].split()[0]
    rec = live.index('0') + 1
    clip = lambda kind, n, rate, out: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, f'music/{kind}/{n:03d}.webm'),
                                                     '-f', 'f32le', '-ac', '1', '-ar', str(rate), out], check=True)
    sp = lambda n: os.path.join(tmp, n)
    clip('atc', 1, 24000, sp('atc24.f32')); clip('pa', 1, 8000, sp('pa8.f32')); clip('pa', rec, 24000, sp('pa24.f32'))
    jobs = [dict(kind='atckeyed', sp=sp('atc24.f32'), q=0.8, het=True, seed=7, out=sp('js-x.f32'), out2=sp('js-tail.f32')),
            dict(kind='paline', sp=sp('pa8.f32'), feed=1, seed=9, out=sp('js-line.f32')),
            dict(kind='atctx', sp=sp('atc24.f32'), q=0.3, het=False, seed=11, secs=6, out=sp('js-atc.f32')),
            dict(kind='atctx', sp=None, q=0.5, het=False, seed=12, secs=1, out=sp('js-click.f32')),
            dict(kind='pa', sp=sp('pa8.f32'), live=True, feed=1, seed=13, secs=14, out=sp('js-pa-live.f32')),
            dict(kind='pa', sp=sp('pa24.f32'), live=False, feed=0, seed=14, secs=30, out=sp('js-pa-rec.f32'))]
    json.dump(jobs, open(sp('jobs.json'), 'w'))
    subprocess.run(['node', os.path.join(HERE, 'game.mjs'), REPO, sp('jobs.json')], check=True)
    run('atckeyed', stx, 0.8, 1, 7, sp('atc24.f32'), sp('n-x.f32'), sp('n-tail.f32'))
    run('paline', 9, 1, sp('pa8.f32'), sp('n-line.f32'))
    run('atctx', stx, 0.3, 0, 11, sp('atc24.f32'), sp('n-atc.f32'))
    run('atctx', stx, 0.5, 0, 12, '-', sp('n-click.f32'))
    run('pa', 1, 13, 1, sp('pa8.f32'), sp('n-pa-live.f32'))
    run('pa', 0, 14, 0, sp('pa24.f32'), sp('n-pa-rec.f32'))

    # Chromium renders in stereo (a transmission is the same on both sides) and in single precision, which the radio
    # chain's filters carry to about −95 dB; the PA's convolver and compressor, to about −70 dB
    def same(name, js, n, stereo, limit, chromium=True):
        a, b = f32(sp(js)), f32(sp(n))
        if stereo:
            a, b = a.reshape(-1, 2), b.reshape(-1, 2)
        elif chromium:
            a = a.reshape(-1, 2)[:, 0]
        m = min(len(a), len(b))
        if limit is None:
            e = float(np.max(np.abs(a[:m] - b[:m]))) if m else 1.0
            check(name, m > 0 and e == 0 and len(a) == len(b), f'{m} samples, largest difference {e:g}')
        else:
            # past the shorter of the two: the end of the room's tail, which the engine lets go below −80 dB
            peak = float(np.max(np.abs(a[:m])))
            tail = float(np.max(np.abs(np.concatenate([a[m:].ravel(), b[m:].ravel()])))) if max(len(a), len(b)) > m else 0.0
            e = db(float(np.max(np.abs(a[:m] - b[:m]))), peak)
            check(name, e < limit and db(tail, peak) < -75, f'{e:.1f} dB from the game in Chromium')
    same('atc before its radio chain', 'js-x.f32', 'n-x.f32', False, None, False)
    same('atc squelch tail', 'js-tail.f32', 'n-tail.f32', False, None, False)
    same('pa phone line', 'js-line.f32', 'n-line.f32', False, None, False)
    same('atc transmission', 'js-atc.f32', 'n-atc.f32', False, -90)
    same('atc mic click', 'js-click.f32', 'n-click.f32', False, -90)
    same('pa live page', 'js-pa-live.f32', 'n-pa-live.f32', True, -60)
    same('pa recorded message', 'js-pa-rec.f32', 'n-pa-rec.f32', True, -60)

    # bringing a clip down from Android's 48 kHz to the game's 24 and 8 kHz: tones up to 0.375 of the new rate pass
    # untouched, tones above its Nyquist are gone
    for k, rate in [(2, 24000), (6, 8000)]:
        t = np.arange(FS * 2) / FS
        keep = [rate * f for f in (0.0125, 0.0417, 0.125, 0.25, 0.375)]
        drop = rate * 0.62
        x = sum(0.15 * np.sin(2 * np.pi * f * t) for f in keep) + 0.15 * np.sin(2 * np.pi * drop * t)
        x.astype(np.float32).tofile(sp('d.f32'))
        run('down', rate, sp('d.f32'), sp('dn.f32'))
        y = f32(sp('dn.f32')).astype(np.float64)
        tt = np.arange(len(y)) / rate
        want = sum(0.15 * np.sin(2 * np.pi * f * tt) for f in keep)
        mid = slice(rate // 4, len(y) - rate // 4)
        e = db(float(np.max(np.abs(y[mid] - want[mid]))), 0.15)
        check(f'down to {rate // 1000} kHz', len(y) == len(x) // k and e < -80, f'{e:.1f} dB from the ideal')

    # the schedule, on four exchanges and three PA messages: the first ATC 4 to 12 s in, the first PA 30 to 90 s,
    # then 22 to 46 s between transmissions (from one's end) and 2 to 5 minutes between messages
    sd = os.path.join(tmp, 'sd')
    os.makedirs(os.path.join(sd, 'atc')); os.makedirs(os.path.join(sd, 'pa'))
    L = data['speechText'].split('\n')
    xs = [l for l in L if l.startswith('atc_x ')][:4]
    sub = [l for l in L if not l.startswith('atc_x ') and not l.startswith('pa ')] + xs + [f'pa {live[:3]} ' + L[-1].split()[2]]
    open(os.path.join(sd, 'speech.txt'), 'w').write('\n'.join(sub))
    used = sorted({int(v) for l in xs for v in l.split()[1::3] if int(v) > 0})
    stereo = lambda kind, n: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, f'music/{kind}/{n:03d}.webm'),
                                             '-f', 'f32le', '-ac', '2', '-ar', str(FS), os.path.join(sd, kind, f'{n:03d}.webm')], check=True)
    for n in used: stereo('atc', n)
    for n in (1, 2, 3): stereo('pa', n)
    log = run('speak', sd, os.path.join(sd, 'speech.txt'), 400).splitlines()
    atc = [float(l.split()[1]) for l in log if l.startswith('atc ')]
    pa = [float(l.split()[1]) for l in log if l.startswith('pa ')]
    cpu = float([l for l in log if l.startswith('cpu')][0].split()[1])
    out = f32(os.path.join(sd, 'speak.f32'))
    ok = len(atc) >= 5 and 4 <= atc[0] <= 12.2 and all(22 <= b - a <= 46 + 40 for a, b in zip(atc, atc[1:]))
    check('atc schedule', ok, 'starts ' + ' '.join(f'{v:g}' for v in atc) + ' s')
    ok = len(pa) >= 2 and 30 <= pa[0] <= 90.2 and all(120 <= b - a <= 300 + 30 for a, b in zip(pa, pa[1:]))
    check('pa schedule', ok, 'starts ' + ' '.join(f'{v:g}' for v in pa) + ' s')
    check('speech: no clipping or NaN', bool(np.isfinite(out).all()) and float(np.max(np.abs(out))) <= 1.0,
          f'peak {float(np.max(np.abs(out))):.3f}')
    print(f'  ATC and PA at 5: {100 * cpu:.3f}% of a core')

    # the whole mix on real files: six songs cut to 12 s
    for i, n in enumerate('abcdef'):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, f'music/doppler/{i + 1:02d}.webm'), '-t', '12',
                        '-f', 'f32le', '-ac', '2', '-ar', str(FS), os.path.join(tmp, f'{n}.f32')], check=True)
    secs = 90
    log = run('mix', tmp, secs).splitlines()
    started = [(float(l.split()[0]), l.split()[1].split(':')[1]) for l in log if ' 1:' in l]
    cpu = float([l for l in log if l.startswith('cpu')][0].split()[1])
    out = f32(os.path.join(tmp, 'out.f32')).reshape(-1, 2)
    ids = [s for _, s in started]
    check('songs in order', ids[:5] == list('abcde'), ' '.join(ids))
    # each song hands over ½ s before its end: 11.5 s apart, give or take the worker's 0.2 s rounds that report it;
    # the pause from 40 to 42 s holds the music for 1.7 s (it plays on through the ⅓ s fade-out)
    gaps = [round(b[0] - a[0], 2) for a, b in zip(started, started[1:])]
    ok = all(abs(g - 11.5) <= 0.21 or abs(g - 13.2) <= 0.21 for g in gaps) and sum(abs(g - 13.2) <= 0.21 for g in gaps) == 1
    check('song handovers', ok, 'gaps ' + ' '.join(f'{g:g}' for g in gaps) + ' s')
    check('no clipping or NaN', bool(np.isfinite(out).all()) and float(np.max(np.abs(out))) <= 1.0,
          f'peak {float(np.max(np.abs(out))):.3f}')
    rms = lambda a, b: float(np.sqrt(np.mean(out[int(a * FS):int(b * FS)] ** 2)))
    paused = rms(40.4, 41.9)
    check('pause is silent', paused == 0, f'rms {paused:g} from 40.4 to 41.9 s')
    playing = rms(20, 39)
    check('playing is heard', playing > 0.01, f'rms {playing:.4f} ({20 * math.log10(playing):.1f} dBFS) from 20 to 39 s')

    # the next song replaced (a filter or a thumb changed, ⏮, a song picked): the one waiting is dropped though already
    # loaded, the new one comes next; replaced and skipped to, it starts as soon as it's loaded
    log = [l.split() for l in run('replace', tmp).splitlines()]
    order = [s for _, s in log]
    at = {s: float(t) for t, s in log}
    ok = order[:3] == ['a', 'c', 'd'] and 'b' not in order and 20 <= at['d'] <= 20.6
    check('next song replaced', ok, ' '.join(f'{s} {t}' for t, s in log))

    # the render's cost alone (decoding is Android's, on its own threads), as a share of one core of this machine
    print('render cost, share of one core here:')
    for layers, scape in [('m', 'clean'), ('mn', 'clean'), ('mfh', 'clean'), ('mrn', 'clean'), ('mrn', 'mall'), ('mrn', 'vapor'), ('mrnfh', 'mall')]:
        c = float(run('cpu', tmp, 120, layers, stxt, scape))
        print(f'  {layers:4s} {scape:6s} {100 * c:.3f}%')

    print('\nall passed' if not fails else f'\n{len(fails)} failed: ' + ', '.join(fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
