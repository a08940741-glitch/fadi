"""Original background music: a small "Gnawa-electro" band (guembri, qraqeb, oud, kalimba, drums, pads), 100 BPM, D minor pentatonic,
arranged on the real timeline so that every section starts on its own downbeat. Pure synthesis, no samples: nothing to license."""
import os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../02_CINEMATIC_SCENE/src')
import numpy as np
from functools import lru_cache
from audio_synth import *
BPM = 100; B = 60 / BPM; BAR = 4 * B; f = lambda m: 440 * 2 ** ((m - 69) / 12)
C = lru_cache(None); k_ = C(lambda v: kick(v)); q_ = C(lambda v, o: qraqeb(v, o)); s_ = C(lambda v: shaker(v)); c_ = C(lambda: clap(.8)); g_ = C(lambda m, d: guembri(f(m), d, 1)); o_ = C(lambda m: oud(f(m), 1.3, 1, m)); l_ = C(lambda m: kalimba(f(m), 1.5, 1))
# (sixteenth, note, length) guembri riffs; D minor pentatonic
RIFF = [[(0, 38, .5), (3, 38, .3), (6, 41, .4), (8, 43, .5), (11, 41, .3), (14, 36, .3)], [(0, 38, .5), (3, 38, .3), (6, 45, .4), (8, 43, .4), (10, 41, .3), (12, 43, .3), (14, 41, .3)],
        [(0, 38, .5), (3, 38, .3), (6, 41, .4), (8, 43, .5), (11, 41, .3), (14, 36, .3)], [(0, 34, .6), (4, 34, .3), (6, 36, .5), (10, 36, .4), (12, 38, .5), (14, 41, .3)]]
WALK = [[(0, 38, 1.1), (8, 45, .9)], [(0, 36, 1.1), (8, 43, .9)], [(0, 34, 1.1), (8, 41, .9)], [(0, 36, 1.1), (8, 43, .6), (12, 45, .6)]]
CH = [[50, 57, 62, 65], [48, 55, 60, 64], [46, 53, 58, 65], [48, 55, 62, 64]]
LICK = [[(0, 74), (3, 72), (6, 69), (10, 67), (12, 69)], [], [(0, 69), (2, 72), (6, 74), (8, 77), (11, 74)], [(4, 72), (8, 69), (10, 67), (12, 65), (14, 62)]]
KAL = [[(0, 74), (3, 81), (6, 77), (10, 79), (13, 74)], [(0, 72), (3, 79), (6, 76), (10, 74), (13, 72)], [(0, 70), (3, 77), (6, 74), (10, 77), (13, 72)], [(0, 72), (3, 79), (6, 76), (8, 79), (12, 81), (14, 79)]]
def section(buf, rev, a, b, parts, lvl=1.0, fill=True):
    """parts: K kick, C clap, Q qraqeb, S shaker, G guembri riff, W walking bass, O oud licks, L kalimba, P pad"""
    x = B / 4; n = int(np.ceil((b - a) / BAR - .02)); r = np.random.default_rng(int(a * 10))
    for i in range(n):
        t0 = a + i * BAR; last = i == n - 1; end = b - .01; brk = b - B if fill and n > 1 else end     # drums stop one beat before the next section
        hit = lambda t, s, g, p=0, lim=None: t < (lim or end) and buf.add(t + r.uniform(-.003, .003), s, g * lvl, p)
        for s in range(16):
            t = t0 + s * x; sw = x * .12 if s % 2 else 0
            if 'K' in parts and s in (0, 6, 8) + ((14,) if i % 4 == 3 else ()): hit(t, k_(.9), .62 if s != 6 else .4, 0, brk)
            if 'C' in parts and s in (4, 12): hit(t, c_(), .30, .1, brk)
            if 'Q' in parts: v, o = [(1, True), None or (0, False), (.55, False), (.75, True)][s % 4]; v and hit(t + sw, q_(v, o), .26, .45, brk)
            if 'S' in parts: hit(t + sw, s_([1, .45, .7, .45][s % 4]), .55, -.4, brk)
        for s, m, d in RIFF[i % 4] if 'G' in parts else []: hit(t0 + s * x, g_(m, d * 1.3), .60)
        for s, m, d in WALK[i % 4] if 'W' in parts else []: hit(t0 + s * x, g_(m, d), .50)
        if 'O' in parts and (i // 2) % 2 == 0:
            for s, m in LICK[i % 4]: t = t0 + s * x; t < end and rev.add(t, o_(m), .26 * lvl, -.35)
        if 'L' in parts:
            for s, m in KAL[i % 4]: t = t0 + s * x; t < end and rev.add(t, l_(m), .17 * lvl, .35 * np.sin(s))
        if 'P' in parts: d = min(BAR + .35, b - t0 + .25); d > .5 and rev.add(t0, pad([f(m) for m in CH[i % 4]], d, 1, 5, min(.35, d * .3), .35), .36 * lvl)
def build(TL):
    M, L, total = TL['marks'], TL['lines'], TL['total']; m0 = lambda k: M[k][0]; t = lambda k: L[k]['t0']; b, r = Buf(total), Buf(total); S = lambda a, z, p, v=1.0, fill=True: section(b, r, a, z, p, v, fill)
    S(.0, t('h2') - .1, 'PS', .9, False); S(t('h2') - .1, t('h5') - .1, 'KQGP'); S(t('h5') - .1, m0('pre_i1'), 'P', 1.1)
    S(m0('pre_i1'), t('i1') - .1, 'KCQSGOP', 1.12, False); S(t('i1') - .1, t('o1') - .1, 'KQSGP', .82); S(t('o1') - .1, t('o4') - .1, 'SWLP'); S(t('o4') - .1, m0('pre_g1'), 'KSWLP')
    S(m0('pre_g1'), t('g3') - .1, 'KQGOP', 1.08); S(t('g3') - .1, t('g6') - .1, 'KCQSGP'); S(t('g6') - .1, t('g12') - .1, 'KCQGO', .95); S(t('g12') - .1, t('g15') - .1, 'SP', .9); S(t('g15') - .1, t('g18') - .1, 'KQGP'); S(t('g18') - .1, m0('pre_c1'), 'KCQSGOP')
    S(m0('pre_c1'), t('c3') - .1, 'WOP', 1.05); S(t('c3') - .1, t('c7') - .1, 'SWLP'); S(t('c7') - .1, t('c8') - .1, 'PW', .9)
    c1 = M['post_c8'][1]; S(c1, t('c11') - .1, 'P', .9, False); S(t('c11') - .1, m0('pre_s1'), 'SWLP')
    S(m0('pre_s1'), t('s4') - .1, 'KSWLP', 1.05); S(t('s4') - .1, t('s7') - .1, 'SWLOP'); S(t('s7') - .1, t('s9') - .1, 'KSWLP'); S(t('s9') - .1, m0('pre_r1'), 'KCSGLP')
    S(m0('pre_r1'), m0('pre_v1'), 'KCQGOP', 1.0); S(m0('pre_v1'), t('v2') - .1, 'P', 1.1, False); S(t('v2') - .1, t('v4') - .1, 'KCQSGOP', 1.05); S(t('v4') - .1, t('e1') - .15, 'SWLP', .95)
    S(t('e1') - .15, t('e3') - .15, 'KQGP', .8); z = total - 1.9; S(t('e3') - .15, z, 'KCQSGOLP', 1.12, False)
    r.add(z, pad([f(m) for m in (38, 50, 57, 62, 65, 69)], 1.9, 1, 5, .02, 1.5), .5); b.add(z, k_(.9), .7); b.add(z, g_(38, 1.6), .8); [r.add(z + i * .07, l_(m), .25) for i, m in enumerate((74, 77, 81, 86))]
    n = int(total * SR); x = reverb(b.a[:n].astype(float), .7, .10, 5000)[:n] + reverb(r.a[:n].astype(float), 1.9, .30, 4500)[:n]; return x
