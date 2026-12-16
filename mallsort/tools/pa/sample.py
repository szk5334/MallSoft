#!/usr/bin/env python3
"""Renders the PA from the game's own code (view/pa.js) in headless Chrome, offline, so a sample is exactly what the
game plays; and measures the PA's loudness for data/pa.js.

  python3 sample.py measure                     # PA_LUFS: 40 announcements back to back, at full
  python3 sample.py run OUT --clips 3,17,6 --feed 17 --gap 4 [--music SONG.webm --pa 3]
SR_URL as the tests (default http://localhost:8765/index.html).
"""
import argparse, asyncio, base64, os, re, subprocess, sys, wave
import numpy as np
from playwright.async_api import async_playwright

URL = os.environ.get('SR_URL', 'http://localhost:8765/index.html'); SR = 48000

RENDER = """async ([items, gap, feed]) => {
  const w = __wh;
  const dec = async (c, live) => c ? await w.paClip(c, live ? w.PA_PHONE : w.PA_REC_SR) : new Float32Array(240);
  const sp = []; for (const [c, live] of items) sp.push(await dec(c, live));
  // lengths first: each announcement's end, then the next after the gap
  const g = w.atcRng(); let t = 0.3; const at = [];
  const probe = new OfflineAudioContext(2, 48000, 48000);
  for (let i = 0; i < items.length; i++) { at.push(t); const s = w.paSched(probe, probe.destination, sp[i], items[i][1], 0, w.atcRng()); t += s.end + gap; }
  const ctx = new OfflineAudioContext(2, Math.ceil(t * 48000), 48000);
  const was = w.PA_FEED;
  items.forEach(([c, live], i) => { w.PA_FEED = feed.includes(c) ? 1 : feed.length ? 0 : was; w.paSched(ctx, ctx.destination, sp[i], live, at[i], g); });
  w.PA_FEED = was;
  const b = await ctx.startRendering(), L = b.getChannelData(0), R = b.getChannelData(1), out = new Int16Array(L.length * 2);
  let peak = 0; for (let i = 0; i < L.length; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
  const k = peak > 0.98 ? 0.98 / peak : 1;
  for (let i = 0; i < L.length; i++) { out[2 * i] = Math.round(L[i] * k * 32767); out[2 * i + 1] = Math.round(R[i] * k * 32767); }
  let s = ''; const u = new Uint8Array(out.buffer); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return [btoa(s), k];
}"""


def write_wav(p, b64):
    w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(base64.b64decode(b64)); w.close()


def lufs(p):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', o, re.M)[-1])


def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)


async def render(items, gap, feed, out):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--autoplay-policy=no-user-gesture-required'])
        pg = await (await b.new_context()).new_page(); await pg.goto(URL); await pg.wait_for_function('!!window.__wh')
        live = await pg.evaluate('__wh.PA_LIVE')
        items = [[c, live[c - 1] == '1'] if c else [0, False] for c in items]
        b64, k = await pg.evaluate(RENDER, [items, gap, feed]); await b.close()
    write_wav(out, b64)
    return k


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest='cmd', required=True)
    s.add_parser('measure')
    p = s.add_parser('run'); p.add_argument('out'); p.add_argument('--clips', required=True); p.add_argument('--feed', default='')
    p.add_argument('--gap', type=float, default=4); p.add_argument('--music'); p.add_argument('--pa', type=float, default=3)
    o = a.parse_args()
    if o.cmd == 'measure':
        k = asyncio.run(render(list(range(1, 41)), 0, [], '/tmp/pa-measure.wav'))
        print(f'PA_LUFS {lufs("/tmp/pa-measure.wav") - 20 * np.log10(k):.1f}')
    else:
        clips = [int(x) for x in o.clips.split(',')]; feed = [int(x) for x in o.feed.split(',') if x]
        f = o.out + '.wav'; asyncio.run(render(clips, o.gap, feed, f))
        if not o.music:
            ff('-i', f, '-af', f'volume={-20 - lufs(f)}dB', '-b:a', '160k', o.out + '.mp3')
        else:
            # the game's balance: the music at its level, the PA at o.pa of 5 (5 as loud as the music)
            secs = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
            m = o.out + '.mus.wav'; ff('-i', o.music, '-t', f'{secs}', '-ar', '48000', '-ac', '2', m)
            gm, gp = -20 - lufs(m), -20 - lufs(f) + 20 * np.log10(o.pa / 5)
            ff('-i', m, '-i', f, '-filter_complex', f'[0]volume={gm}dB,lowpass=f=9000[m];[1]volume={gp}dB[p];[m][p]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.9:level=false', '-b:a', '160k', o.out + '.mp3')
            os.remove(m)
        os.remove(f); print('->', o.out + '.mp3')


if __name__ == '__main__':
    main()
