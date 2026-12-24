"""Timeline of the vertical short: takes lines of the long video's voice-over and puts them one after the other.
usage: python timeline_short.py   ->  timeline.json, SHORT.darija.srt"""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(H + '/../05_VIDEO_EDITING/timeline.json')); L0 = T['lines']
ORDER = [('h1', .12), ('h2', .12), ('h3', .14), ('h6', 1.05), ('g13', .10), ('g14', .45), ('g15', .12), ('g16', .30), ('g17', .12), ('g18', .60), ('v1', 0)]     # line, silence after it
t = .10; L = {}; caps = []
for k, gap in ORDER:
    o = L0[k]; d = t - o['t0']; L[k] = {**o, 't0': round(t, 3), 't1': round(o['t1'] + d, 3)}
    ph = [p for c in T['caps'] if o['t0'] - .08 <= c['a'] < o['t1'] for p in c['ph']]; g = []
    for a, b, x in ph:     # short groups: they are read on a phone
        if g and len(g[-1][-1][2]) + len(x) < 18: g[-1].append([a, b, x])
        else: g.append([[a, b, x]])
    for i, c in enumerate(g): caps.append({'a': round(c[0][0] + d - .05, 3), 'b': round((g[i + 1][0][0] - .05 if i + 1 < len(g) else o['t1'] + min(.3, gap)) + d, 3), 'ph': [[round(a + d, 3), round(b + d, 3), x] for a, b, x in c]})
    t = o['t1'] + d + gap
for p, c in zip(caps, caps[1:]): c['a'] = max(c['a'], p['b'])
total = round(t + 2.7, 2); json.dump({'fps': 30, 'total': total, 'lines': L, 'marks': {}, 'caps': caps}, open(H + '/timeline.json', 'w'), ensure_ascii=False)
ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'
open(H + '/SHORT.darija.srt', 'w').write(''.join(f"{i}\n{ts(c['a'])} --> {ts(c['b'])}\n{' '.join(p[2] for p in c['ph'])}\n\n" for i, c in enumerate(caps, 1)))
print('total', total, {k: (v['t0'], v['t1']) for k, v in L.items()}); [print(c['a'], c['b'], ' '.join(p[2] for p in c['ph'])) for c in caps]
