#!/usr/bin/env python3
"""Each song's tempo (BPM, for the tempo-matched shuffle) and tempo group (Slow, Mid, Upbeat, for Options → Tempo).

Seth's blocks of six were made slow, mid, upbeat, mid, slow, upbeat, but songs don't always land
where they were meant to, so each song is measured instead. Two readings of its tempo: the beat tracker's
(tools/music-bpm.py's tempo(): four stretches, on a coarse grid) and the peak of its onset envelope's autocorrelation
over the whole song (hop 256 at 22.05 kHz, interpolated: finer), each folded into 70–140 BPM. A reading under 88.5 is slow, under 97.8 mid
(halfway, in ratio, between the groups' middles: about 85, 92 and 104 BPM), else upbeat; one at 115 or more could be a
fast song or a slow one heard at double time, so it counts as either. A song stays in the group its place gives it if
either reading allows it; it moves only if both readings put it in the same other group; if they can't agree it stays
(and is printed, to check by ear). Its tempo is then the reading that fits its group, the finer one first (a reading
of 115+ in the slow group is taken at half); with none, the finer one. Prints each playlist's bpm list and tiers string
to paste into src/data/music.js ('s', 'm', 'u'), and writes the readings to READINGS (json) to rerun from them.
Usage: python3 tools/music-tiers.py [ROOT] [--readings FILE]   (needs librosa, numpy, ffmpeg; the
readings are measured afresh unless FILE has them)"""
import importlib.util, json, math, os, re, subprocess, sys, pathlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
SR, HOP = 22050, 256
PLACE = ['s', 'm', 'u', 'm', 's', 'u']
def acf_bpm(f):
    import librosa
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    env = librosa.onset.onset_strength(y=np.frombuffer(raw, np.float32), sr=SR, hop_length=HOP); e = env - env.mean(); n = len(e)
    F = np.fft.rfft(e, 2 * n); ac = np.fft.irfft(F * np.conj(F))[:n]; fps = SR / HOP
    lo, hi = int(fps * 60 / 200), int(fps * 60 / 55) + 1; k = int(np.argmax(ac[lo:hi])) + lo
    a, b, c = ac[k - 1], ac[k], ac[k + 1]; d = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0
    return 60 * fps / (k + d)
def fold(b):
    while b >= 140: b /= 2
    while b < 70: b *= 2
    return b
def groups(t): return {'s'} if t < 88.5 else {'m'} if t < 97.8 else {'u'} if t < 115 else {'u', 's'}
def place(n): return PLACE[(n - 1) % 6]
GROUP = {'s': 'slow', 'm': 'mid', 'u': 'up'}
def tracker_bpm(f):
    spec = importlib.util.spec_from_file_location('music_bpm', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'music-bpm.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m.tempo(f)
def readings(f): return [round(float(acf_bpm(f)), 2), round(float(tracker_bpm(f)), 1)]
# the song's tempo: the reading (finer first) that fits group g, a 115+ one halved for slow; else the finer one
def tempo_in(g, a, b):
    for t in (fold(a), fold(b)):
        if g in groups(t): return round(t / 2 if t >= 115 and g == 's' else t, 1)
    return round(fold(a), 1)
if __name__ == '__main__':
    args = sys.argv[1:]; rfile = None
    if '--readings' in args: i = args.index('--readings'); rfile = args[i + 1]; del args[i:i + 2]
    root = pathlib.Path(args[0] if args else '.')
    src = (root / 'src/data/music.js').read_text()
    R = json.load(open(rfile)) if rfile and os.path.exists(rfile) else {}
    for m in re.finditer(r"\{ id: '(\w+)', name: '[^']*', gain: (\[[^\]]*\]),\s*bpm: \[[^\]]*\](?:,\s*titles: (\[.*?\]))?", src, re.S):
        pid, gain = m.group(1), json.loads(m.group(2)); titles = json.loads(m.group(3)) if m.group(3) else [None] * len(gain)
        keys = [f'{pid}/{i + 1:02d}' for i, g in enumerate(gain) if g is not None]
        todo = [k for k in keys if k not in R]
        with ProcessPoolExecutor(2) as ex: R.update(zip(todo, ex.map(readings, [root / 'music' / f'{k}.webm' for k in todo])))
        tiers, bpm = [], []
        for i, g in enumerate(gain):
            k = f'{pid}/{i + 1:02d}'
            if g is None: tiers.append(place(i + 1)); bpm.append(None); continue
            a, b = R[k]; p, ga, gb = place(i + 1), groups(fold(a)), groups(fold(b))
            if p in ga or p in gb: t = p
            elif len(ga) == 1 and ga == gb: t = next(iter(ga))
            elif len(ga & gb) == 1: t = next(iter(ga & gb))
            else: t = p; print(f'  {k} unclear, left {GROUP[p]}: {titles[i]}', file=sys.stderr)
            tiers.append(t); bpm.append(tempo_in(t, a, b))
        print(f"{pid}: bpm: {json.dumps(bpm, separators=(',', ':'))}")
        print(f"{pid}: tiers: '{''.join(tiers)}'")
    if rfile: json.dump(R, open(rfile, 'w'), indent=0)
