"""Builds the master timeline from the real length of every voice line.
usage: python timeline.py <words.json> <voice_dir>   ->  timeline.json + ../07_SUBTITLES/*.srt + ../06_VOICEOVER/timing_sheet.csv"""
import sys, json, re, os, csv
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../06_VOICEOVER')
from script import LINES
W = json.load(open(sys.argv[1])); FPS = 30; CINE = 23.5
PRE = {'h1': .5, 'i1': 3.5, 'g1': 1.7, 'c1': 1.7, 's1': 1.7, 'r1': .7, 'v1': .8}; POST = {'c8': CINE, 'e3': 5.0}
SPLIT = r'(?<=[،…؟.:])\s+'
def phrases(say, cap, words):
    a = [p for p in re.split(SPLIT, say.replace('...', '…')) if p]; b = [p for p in re.split(SPLIT, cap) if p]
    n = lambda s: len(re.findall(r'\w+', s)); out = []
    if len(a) == len(b) and sum(n(p) for p in a) == len(words):
        i = 0
        for x, y in zip(a, b): k = n(x); w = words[i:i + k]; i += k; out.append([w[0][0], w[-1][0] + w[-1][1], y])
    else:
        t0, t1 = words[0][0], words[-1][0] + words[-1][1]; tot = sum(len(p) for p in b); c = 0
        for y in b: out.append([t0 + (t1 - t0) * c / tot, t0 + (t1 - t0) * (c + len(y)) / tot, y]); c += len(y)
    return out
# Lines missing from the recording: BEAT gives a silent on-screen beat (music only) so that the next line still makes sense; the others are simply cut.
BEAT = {'o4': 1.9, 'o5': 1.8, 'c4': 2.3, 's8': 2.6}
t = 0; L = {}; marks = {}; caps = []; exact = 0
for id_, sec, say, cap, msa, gap in LINES:
    if id_ not in W: d = BEAT.get(id_, 0); L[id_] = {'t0': round(t, 3), 't1': round(t + d, 3), 'lead': 0, 'sec': sec, 'msa': '', 'cap': '', 'mute': 1}; t += d; continue
    if id_ in PRE: marks['pre_' + id_] = [t, t + PRE[id_]]; t += PRE[id_]
    w = W[id_]; w0 = w[0][0]; dur = w[-1][0] + w[-1][1] - w0
    ph = phrases(say, cap, w); ph = [[t + a - w0, t + b - w0, x] for a, b, x in ph]
    # merge short phrases into one caption of at most 46 letters
    g = []
    for a, b, x in ph:
        if g and len(g[-1][2]) + len(x) < 46: g[-1][1] = b; g[-1][2] += ' ' + x; g[-1][3].append([a, b, x])
        else: g.append([a, b, x, [[a, b, x]]])
    for k, c in enumerate(g): caps.append({'a': round(c[0] - .06, 3), 'b': round((g[k + 1][0] - .06) if k + 1 < len(g) else c[1] + min(.3, gap), 3), 'ph': [[round(a, 3), round(b, 3), x] for a, b, x in c[3]]})
    L[id_] = {'t0': round(t, 3), 't1': round(t + dur, 3), 'lead': round(w0, 3), 'sec': sec, 'msa': msa, 'cap': cap}
    t += dur + gap
    if id_ in POST: marks['post_' + id_] = [t, t + POST[id_]]; t += POST[id_]
for p, c in zip(caps, caps[1:]): c['a'] = max(c['a'], p['b'])  # one caption at a time, also in the SRT
total = round(t, 2); json.dump({'fps': FPS, 'total': total, 'lines': L, 'marks': {k: [round(a, 3), round(b, 3)] for k, (a, b) in marks.items()}, 'caps': caps}, open(H + '/timeline.json', 'w'), ensure_ascii=False)
ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'
os.makedirs(H + '/../07_SUBTITLES', exist_ok=True)
with open(H + '/../07_SUBTITLES/ANOUAR_MANSOURI_OPUS_5_6.darija.srt', 'w') as f:
    for i, c in enumerate(caps, 1): f.write(f"{i}\n{ts(c['a'])} --> {ts(c['b'])}\n{' '.join(p[2] for p in c['ph'])}\n\n")
with open(H + '/../07_SUBTITLES/ANOUAR_MANSOURI_OPUS_5_6.ar.srt', 'w') as f:
    for i, l in enumerate([l for l in L.values() if 'mute' not in l], 1): f.write(f"{i}\n{ts(l['t0'])} --> {ts(l['t1'] + .15)}\n{l['msa']}\n\n")
with open(H + '/../06_VOICEOVER/timing_sheet.csv', 'w', encoding='utf-8-sig') as f:
    c = csv.writer(f); c.writerow(['السطر', 'المقطع', 'البداية (ث)', 'النهاية (ث)', 'المدة (ث)', 'النص'])
    for k, l in L.items(): 'mute' in l or c.writerow([k, l['sec'], l['t0'], l['t1'], round(l['t1'] - l['t0'], 2), l['cap']])
s = {}
for l in L.values(): s.setdefault(l['sec'], [l['t0'], 0])[1] = l['t1']
print('total', total, '=', f'{int(total // 60)}:{total % 60:04.1f}', {k: f'{v[0]:.0f}-{v[1]:.0f}' for k, v in s.items()}, len(caps), 'captions, longest', max(len(' '.join(p[2] for p in c['ph'])) for c in caps))
