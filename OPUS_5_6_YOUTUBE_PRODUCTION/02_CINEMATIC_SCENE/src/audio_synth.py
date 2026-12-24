"""Every sound in the video that is not the voice or the game: instruments, music, effects. Pure numpy, no samples."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 48000; rng = np.random.default_rng(56)
T = lambda d: np.arange(int(d * SR)) / SR
def filt(x, kind, f, o=2): return sosfilt(butter(o, np.array(f) / (SR / 2), kind, output='sos'), x)
noise = lambda d: rng.standard_normal(int(d * SR))
def env(x, a=.003, r=.02):
    n = len(x); e = np.ones(n); A, R = max(1, int(a * SR)), max(1, int(r * SR)); e[:A] = np.linspace(0, 1, A); e[-R:] *= np.linspace(1, 0, R); return x * e
def ks(f, d, bright=.5, damp=.996, seed=0):
    """Karplus-Strong plucked string"""
    r = np.random.default_rng(seed); n = int(d * SR); p = SR / f; N = int(p - .5); b = r.uniform(-1, 1, N); b = lfilter([1 - (1 - bright)], [1, -(1 - bright)], b); x = np.zeros(n); x[:N] = b; fr = p - .5 - N
    # loop filter: two-point average, fractional delay by linear interpolation
    a = np.zeros(N + 3); a[0] = 1; w = damp * .5; a[N] -= w * (1 - fr); a[N + 1] -= w * (1 - fr) + w * fr; a[N + 2] -= w * fr
    return lfilter([1], a, x)
def guembri(f, d=.75, v=1): t = T(d); s = ks(f, d, .16, .990, int(f * 10)); s = filt(s, 'low', 900); body = np.sin(2 * np.pi * (f * t + 9 * np.exp(-t * 40) / 40 * -1)) * np.exp(-t * 5.5); tap = filt(noise(.03), 'band', [500, 1800]); y = s * 2.2 + body * .8; y[:len(tap)] += tap * .22 * np.linspace(1, 0, len(tap)); return env(y, .002, .08) * v * .5
def oud(f, d=1.4, v=1, seed=1): y = ks(f, d, .62, .9965, seed) + .7 * ks(f * 1.003, d, .55, .996, seed + 5); y = filt(y, 'high', 110) ; return env(y, .001, .2) * v * .5
def kalimba(f, d=1.6, v=1): t = T(d); return env((np.sin(2 * np.pi * f * t) * np.exp(-t * 4.2) + .28 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 8) + .16 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 26)), .001, .1) * v * .4
def bell(f, d=4, v=1): t = T(d); y = sum(a * np.sin(2 * np.pi * f * r * t + r) * np.exp(-t * k) for r, a, k in [(1, 1, 1.1), (2.0, .5, 1.7), (2.76, .35, 2.6), (4.07, .2, 4), (5.43, .14, 6)]); return env(y, .002, .4) * v * .3
def qraqeb(v=1, op=False): d = .13 if op else .06; t = T(d); y = sum(np.sin(2 * np.pi * f * t + f) for f in (2350, 3180, 4420, 6100)) * .25 + filt(noise(d), 'high', 3000) * .5; return env(y * np.exp(-t * (26 if op else 60)), .0006, .01) * v * .35
def kick(v=1): t = T(.38); ph = 2 * np.pi * (46 * t + 92 / 32 * (1 - np.exp(-t * 32))); y = np.sin(ph) * np.exp(-t * 8.5); y[:240] += noise(.005) * .12; return env(y, .001, .05) * v
def clap(v=1):
    d = .22; y = np.zeros(int(d * SR)); n = filt(noise(d), 'band', [900, 4200]); t = T(d)
    for o in (0, .011, .021): i = int(o * SR); y[i:] += (n * np.exp(-t * 60))[:len(y) - i]
    return (y * .5 + n * np.exp(-t * 20) * .35) * v * .8
def shaker(v=1): t = T(.07); return env(filt(noise(.07), 'high', 6200) * np.sin(np.pi * t / .07), .004, .01) * v * .22
def pad(fs, d, v=1, bright=6, a=.6, r=.9):
    t = T(d); L = np.zeros(len(t)); R = np.zeros(len(t))
    for f in fs:
        for k in range(1, bright + 1):
            for s, o in ((.9985, L), (1.0015, R)): o += np.sin(2 * np.pi * f * k * s * t + f * k + s * 99) / k ** 1.7 * (1 + .12 * np.sin(2 * np.pi * .23 * t + k))
    y = np.stack([L, R], 1) / len(fs) * .35 * v; A, Q = int(a * SR), int(r * SR); e = np.ones(len(t)); e[:A] = np.sin(np.linspace(0, np.pi / 2, A)) ** 2; e[-Q:] *= np.cos(np.linspace(0, np.pi / 2, Q)) ** 2; return y * e[:, None]
def reverb(x, d=1.8, wet=.3, dark=5000):
    if x.ndim == 1: x = np.stack([x, x], 1)
    n = int(d * SR); t = np.arange(n) / SR; out = np.zeros((len(x) + n - 1, 2))
    for c in (0, 1): ir = np.random.default_rng(100 + c).standard_normal(n) * np.exp(-t * 6.9 / d); ir[:int(.012 * SR)] = 0; ir = filt(ir, 'low', dark); ir /= np.sqrt((ir ** 2).sum()); out[:, c] = fftconvolve(x[:, c], ir)
    out *= wet; out[:len(x)] += x; return out
class Buf:
    def __init__(s, d): s.a = np.zeros((int(d * SR) + SR * 6, 2), dtype=np.float32)
    def add(s, t, x, g=1, pan=0):
        i = int(round(t * SR));
        if x.ndim == 1: th = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(th), x * np.sin(th)], 1) * 1.414
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(s.a) - i)
        if n > 0: s.a[i:i + n] += x[:n] * g
# ------------------------------------------------------------------ sound effects
def sweep(d, f0, f1, q=.5, shape=1.0):
    n = noise(d); out = np.zeros_like(n); B = 40; L = len(n) // B; zi = None
    for k in range(B):
        u = k / (B - 1); f = f0 * (f1 / f0) ** u; sos = butter(1, [f * (1 - q * .5) / (SR / 2), min(.98, f * (1 + q) / (SR / 2))], 'band', output='sos'); zi = np.zeros((sos.shape[0], 2)) if zi is None else zi; a, b = k * L, (k + 1) * L if k < B - 1 else len(n); out[a:b], zi = sosfilt(sos, n[a:b], zi=zi)
    t = np.linspace(0, 1, len(n)); return out * np.sin(np.pi * t ** shape) ** 1.6
def make_sfx():
    S = {}; st = lambda y: y if y.ndim == 2 else np.stack([y, y], 1)
    S['whoosh'] = sweep(.55, 300, 3800, .7, .8) * 1.4; S['swipe'] = sweep(.28, 900, 6000, .6, .7) * 1.1; S['brake'] = env(sum(np.sin(2 * np.pi * f * T(.55) + 3 * np.sin(2 * np.pi * 31 * T(.55))) for f in (1450, 1930, 2380)) * np.exp(-T(.55) * 4) * .08 + sweep(.55, 2400, 1200, .3, .6) * .5, .01, .1)
    t = T(.16); S['pop'] = env(np.sin(2 * np.pi * (420 * t + 520 * t ** 2 * 5)) * np.exp(-t * 26), .002, .02) * .6; t = T(.03); S['tick'] = env(np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 190) + filt(noise(.03), 'high', 5000) * np.exp(-t * 260) * .4, .0005, .004) * .32
    k = kick(1.0); t = T(.7); S['hit'] = np.pad(k, (0, len(t) - len(k))) * .8 + filt(noise(.7), 'low', 1600) * np.exp(-t * 16) * .45
    t = T(1.0); S['slam'] = np.sin(2 * np.pi * (38 * t + 3.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 6) + filt(noise(1.0), 'band', [200, 3000]) * np.exp(-t * 26) * .9; S['slam'] = reverb(S['slam'] * .8, .9, .25, 3000)
    t = T(2.4); S['boom'] = reverb((np.sin(2 * np.pi * (34 * t + 4 * (1 - np.exp(-t * 14)))) * np.exp(-t * 2.2) + filt(noise(2.4), 'low', 500) * np.exp(-t * 5) * .7) * .8, 2.2, .3, 2200)
    d = 1.5; t = T(d); S['riser'] = env(sweep(d, 250, 5200, .5, 3.2) * .9 + np.sin(2 * np.pi * (110 * t + 90 * t ** 2.4)) * (t / d) ** 2 * .12, .05, .03)
    y = np.zeros(int(1.5 * SR));   # wooden door: latch + creak + thud
    for o, f in ((0, 900), (.07, 620)): i = int(o * SR); q = np.sin(2 * np.pi * f * T(.06)) * np.exp(-T(.06) * 70) + filt(noise(.06), 'band', [600, 3000]) * np.exp(-T(.06) * 80); y[i:i + len(q)] += q * .6
    t = T(.95); cr = np.sign(np.sin(2 * np.pi * (34 * t + 9 * np.sin(2 * np.pi * .9 * t)))) * (.4 + .6 * rng.random(len(t))); cr = filt(filt(cr, 'band', [420, 1500]), 'band', [500, 2600]) * np.sin(np.pi * t / .95) ** 1.3; y[int(.14 * SR):int(.14 * SR) + len(cr)] += cr * .33; th = kick(.6); y[int(1.02 * SR):int(1.02 * SR) + len(th)] += th[:len(y) - int(1.02 * SR)]; S['door'] = reverb(y, 1.1, .3, 3500)
    y = np.zeros(int(.6 * SR)); 
    for o in (0, .16, .32): i = int(o * SR); t = T(.11); q = np.sin(2 * np.pi * 210 * t) * np.exp(-t * 45) + filt(noise(.11), 'band', [300, 1500]) * np.exp(-t * 70); y[i:i + len(q)] += q
    S['knock'] = reverb(y * .6, .5, .2, 3000)
    t = T(.22); S['paper'] = filt(noise(.22), 'band', [1800, 8000]) * (np.exp(-t * 18) + .7 * np.exp(-((t - .09) / .02) ** 2)) * .5
    y = np.zeros(int(1.0 * SR)); r = np.random.default_rng(4)
    for i in range(12): o = int((i * .075 + r.random() * .03) * SR); q = filt(r.standard_normal(1300), 'band', [1500, 5200]) * np.exp(-np.arange(1300) / 170); y[o:o + 1300] += q[:len(y) - o] * (.5 + .5 * r.random())
    S['type'] = y * .4
    y = np.zeros(int(1.0 * SR)); 
    for i in range(16): o = int((i / 16) ** .8 * .85 * SR); q = np.sin(2 * np.pi * (700 + i * 45) * T(.03)) * np.exp(-T(.03) * 120); y[o:o + len(q)] += q
    S['count'] = y * .22
    t = T(.42); S['error'] = env((np.sign(np.sin(2 * np.pi * 146 * t)) + np.sign(np.sin(2 * np.pi * 155 * t))) * (t < .15) + (np.sign(np.sin(2 * np.pi * 110 * t)) + np.sign(np.sin(2 * np.pi * 116.5 * t))) * (t >= .17), .002, .05) * .16; S['error'] = filt(S['error'], 'low', 2600)
    y = np.zeros(int(1.6 * SR)); 
    for i, f in enumerate((587.3, 880, 1174.7)): q = kalimba(f, 1.2, 1); o = int(i * .075 * SR); y[o:o + len(q)] += q
    S['ok'] = reverb(y, 1.2, .3); y = np.zeros(int(1.4 * SR)); 
    for i, f in enumerate((440, 587.3)): q = kalimba(f, .9, .8); o = int(i * .11 * SR); y[o:o + len(q)] += q
    S['start'] = y; t = T(1.4); S['scan'] = env(np.sin(2 * np.pi * (900 * t + 260 * np.sin(2 * np.pi * 1.4 * t))) * .05 + sweep(1.4, 1500, 4200, .25, 1) * .35, .05, .1)
    t = T(.9); S['crash'] = reverb((filt(noise(.9), 'band', [250, 6000]) * np.exp(-t * 11) + sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, k in ((183, 14), (412, 18), (977, 24), (1730, 30))) * .35) * .85, .6, .2)
    t = T(.2); S['block'] = np.sin(2 * np.pi * (120 * t + 1.4 * (1 - np.exp(-t * 50)))) * np.exp(-t * 26) * .7 + filt(noise(.2), 'low', 900) * np.exp(-t * 40) * .6; t = T(.05); S['click'] = (filt(noise(.05), 'band', [1500, 6000]) * np.exp(-t * 160) + np.sin(2 * np.pi * 320 * t) * np.exp(-t * 90)) * .9
    y = np.zeros((int(2.2 * SR), 2))
    for i, f in enumerate((1174.7, 1396.9, 1760, 2093, 2349.3)): q = bell(f, 1.6, .5); o = int(i * .06 * SR); y[o:o + len(q), i % 2] += q; y[o:o + len(q), 1 - i % 2] += q * .4
    S['shine'] = reverb(y, 1.6, .35); return {k: st(v).astype(np.float32) for k, v in S.items()}
