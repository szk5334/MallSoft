#!/usr/bin/env python3
"""Puts the spoken announcements in the game: copies clips/<nnn>.webm to music/pa/ and writes src/data/pa.js
(PA_LIVE: which clips are live pages; PA_LUFS: the PA's loudness, from tools/pa/sample.py's measure).

  python3 bank.py LINES CLIPS [--lufs -24.5]
"""
import argparse, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__)); STOCK = os.path.abspath(os.path.join(HERE, '..', '..'))
a = argparse.ArgumentParser(); a.add_argument('lines'); a.add_argument('clips'); a.add_argument('--lufs', type=float, required=True)
o = a.parse_args()
L = json.load(open(o.lines)); out = os.path.join(STOCK, 'music', 'pa'); os.makedirs(out, exist_ok=True)
for f in os.listdir(out): os.remove(os.path.join(out, f))
for i in range(len(L)): shutil.copy(os.path.join(o.clips, f'{i + 1:03d}.webm'), os.path.join(out, f'{i + 1:03d}.webm'))
live = ''.join('1' if l['kind'] == 'live' else '0' for l in L)
open(os.path.join(STOCK, 'src', 'data', 'pa.js'), 'w').write(f"""// ---------- the PA's data ----------
// Made by tools/pa/bank.py from tools/pa/pa.py's announcements; made again, not edited by hand.
// PA_LIVE: one character a clip (music/pa/<nnn>.webm, 001 on): 1 a live page (an employee on the phone), 0 a
// recorded message (the store's own voice). PA_LUFS: the PA's loudness at full, as tools/pa/sample.py measures it.
const PA_LIVE = '{live}', PA_LUFS = {o.lufs};
""")
print(f'{len(L)} clips ({live.count("1")} live, {live.count("0")} recorded) -> {out}; src/data/pa.js')
