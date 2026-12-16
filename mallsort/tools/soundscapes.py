#!/usr/bin/env python3
"""The soundscapes (☰ → Options → Soundscape) as a model, and the maker of src/data/scapes.js.

The game runs each soundscape's chain live (core/sound.js builds it; core/room.js's worklets do the tape and the rooms). This file is the same chains in numpy/numba, sample for sample (the game matches it 73-100 dB down, the rest
being the tape's per-block steps), to hear them and to work out the numbers the game needs:
- ROOMS: four feedback-delay-network rooms. Mall's was tuned by ear (Dec 15: a mall-sized hall, 60 ms pre-delay, the
  reflections at 0.8 for "echo-i-ness" on downbeats). Forecast's (a living room, 0.55 s), Lobby's (marble, 1.3 s) and
  Vapor's (3.6 s) were fitted to the noise-built rooms Seth heard in the samples: tail by octave band, the first moments'
  share and the energy.
- SCAPES: each chain's stages (see data/scapes.js's header for what each does) and its room's send.
- The levels: each soundscape's gain so its integrated loudness (BS.1770) equals Clean's, the mean over seven songs.
Usage: python3 tools/soundscapes.py [ROOT]   (needs numpy, scipy, numba, pyloudnorm, ffmpeg and the
music; writes src/data/scapes.js)"""
import json, sys, subprocess, pathlib, numpy as np, numba
from scipy.signal import butter, sosfilt, lfilter, fftconvolve, resample_poly
FS = 48000
ROOMS = {
 "forecast": {
  "rt": 0.5501465981670074,
  "pre": 0.008,
  "scale": 0.3,
  "ap_scale": 0.5,
  "ap_g": 0.5,
  "hf": 0.4063600624959296,
  "er": [
   [
    0.002410218335745274,
    0.09852539024503579,
    0,
    0.0,
    0.375
   ],
   [
    0.006460953484388882,
    0.07998654516121449,
    1,
    0.0,
    0.375
   ],
   [
    0.031065877951539318,
    0.10382026147620674,
    0,
    0.0,
    0.375
   ],
   [
    0.05799342539038269,
    0.0687659772290849,
    1,
    0.0,
    0.375
   ],
   [
    0.026154875043830197,
    0.0575914794061976,
    0,
    0.0,
    0.375
   ],
   [
    0.05826855289990792,
    0.05411073722522507,
    1,
    0.0,
    0.375
   ],
   [
    0.05988254120281342,
    0.0487344222475695,
    0,
    0.0,
    0.375
   ],
   [
    0.0031336989252855104,
    0.08490736467911131,
    1,
    0.0,
    0.375
   ],
   [
    0.05056844282593602,
    0.03183945140326839,
    0,
    0.0,
    0.375
   ],
   [
    0.047825077904301204,
    0.048281175703646186,
    1,
    0.0,
    0.375
   ],
   [
    0.034831722299674815,
    0.04997266285925509,
    0,
    0.0,
    0.375
   ],
   [
    0.051677278170122916,
    0.07032554670735476,
    1,
    0.0,
    0.375
   ]
  ],
  "er_lp": 0,
  "er_gain": 1.985939772648509,
  "tail": 0.5029439693127191
 },
 "lobby": {
  "rt": 1.3406616291621931,
  "pre": 0.022,
  "scale": 0.55,
  "ap_scale": 0.8,
  "ap_g": 0.5,
  "hf": 0.3823055975660825,
  "er": [
   [
    0.021197068525262597,
    0.31953663365849755,
    0,
    0.0,
    0.375
   ],
   [
    0.03423766318934827,
    0.1675983626284434,
    1,
    0.0,
    0.375
   ],
   [
    0.02444109296336064,
    0.39979843880120813,
    0,
    0.0,
    0.375
   ],
   [
    0.03229814890025916,
    0.19027211262535365,
    1,
    0.0,
    0.375
   ],
   [
    0.027826716914323223,
    0.17208239719046134,
    0,
    0.0,
    0.375
   ],
   [
    0.023330455111507713,
    0.21590877363591682,
    1,
    0.0,
    0.375
   ],
   [
    0.04140392286158135,
    0.20230062210592575,
    0,
    0.0,
    0.375
   ],
   [
    0.052482653777184606,
    0.27568841445998293,
    1,
    0.0,
    0.375
   ],
   [
    0.013609611695577471,
    0.24435712383535477,
    0,
    0.0,
    0.375
   ],
   [
    0.05900007714085178,
    0.23093837010708881,
    1,
    0.0,
    0.375
   ],
   [
    0.059369413376956275,
    0.14220449493309986,
    0,
    0.0,
    0.375
   ],
   [
    0.04142513052393481,
    0.19962111317177444,
    1,
    0.0,
    0.375
   ]
  ],
  "er_lp": 0,
  "er_gain": 2.756760940798455,
  "tail": 0.34414289256606817
 },
 "vapor": {
  "rt": 3.7054665393872006,
  "pre": 0.04,
  "scale": 1.0,
  "ap_scale": 1.0,
  "ap_g": 0.5,
  "hf": 0.40134356200171006,
  "er": [
   [
    0.049007600621552995,
    0.14958646284137223,
    0,
    0.0,
    0.375
   ],
   [
    0.014730840256097812,
    0.22927006097292188,
    1,
    0.0,
    0.375
   ],
   [
    0.017137785353041425,
    0.215774547690916,
    0,
    0.0,
    0.375
   ],
   [
    0.04122446491502985,
    0.1623372287935761,
    1,
    0.0,
    0.375
   ],
   [
    0.022587516841362183,
    0.2899700727825622,
    0,
    0.0,
    0.375
   ],
   [
    0.05844396478869034,
    0.18934048029011177,
    1,
    0.0,
    0.375
   ],
   [
    0.005618951355997749,
    0.2447485120146288,
    0,
    0.0,
    0.375
   ],
   [
    0.05911908540742725,
    0.1691669758670178,
    1,
    0.0,
    0.375
   ],
   [
    0.032261385319265014,
    0.2110635832152432,
    0,
    0.0,
    0.375
   ],
   [
    0.02597887559053739,
    0.2812155468416145,
    1,
    0.0,
    0.375
   ],
   [
    0.057227822298508306,
    0.21184228891509366,
    0,
    0.0,
    0.375
   ],
   [
    0.016657617226023942,
    0.2720511920551837,
    1,
    0.0,
    0.375
   ]
  ],
  "er_lp": 0,
  "er_gain": 3.5861158451553194,
  "tail": 0.2675280256755768
 },
 "mall": {
  "rt": 3.2396,
  "pre": 0.06,
  "scale": 1.0,
  "ap_g": 0.5,
  "hf": 0.45,
  "er": [
   [
    0.040854166666666664,
    3.8472047767252997,
    0,
    0.0013958333333333333,
    0.3333333333333333
   ],
   [
    0.016875,
    2.8288278370375473,
    1,
    0.0018958333333333334,
    0.3333333333333333
   ],
   [
    0.026895833333333334,
    2.7073509023057483,
    0,
    0.0019166666666666666,
    0.3333333333333333
   ],
   [
    0.15925,
    2.654885502443216,
    1,
    0.0012708333333333332,
    0.3333333333333333
   ],
   [
    0.16908333333333334,
    2.364640242441899,
    0,
    0.0007083333333333334,
    0.3333333333333333
   ],
   [
    0.199125,
    3.1480442253333587,
    1,
    0.0012708333333333332,
    0.3333333333333333
   ],
   [
    0.20602083333333332,
    2.820746773772206,
    0,
    0.001979166666666667,
    0.3333333333333333
   ],
   [
    0.059083333333333335,
    3.873388705040603,
    1,
    0.0012291666666666666,
    0.3333333333333333
   ],
   [
    0.09479166666666666,
    3.700819914891669,
    0,
    0.0008541666666666667,
    0.3333333333333333
   ],
   [
    0.20252083333333334,
    3.585735456653583,
    1,
    0.0006875,
    0.3333333333333333
   ]
  ],
  "er_lp": 3500,
  "er_gain": 0.8,
  "tail": 0.31361155408688457
 }
}
HEADER = "// ---------- the soundscapes' data ----------\n// Made by tools/soundscapes.py (do not edit here): each soundscape the music can play through (☰ → Options →\n// Soundscape), before its volume and the 9 kHz roll-off. id, name; gain, so each is as loud as Clean; rate, the speed\n// the songs play at (and their pitch with it); chain, its stages in order: ['mono', k] (k of each ear from the middle),\n// ['hp', Hz] / ['lp', Hz] (Butterworth), ['peak', Hz, dB, Q], ['drive', d] (tanh(d·x) / tanh(d), on the song at its\n// file level), ['tape', wow cents, flutter cents, chorus?] (chorus: [delay s, swing s, Hz, dB], the ears crossed);\n// room, a feedback-delay-network room (core/room.js) sent roomDb under the music.\n"

LINES_MS = np.array([37.1, 43.7, 51.3, 59.9, 67.1, 73.7, 83.3, 93.1]); AP_MS = np.array([4.7, 6.3, 9.1, 13.3])
SL = np.array([1, 1, -1, -1, 1, -1, 1, -1], float); SR_ = np.array([1, -1, 1, -1, -1, 1, 1, -1], float)
def prep(R, fs=FS):
    L = np.maximum(16, np.floor(LINES_MS * R['scale'] * fs / 1000 + 0.5)).astype(np.int64)
    g = 10 ** (-3 * L / (R['rt'] * fs)); w = 2 * np.pi * 8000 / fs; a = np.zeros(8)
    for i in range(8):
        e = 10 ** (-3 * L[i] / (R['rt'] * fs) * (1 / R['hf'] - 1)); e2 = e * e; A = 1 - e2; B = -2 * (1 - e2 * np.cos(w))
        a[i] = (-B - np.sqrt(B * B - 4 * A * A)) / (2 * A)
    ap = np.maximum(8, np.floor(AP_MS * R.get('ap_scale', 1) * fs / 1000 + 0.5)).astype(np.int64)
    er = np.array(R['er'], float) if R['er'] else np.zeros((0, 5))
    return L, g, a, ap, int(np.floor(R['pre'] * fs + 0.5)), er
@numba.njit(cache=True)
def run(x, L, g, a, ap, pre, er_d, er_g, er_s, er_o, er_go, er_lp, apg, er_gain, tail, sl, sr):
    n = len(x); out = np.zeros((n, 2)); P = pre + 30000; pb = np.zeros(P); pw = 0
    aoff = np.zeros(5, np.int64)
    for j in range(4): aoff[j + 1] = aoff[j] + ap[j]
    apb = np.zeros(aoff[4]); apw = np.zeros(4, np.int64)
    loff = np.zeros(9, np.int64)
    for i in range(8): loff[i + 1] = loff[i] + L[i]
    lb = np.zeros(loff[8]); lw = np.zeros(8, np.int64); lp = np.zeros(8); h = np.zeros(8); r8 = 1 / np.sqrt(8.0)
    e0l = 0.0; e1l = 0.0
    for t in range(n):
        pb[pw] = x[t]; q0 = (pw - pre) % P; u = pb[q0]; e0 = 0.0; e1 = 0.0
        for k in range(len(er_d)):
            s1 = pb[(q0 - er_d[k]) % P] * er_g[k]; s2 = pb[(q0 - er_d[k] - er_o[k]) % P] * er_g[k] * er_go[k]
            if er_s[k] == 0:
                e0 += s1; e1 += s2
            else:
                e1 += s1; e0 += s2
        if er_lp > 0:
            e0l += er_lp * (e0 - e0l); e1l += er_lp * (e1 - e1l)
        else:
            e0l = e0; e1l = e1
        pw = (pw + 1) % P
        for j in range(4):
            i = aoff[j] + apw[j]; d = apb[i]; w = u + apg * d; u = d - apg * w; apb[i] = w; apw[j] = (apw[j] + 1) % ap[j]
        for i in range(8):
            y = lb[loff[i] + lw[i]]; lp[i] = (1 - a[i]) * y + a[i] * lp[i]; h[i] = lp[i] * g[i]
        s = 1
        while s < 8:
            for i0 in range(0, 8, 2 * s):
                for k in range(i0, i0 + s):
                    p = h[k]; q = h[k + s]; h[k] = p + q; h[k + s] = p - q
            s *= 2
        l = 0.0; r = 0.0
        for i in range(8):
            z = h[i] * r8 + u; lb[loff[i] + lw[i]] = z; lw[i] = (lw[i] + 1) % L[i]; l += sl[i] * z; r += sr[i] * z
        out[t, 0] = tail * l + tail * er_gain * e0l; out[t, 1] = tail * r + tail * er_gain * e1l
    return out
def impulse(R, seconds=None, fs=FS):
    L, g, a, ap, pre, er = prep(R, fs); seconds = seconds or (R['pre'] + R['rt'] * 1.3 + 0.3)
    x = np.zeros(int(seconds * fs)); x[0] = 1
    er_d = np.floor(er[:, 0] * fs + 0.5).astype(np.int64); er_o = np.floor(er[:, 3] * fs + 0.5).astype(np.int64)
    lpc = 1 - np.exp(-2 * np.pi * R['er_lp'] / fs) if R.get('er_lp') else 0.0
    return run(x, L, g, a, ap, pre, er_d, er[:, 1].copy(), er[:, 2].astype(np.int64), er_o, er[:, 4].copy(), lpc, R['ap_g'], R['er_gain'], R['tail'], SL, SR_)

WARBLE = [[[0.23, 0.35, 0.4], [0.47, 0.3, 2.1], [0.83, 0.2, 4.0], [1.37, 0.15, 5.3]], [[7.1, 0.5, 1.2], [9.8, 0.3, 3.3], [12.3, 0.2, 0.7]]]
SCAPES = {
    'mall': {'chain': [['tape', 18, 4]], 'room': 'mall', 'roomDb': -19.5},
    'forecast': {'chain': [['mono', 0.85], ['hp', 250], ['lp', 4500], ['drive', 1.8], ['tape', 8, 3]], 'room': 'forecast', 'roomDb': -9},
    'lobby': {'chain': [['hp', 180], ['lp', 7000], ['peak', 2500, 3, 0.9]], 'room': 'lobby', 'roomDb': -11},
    'vapor': {'rate': 0.85, 'chain': [['tape', 22, 5, [0.018, 0.0025, 0.6, -8]], ['lp', 6000], ['drive', 1.4]], 'room': 'vapor', 'roomDb': -7},
    'clean': {'chain': []},
}
def tape(m, wow, flut, chorus=None, base=0.006):
    n = len(m); t = np.arange(n) / FS; d = np.full(n, base)
    for k, setk in enumerate(WARBLE):
        bend = 2 ** ([wow, flut][k] / 1200) - 1
        for f, w, ph in setk: d += bend * w / (2 * np.pi * f) * np.sin(2 * np.pi * f * t + ph)
    idx = np.arange(n) - d * FS; o = np.stack([np.interp(idx, np.arange(n), m[:, c], left=0, right=0) for c in range(2)], 1)
    if chorus:
        cd, depth, rate, mix = chorus; d2 = cd + depth * np.sin(2 * np.pi * rate * t); idx = np.arange(n) - d2 * FS
        c = np.stack([np.interp(idx, np.arange(n), o[:, ch], left=0, right=0) for ch in (1, 0)], 1); o = o + 10 ** (mix / 20) * c
    return o
def peak(m, f0, db, q):
    A = 10 ** (db / 40); w = 2 * np.pi * f0 / FS; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], m, axis=0)
LP9 = butter(2, 9000, 'lowpass', fs=FS, output='sos')
def stage(m, s):
    k = s[0]
    if k == 'mono': mid = m.mean(1, keepdims=True); return mid * s[1] + m * (1 - s[1])
    if k == 'hp': return sosfilt(butter(2, s[1], 'highpass', fs=FS, output='sos'), m, axis=0)
    if k == 'lp': return sosfilt(butter(2, s[1], 'lowpass', fs=FS, output='sos'), m, axis=0)
    if k == 'peak': return peak(m, s[1], s[2], s[3])
    if k == 'drive': return np.tanh(s[1] * m) / np.tanh(s[1])
    if k == 'tape': return tape(m, s[1], s[2], s[3] if len(s) > 3 else None)
IRS = {}
def play(m, sid, gain=1.0):
    """m: the song at file level (as decoded); returns what the game sends to the speakers, before the volume"""
    S = SCAPES[sid]
    if S.get('rate'): m = resample_poly(m, int(round(1000 / S['rate'])), 1000, axis=0)
    for s in S['chain']: m = stage(m, s)
    if S.get('room'):
        if S['room'] not in IRS: IRS[S['room']] = impulse(ROOMS[S['room']])
        ir = IRS[S['room']]; n = len(m); mid = m.mean(1)            # the room hears both ears mixed
        wet = np.stack([fftconvolve(mid, ir[:, 0])[:n], fftconvolve(mid, ir[:, 1])[:n]], 1); m = m + 10 ** (S['roomDb'] / 20) * wet
    return sosfilt(LP9, m, axis=0) * gain

NAMES = {'mall': 'Mall', 'forecast': 'Forecast', 'lobby': 'Lobby', 'vapor': 'Vapor', 'clean': 'Clean'}
def load(f, ss, t):
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-ss', str(ss), '-t', str(t), '-i', str(f), '-ac', '2', '-ar', str(FS), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
def room_js(R):
    return {'rt': round(R['rt'], 9), 'pre': R['pre'], 'scale': R['scale'], 'apScale': R.get('ap_scale', 1), 'apG': R['ap_g'], 'hf': round(R['hf'], 9),
            'er': [[round(d, 9), round(g, 9), int(s), round(o, 9), round(go, 9)] for d, g, s, o, go in R['er']], 'erLp': R.get('er_lp', 0) or 0,
            'erGain': round(R['er_gain'], 9), 'tail': round(R['tail'], 9)}
if __name__ == '__main__':
    import pyloudnorm as pyln
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    songs = [load(root / 'music' / f, 35, 30) for f in ['muzak/05.webm', 'muzak/22.webm', 'muzak/31.webm', 'jazz/01.webm', 'jazz/12.webm', 'jazz/23.webm', 'jazz/30.webm']]
    meter = pyln.Meter(FS); gains = {}
    for sid in SCAPES:
        d = [meter.integrated_loudness(play(x, sid)) - meter.integrated_loudness(play(x, 'clean')) for x in songs]
        gains[sid] = round(float(10 ** (-np.mean(d) / 20)), 3); print(f'{sid}: {np.mean(d):+.2f} LU before its gain {gains[sid]}')
    out = []
    for sid in ['mall', 'forecast', 'lobby', 'vapor', 'clean']:
        S = SCAPES[sid]; o = {'id': sid, 'name': NAMES[sid], 'gain': gains[sid]}
        if S.get('rate'): o['rate'] = S['rate']
        o['chain'] = S['chain']
        if S.get('room'): o['room'] = room_js(ROOMS[S['room']]); o['roomDb'] = S['roomDb']
        out.append(o)
    js = (HEADER + 'const SCAPES = ' + json.dumps(out, separators=(',', ':')).replace('},{"id"', '},\n  {"id"').replace('[{"id"', '[\n  {"id"')[:-1] + '\n];\n'
)
    (root / 'src/data/scapes.js').write_text(js); print('wrote src/data/scapes.js')
