"""Each song's key, for the music's pad and the chimes that follow it: writes `keys` into src/data/music.js, one number a
song (0–11: a major key's tonic, C = 0; 12–23: a minor key's tonic + 12; null where a song isn't in).
Reads music/<playlist>/<nn>.webm: the middle 90 s, mono at 22.05 kHz, through ffmpeg; its chroma (librosa's CQT)
matched against the Krumhansl–Kessler key profiles in all 24 keys.
Usage: python3 tools/music-keys.py    (needs ffmpeg, numpy, librosa)"""
import json, os, re, subprocess, sys
from multiprocessing import Pool
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'src', 'data', 'music.js')
MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
SR = 22050


def key_of(path):
    import librosa
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                               capture_output=True, text=True).stdout or 0)
    start = max(0.0, dur / 2 - 45)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', '90', '-i', path, '-ac', '1', '-ar', str(SR),
                          '-f', 'f32le', '-'], capture_output=True).stdout
    y = np.frombuffer(raw, dtype='<f4')
    if len(y) < SR * 5:
        return None
    ch = librosa.feature.chroma_cqt(y=y, sr=SR).mean(axis=1)
    best = max(((np.corrcoef(np.roll(p, k), ch)[0, 1], k + 12 * m) for m, p in enumerate((MAJ, MIN)) for k in range(12)))
    return int(best[1])


def main():
    text = open(DATA, encoding='utf-8').read()
    lists = re.findall(r"\{ id: '(\w+)', name: '[^']*', gain: \[([^\]]*)\]", text)
    jobs = [(pid, i) for pid, gains in lists for i, g in enumerate(gains.split(',')) if g.strip() != 'null']
    paths = [os.path.join(ROOT, 'music', pid, f'{i + 1:02d}.webm') for pid, i in jobs]
    with Pool(max(1, os.cpu_count() or 1)) as pool:
        found = pool.map(key_of, paths)
    keys = {pid: [None] * len(gains.split(',')) for pid, gains in lists}
    for (pid, i), k in zip(jobs, found):
        keys[pid][i] = k
    for pid, ks in keys.items():
        line = f"    keys: {json.dumps(ks, separators=(',', ':'))},\n"
        m = re.search(r"(\{ id: '" + pid + r"',.*?\n)(    keys: [^\n]*\n)?(    tiers: )", text, re.S)
        text = text[:m.start(2) if m.group(2) else m.start(3)] + line + text[m.start(3):]
    open(DATA, 'w', encoding='utf-8').write(text)
    print({pid: sum(k is not None for k in ks) for pid, ks in keys.items()})


if __name__ == '__main__':
    main()
