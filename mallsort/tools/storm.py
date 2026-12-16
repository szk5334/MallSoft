#!/usr/bin/env python3
"""Storm, the ambience: a rain bed and a pool of thunder claps, cut from two field recordings, that the game shuffles
so the storm never repeats (view/storm.js).

  Thunderstorm 1.wav by icmusic (https://freesound.org/s/37564/), CC BY 4.0: the rain bed and claps
  Thunderstorm.WAV by inchadney (https://freesound.org/s/19037/), CC BY 4.0: claps

Usage: storm.py IC.wav INCH.wav OUTDIR [--js src/data/storm.js] [--sample SECONDS]
Writes OUTDIR/bed.webm (the rain, quietest to heaviest) and OUTDIR/thunder.webm (the claps end to end, a second apart),
Opus 48 kbps, and OUTDIR/storm.json (where each clap came from); with --js, the game's data (data/storm.js); with
--sample, OUTDIR/sample.wav: the game's shuffle rendered for that long. Needs numpy, scipy, soundfile, pyloudnorm,
ffmpeg. The music goes to music/storm/ (served as plain files).
"""
import sys, re, subprocess, json, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import butter, sosfiltfilt, resample_poly, stft, istft

FS = 48000
BED_LUFS = -22.7          # the old Rain's loudness, so its volume setting carries over
CLAP_OVER = 9.0           # a clap's loudest 400 ms at full, above the bed (LUFS)
BED_FILE = -6.0           # the bed sits this far down in its file, and the claps CLAP_FILE, for headroom (a raindrop
CLAP_FILE = -8.0          # thumps the mic at 178 s); the game puts both back (STORM.lufs, STORM.clapGain)

def load(p):
    x, fs = sf.read(p, always_2d=True)
    if fs != FS: x = resample_poly(x, FS // np.gcd(FS, fs), fs // np.gcd(FS, fs), axis=0)
    return x

def bands(m):
    lo = sosfiltfilt(butter(4, 200, 'low', fs=FS, output='sos'), m)
    hi = sosfiltfilt(butter(4, 2000, 'high', fs=FS, output='sos'), m)
    w = FS // 10; n = len(m) // w
    db = lambda s: 10 * np.log10(np.mean(s[:n * w].reshape(n, w) ** 2, 1) + 1e-12)
    return db(lo), db(hi)

def events(x):
    """thunder in a recording: stretches whose lows (under 200 Hz) rise 12 dB over their minute's floor, joined when
    under 3 s apart; each (start, end, peak excess) in s"""
    L, H = bands(x.mean(1)); n = len(L)
    fl = np.array([np.percentile(L[max(0, i - 300):i + 300], 20) for i in range(n)]); ex = L - fl
    ev = []; i = 0
    while i < n:
        if ex[i] > 12:
            s = i
            while s > 0 and ex[s] > 4 and i - s < 40: s -= 1
            e = i; pk = i
            while e < n and (ex[e] > 4 or e - pk < 20):
                if L[e] > L[pk]: pk = e
                e += 1
            while e < n and ex[e] > 2 and e - s < 300: e += 1
            if ev and s / 10 - ev[-1][1] < 3: ev[-1] = (ev[-1][0], e / 10, max(ev[-1][2], ex[pk]))
            else: ev.append((s / 10, e / 10, ex[pk]))
            i = e
        i += 1
    return ev, H

def body(x, e):
    """how far a clap rises over the rain before it, 60–250 Hz, in dB: real thunder has body there; a thump that's
    only infrasound (wind, a truck, the mic) doesn't"""
    m = x.mean(1); f = sosfiltfilt(butter(4, (60, 250), 'band', fs=FS, output='sos'), m)
    t0, t1, _ = e; a, b = int(t0 * FS), int(min(t1, t0 + 6) * FS)
    r0 = max(0, int((t0 - 8) * FS)); r1 = max(r0 + FS, int((t0 - 1) * FS))
    return 10 * np.log10(np.max([np.mean(f[i:i + FS // 2] ** 2) for i in range(a, b - FS // 2, FS // 10)]) / np.mean(f[r0:r1] ** 2))

def derain(clip, rain):
    """the rain taken out from under a clap (so it lies over the bed without doubling it): a Wiener-style gain per
    frequency from the rain just before it, floored at −20 dB (what's left hides under the bed)"""
    n = 2048
    _, _, R = stft(rain.mean(1), FS, nperseg=n)
    N = np.median(np.abs(R) ** 2, 1, keepdims=True) * 1.6
    _, _, X = stft(clip.mean(1), FS, nperseg=n)
    P = np.abs(X) ** 2
    G = np.maximum(1 - N / np.maximum(P, 1e-20), 0.01) ** 0.5
    G = np.maximum(G, 0.1)
    from scipy.ndimage import uniform_filter
    G = uniform_filter(G, size=(3, 5))
    out = []
    for c in range(clip.shape[1]):
        _, _, Y = stft(clip[:, c], FS, nperseg=n)
        _, y = istft(Y * G, FS, nperseg=n); out.append(y[:len(clip)])
    return np.stack(out, 1)

def fade(x, a, b):
    x = x.copy(); na, nb = int(a * FS), int(b * FS)
    x[:na] *= np.sin(np.linspace(0, np.pi / 2, na))[:, None] ** 2
    x[-nb:] *= np.cos(np.linspace(0, np.pi / 2, nb))[:, None] ** 2
    return x

def mloud(x, meter):
    """the loudest 400 ms (momentary loudness), LUFS"""
    w, h = int(0.4 * FS), int(0.1 * FS)
    return max(meter.integrated_loudness(x[i:i + w]) for i in range(0, len(x) - w, h))

HEADER = '''// ---------- the storm's data ----------
// Made by tools/storm.py from two field recordings (never edit by hand): bed, the rain bed's length in s
// (music/storm/bed.webm, quietest rain to heaviest); lufs, its loudness as encoded; clapGain, the thunder's gain over
// the bed's (music/storm/thunder.webm); claps, each clap's [start, length] in s in thunder.webm.
'''

def main(ic_p, inch_p, out, js=None, sample=0):
    meter = pyln.Meter(FS, block_size=0.4)
    hp = butter(2, 30, 'high', fs=FS, output='sos')
    lp = butter(4, 3500, 'low', fs=FS, output='sos')     # a clap's highs are mostly rain the derain left behind
    src = {'ic': load(ic_p), 'inch': load(inch_p)}
    clips, info, beds = [], [], []
    for name, x in src.items():
        ev, H = events(x)
        # the bed (icmusic's only, the heavier rain): the stretches between thunder, 2 s clear of it, 25 s or longer
        if name == 'ic':
            t = 2.0
            for (t0, t1, _) in ev + [(len(x) / FS, 0, 0)]:
                if t0 - 2 - t >= 25: beds.append((t, t0 - 2, float(np.median(H[int(t * 10):int((t0 - 2) * 10)]))))
                t = max(t, t1 + 2)
        for e in ev:
            t0, t1, over = e
            if t1 - t0 < 2 or body(x, e) < 8: continue
            a, b = max(0, t0 - 1.5), min(len(x) / FS - 0.1, t1 + 5)
            r0 = max(0, t0 - 9); r1 = max(r0 + 2, t0 - 1.5)
            c = derain(x[int(a * FS):int(b * FS)], x[int(r0 * FS):int(r1 * FS)])
            c = fade(sosfiltfilt(lp, sosfiltfilt(hp, c, axis=0), axis=0), 0.4, 3.0)
            clips.append(c); info.append(dict(src=name, at=round(a, 1), len=round(b - a, 1)))
    # the bed: its stretches quietest rain to heaviest, each crossfading 6 s into the next
    beds.sort(key=lambda s: s[2]); X = 6 * FS
    bed = None
    for (t0, t1, h) in beds:
        s = sosfiltfilt(hp, src['ic'][int(t0 * FS):int(t1 * FS)], axis=0)
        if bed is None: bed = s; continue
        u = np.linspace(0, np.pi / 2, X)[:, None]
        bed = np.concatenate([bed[:-X], bed[-X:] * np.cos(u) + s[:X] * np.sin(u), s[X:]])
    bed *= 10 ** ((BED_LUFS - meter.integrated_loudness(bed)) / 20)
    # each clap at CLAP_OVER over the bed at its loudest; they're laid end to end with a second of silence between
    th, at = [], 0.0
    for c, d in zip(clips, info):
        g = 10 ** ((BED_LUFS + CLAP_OVER - mloud(c, meter)) / 20); c = c * g
        d.update(start=round(at, 3), dur=round(len(c) / FS, 3), peak=round(20 * np.log10(np.abs(c).max()), 1))
        th += [c, np.zeros((FS, 2))]; at += len(c) / FS + 1
    th = np.concatenate(th) * 10 ** (CLAP_FILE / 20)
    for nm, y in (('bed', bed * 10 ** (BED_FILE / 20)), ('thunder', th)):
        sf.write(f'{out}/{nm}.wav', y.astype(np.float32), FS, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{out}/{nm}.wav', '-c:a', 'libopus', '-b:a', '48k', '-vbr', 'on',
                        f'{out}/{nm}.webm'], check=True)
        r = subprocess.run(['ffmpeg', '-nostats', '-i', f'{out}/{nm}.webm', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                           capture_output=True, text=True).stderr
        tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1]); assert tp <= -2.0, (nm, tp); print(nm, 'true peak', tp)
    if js:
        lufs = round(BED_LUFS + BED_FILE, 1); cg = round(10 ** ((BED_FILE - CLAP_FILE) / 20), 4)
        cl = ','.join(f'[{d["start"]},{d["dur"]}]' for d in info)
        open(js, 'w').write(HEADER + f'const STORM = {{ bed: {round(len(bed) / FS, 1)}, lufs: {lufs}, clapGain: {cg},\n  claps: [{cl}] }};\n')
    json.dump(dict(bed=round(len(bed) / FS, 1), beds=[(round(a, 1), round(b, 1), round(h, 1)) for a, b, h in beds], claps=info), open(f'{out}/storm.json', 'w'), indent=1)
    print(f'bed {len(bed) / FS:.0f} s from {len(beds)} stretches; {len(clips)} claps, {len(th) / FS:.0f} s')
    for d in info: print('  ', d)
    if sample: render(bed, th, info, sample, f'{out}/sample.wav')

# ---------- the game's shuffle (view/storm.js), rendered ----------
HOP = (50, 110); HOP_X = 8          # the bed jumps to a new spot every 50–110 s, crossfading 8 s
GAP = (110, 30); GAP_MIN = 12       # mean time between claps, calm to wild; never under 12 s
RATE = (0.82, 1.06)                 # a clap's speed (and pitch)
def activity(t, ph):
    """the storm's mood, 0 calm to 1 wild: two slow waves (7 and 17 min) from random starting points"""
    return float(np.clip(0.5 + 0.3 * np.sin(2 * np.pi * t / 420 + ph[0]) + 0.25 * np.sin(2 * np.pi * t / 1020 + ph[1]), 0, 1))

def render(bed, th, info, secs, path, seed=7):
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 2 * np.pi, 2)
    n = int(secs * FS); out = np.zeros((n, 2)); B = len(bed) / FS
    # the bed: two copies crossfading from spot to spot, the spot following the mood (heavier rain when it's wild)
    t = 0.0; cur = None
    while t < secs:
        a = activity(t, ph); spot = np.clip(a * (B - 130) + rng.uniform(-40, 40), 0, B - 125)
        hop = rng.uniform(*HOP)
        seg = bed[int(spot * FS):int((spot + hop + HOP_X) * FS)]
        seg = seg.copy(); u = np.linspace(0, np.pi / 2, HOP_X * FS)[:, None]
        if t > 0: seg[:HOP_X * FS] *= np.sin(u)
        seg[-HOP_X * FS:] *= np.cos(u)
        i = int(t * FS); m = min(len(seg), n - i); out[i:i + m] += seg[:m]; t += hop
    # the claps: from a bag (each heard before any comes again), at a random distance: far ones quieter and duller
    t = rng.uniform(4, 15); bag = []
    while t < secs:
        a = activity(t, ph)
        if not bag: bag = list(rng.permutation(len(info)))
        d = info[bag.pop()]
        c = th[int(d['start'] * FS):int((d['start'] + d['dur']) * FS)] * 10 ** (-CLAP_FILE / 20)
        r = rng.uniform(*RATE); c = resample_poly(c, 100, int(round(100 * r)), axis=0)
        near = rng.beta(1 + 3 * a, 3 - a)                # wild storms come closer
        g = 10 ** (-12 * (1 - near) / 20); cut = 700 * (8000 / 700) ** near
        c = sosfiltfilt(butter(2, min(cut, 20000), 'low', fs=FS, output='sos'), c, axis=0) * g
        p = rng.uniform(-0.5, 0.5) * near; l, rr = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
        c = np.stack([c[:, 0] * l * 1.414, c[:, 1] * rr * 1.414], 1)
        i = int(t * FS); m = min(len(c), n - i); out[i:i + m] += c[:m]
        print(f"  clap {int(t) // 60}:{int(t) % 60:02d} {d['src']} {d['at']} near {near:.2f} rate {r:.2f}")
        mean = GAP[0] + (GAP[1] - GAP[0]) * a
        t += max(GAP_MIN, rng.exponential(mean))
    for k in range(0, int(secs), 30): print(f'  {k // 60}:{k % 60:02d} mood {activity(k, ph):.2f}')
    sf.write(path, out.astype(np.float32), FS, subtype='FLOAT')
    print('sample peak', round(20 * np.log10(np.abs(out).max()), 1), 'dBFS')

if __name__ == '__main__':
    a = sys.argv[1:]; s = 0; js = None
    if '--sample' in a: i = a.index('--sample'); s = float(a[i + 1]); del a[i:i + 2]
    if '--js' in a: i = a.index('--js'); js = a[i + 1]; del a[i:i + 2]
    main(*a, js=js, sample=s)
