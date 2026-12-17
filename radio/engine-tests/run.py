#!/usr/bin/env python3
"""MallCore Radio's engine tests, on Linux. Builds the engine with its test driver, then checks each piece against
what it models: the biquads against scipy's Butterworth, the noise and the rng against the game's own JS (run in
node), the panner and the crossfade against the Web Audio spec, the soundscapes (each room against the game's roomIR,
each whole chain against a model of the game's Web Audio graph), the made rain (its level and spectrum against the
design's), and the whole mix (song handovers, Rain, Noise, pausing) on real files. Ends with the render's CPU cost.

    python3 radio/engine-tests/run.py      (needs cmake, a C++17 compiler, ffmpeg, node, numpy, scipy)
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
    for S in SC:
        ir = None
        if S.get('room'):
            js = json.loads(node(roomir + f'\nconst [l, r] = roomIR({json.dumps(S["room"])}, {FS}, 1.3);'
                                 '\nprocess.stdout.write(JSON.stringify([Array.from(l), Array.from(r)]));'))
            ir = np.array(js, dtype=np.float64)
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
    for motion in (1, 0):
        cpu = float(run('rain', 60, motion, 8, os.path.join(tmp, 'rain.f32')))
        r = f32(os.path.join(tmp, 'rain.f32')).reshape(-1, 2)
        ok = bool(np.isfinite(r).all())
        lvl = db(float(np.sqrt(np.mean(r ** 2))), 1.0)
        f, P = signal.welch(r.mean(1), FS, nperseg=8192)
        band = lambda c: 10 * math.log10(float(P[(f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)].sum()))
        got = {c: band(c) - band(1000) for c in want}
        off = max(abs(got[c] - want[c]) for c in want)
        name = 'moving' if motion else 'still'
        check(f'rain {name}: level', ok and abs(lvl + 44.7) <= 1, f'{lvl:.1f} dBFS RMS')
        check(f'rain {name}: spectrum', off <= 2, 'octaves ' + ' '.join(f'{got[c]:+.1f}' for c in want) + f' (off by {off:.1f} dB at most)')
        print(f'  rain {name}: {100 * cpu:.3f}% of a core')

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

    # the render's cost alone (decoding is Android's, on its own threads), as a share of one core of this machine
    print('render cost, share of one core here:')
    for layers, scape in [('m', 'clean'), ('mn', 'clean'), ('mrn', 'clean'), ('mrn', 'mall'), ('mrn', 'vapor')]:
        c = float(run('cpu', tmp, 120, layers, stxt, scape))
        print(f'  {layers:4s} {scape:6s} {100 * c:.3f}%')

    print('\nall passed' if not fails else f'\n{len(fails)} failed: ' + ', '.join(fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
