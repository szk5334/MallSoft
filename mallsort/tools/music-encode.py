# Turns a playlist's source songs into the game's music files, the same way for every song:
#   silence trimmed at each end (below -50 dB), a plain gain to -16 LUFS, Opus 48 kbps in WebM,
#   then re-encoded quieter until the decoded file's true peak is at most -2.0 dBTP.
# Needs only ffmpeg (with libopus). Songs are taken in name order and numbered 01, 02, ...
#   python3 tools/music-encode.py SRC_DIR OUT_DIR [--start N]
# Prints one line a song: number, source name, LUFS and true peak of the file written, and any gain taken off.
# Then run music-gains.py, music-bpm.py and music-tiers.py on OUT_DIR for data/music.js.
import os, re, subprocess, sys

LUFS, PEAK, FLOOR, KBPS = -16.0, -2.0, -50, 48
EXT = ('.mp3', '.wav', '.flac', '.m4a', '.ogg', '.webm', '.opus', '.aac')


def run(args):
    return subprocess.run(args, capture_output=True, text=True).stderr


def measure(path):
    # integrated loudness and true peak, by ffmpeg's EBU R128 meter
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', err)
    p = re.findall(r'Peak:\s+(-?[\d.inf]+) dBFS', err)
    return float(i[-1]), float(p[-1])


def trimmed(src, tmp):
    # trim leading and trailing silence; kept as 48 kHz float WAV for measuring and encoding
    af = (f'silenceremove=start_periods=1:start_threshold={FLOOR}dB,'
          f'areverse,silenceremove=start_periods=1:start_threshold={FLOOR}dB,areverse')
    run(['ffmpeg', '-hide_banner', '-y', '-i', src, '-af', af, '-ar', '48000', '-c:a', 'pcm_f32le', tmp])


def encode(wav, out, gain):
    run(['ffmpeg', '-hide_banner', '-y', '-i', wav, '-af', f'volume={gain:.3f}dB',
         '-c:a', 'libopus', '-b:a', f'{KBPS}k', '-vbr', 'on', '-application', 'audio', out])


def main():
    if len(sys.argv) < 3:
        sys.exit('python3 tools/music-encode.py SRC_DIR OUT_DIR [--start N]')
    src, out = sys.argv[1], sys.argv[2]
    start = int(sys.argv[sys.argv.index('--start') + 1]) if '--start' in sys.argv else 1
    os.makedirs(out, exist_ok=True)
    songs = sorted(f for f in os.listdir(src) if f.lower().endswith(EXT))
    for n, name in enumerate(songs, start):
        wav, dst = os.path.join(out, '.tmp.wav'), os.path.join(out, f'{n:02d}.webm')
        trimmed(os.path.join(src, name), wav)
        lufs, _ = measure(wav)
        gain, cut = LUFS - lufs, 0.0
        for _ in range(6):
            encode(wav, dst, gain - cut)
            got, peak = measure(dst)
            if peak <= PEAK:
                break
            cut += peak - PEAK + 0.1
        os.remove(wav)
        print(f'{n:02d}  {name}  {got:.1f} LUFS  {peak:.1f} dBTP' + (f'  (-{cut:.1f} dB for the peak)' if cut else ''))


if __name__ == '__main__':
    main()
