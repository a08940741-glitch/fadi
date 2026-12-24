"""Builds the master timeline from the real length of every voice line.
usage: python timeline.py [words.json]   (without a file: estimated lengths, only for previews)   ->  timeline.json + ../07_SUBTITLES/*.srt"""
import sys, json, re, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../04_VOICEOVER')
from script import LINES
def guess(s): o, t = [], .1; [(o.append([round(t, 3), round(len(w) / 12.1, 3)]), t := t + (len(w) + 1) / 12.1 + (.35 if w[-1] in '.؟:' else .15 if w[-1] in '،' else 0)) for w in s.split()]; return o
W = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {l[0]: guess(l[2]) for l in LINES}; FPS = 30; AD = 15.4
PRE = {'h1': .5, 'i1': 3.2, 'w1': .7, 'r1': 1.9, 'a1': .8, 'v1': .8}; POST = {'e3': 4.6}; AT = {'x1': 1.4, 'x2': 8.9, 'x3': 12.4}      # the advert has a fixed length; its three lines sit at fixed places
SPLIT = r'(?<=[،…؟.:])\s+'
def phrases(say, cap, words):
    a = [p for p in re.split(SPLIT, say.replace('...', '…')) if p]; b = [p for p in re.split(SPLIT, cap) if p]; n = lambda s: len(s.split()); out = []
    if len(a) == len(b) and sum(n(p) for p in a) == len(words):
        i = 0
        for x, y in zip(a, b): k = n(x); w = words[i:i + k]; i += k; out.append([w[0][0], w[-1][0] + w[-1][1], y])
    else:
        t0, t1 = words[0][0], words[-1][0] + words[-1][1]; tot = sum(len(p) for p in b); c = 0
        for y in b: out.append([t0 + (t1 - t0) * c / tot, t0 + (t1 - t0) * (c + len(y)) / tot, y]); c += len(y)
    return out
t = 0; L, marks, caps = {}, {}, []
for id_, sec, say, cap, gap in LINES:
    cap = cap or say.replace('...', '…')
    if id_ in PRE: marks['pre_' + id_] = [t, t + PRE[id_]]; t += PRE[id_]
    if id_ == 'x1': ad0 = t; marks['ad'] = [t, t + AD]
    if id_ in AT: t = max(t, ad0 + AT[id_])
    w = W[id_]; w0 = w[0][0]; dur = w[-1][0] + w[-1][1] - w0; ph = [[t + a - w0, t + b - w0, x] for a, b, x in phrases(say, cap, w)]; g = []
    for a, b, x in ph:      # short phrases share one caption of at most 46 letters
        if g and len(g[-1][2]) + len(x) < 46: g[-1][1] = b; g[-1][2] += ' ' + x; g[-1][3].append([a, b, x])
        else: g.append([a, b, x, [[a, b, x]]])
    for k, c in enumerate(g): caps.append({'a': round(c[0] - .06, 3), 'b': round((g[k + 1][0] - .06) if k + 1 < len(g) else c[1] + min(.3, gap), 3), 'ph': [[round(a, 3), round(b, 3), x] for a, b, x in c[3]], 'ad': int(sec == 'advert')})
    L[id_] = {'t0': round(t, 3), 't1': round(t + dur, 3), 'lead': round(w0, 3), 'sec': sec, 'cap': cap, 'w': [round(t + a - w0, 3) for a, *_ in w]}; t += dur + gap
    if id_ == 'x3': t = max(t, ad0 + AD)
    if id_ in POST: marks['post_' + id_] = [t, t + POST[id_]]; t += POST[id_]
for p, c in zip(caps, caps[1:]): c['a'] = max(c['a'], p['b'])
total = round(t, 2); json.dump({'fps': FPS, 'total': total, 'guess': len(sys.argv) < 2, 'lines': L, 'marks': {k: [round(a, 3), round(b, 3)] for k, (a, b) in marks.items()}, 'caps': caps}, open(H + '/timeline.json', 'w'), ensure_ascii=False)
if len(sys.argv) > 1:
    ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'; os.makedirs(H + '/../07_SUBTITLES', exist_ok=True)
    with open(H + '/../07_SUBTITLES/ANOUAR_MANSOURI_BARBER.darija.srt', 'w') as f:
        for i, c in enumerate(caps, 1): f.write(f"{i}\n{ts(c['a'])} --> {ts(c['b'])}\n{' '.join(p[2] for p in c['ph'])}\n\n")
s = {}
for l in L.values(): s.setdefault(l['sec'], [l['t0'], 0])[1] = l['t1']
print('total', f'{int(total // 60)}:{total % 60:04.1f}', {k: f'{v[0]:.0f}-{v[1]:.0f}' for k, v in s.items()}, len(caps), 'captions, longest', max(len(' '.join(p[2] for p in c['ph'])) for c in caps))
