"""Timeline of the services promo. Every phrase was measured between two pauses of the recording (silencedetect -38 dB) and checked with speech recognition.
usage: python timeline.py  ->  timeline.json, ../03_FINAL/PROMO.srt"""
import json, os; H = os.path.dirname(os.path.abspath(__file__)); LEAD, TOTAL = .30, 59.4      # the voice starts LEAD seconds into the film
P = """s1 0.02 0.78 يا صديقي...
s2 1.15 1.98 *توقف لحظة.
q1 2.44 3.49 *هل تريد موقعاً؟
q2 3.74 4.50 *أو تطبيقاً؟
q3 4.78 5.29 *أو لعبة؟
n1 5.67 7.07 *أنا أنور المنصوري،
n2 7.41 10.76 وأنشئ المواقع الممتازة، |والتطبيقات الممتازة،
n3 10.99 12.37 والألعاب الممتعة.
l1 12.87 13.42 *انظر معي.
g1 13.71 15.29 هذه لعبة سيارات،
g2 15.57 17.70 تلعبها مباشرة |في المتصفح.
h1 17.96 19.44 وهذا موقع فندق،
h2 19.73 21.58 يعمل في الهاتف |وفي الحاسوب.
b1 21.83 24.42 وهذا تطبيق حجز |لمحل حلاقة.
b2 24.64 27.76 جربناه بـ500 طلب |في اللحظة نفسها...
b3 27.99 29.89 ولم يختلط أي موعد.
d1 30.32 30.82 *والآن،
d2 31.11 32.27 *جاء دورك أنت.
m1 32.62 33.40 *عندك محل؟
m2 33.70 34.29 *أو مطعم؟
m3 34.48 35.55 *أو مشروع صغير؟
m4 35.79 37.59 *أو مجرد فكرة في رأسك؟
f1 38.02 38.84 أعطني الفكرة...
f2 39.13 41.52 وأنا أحولها |إلى شيء حقيقي،
f3 41.68 43.58 يفتحه الناس |في هواتفهم.
p1 43.98 44.50 *والثمن؟
p2 44.83 45.91 *مناسب جداً.
c1 46.38 47.12 *الأمر سهل.
c2 47.58 48.67 اكتب لي في التعليق:
c3 48.95 49.46 *موقع،
c4 49.70 50.39 *أو تطبيق،
c5 50.61 51.14 *أو لعبة.
r1 51.53 53.66 وأنا سأتكلم معك |في الرسائل.
e1 54.15 55.05 *أنور المنصوري.
e2 55.44 56.05 *فكرتك...
e3 56.36 57.35 *تصبح حقيقة."""      # * = the words are already the picture itself, no caption
L, caps, srt = {}, [], []; R = [(q[0], float(q[1]) + LEAD, float(q[2]) + LEAD, q[3]) for q in (l.split(' ', 3) for l in P.split('\n'))]
for i, (k, a, b, x) in enumerate(R):
    s = x.lstrip('*').replace('|', ''); w = s.split(' '); n = len(s.replace(' ', '')); c = 0; W = []
    for y in w: W.append(round(a + (b - a) * c / n, 3)); c += len(y)
    L[k] = {'t0': round(a, 3), 't1': round(b, 3), 'w': W}; nx = R[i + 1][1] if i + 1 < len(R) else TOTAL; srt.append((a, min(b + .3, nx - .03), s))
    if x[0] != '*':
        g = [q.split() for q in x.split('|')]; j = 0
        for q in g: e = W[j + len(q)] if j + len(q) < len(w) else b; caps.append({'a': round(W[j] - .06, 3), 'b': round(e - .06 if e < b else min(b + .25, nx - .08), 3), 'ph': [[W[j], e, ' '.join(q)]]}); j += len(q)
json.dump({'fps': 30, 'total': TOTAL, 'lead': LEAD, 'lines': L, 'marks': {}, 'caps': caps}, open(H + '/timeline.json', 'w'), ensure_ascii=False)
ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'; open(H + '/../03_FINAL/PROMO.srt', 'w').write(''.join(f'{i}\n{ts(a)} --> {ts(b)}\n{s}\n\n' for i, (a, b, s) in enumerate(srt, 1)))
print(len(caps), 'captions', min(round(c['b'] - c['a'], 2) for c in caps), [(' '.join(p[2] for p in c['ph'])) for c in caps])
