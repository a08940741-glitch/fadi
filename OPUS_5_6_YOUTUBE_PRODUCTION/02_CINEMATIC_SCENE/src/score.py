"""Original score and sound design of the scene, synthesised with numpy (no recordings, no samples).  python score.py out.wav"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from audio_synth import *
S1, S2, S3, S4, S5, END = 0, 3.8, 8.0, 12.6, 18.6, 23.3; n2f = lambda m: 440 * 2 ** ((m - 69) / 12); r = np.random.default_rng(7)
def bendir(v=1): t = T(.9); y = np.sin(2 * np.pi * (72 * t + 1.6 * (1 - np.exp(-t * 26)))) * np.exp(-t * 5) + filt(noise(.9), 'band', [180, 900]) * np.exp(-t * 14) * .25; return env(y, .002, .1) * v
def score():
    dry, wet = Buf(END + .2), Buf(END + .2); d = END
    # night air: slow filtered wind, a few crickets outside, almost nothing indoors
    n = int((END + .2) * SR); t = np.arange(n) / SR; out = np.interp(t, [0, 3.7, 3.9, 12, 18.5, 18.8, 23.3], [1, 1, .22, .18, .18, 1, 1])
    for c in (0, 1): w = filt(np.random.default_rng(c).standard_normal(n), 'band', [140, 620]) * (.6 + .4 * np.sin(2 * np.pi * .13 * t + c * 1.3)) * out * .11; dry.a[:n, c] += w
    cr = np.sin(2 * np.pi * 4150 * t) * (np.sin(2 * np.pi * 21 * t) > .2) * ((t % 1.15) < .42) * .012 * (out > .5); dry.add(0, filt(cr, 'band', [3300, 5200]), 1, .6); dry.add(.35, filt(cr, 'band', [3300, 5200]), .6, -.7)
    dr = pad([n2f(38), n2f(45)], 12.7, .5, 5, 1.6, .25); wet.add(0, dr, .55)                                              # low D drone up to the lighting
    # shot 1: the star falls (0.55 -> 3.65)
    q = 3.1; tt = T(q); fall = sum(np.sin(2 * np.pi * np.cumsum(n2f(98 - 26 * (tt / q) ** .8 + k * 7)) / SR) * a for k, a in ((0, 1), (1, .5), (2, .25))) * (.35 + .65 * np.abs(np.sin(2 * np.pi * 13 * tt))) * np.sin(np.pi * np.clip(tt / q, 0, 1)) ** .7; wet.add(.55, fall * .035, 1, -.3); dry.add(.6, sweep(3.1, 3800, 500, .5, 1.9) * .32, 1, -.15)
    for k in range(26): wet.add(.7 + k * .115 + r.random() * .05, bell(n2f([86, 87, 90, 91, 93, 98][k % 6]), .9, .10), .5, r.uniform(-.6, .4))
    wet.add(3.62, bell(n2f(74), 2.5, .5), .5)
    # shot 2: inside the workshop, oud answers the spark
    for k in range(34): wet.add(S2 + .1 + k * .12 + r.random() * .06, bell(n2f([93, 94, 97, 98, 102][r.integers(5)]), .7, .055 + .03 * r.random()), .55, mix_pan(k / 34))
    for o, m, v in ((.35, 69, .9), (.78, 67, .7), (1.2, 66, .75), (1.62, 63, .8), (2.3, 62, 1.0), (3.05, 57, .7), (3.45, 62, .6)): wet.add(S2 + o, oud(n2f(m), 1.7, v, m), .55, .12)
    wet.add(S2 + .2, guembri(n2f(38), 1.6, .8), .7); wet.add(S2 + 2.3, guembri(n2f(38), 1.6, .8), .7)
    # shot 3: it hesitates. few notes, then a breath in
    for o, m, v in ((.5, 74, .5), (1.35, 75, .45), (2.1, 74, .5), (2.55, 70, .4)): wet.add(S3 + o, oud(n2f(m), 1.5, v, m + 9), .5, -.1)
    for k in range(20): wet.add(S3 + .2 + k * .19 + r.random() * .05, bell(n2f([98, 99, 102, 105][r.integers(4)]), .5, .045), .5, np.sin(k * .7) * .6)
    dry.add(S4 - 1.35, sweep(1.6, 250, 3600, .5, 3.0) * .42); wet.add(S4 - .9, pad([n2f(62), n2f(63)], 1.15, .4, 5, 1.0, .06), .5)
    # shot 4: it catches (0.35 s), then lantern after lantern (1.9 s + 0.36 s each)
    z = S4 + .36; b = T(3); dry.add(z, (np.sin(2 * np.pi * (33 * b + 5 * (1 - np.exp(-b * 12)))) * np.exp(-b * 1.7) + filt(noise(3), 'low', 420) * np.exp(-b * 4) * .8) * .62); dry.add(z - .12, sweep(.9, 260, 1500, .7, .7) * .6)
    for m, v in ((62, .5), (69, .35), (74, .4), (78, .3)): wet.add(z, bell(n2f(m), 4.5, v), .6)
    wet.add(z, pad([n2f(m) for m in (38, 50, 57, 62, 66, 69)], 6.0, 1.0, 6, .5, 1.0), .85)
    for i, m in enumerate((74, 75, 78, 79, 81, 82, 86)): wet.add(S4 + 1.92 + i * .36, bell(n2f(m), 2.6, .52), .6, [-.7, .5, -.2, .8, -.5, .3, 0][i]); dry.add(S4 + 1.88 + i * .36, sweep(.35, 400, 2200, .6, .6) * .16, 1, [-.7, .5, -.2, .8, -.5, .3, 0][i])
    for o, m, v in ((1.9, 62, .9), (2.62, 66, .8), (3.34, 69, .9), (3.7, 70, .7), (4.06, 69, .9), (4.78, 67, .7), (5.14, 66, .8), (5.5, 69, .8)): wet.add(S4 + o, oud(n2f(m), 1.6, v, m), .6, .1); wet.add(S4 + o, oud(n2f(m - 12), 1.6, v * .5, m + 3), .5, -.1)
    for k in range(6): dry.add(S4 + 1.9 + k * .72, bendir([.8, .45][k % 2]), .55); dry.add(S4 + 1.9 + k * .72, guembri(n2f([38, 38, 43, 38, 45, 38][k]), .8, .8), .75)
    # shot 5: the village answers
    dry.add(S5, S5hit(), .8); wet.add(S5, pad([n2f(m) for m in (31, 43, 50, 55, 58, 62, 67)], 2.55, 1.1, 6, .12, .5), .9); wet.add(S5 + 2.2, pad([n2f(m) for m in (38, 45, 50, 57, 62, 66, 69, 74)], 2.9, 1.25, 6, .45, 1.6), .95)
    for k in range(30): wet.add(S5 + .75 + (k / 30) ** .8 * 2.6, bell(n2f([74, 78, 81, 86, 87, 90, 93][r.integers(7)]), 1.3, .13), .5, r.uniform(-.9, .9))
    for o, m, v in ((0, 74, 1), (.36, 75, .8), (.72, 74, .9), (1.08, 72, .8), (1.44, 70, .8), (1.8, 69, .9), (2.2, 74, 1.05)): wet.add(S5 + o, oud(n2f(m), 2.2, v, m), .62, .05); wet.add(S5 + o, oud(n2f(m - 12), 2.2, v * .6, m + 2), .5, -.15)
    for k in range(4): dry.add(S5 + k * .72, bendir([1, .6][k % 2]), .6); dry.add(S5 + k * .72, guembri(n2f([31, 31, 43, 38][k]), 1.0, .9), .8)
    for k in range(12): dry.add(S5 + k * .24, qraqeb([.6, .28, .4][k % 3]), .22, .5)
    x = reverb(wet.a.astype(float), 2.6, .42, 4200)[:n] + reverb(dry.a.astype(float), 1.0, .12, 3500)[:n]; x *= np.interp(t, [0, .5, 21.9, END, END + .2], [0, 1, 1, 0, 0])[:, None]
    x = np.tanh(x * .95); return (x / np.abs(x).max() * .84).astype(np.float32)
def mix_pan(u): return -.7 + 1.1 * u
def S5hit(): b = T(2.0); return (np.sin(2 * np.pi * (36 * b + 3 * (1 - np.exp(-b * 16)))) * np.exp(-b * 2.4) + filt(noise(2), 'low', 700) * np.exp(-b * 7) * .5) * .7
if __name__ == '__main__': x = score(); sf.write(sys.argv[1], x, SR); print(len(x) / SR, 's  rms per shot (dB):', [round(20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean())), 1) for a, b in ((S1, S2), (S2, S3), (S3, S4), (S4, S5), (S5, END))])
