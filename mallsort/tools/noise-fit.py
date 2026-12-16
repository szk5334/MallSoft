#!/usr/bin/env python3
"""The noise (Noise in Options; core/room.js's noise worklet): fits the weights of six one-pole low-passes of white
noise so their sum tilts −4.5 dB an octave from 20 Hz to 9 kHz, and measures the result's loudness through the game's
20 Hz high-pass and 9 kHz low-pass, for NOISE_VOL (view/music.js): MUS_VOL × 10^((−28.9 − LUFS) / 20).
Needs numpy, scipy, pyloudnorm."""
import numpy as np, pyloudnorm as pyln
from scipy.optimize import least_squares
from scipy.signal import lfilter, butter, sosfilt
FS, POLES, SLOPE = 48000, [8, 32, 128, 512, 2048, 8192], -4.5
F = np.geomspace(20, 9000, 200); z = np.exp(-2j * np.pi * F / FS)
P = np.exp(-2 * np.pi * np.array(POLES) / FS)
H = np.stack([(1 - p) / (1 - p * z) for p in P] + [np.ones_like(z)], 1)   # each one-pole, and the white itself
target = SLOPE / 20 / np.log10(2) * np.log(F / 1000)
def err(lw):
    r = np.log(np.abs(H @ np.exp(lw))) - target; return r - r.mean()
w = np.exp(least_squares(err, np.zeros(len(POLES) + 1)).x); w = w / w.max()
dev = 20 * np.log10(np.abs(H @ w)) - SLOPE * np.log2(F / 1000); dev -= dev.mean()
print('weights', np.round(w[:-1], 5).tolist(), '(white', round(w[-1], 5), ') off by at most', round(np.abs(dev).max(), 2), 'dB')
rng = np.random.default_rng(1); n = 31 * FS; W = np.round(w[:-1], 5)
y = np.stack([sum(wk * lfilter([1 - p], [1, -p], x) for wk, p in zip(W, P)) for x in rng.uniform(-1, 1, (2, n))], 1)
y = sosfilt(butter(2, 9000, 'low', fs=FS, output='sos'), sosfilt(butter(2, 20, 'high', fs=FS, output='sos'), y, axis=0), axis=0)[FS:]
L = pyln.Meter(FS).integrated_loudness(y)
print('loudness', round(L, 2), 'LUFS; NOISE_VOL', round(0.18 * 10 ** ((-28.9 - L) / 20), 4))
