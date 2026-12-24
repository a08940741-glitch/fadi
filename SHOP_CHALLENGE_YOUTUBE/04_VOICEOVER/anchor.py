"""Second pass for import_voice.py: uses what a speech recogniser heard in each window to estimate where every script line starts.
usage: python anchor.py <log of import_voice (V=-v)> <asr outputs...>  -> prints JSON {id: seconds}"""
import sys, re, json, difflib, os, numpy as np; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script import LINES
norm = lambda s: re.sub(r'[^\w ]', ' ', re.sub('[أإآ]', 'ا', re.sub('[ًٌٍَُِّْ]', '', s)).replace('ة', 'ه').replace('ى', 'ي').replace('ـ', '')).split()
W = {p[0]: (float(p[1]), float(p[2])) for p in (l.split() for l in open(sys.argv[1])) if len(p) == 4 and re.match(r'^[a-z]\d+$', p[0])}; H = {}
for f in sys.argv[2:]:
    t = open(f).read().split('\n')
    for i, l in enumerate(t):
        m = re.match(r'^[01]\.\d+ (\w+)', l)
        if m and i + 1 < len(t): H[m[1]] = t[i + 1].split('->', 1)[1].strip()
hw = []
for k in [l[0] for l in LINES]:
    if k in H and k in W:
        ws = norm(H[k])[:40]; a, b = W[k]; n = sum(map(len, ws)) or 1; c = 0
        for w in ws: hw.append((w, a + (b - a) * c / n)); c += len(w)
sw = [(w, l[0], j) for l in LINES if l[0] in W for j, w in enumerate(norm(l[2]))]; N, M = len(sw), len(hw)
def sim(a, b): return difflib.SequenceMatcher(None, a, b).ratio()
S = np.zeros((N + 1, M + 1)); D = np.zeros((N + 1, M + 1), int); cache = {}
for i in range(1, N + 1):
    for j in range(max(1, int(i * M / N) - 90), min(M, int(i * M / N) + 90) + 1):
        k = (sw[i - 1][0], hw[j - 1][0]); q = cache.get(k); q = cache.setdefault(k, sim(*k)) if q is None else q; o = (S[i - 1, j - 1] + (q * 2 - .9) * min(len(k[0]), 6), S[i - 1, j] - .05, S[i, j - 1] - .05); D[i, j] = int(np.argmax(o)); S[i, j] = max(o)
i, j, hit = N, M, {}
while i > 0 and j > 0:
    if D[i, j] == 0:
        if cache.get((sw[i - 1][0], hw[j - 1][0]), 0) > .6: hit[i - 1] = hw[j - 1][1]
        i -= 1; j -= 1
    elif D[i, j] == 1: i -= 1
    else: j -= 1
ks = sorted(hit); first = {}
for n, (w, l, j) in enumerate(sw):
    if j == 0: first[l] = round(float(np.interp(n, ks, [hit[k] for k in ks])), 2)
print(json.dumps(first)); print(len(ks), 'of', N, 'words matched', file=sys.stderr)
