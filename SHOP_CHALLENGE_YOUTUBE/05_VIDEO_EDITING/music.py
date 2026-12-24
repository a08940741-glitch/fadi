"""Original music of the barber video: a 6/8 chaabi band (guembri, darbuka, qraqeb, hand claps, oud, kalimba, a whistled tune), all synthesised.
Bright G mixolydian for the shop, D hijaz for the rush, a ticking clock for the mistake, and a separate 15 s theme for the advert."""
import os, sys; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from functools import lru_cache
from sound import *
E8 = .2; BAR = 6 * E8; f = lambda m: 440 * 2 ** ((m - 69) / 12); C = lru_cache(None)
d_ = C(lambda v: dum(v)); t_ = C(lambda v: tek(v)); q_ = C(lambda v, o: qraqeb(v, o)); c_ = C(lambda: clap(.8)); g_ = C(lambda m, d: guembri(f(m), d, 1)); o_ = C(lambda m: oud(f(m), 1.0, 1, m)); l_ = C(lambda m: kalimba(f(m), 1.3, 1)); w_ = C(lambda m, d: whistle(f(m), d, 1)); k_ = C(lambda v: kick(v)); x_ = C(lambda h: ticker(1, h))
SH = {'maj': dict(bass=[[(0, 43, 1.6), (2, 43, .8), (3, 50, 1.6), (5, 47, .9)], [(0, 41, 1.6), (2, 41, .8), (3, 48, 1.6), (5, 45, .9)], [(0, 36, 1.6), (2, 48, .8), (3, 43, 1.6), (5, 40, .9)], [(0, 43, 1.6), (2, 47, .8), (3, 50, .9), (4, 52, .9), (5, 50, .9)]],
                  ch=[[55, 59, 62, 67], [53, 57, 60, 65], [55, 60, 64, 67], [55, 59, 62, 65]], oud=[[(0, 67), (1, 71), (2, 74), (3, 71), (5, 69)], [(0, 65), (1, 69), (2, 72), (3, 69), (5, 67)], [(0, 64), (1, 67), (2, 72), (3, 76), (5, 72)], [(0, 71), (2, 69), (3, 67)]],
                  kal=[[(0, 79), (2, 83), (3, 86), (5, 83)], [(0, 77), (2, 81), (3, 84), (5, 81)], [(0, 76), (2, 79), (3, 84), (5, 79)], [(0, 79), (1, 81), (2, 83), (3, 86)]],
                  tune=[[(0, 79, 2), (2, 81, 1), (3, 83, 2), (5, 81, 1)], [(0, 81, 2), (2, 79, 1), (3, 77, 3)], [(0, 76, 2), (2, 77, 1), (3, 79, 2), (5, 77, 1)], [(0, 74, 5)], [(0, 79, 2), (2, 81, 1), (3, 83, 2), (5, 86, 1)], [(0, 84, 2), (2, 83, 1), (3, 81, 3)], [(0, 79, 1), (1, 81, 1), (2, 79, 1), (3, 76, 2), (5, 77, 1)], [(0, 79, 5)]]),
      'hij': dict(bass=[[(0, 38, 1.6), (2, 38, .8), (3, 39, .9), (4, 38, .9)], [(0, 38, 1.6), (2, 38, .8), (3, 42, .9), (4, 39, .9), (5, 38, .9)], [(0, 43, 1.6), (2, 43, .8), (3, 42, .9), (4, 39, .9)], [(0, 38, 1.6), (2, 45, .8), (3, 39, 1.6), (5, 38, .9)]],
                  ch=[[50, 57, 62, 66], [50, 57, 62, 66], [50, 55, 58, 62], [51, 55, 58, 63]], oud=[[(0, 62), (1, 63), (2, 66), (3, 67), (4, 66), (5, 63)], [(0, 62), (3, 69), (5, 67)], [(0, 70), (1, 69), (2, 67), (3, 66), (4, 67), (5, 69)], [(0, 66), (1, 63), (2, 62)]],
                  kal=[[(0, 74), (3, 78)], [(0, 75), (3, 74)], [(0, 79), (3, 78)], [(0, 75), (2, 74)]], tune=[[(0, 74, 2), (2, 75, 1), (3, 78, 3)], [(0, 79, 1), (1, 78, 1), (2, 75, 1), (3, 74, 3)], [(0, 81, 2), (2, 82, 1), (3, 81, 1), (4, 79, 1), (5, 78, 1)], [(0, 75, 1), (1, 74, 4)]])}
def section(buf, rev, a, b, parts, lvl=1.0, mode='maj', fill=True, bar0=0):
    """D dum/tek drums, C claps, Q qraqeb, G guembri, W whistled tune, O oud, L kalimba, P pad, X clock"""
    S = SH[mode]; n = int(np.ceil((b - a) / BAR - .02)); r = np.random.default_rng(int(a * 10) + 3); end = b - .01; brk = b - 2 * E8 if fill and n > 2 else end
    hit = lambda t, s, g, p=0, lim=None: t < (lim or end) and buf.add(t + r.uniform(-.003, .003), s, g * lvl, p)
    for i in range(n):
        t0 = a + i * BAR; j = i + bar0; at = lambda k: t0 + k * E8
        if 'D' in parts:
            for k, s, g in [(0, d_(1.), .62), (2, t_(.9), .30), (3, d_(.8), .42), (5, t_(1.), .36)] + ([(4, t_(.6), .22), (4.5, t_(.5), .18)] if j % 4 == 3 else [(1, t_(.35), .16)]): hit(at(k), s, g, .15 if k in (1, 2, 5) else 0, brk)
        if 'C' in parts: [hit(at(k), c_(), g, p, brk) for k, g, p in ((2, .20, -.3), (5, .27, .3))]
        if 'Q' in parts: [hit(at(k), q_(v, o), .25, .45, brk) for k, v, o in ((0, 1., True), (1, .5, False), (2, .7, False), (3, .9, True), (4, .5, False), (5, .75, False))]
        if 'X' in parts: hit(at(0), x_(True), .34, -.25); hit(at(3), x_(False), .30, .25)
        if 'G' in parts: [hit(at(k), g_(m, d * E8 * 1.25), .56) for k, m, d in S['bass'][j % 4]]
        if 'O' in parts and (j // 2) % 2 == 0 or 'o' in parts: [at(k) < end and rev.add(at(k), o_(m), .25 * lvl, -.35) for k, m in S['oud'][j % 4]]
        if 'L' in parts: [at(k) < end and rev.add(at(k), l_(m), .16 * lvl, .35 * np.sin(k + j)) for k, m in S['kal'][j % 4]]
        if 'W' in parts: [at(k) + .1 < end and rev.add(at(k), w_(m, min(d * E8 * .96, end - at(k))), .30 * lvl, .12) for k, m, d in S['tune'][j % len(S['tune'])]]
        if 'P' in parts: d = min(BAR + .3, b - t0 + .25); d > .5 and rev.add(t0, pad([f(m) for m in S['ch'][j % 4]], d, 1, 5, min(.3, d * .3), .3), .33 * lvl)
def finish(b, r, total): n = int(total * SR); return reverb(b.a[:n].astype(float), .6, .10, 5000)[:n] + reverb(r.a[:n].astype(float), 1.7, .28, 4800)[:n]
def chord(r, b, z, notes, low, d=1.9): r.add(z, pad([f(m) for m in notes], d, 1, 5, .02, d * .8), .5); b.add(z, k_(.9), .7); b.add(z, g_(low, 1.6), .8); [r.add(z + i * .07, l_(m), .25) for i, m in enumerate((79, 83, 86, 91))]
def build(TL):
    M, L, total = TL['marks'], TL['lines'], TL['total']; m0 = lambda k: M[k][0]; t = lambda k: L[k]['t0'] - .1; b, r = Buf(total), Buf(total); S = lambda a, z, p, v=1.0, mode='maj', **k: section(b, r, a, z, p, v, mode, **k)
    press = L['r4']['t1'] + .15; won = L['r5']['t0']
    S(0, t('h3'), 'XGP', .95, 'hij', fill=False); S(t('h3'), t('h5'), 'DQGP', 1, 'hij'); S(t('h5'), m0('pre_i1'), 'XP', 1.1, 'hij', fill=False)
    S(m0('pre_i1'), t('i1'), 'DCQGOWP', 1.12, fill=False); S(t('i1'), t('i4'), 'DQGP', .85); S(t('i4'), t('p1'), 'DCQGOP', .95); S(t('p1'), t('p3'), 'DGOW', .9); S(t('p3'), m0('pre_w1'), 'XGP', 1, 'hij')
    S(m0('pre_w1'), t('w3'), 'DCQGOWP', 1.05); S(t('w3'), t('w5'), 'DQGLP', .95); S(t('w5'), t('w6'), 'QGLP'); S(t('w6'), m0('pre_r1'), 'GP', 1, 'hij')
    S(m0('pre_r1'), t('r2'), 'DQGOP', 1.08, 'hij'); S(t('r2'), t('r3'), 'DGLP', .95, 'hij'); S(t('r3'), t('r4'), 'DCQGOP', 1.05, 'hij')
    [b.add(t('r4') + i * .8, k_(.9), .7) or b.add(t('r4') + i * .8 + .18, k_(.6), .45) for i in range(int((press - t('r4') - .3) / .8) + 1)]; r.add(t('r4'), pad([f(m) for m in (38, 45, 50)], press - t('r4') + .1, 1, 5, .3, .1), .55)
    S(won, t('r6'), 'DQGP', .95, 'hij'); S(t('r6'), t('r8'), 'XGLP', 1, 'hij'); S(t('r8'), t('c1'), 'DCQGOP', 1.05)
    S(t('c1'), t('c2'), 'XP', 1, 'hij', fill=False); S(t('c2'), t('c6'), 'XGLP', 1, 'hij'); S(t('c6'), t('c9'), 'DXGOP', .95); S(t('c9'), t('c11'), 'QGLP', .95, 'hij'); S(t('c11'), m0('pre_a1'), 'DCQGWP', 1.08)
    S(m0('pre_a1'), t('a3'), 'DCQGOP', 1.02); S(t('a3'), t('a5'), 'DQGLOP', .95); S(t('a5'), m0('ad') - .3, 'P', 1.1, 'hij', fill=False)
    S(m0('pre_v1'), t('v3'), 'DCQGOWP', 1.02); S(t('v3'), t('v5'), 'GLP', .95); S(t('v5'), t('e1'), 'DQGOP', .95); S(t('e1'), t('e3'), 'DCQGLP', .9); z = total - 1.9; S(t('e3'), z, 'DCQGOWP', 1.12, fill=False); chord(r, b, z, (43, 55, 59, 62, 67, 71), 43)
    return finish(b, r, total)
def advert(total=15.4, cuts=(4.2, 8.8, 12.4)):
    """its own theme: oud and guembri first, claps and the whistle when the chair turns, everything stops on the sign"""
    b, r = Buf(total), Buf(total); a = .3; one = a + 3 * BAR + .0; S = lambda x, z, p, v=1.0, k=0: section(b, r, x, z, p, v, 'maj', bar0=k, fill=False)
    g = (cuts[1] - cuts[0]) / 4; S(a, cuts[0], 'oGP', 1.0); S(cuts[0], cuts[1], 'DCQGoWP', 1.05); S(cuts[1], cuts[2] - .05, 'DQGWP', 1.0, 4); z = cuts[2]; chord(r, b, z, (43, 55, 59, 62, 67, 71), 43, 2.6)
    for i, (m, d) in enumerate(((83, 1), (86, 1), (91, 3))): r.add(z + .5 + i * .2, w_(m, d * .2), .3, .1)
    for c in cuts[:2]: b.add(c - .24, snip(), .7, .3); b.add(c - .02, snip(), .6, -.2)
    return finish(b, r, total)
if __name__ == '__main__':
    import soundfile as sf; x = advert(); x *= .8 / np.abs(x).max(); sf.write(sys.argv[1], x.astype(np.float32), SR); print('advert', len(x) / SR, 's peak', np.abs(x).max())
