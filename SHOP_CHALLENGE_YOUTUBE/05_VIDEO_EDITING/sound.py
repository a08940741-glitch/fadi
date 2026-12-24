"""The extra instruments of this video: whistle, darbuka, bendir, scissors, clock. Pure synthesis, no samples."""
import numpy as np
from audio_synth import *
def whistle(f, d, v=1):
    t = T(d + .06); vib = 1 + .0075 * np.sin(2 * np.pi * 5.4 * t) * np.clip((t - .14) / .2, 0, 1); gl = 1 - .035 * np.exp(-t * 42); ph = 2 * np.pi * np.cumsum(f * vib * gl) / SR
    y = np.sin(ph) + .10 * np.sin(2 * ph) + .03 * np.sin(3 * ph); br = filt(np.random.default_rng(int(f)).standard_normal(len(t)), 'band', [f * .8, min(f * 1.7, 9000)]) * .09
    return env((y + br) * (.86 + .14 * np.exp(-t * 6)), .028, .055) * v * .30
def dum(v=1): t = T(.42); ph = 2 * np.pi * (74 * t + 60 / 30 * (1 - np.exp(-t * 30))); return env(np.sin(ph) * np.exp(-t * 9) + filt(noise(.42), 'band', [180, 900]) * np.exp(-t * 60) * .5, .001, .05) * v
def tek(v=1): t = T(.13); return env(filt(noise(.13), 'band', [1600, 5200]) * np.exp(-t * 62) + sum(np.sin(2 * np.pi * f * t) for f in (610, 1130)) * .28 * np.exp(-t * 48), .0006, .02) * v * .62
def snip(v=1):
    """two blades sliding past each other, then the click where they close"""
    y = np.zeros(int(.34 * SR)); r = np.random.default_rng(8); n = int(.13 * SR); t = np.arange(n) / SR; sl = filt(r.standard_normal(n), 'band', [3800, 11000]) * (t / .13) ** 1.6 * .5; y[:n] += sl
    m = len(y) - n; t = np.arange(m) / SR; y[n:] += (filt(r.standard_normal(m), 'high', 3000) * np.exp(-t * 210) * 1.1 + sum(np.sin(2 * np.pi * f * t + f) * np.exp(-t * k) for f, k in ((3120, 26), (4710, 34), (7340, 46))) * .22); return env(y, .002, .03) * v * .55
def ticker(v=1, hi=True): t = T(.05); f = 1900 if hi else 1420; return env(np.sin(2 * np.pi * f * t) * np.exp(-t * 130) + filt(noise(.05), 'band', [2500, 8000]) * np.exp(-t * 260) * .6, .0004, .01) * v * .4
def more_sfx(S):
    st = lambda y: np.stack([y, y], 1).astype(np.float32); a = snip(); y = np.zeros(int(.62 * SR)); y[:len(a)] += a; i = int(.24 * SR); y[i:i + len(a)] += a[:len(y) - i] * .8; S['snip'] = st(y); return S
