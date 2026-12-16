#!/usr/bin/env python3
"""ATC chatter: write radio exchanges, speak them with Kokoro, flatten them like controllers talk, put them on a VHF
radio and mix them over music. See README.md.

  python3 atc.py script  -n 40 -o lines.json        # random US/UK exchanges (made-up call signs)
  python3 atc.py speak   lines.json -o clips         # clean, flattened speech clips + clips/manifest.json
  python3 atc.py radio   clips -o chatter.wav        # through the radio, one after another
  python3 atc.py radio   clips -o mix.mp3 --music song.webm
  python3 atc.py sample  -n 8 -o sample --music song.webm   # all three in one go
"""
import argparse, json, os, random, re, subprocess, sys, time, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 24000

# ---------------------------------------------------------------- presets
def load_presets(path=None):
    return json.load(open(path or os.path.join(HERE, 'presets.json')))

def lerp(pair, q):
    return pair[0] + (pair[1] - pair[0]) * q

# ---------------------------------------------------------------- script: the words
DIG = 'zero one two three four five six seven eight niner'.split()
def digits(s): return ' '.join(DIG[int(c)] for c in str(s))
def alt_words(ft):
    th, hu = divmod(ft, 1000); hu //= 100
    w = (digits(th) if th >= 10 else DIG[th]) + ' thousand' if th else ''
    return (w + (' ' + DIG[hu] + ' hundred' if hu else '')).strip()
# made up: none is an airline's call sign (checked against Wikipedia's list of airline codes)
AIRLINES = ['Bluegrass', 'Highland', 'Lakeshore', 'Pinewood', 'Copperline', 'Bayline', 'Redcliff', 'Lantern', 'Fernhill',
            'Ambergate', 'Wrenfield', 'Tollgate', 'Marigold', 'Stonebridge', 'Larkspur']
FIXES = ['Foxtrot', 'Hotel', 'Kilo', 'Tango', 'Delta', 'Romeo', 'Sierra', 'Whiskey']
TWYS = ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Golf', 'Kilo', 'Lima']

def callsign(r):
    n = r.randint(10, 999)
    spoken = digits(n) if r.random() < 0.7 or n < 100 else f'{DIG[n // 100]} {num_words(n % 100)}'  # "three forty four"
    return f'{r.choice(AIRLINES)} {spoken}'
def num_words(n):
    ones = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
    tens = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
    if n < 10: return 'oh ' + ones[n]
    if n < 20: return ones[n]
    return tens[n // 10] + ('' if n % 10 == 0 else ' ' + ones[n % 10])

def exchange(r, acc):
    """One controller call and the pilot's readback, run together the way controllers talk: only the comma after the
    call sign (and before it in a readback) is kept, so Kokoro pauses there and nowhere else."""
    cs = callsign(r); lr = r.choice(['left', 'right'])
    hdg = digits(f'{r.randint(1, 36) * 10:03d}'); fl = digits(r.choice(range(80, 400, 10)))
    alt = r.choice(range(3000, 14000, 1000)); rwy = f'{r.randint(1, 36):02d}'; rwys = digits(rwy) + (' ' + r.choice(['left', 'right', '']) if acc == 'us' else '')
    rwys = rwys.strip(); sq = ''.join(str(r.randint(0, 7)) for _ in range(4)); wd = digits(f'{r.randint(1, 36) * 10:03d}'); ws = digits(r.randint(3, 22))
    fq = f'1{r.randint(18, 35)}{r.choice(["0", "2", "5", "7"])}{r.choice(["0", "5"])}'; dec = 'point' if acc == 'us' else 'decimal'
    fqs = f'{digits(fq[:3])} {dec} {digits(fq[3:].rstrip("0") or "0")}'
    t1 = r.choice(TWYS); t2, fx, spd = r.choice([x for x in TWYS if x != t1]), r.choice(FIXES), digits(r.choice([170, 180, 210, 250]))
    if acc == 'us':
        T = [
            (f'turn {lr} heading {hdg} descend and maintain {alt_words(alt)}', f'{lr} heading {hdg} down to {alt_words(alt)}'),
            (f'climb and maintain flight level {fl}', f'up to flight level {fl}'),
            (f'contact {r.choice(["Center", "Approach", "Departure"])} {fqs}', f'{fqs}'),
            (f'runway {rwys} cleared for takeoff wind {wd} at {ws}', f'cleared for takeoff {rwys}'),
            (f'runway {rwys} cleared to land', f'cleared to land {rwys}'),
            (f'traffic {r.choice(["ten", "eleven", "twelve", "one", "two"])} o\'clock {r.choice(["five", "eight", "ten"])} miles opposite direction altitude indicates {alt_words(alt)}', 'looking for the traffic'),
            (f'reduce speed to {spd} knots', f'{spd} knots'),
            (f'taxi to runway {rwys} via {t1} hold short of {t2}', f'runway {rwys} via {t1} hold short {t2}'),
            (f'squawk {digits(sq)}', f'squawk {digits(sq)}'),
            (f'proceed direct {fx} resume own navigation', f'direct {fx}'),
        ]
    else:
        T = [
            (f'climb flight level {fl}', f'climb flight level {fl}'),
            (f'descend altitude {alt_words(alt)} feet QNH {digits(r.randint(990, 1030))}', None),
            (f'turn {lr} heading {hdg}', f'{lr} heading {hdg}'),
            (f'contact London {fqs}', f'London {fqs}'),
            (f'runway {rwys} cleared to land wind {wd} degrees {ws} knots', f'cleared to land runway {rwys}'),
            (f'squawk {digits(sq)}', f'squawk {digits(sq)}'),
            (f'route direct {fx}', f'direct {fx}'),
            (f'hold at {fx} expect onward clearance time {digits(f"{r.randint(0, 23):02d}{r.randint(0, 59):02d}")}', None),
        ]
    call, rb = r.choice(T)
    if rb is None: rb = call                                               # a full readback of the clearance
    if call.startswith('contact') and r.random() < 0.5: rb += ' good day'
    return f'{cs}, {call}.', f'{rb[0].upper() + rb[1:]}, {cs}.', cs

def atis(r, acc):
    letter = r.choice(['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot']); name = r.choice(['Riverton', 'Ashford', 'Millbrook', 'Kingsbridge'])
    t = digits(f'{r.randint(0, 23):02d}{r.choice(["20", "50"])}'); wd = digits(f'{r.randint(1, 36) * 10:03d}'); ws = digits(r.randint(3, 18)); rwy = digits(f'{r.randint(1, 36):02d}')
    if acc == 'us':
        return (f'{name} information {letter}, {t} Zulu, wind {wd} at {ws}, visibility one zero, ceiling {alt_words(r.choice(range(2000, 9000, 1000)))} broken, '
                f'altimeter {digits(r.randint(2970, 3030))}, landing and departing runway {rwy}, advise on initial contact you have information {letter}.')
    return (f'This is {name} information {letter}, time {t}, runway {rwy} in use, wind {wd} degrees {ws} knots, visibility one zero kilometres, '
            f'QNH {digits(r.randint(990, 1030))}, report information {letter} on first contact.')

def make_script(n, seed, uk_share, P):
    """n exchanges. 'new' marks the first line of each exchange: a wait comes before it, a short gap before the rest."""
    r = random.Random(seed); E = P['events']; V = P['voices']; out = []
    def voice(acc, avoid=None):
        return r.choice([v for v in V[acc] if v != avoid] or V[acc])
    def add(group):
        for j, l in enumerate(group): l['new'] = j == 0; out.append(l)
    for _ in range(n):
        acc = 'uk' if r.random() < uk_share else 'us'
        if r.random() < E['atis']:
            add([{'who': 'atis', 'acc': acc, 'v': voice(acc), 't': atis(r, acc), 'q': round(r.uniform(0, 0.3), 2)}]); continue
        if r.random() < E['double_click']:
            add([{'who': 'clicks'}])
        call, rb, cs = exchange(r, acc); cv = voice(acc); pv = voice(acc, cv); g = []
        if r.random() < E['say_again']:   # the pilot calls in unreadable, the controller asks again, the pilot repeats
            unit = r.choice(['Approach', 'Center', 'Tower'] if acc == 'us' else ['Approach', 'London Control', 'Tower'])
            hello = f'{unit}, {cs}, with you {"level" if acc == "uk" else "at"} {digits(r.choice(range(80, 300, 10)))}.'
            g += [{'who': 'plt', 'acc': acc, 'v': pv, 't': hello, 'q': 1.0},
                  {'who': 'ctl', 'acc': acc, 'v': cv, 't': f'Station calling {unit}, say again your call sign.', 'q': round(r.uniform(0, 0.3), 2)},
                  {'who': 'plt', 'acc': acc, 'v': pv, 't': hello, 'q': round(r.uniform(0.6, 0.85), 2)}]
        g.append({'who': 'ctl', 'acc': acc, 'v': cv, 't': call, **({'het': True} if r.random() < E['heterodyne'] else {})})
        g.append({'who': 'plt', 'acc': acc, 'v': pv, 't': rb})
        add(g)
    return out

# ---------------------------------------------------------------- speak: Kokoro + pitch flattening
def syllables(t):
    n = 0
    for w in re.findall(r"[A-Za-z']+", t.lower()):
        k = len(re.findall(r'[aeiouy]+', w)); k -= w.endswith('e') and not w.endswith(('ee', 'le')) and k > 1; n += max(1, k)
    return n

def speak(lines, outdir, P, model, voices, seed=11, opus=False):
    from kokoro_onnx import Kokoro
    import parselmouth
    from parselmouth.praat import call
    k = Kokoro(model, voices); r = random.Random(seed); os.makedirs(outdir, exist_ok=True); t0 = time.time()
    for i, l in enumerate(lines):
        if l['who'] == 'clicks': continue
        sp = r.uniform(*P['speed'][f"{l['who']}/{l['acc']}"])
        s, sr = k.create(l['t'], voice=l['v'], speed=sp, lang='en-gb' if l['acc'] == 'uk' else 'en-us')
        s = np.asarray(s, dtype=np.float64); nz = np.nonzero(np.abs(s) > 0.008)[0]; s = s[max(0, nz[0] - 720):nz[-1] + 720]
        snd = parselmouth.Sound(s, sr); dur = snd.duration
        f0 = snd.to_pitch(pitch_floor=60, pitch_ceiling=400).selected_array['frequency']; med = float(np.median(f0[f0 > 0]))
        m = call(snd, 'To Manipulation', 0.01, 60, 400); pt = call(m, 'Extract pitch tier'); pp = P['pitch']; kk = pp['keep'][l['who']]; fs = pp['fall_s']
        call(pt, 'Formula', f"{med} * (self/{med})^{kk} * 2^((-{pp['drift']}*x/{dur} - (if x > {dur - fs} then {pp['fall']}*(x-{dur - fs})/{fs} else 0 fi))/12)")
        call([pt, m], 'Replace pitch tier'); y = call(m, 'Get resynthesis (overlap-add)').values[0]
        name = f'{i:03d}-{l["who"]}-{l["acc"]}.wav'; write_wav(os.path.join(outdir, name), y / max(1e-9, np.max(np.abs(y))) * 0.9)
        if opus:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(outdir, name), '-c:a', 'libopus', '-b:a', '16k', os.path.join(outdir, name[:-4] + '.webm')], check=True)
        l.update(file=name, speed=round(sp, 2), dur=round(dur, 2), syl_per_s=round(syllables(l['t']) / dur, 1))
        print(f"{i:3d} {l['who']:4s} {l['acc']} {l['v']:12s} speed {sp:.2f}  {dur:4.1f} s  {l['syl_per_s']} syl/s   {l['t']}", flush=True)
    json.dump(lines, open(os.path.join(outdir, 'manifest.json'), 'w'), indent=1)
    print(f'spoke {sum(1 for l in lines if "file" in l)} lines in {time.time() - t0:.0f} s -> {outdir}/manifest.json')

# ---------------------------------------------------------------- radio: the VHF chain and its sounds
def biquad(x, kind, f, qdb):
    from scipy.signal import lfilter
    Q = 10 ** (qdb / 20); w = 2 * np.pi * f / SR; a = np.sin(w) / (2 * Q); c = np.cos(w)   # Web Audio's Q is in dB
    b = [(1 - c) / 2, 1 - c, (1 - c) / 2] if kind == 'lp' else [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    return lfilter(b, [1 + a, -2 * c, 1 - a], x)

class Radio:
    """Mirrors the in-browser chain (highpass, two cascaded lowpasses, tanh soft clip) with a quality q per transmission."""
    def __init__(self, P, seed=5):
        self.R = P['radio']; self.rng = np.random.default_rng(seed)
    def chain(self, x, q, cut=None):
        R = self.R; cut = cut or R['cutoff_hz'][0] * (R['cutoff_hz'][1] / R['cutoff_hz'][0]) ** q; d = lerp(R['drive'], q)
        y = biquad(x, 'hp', lerp(R['highpass_hz'], q), 0.85); y = biquad(y, 'lp', cut, 1.0); y = biquad(y, 'lp', cut + 180, 0.75)
        return np.tanh(y * d) / np.tanh(d) * R['master']
    def click(self, n, amp):
        z = np.zeros(n); m = int(0.0015 * SR); z[:m] = amp * np.sin(np.linspace(0, np.pi, m)); return z
    def transmission(self, speech, q, het=False):
        R, rng = self.R, self.rng
        pre, post = int(rng.uniform(*R['carrier_lead_s']) * SR), int(0.03 * SR)
        n = pre + len(speech) + post; t = np.arange(n) / SR
        v = np.zeros(n)
        if len(speech): v[pre:pre + len(speech)] = np.clip(speech * 0.14 / (np.sqrt(np.mean(speech ** 2)) + 1e-9), -0.95, 0.95) * lerp(R['voice'], q)
        hiss = R['hiss'][0] + (R['hiss'][1] - R['hiss'][0]) * q ** 1.5; burst = hiss * R['burst']
        env = np.full(n, hiss); a, b = int(0.006 * SR), int(0.022 * SR)
        env[:a] = np.linspace(0, burst, a); env[a:b] = np.linspace(burst, hiss, b - a)       # key-up: just above the hiss
        noise = rng.uniform(-1, 1, n) * env
        d = R['flutter_depth'] * max(0, q - R['flutter_from_q']) / (1 - R['flutter_from_q'])
        if d:   # the signal fading in and out
            rate = rng.uniform(4, 13) + np.cumsum(rng.normal(0, 0.02, n)); v *= 1 - d * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 2
        if q > R['dropouts_from_q']:
            for _ in range(int((q - R['dropouts_from_q']) * 12)):
                s0 = rng.integers(pre, max(pre + 1, n - post)); w = int(rng.uniform(0.04, 0.14) * SR); v[s0:s0 + w] *= 0.05; noise[s0:s0 + w] *= 1.8
        x = v + noise + (rng.random(n) < R['crackle_per_s'] * q ** 2 / SR) * rng.uniform(-0.9, 0.9, n)
        if het:  # stepped on: a second carrier beating against this one, a whine that wobbles
            H = R['heterodyne']; s0, s1 = int(n * 0.35), int(n * 0.75); f = H['hz'] + H['wobble_hz'] * np.sin(2 * np.pi * 0.7 * t[s0:s1])
            x[s0:s1] += H['level'] * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(s1 - s0) ** 0.3
        x += self.click(n, R['click'])
        y = self.chain(x, q)
        tl = int(rng.uniform(*R['tail_s']) * SR)   # key-off: a click, then the squelch tail, also just above the hiss
        tail = rng.uniform(-1, 1, tl) * burst * np.linspace(1, 0.7, tl); tail += self.click(tl, -R['click'])
        tail = self.chain(tail, q); f = int(0.004 * SR); tail[-f:] *= np.linspace(1, 0, f)
        return np.concatenate([y, tail])

def pick_q(r, mix):
    w = [m[0] for m in mix]; m = r.choices(mix, weights=w)[0]; return round(r.uniform(m[1], m[2]), 2)

def render(lines, clipdir, P, mixname='default', seed=5):
    radio = Radio(P, seed); r = random.Random(seed); T = P['timing']; parts = []; cur = 1.0; log = []
    for l in lines:
        if 'wait' in l or 'gap' in l: cur += l.get('wait', l.get('gap'))          # a line can set its own spacing
        else: cur += r.uniform(*T['wait']) if l.get('new') or l['who'] in ('clicks', 'atis') else r.uniform(*T['gap'])
        q = l['q'] if l.get('q') is not None else pick_q(r, P['quality_mixes'][mixname])
        if l['who'] == 'clicks':   # a double mic click: two keyed carriers, no voice
            for _ in range(2):
                y = radio.transmission(np.zeros(0), q); parts.append((cur, y)); cur += len(y) / SR + 0.09
            log.append(f'{cur:6.1f}  double click'); continue
        sp = read_wav(os.path.join(clipdir, l['file']))
        y = radio.transmission(sp, q, l.get('het', False)); parts.append((cur, y)); log.append(f'{cur:6.1f}  q {q:.2f}  {l["t"]}'); cur += len(y) / SR
    out = np.zeros(int((cur + 1.5) * SR))
    for s, y in parts: i = int(s * SR); out[i:i + len(y)] += y
    return out, log

# ---------------------------------------------------------------- files and loudness
def write_wav(p, x, sr=SR):
    w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def read_wav(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32767; w.close(); return x
def lufs(p):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', o, re.M)[-1])
def ff(*a): subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)

def finish(atc, out, P, music=None):
    """Writes the ATC alone at the mix's ATC level, or over music at the game's balance (see presets 'mix')."""
    M = P['mix']; tmp = out + '.raw.wav'; write_wav(tmp, atc); g = M['atc'] - lufs(tmp)
    if not music:
        ff('-i', tmp, '-af', f'volume={g}dB', out); os.remove(tmp); return
    secs = len(atc) / SR; mus = out + '.mus.wav'
    ff('-i', music, '-t', f'{secs}', '-ac', '1', '-ar', '48000', mus); gm = M['music'] - lufs(mus); mix = out + '.mix.wav'
    ff('-i', mus, '-i', tmp, '-filter_complex', f'[0]volume={gm}dB,afade=t=out:st={max(0, secs - 3)}:d=3[m];[1]volume={g}dB,aresample=48000[a];[m][a]amix=inputs=2:normalize=0:duration=first', mix)
    ff('-i', mix, '-af', f'volume={M["out"] - lufs(mix)}dB,alimiter=limit=0.8:level=false', out)
    for p in (tmp, mus, mix): os.remove(p)

# ---------------------------------------------------------------- command line
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--presets', help='presets file (default: presets.json beside atc.py)')
    a.add_argument('--model', default=os.path.join(HERE, 'models', 'kokoro-v1.0.int8.onnx'))
    a.add_argument('--voices', default=os.path.join(HERE, 'models', 'voices-v1.0.bin'))
    s = a.add_subparsers(dest='cmd', required=True)
    p = s.add_parser('script', help='write random exchanges to a lines file'); p.add_argument('-n', type=int, default=20, help='exchanges'); p.add_argument('-o', default='lines.json'); p.add_argument('--seed', type=int, default=1); p.add_argument('--uk', type=float, default=0.35, help='share of UK exchanges')
    p = s.add_parser('speak', help='speak a lines file into clean clips'); p.add_argument('lines'); p.add_argument('-o', default='clips'); p.add_argument('--seed', type=int, default=11); p.add_argument('--opus', action='store_true', help='also write 16 kbps Opus .webm clips for the game')
    p = s.add_parser('radio', help='put spoken clips on the radio and mix them'); p.add_argument('clips', help='folder with manifest.json'); p.add_argument('-o', default='chatter.wav'); p.add_argument('--mix', default='default', help='quality mix from presets'); p.add_argument('--music'); p.add_argument('--seed', type=int, default=5)
    p = s.add_parser('sample', help='script + speak + radio'); p.add_argument('-n', type=int, default=8); p.add_argument('-o', default='sample'); p.add_argument('--lines', help='use this lines file instead of a random script'); p.add_argument('--uk', type=float, default=0.35); p.add_argument('--mix', default='default'); p.add_argument('--music'); p.add_argument('--seed', type=int, default=1)
    o = a.parse_args(); P = load_presets(o.presets)
    if o.cmd == 'script':
        L = make_script(o.n, o.seed, o.uk, P); json.dump(L, open(o.o, 'w'), indent=1); print(f'{len(L)} lines -> {o.o}')
    elif o.cmd == 'speak':
        speak(json.load(open(o.lines)), o.o, P, o.model, o.voices, o.seed, o.opus)
    elif o.cmd == 'radio':
        L = json.load(open(os.path.join(o.clips, 'manifest.json'))); y, log = render(L, o.clips, P, o.mix, o.seed); print('\n'.join(log)); finish(y, o.o, P, o.music); print('->', o.o)
    elif o.cmd == 'sample':
        os.makedirs(o.o, exist_ok=True); L = json.load(open(o.lines)) if o.lines else make_script(o.n, o.seed, o.uk, P)
        clips = os.path.join(o.o, 'clips'); speak(L, clips, P, o.model, o.voices, o.seed)
        y, log = render(L, clips, P, o.mix, o.seed); print('\n'.join(log))
        finish(y, os.path.join(o.o, 'atc-alone.mp3'), P)
        if o.music: finish(y, os.path.join(o.o, 'atc-over-music.mp3'), P, o.music)
        print('->', o.o)

if __name__ == '__main__':
    main()
