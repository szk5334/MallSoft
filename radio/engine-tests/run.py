#!/usr/bin/env python3
"""MallCore Radio's engine tests, on Linux. Builds the engine with its test driver, then checks each piece against
what it models: the biquads against scipy's Butterworth, the noise and the rng against the game's own JS (run in
node), the panner and the crossfade against the Web Audio spec, and the whole mix (song handovers, the storm, Noise,
pausing) on real files. Ends with the render's CPU cost.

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

    # the whole mix on real files: six songs cut to 12 s, the storm's bed and thunder
    for i, n in enumerate('abcdef'):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, f'music/doppler/{i + 1:02d}.webm'), '-t', '12',
                        '-f', 'f32le', '-ac', '2', '-ar', str(FS), os.path.join(tmp, f'{n}.f32')], check=True)
    for n, t in [('bed', None), ('thunder', 130)]:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(GAME, f'music/storm/{n}.webm'), *(['-t', str(t)] if t else []),
                        '-f', 'f32le', '-ac', '2', '-ar', str(FS), os.path.join(tmp, f'{n}.f32')], check=True)
    secs = 90
    log = run('mix', tmp, secs).splitlines()
    started = [(float(l.split()[0]), l.split()[1].split(':')[1]) for l in log if ' 1:' in l]
    claps = int([l for l in log if l.startswith('claps')][0].split()[1])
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
    check('thunder', claps >= 1, f'{claps} claps in {secs} s')

    # the render's cost alone (decoding is Android's, on its own threads), as a share of one core of this machine
    print('render cost, share of one core here:')
    for layers in ['m', 'mn', 'msn']:
        c = float(run('cpu', tmp, 120, layers))
        print(f'  {layers:4s} {100 * c:.3f}%')

    print('\nall passed' if not fails else f'\n{len(fails)} failed: ' + ', '.join(fails))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
