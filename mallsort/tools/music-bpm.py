#!/usr/bin/env python3
"""Each song's tempo (BPM), for the music's tempo-aware shuffle.

For each playlist in src/data/music.js, every song (music/<id>/01.webm, 02.webm, …) is decoded to mono 22.05 kHz and
its beats tracked (librosa) four times: the middle 90 s, and 60 s from 15%, 45% and 70% of the way in (a tighter
tracker, the tempo from the median gap between beats). Readings more than half again off the median are taken as
half- or double-time and folded to its octave; the song's tempo is the median of the four, to one place.
Prints each playlist's bpm list to paste into src/data/music.js.
Usage: python3 tools/music-bpm.py [ROOT]   (needs librosa and ffmpeg; rerun when a playlist's songs change)"""
import json, re, statistics, subprocess, sys, pathlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
SR = 22050
def load(f):
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(f), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32)
def middle(y):
    import librosa
    n = len(y); mid = y[max(0, n // 2 - 45 * SR): n // 2 + 45 * SR]
    t, _ = librosa.beat.beat_track(onset_envelope=librosa.onset.onset_strength(y=mid, sr=SR), sr=SR)
    return float(np.atleast_1d(t)[0])
def window(y):
    import librosa
    oenv = librosa.onset.onset_strength(y=y, sr=SR, hop_length=256)
    _, b = librosa.beat.beat_track(onset_envelope=oenv, sr=SR, hop_length=256, start_bpm=120, tightness=200)
    ib = np.diff(librosa.frames_to_time(b, sr=SR, hop_length=256))
    return 60 / float(np.median(ib)) if len(ib) > 8 else float('nan')
def tempo(f):
    y = load(f); n = len(y)
    xs = [round(window(y[int(n * a):int(n * a) + 60 * SR]), 1) for a in (0.15, 0.45, 0.7)] + [round(middle(y), 1)]
    xs = [x for x in xs if x == x]
    m = statistics.median(xs)
    return round(statistics.median([x * 2 if x < m / 1.5 else x / 2 if x > m * 1.5 else x for x in xs]), 1)
if __name__ == '__main__':
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    src = (root / 'src/data/music.js').read_text()
    for pid in re.findall(r"\{ id: '(\w+)'", src):
        files = sorted((root / 'music' / pid).glob('[0-9][0-9].webm'))
        with ProcessPoolExecutor(2) as ex: bpm = list(ex.map(tempo, files))
        print(f'{pid} ({len(files)} songs): bpm: ' + json.dumps(bpm, separators=(',', ':')))
