"""Where every sentence of the narration sits in the film.   usage: python timeline.py  ->  timeline.json, ../03_FINAL/WASLA.srt"""
import json, os; H = os.path.dirname(os.path.abspath(__file__)); WD = json.load(open(H + '/../01_VOICE/words.json')); PRE, TAIL = .05, 2.9
GAP = {'a1': .2, 'a2': .42, 'a3': .3, 'b1': .55, 'c1': .5, 'd1': .4, 'e1': .5, 'e2': .3}      # pause before each sentence
CUT = {'a1': (1.12, 1.57)}                                                                    # a pause of the recording made shorter
# phrase: sentence, first word, last word (exclusive), text; * = the words are already the picture itself, no caption
P = """a1 a1 0 1 *أصدقائي...
n1 a1 1 3 *لا تنسوا!
a2 a2 0 4 *إطلاق منصة وصلة يقترب.
a3 a3 0 1 *الموعد:
a4 a3 1 4 *يوم فاتح يناير.
b1 b1 0 1 *وصلة،
b2 b1 1 3 *منصة مغربية،
b3 b1 3 9 تجمع لك طلبيات |الدفع عند الاستلام،
b4 b1 9 12 في مكان واحد.
c1 c1 0 2 *ادخل الآن،
c2 c1 2 4 وسجّل معلوماتك،
c3 c1 4 7 *لتكون من الأوائل.
d1 d1 0 5 *وتستفيد من سبعة أيام مجانية
d2 d1 5 7 *بجميع المميزات،
d3 d1 7 11 *وربط متجرك في يوكان
d4 d1 11 12 *بالمجان.
e1 e1 0 3 *فاتح يناير قريب.
e2 e2 0 2 *سجّل الآن،
e3 e2 2 5 *وكن أنت الأول!"""
clip, t = {}, 0
for s, w in WD.items():
    c = CUT.get(s, (99, 99)); a, z = w[0][0] - PRE, w[-1][1] + .22; t += GAP[s]; clip[s] = {'at': round(t - PRE, 3), 'from': a, 'to': z, 'cut': c}; t += z - a - PRE - (c[1] - c[0] if c[0] < 99 else 0) - .22
at = lambda s, x: clip[s]['at'] + x - clip[s]['from'] - (clip[s]['cut'][1] - clip[s]['cut'][0] if x > clip[s]['cut'][0] else 0)
TOTAL = round(round((t + TAIL) * 30) / 30, 3); L, caps, srt = {}, [], []; R = [l.split(' ', 4) for l in P.split('\n')]
for i, (k, s, a, b, x) in enumerate(R):
    w = [[round(at(s, q[0]), 3), round(at(s, q[1]), 3)] for q in WD[s][int(a):int(b)]]; L[k] = {'t0': w[0][0], 't1': w[-1][1], 'w': [q[0] for q in w]}
for i, (k, s, a, b, x) in enumerate(R):
    l = L[k]; nx = L[R[i + 1][0]]['t0'] if i + 1 < len(R) else TOTAL; srt.append((l['t0'], min(l['t1'] + .35, nx - .03), x.lstrip('*').replace('|', '')))
    if x[0] != '*':
        g = [q.split() for q in x.split('|')]; j = 0; assert sum(map(len, g)) == len(l['w']), k
        for q in g: e = l['w'][j + len(q)] if j + len(q) < len(l['w']) else l['t1']; caps.append({'a': round(l['w'][j] - .06, 3), 'b': round(e - .06 if e < l['t1'] else min(l['t1'] + .3, nx - .08), 3), 'ph': [[l['w'][j], e, ' '.join(q)]]}); j += len(q)
json.dump({'fps': 30, 'total': TOTAL, 'clips': clip, 'lines': L, 'marks': {}, 'caps': caps}, open(H + '/timeline.json', 'w'), ensure_ascii=False)
ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'; open(H + '/../03_FINAL/WASLA.srt', 'w').write(''.join(f'{i}\n{ts(a)} --> {ts(b)}\n{s}\n\n' for i, (a, b, s) in enumerate(srt, 1)))
print(TOTAL, int(round(TOTAL * 30)), 'frames'); [print(k, v['t0'], v['t1']) for k, v in L.items()]
