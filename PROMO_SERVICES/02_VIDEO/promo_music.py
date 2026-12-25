"""Original music of the services promo: a bright 120 bpm dance-pop groove with a Moroccan band inside it (darbuka, qraqeb, guembri, oud, kalimba, whistle). All synthesised.
Each part starts exactly on the cut it belongs to, and the band stops when the voice says stop."""
import os, sys; E = os.environ.get('ENGINE') or os.path.dirname(os.path.abspath(__file__)) + '/../../SHOP_CHALLENGE_YOUTUBE/05_VIDEO_EDITING'; sys.path.insert(0, E)
from functools import lru_cache
from sound import *
B = .5; S16 = B / 4; f = lambda m: 440 * 2 ** ((m - 69) / 12); C = lru_cache(None)
k_ = C(lambda v: kick(v)); d_ = C(lambda v: dum(v)); t_ = C(lambda v: tek(v)); q_ = C(lambda v, o: qraqeb(v, o)); c_ = C(lambda: clap(.9)); g_ = C(lambda m, d: guembri(f(m), d, 1)); o_ = C(lambda m: oud(f(m), .9, 1, m)); l_ = C(lambda m: kalimba(f(m), 1.1, 1)); w_ = C(lambda m, d: whistle(f(m), d, 1)); s_ = C(lambda: shaker(1.)); x_ = C(lambda h: ticker(1, h))
@lru_cache(None)
def stab(ch, d):
    """short bright chord, the pop side of the band"""
    t = T(d); y = sum(np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(4 * np.pi * f(m) * t + .3) + .22 * np.sin(6 * np.pi * f(m) * 1.002 * t) for m in ch); return env(y * np.exp(-t * 7) / len(ch), .003, .05) * .42
# two beats per chord: C  G  Am  F, and the tense side: Am  F  Dm  E
CH = {'up': [((60, 64, 67, 72), 36), ((59, 62, 67, 74), 43), ((60, 64, 69, 76), 45), ((60, 65, 69, 72), 41)], 'low': [((57, 60, 64, 69), 45), ((57, 60, 65, 69), 41), ((57, 62, 65, 69), 38), ((56, 59, 64, 68), 40)]}
HOOK = [[(0, 79, 2), (3, 76, 1), (4, 79, 2), (6, 84, 2)], [(0, 83, 2), (3, 79, 1), (4, 74, 4)], [(0, 76, 2), (3, 72, 1), (4, 76, 2), (6, 81, 2)], [(0, 79, 1), (1, 77, 1), (2, 76, 2), (4, 72, 4)]]      # in sixteenths, two beats each
def part(b, r, a, z, p, lvl=1., mode='up', fill=True):
    """K kick, C claps, S shaker, D darbuka, Q qraqeb, G bass, T stabs, L kalimba arpeggio, O oud answer, W whistled hook, P pad, X clock"""
    n = int(np.ceil((z - a) / S16 - .05)); rg = np.random.default_rng(int(a * 100)); brk = z - 2 * S16 if fill and z - a > 1.6 else z; dry = lambda t, s, g, pan=0, lim=None: t < (lim or z) - .01 and b.add(t + rg.uniform(-.002, .002), s, g * lvl, pan); wet = lambda t, s, g, pan=0: t < z - .01 and r.add(t, s, g * lvl, pan)
    for i in range(n):
        t, s, h = a + i * S16, i % 16, i % 8; ch, root = CH[mode][(i // 8) % 4]
        if 'K' in p and s % 4 == 0: dry(t, k_(.95), .62, 0, brk)
        if 'C' in p and s in (4, 12): dry(t, c_(), .42, -.1, brk); dry(t + .012, c_(), .2, .3, brk)
        if 'S' in p: dry(t, s_(), .5 if i % 4 == 2 else .26, .35, brk)
        if 'D' in p and s in (0, 3, 6, 8, 11, 12, 14): dry(t, d_(.9) if s in (0, 8, 11) else t_(1.), .30 if s in (0, 8, 11) else .34, -.25, brk)
        if 'Q' in p and i % 2 == 0: dry(t, q_(1. if i % 4 == 2 else .5, i % 4 == 2), .24, .5, brk)
        if 'G' in p and h in (0, 3, 6): dry(t, g_(root + (12 if h == 6 else 0), .34 if h else .42), .62)
        if 'T' in p and h in (2, 5): wet(t, stab(ch, .5), .34, .2 if h == 2 else -.2)
        if 'L' in p: wet(t, l_(ch[(i * 3) % 4] + 12), .15 if i % 2 == 0 else .10, .5 * np.sin(i))
        if 'O' in p and (i // 8) % 4 in (1, 3) and h in (0, 2, 3, 5): wet(t, o_([ch[3], ch[2], ch[3] + 2, ch[2]][(0, 2, 3, 5).index(h)]), .26, -.35)
        if 'W' in p: [wet(t, w_(m, min(d * S16 * .95, z - t)), .28, .1) for q, m, d in HOOK[(i // 8) % 4] if q == h and z - t > .12]
        if 'P' in p and h == 0 and z - t > .2: wet(t, pad([f(m - 12) for m in ch], min(1.25, z - t + .15), 1, 6, .05, .2), .34)
        if 'X' in p and i % 4 == 0: dry(t, x_(i % 8 == 0), .4, -.2)
    if brk < z: [b.add(brk + j * S16 * .5, t_(.6 + .15 * j), .4 * lvl, .2 * (-1) ** j) for j in range(4)]
def chord(b, r, t, d=2.4): r.add(t, pad([f(m) for m in (48, 55, 60, 64, 67, 72)], d, 1, 6, .01, d * .8), .55); b.add(t, k_(1.), .8); b.add(t, c_(), .45); b.add(t, g_(36, 1.4), .8); [r.add(t + i * .06, l_(m), .26, .2) for i, m in enumerate((72, 76, 79, 84, 88))]
def build(TL):
    L, total = TL['lines'], TL['total']; t = lambda k: L[k]['t0'] - .2; b, r = Buf(total + 1), Buf(total + 1); P = lambda a, z, p, v=1., mode='up', **k: part(b, r, a, z, p, v, mode, **k); stop = L['s2']['t0'] + .02
    P(0, stop, 'KSQGL', 1.05, fill=False)                                                        # the feed runs, then the band stops dead
    P(t('q1'), t('q2') + .08, 'KGP', 1.05, fill=False); P(t('q2') + .08, t('q3') + .08, 'KCGPS', 1.1, fill=False); P(t('q3') + .08, t('n1'), 'KCGPSDT', 1.15)
    P(t('n1'), t('l1'), 'KCSQGTWP', 1.05); P(t('l1'), t('g1'), 'SP', 1., fill=False)
    P(t('g1'), t('h1'), 'KCSDGTL', 1.12, 'low'); P(t('h1'), t('b1'), 'KCSGTL', .98); P(t('b1'), t('b2'), 'KDQGTO', 1.); P(t('b2'), L['b2']['w'][4] + .25, 'KSGPX', 1.05, 'low', fill=False)
    P(t('b3') + .9, t('d1'), 'GLP', 1., fill=False); P(t('d1'), t('m1'), 'KP', 1.05); P(t('m1'), t('m4') + .07, 'KCSQGTO', 1.1); P(t('m4') + .07, t('f1'), 'GLP', 1.05)
    P(t('f1'), t('f2'), 'XGL', 1., fill=False); P(t('f2'), t('f3'), 'KSGLP', 1.05); P(t('f3'), t('p1'), 'KCSQGTWP', 1.05); P(t('p1'), t('p2') + .1, 'X', 1., fill=False); P(t('p2') + .14, t('c1'), 'KCGTP', 1.05)
    P(t('c1'), t('c3') + .1, 'KSGTL', 1.); P(t('c3') + .1, t('r1'), 'KCSDGT', 1.08); P(t('r1'), t('e1'), 'KCSGTOP', 1.); z = L['e3']['t1'] + .3; P(t('e1'), z, 'KCSQGTWP', 1.1); chord(b, r, z)
    n = int(total * SR); y = reverb(b.a[:n].astype(float), .5, .08, 6000)[:n] + reverb(r.a[:n].astype(float), 1.5, .24, 5200)[:n]; m = int(.5 * SR); y[-m:] *= np.linspace(1, 0, m)[:, None] ** 1.5; return y
