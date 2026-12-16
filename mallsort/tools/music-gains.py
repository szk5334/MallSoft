#!/usr/bin/env python3
"""Each song's own gain, so every song plays as loud as the music's level in the game.

For each playlist in src/data/music.js, measures the integrated loudness of its songs (music/<id>/01.webm, 02.webm, …)
with ffmpeg's ebur128 and gives each a gain of 10^((TARGET - its LUFS) / 20), at most +BOOST_DB (a quiet song isn't
pushed into clipping), rounded to 3 places. Prints each playlist's gain list to paste into src/data/music.js.
Usage: python3 tools/music-gains.py [ROOT]   (rerun when a playlist's songs change)"""
import json, re, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
TARGET, BOOST_DB = -30.0, 6.0   # LUFS: the music's level in the game; the most a song is raised
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
src = (root / 'src/data/music.js').read_text()
def lufs(f):
    r = subprocess.run(['ffmpeg', '-nostats', '-nostdin', '-i', str(f), '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r); return float(m[-1]) if m else None
for pid in re.findall(r"\{ id: '(\w+)'", src):
    files = sorted((root / 'music' / pid).glob('*.webm'))
    with ThreadPoolExecutor(2) as ex: L = list(ex.map(lufs, files))
    gains = [round(min(10 ** (BOOST_DB / 20), 10 ** ((TARGET - l) / 20)), 3) if l is not None and l > -70 else 1 for l in L]
    print(f'{pid} ({len(files)} songs): gain: ' + json.dumps(gains, separators=(',', ':')))
    print(pid, json.dumps(L), file=sys.stderr)
