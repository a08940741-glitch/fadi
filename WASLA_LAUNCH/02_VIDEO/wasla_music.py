"""Original music of the Wasla launch film: the same synthesised Moroccan pop band as the services promo (120 bpm), with its own chords and its own tune.
It starts like a clock while the calendar loses its days, and opens up on 1 January."""
import os, sys; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_ + '/../../PROMO_SERVICES/02_VIDEO'); import promo_music as B_; from promo_music import *
# two beats per chord: Dm  Bb  F  C, and the tense side: Dm  Gm  Bb  A
B_.CH = {'up': [((62, 65, 69, 74), 38), ((62, 65, 70, 74), 46), ((60, 65, 69, 72), 41), ((60, 64, 67, 72), 36)], 'low': [((57, 62, 65, 69), 38), ((58, 62, 67, 70), 43), ((58, 62, 65, 70), 46), ((57, 61, 64, 69), 45)]}
B_.HOOK = [[(0, 81, 3), (3, 77, 1), (4, 74, 2), (6, 77, 2)], [(0, 82, 2), (2, 81, 2), (4, 77, 4)], [(0, 84, 3), (3, 81, 1), (4, 77, 2), (6, 79, 2)], [(0, 79, 2), (2, 76, 2), (4, 72, 4)]]
def bang(b, r, t, root, notes, d=1.6): r.add(t, pad([f(m) for m in notes], d, 1, 6, .01, d * .8), .5); b.add(t, k_(1.), .8); b.add(t, c_(), .42); b.add(t, g_(root, 1.2), .75)
def build(TL):
    L, total = TL['lines'], TL['total']; t = lambda k: L[k]['t0'] - .2; w = lambda k, i: L[k]['w'][i]; b, r = Buf(total + 1), Buf(total + 1); P = lambda a, z, p, v=1., mode='up', **k: part(b, r, a, z, p, v, mode, **k); jan = w('a4', 1) + .1
    P(0, t('n1') + .22, 'XPL', 1., 'low', fill=False); bang(b, r, L['n1']['t0'] + .05, 38, (50, 57, 62, 65, 69), .9)                # clock, then the reminder lands
    P(t('a2'), t('a3'), 'XKGP', 1.05, 'low', fill=False); P(t('a3'), jan, 'XKGDP', 1.1, 'low')                                      # days go
    P(jan, t('b1'), 'KCSQGTWP', 1.15); P(t('b1'), t('b3'), 'KGTLP', 1.05); P(t('b3'), L['b4']['t0'] + .1, 'KDQGTO', 1.05, 'low'); P(L['b4']['t0'] + .12, t('c1'), 'KCGLP', 1.08)
    P(t('c1'), t('c3'), 'KCSGTL', 1.02); P(t('c3'), t('d1'), 'KCSQGTL', 1.05); P(t('d1'), t('d3'), 'KCSQGTWP', 1.05); P(t('d3'), t('d4') + .15, 'KSGPL', 1.); P(t('d4') + .2, t('e1'), 'KCGTP', 1.05, fill=False)
    P(t('e1'), t('e2'), 'XKGP', 1.05, 'low', fill=False); P(t('e2'), t('e3') + .1, 'XKDGP', 1.1, 'low'); z = L['e3']['t1'] + .3; P(t('e3') + .1, z, 'KCSGTP', 1.1); P(z, z + 1., 'KCSQGTW', 1.05, fill=False); chord(b, r, z + 1., 1.9)
    n = int(total * SR); y = reverb(b.a[:n].astype(float), .5, .08, 6000)[:n] + reverb(r.a[:n].astype(float), 1.5, .24, 5200)[:n]; m = int(.5 * SR); y[-m:] *= np.linspace(1, 0, m)[:, None] ** 1.5; return y
