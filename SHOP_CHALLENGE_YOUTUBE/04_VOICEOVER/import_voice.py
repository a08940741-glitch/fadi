"""Puts a human (or any other) voice-over into the edit.
usage: python import_voice.py <guide_words.json> <out_dir> <audio files...>
  audio: either ONE file with the whole text, or 10 files whose names contain 01..10 (the sections of VOICE_TEXT.txt).
Finds the pauses, matches them to the 57 lines of script.py (dynamic programming on speech length + pause length), writes <out>/<id>.wav and <out>/words.json.
ANCHORS=file.json (from anchor.py) adds a rough start time per line, for voices with short pauses.
FIX=id=seconds,... sets starts that were checked by hand.
Lines that were not recorded (v6 for a human voice) are given with  SKIP=v6."""
import sys, os, json, re, subprocess, numpy as np, soundfile as sf; sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from script import LINES
SR = 48000; G, OUT, FILES = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3:]; SKIP = set(os.environ.get('SKIP', '').split(',')); AN = json.load(open(os.environ['ANCHORS'])) if os.environ.get('ANCHORS') else {}; ORDER = list(dict.fromkeys(l[1] for l in LINES)); os.makedirs(OUT, exist_ok=True)
load = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', 'highpass=f=70', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
FIX = {k: float(v) for k, v in (p.split('=') for p in os.environ.get('FIX', '').split(',') if p)}      # FIX=c1=122.78,c2=127.02 : starts checked by hand
def runs(x):
    hop = SR // 100; e = np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1) + 1e-12); d = 20 * np.log10(e); hi, lo = np.percentile(d, 92), np.percentile(d, 6); th = max(hi - 30, lo + min(10, (hi - lo) * .35)); a = d > th; s = []; i = 0
    while i < len(a):
        if a[i]:
            j = i
            while j < len(a) and (a[j] or a[j:j + 12].any()): j += 1
            if j - i >= 6: s.append([i / 100, j / 100])
            i = j
        else: i += 1
    return s
def align(x, ids):
    """split speech runs into len(ids) consecutive groups; group length ~ guide length, and cuts prefer long pauses"""
    s = runs(x); n, m = len(s), len(ids); g = np.array([G[k][-1][0] + G[k][-1][1] - G[k][0][0] for k in ids]); assert n >= m, f'only {n} speech runs for {m} lines'
    span = sum(b - a for a, b in s); k = span / g.sum() * 1.06; INF = 1e18; C = np.full((m + 1, n + 1), INF); B = np.zeros((m + 1, n + 1), int); C[0, 0] = 0
    for i in range(1, m + 1):
        for j in range(i, n + 1):
            for q in range(max(i - 1, j - 14), j):
                if C[i - 1, q] >= INF or (ids[i - 1] in FIX and abs(s[q][0] - FIX[ids[i - 1]]) > .15): continue
                L = s[j - 1][1] - s[q][0]; pen = (np.log(L / (g[i - 1] * k))) ** 2 * 6; gap = (s[j][0] - s[j - 1][1]) if j < n else 1; inner = sum(max(0, s[r + 1][0] - s[r][1] - .45) for r in range(q, j - 1)); c = C[i - 1, q] + pen - .9 * min(gap, .8) + 1.2 * inner + (1.5 * min(6, max(0, abs(s[q][0] - AN[ids[i - 1]]) - .35)) if ids[i - 1] in AN else 0)
                if c < C[i, j]: C[i, j], B[i, j] = c, q
    out = []; j = n
    for i in range(m, 0, -1): q = B[i, j]; out.append((ids[i - 1], s[q][0], s[j - 1][1])); j = q
    return out[::-1]
SAY = {l[0]: l[2] for l in LINES}
def phrase_fit(id_, x, a, b, a0):
    """word times of one line: every phrase (between punctuation marks) starts after a real pause of the recording; words are spread inside their phrase"""
    g = G[id_]; n = [len(re.findall(r'\w+', p)) for p in re.split(r'(?<=[،…؟.:])\s+', SAY[id_].replace('...', '…')) if p]; s = [r for r in runs(x[int((a - .02) * SR):int((b + .02) * SR)])]; s = [[max(a, u + a - .02), min(b, v + a - .02)] for u, v in s]; s[0][0], s[-1][1] = a, b
    if sum(n) != len(g): n = [len(g)]
    ix = np.cumsum([0] + n); gl = np.array([g[ix[i + 1] - 1][0] + g[ix[i + 1] - 1][1] - g[ix[i]][0] for i in range(len(n))]); best = None
    if len(n) > 1 and len(s) >= len(n):
        import itertools
        sp = sum(v - u for u, v in s); k = sp / gl.sum()
        for cut in itertools.combinations(range(1, len(s)), len(n) - 1):
            c = [0, *cut, len(s)]; L = np.array([sum(v - u for u, v in s[c[i]:c[i + 1]]) for i in range(len(n))]); cost = (np.log(L / (gl * k)) ** 2).sum() * 2 - sum(min(.6, s[q][0] - s[q - 1][1]) for q in cut)
            if best is None or cost < best[0]: best = (cost, [(s[c[i]][0], s[c[i + 1] - 1][1]) for i in range(len(n))])
    sp = best[1] if best else None; out = []
    if sp is None: f = (b - a) / (g[-1][0] + g[-1][1] - g[0][0]); return [[round(a - a0 + (w[0] - g[0][0]) * f, 3), round(w[1] * f, 3), *w[2:]] for w in g]
    for i, (u, v) in enumerate(sp):
        q = g[ix[i]:ix[i + 1]]; f = (v - u) / max(.05, q[-1][0] + q[-1][1] - q[0][0]); out += [[round(u - a0 + (w[0] - q[0][0]) * f, 3), round(w[1] * f, 3), *w[2:]] for w in q]
    return out
W = {}; rep = []
groups = [[l[0] for l in LINES if l[1] == o and l[0] not in SKIP] for o in ORDER]
jobs = [(FILES[0], sum(groups, []))] if len(FILES) == 1 else [(next(f for f in FILES if re.search(rf'(?<!\d)0?{i + 1}(?!\d)', os.path.basename(f))), g) for i, g in enumerate(groups)]
for p, ids in jobs:
    x = load(p)
    for id_, a, b in align(x, ids):
        a0 = max(0, a - .08); y = x[int(a0 * SR):int((b + .25) * SR)]; sf.write(f'{OUT}/{id_}.wav', y, SR); g = G[id_]; W[id_] = phrase_fit(id_, x, a, b, a0); rep.append((id_, a, b, round((b - a) / (g[-1][0] + g[-1][1] - g[0][0]), 2)))
json.dump(W, open(OUT + '/words.json', 'w'), ensure_ascii=False); print(len(W), 'lines'); odd = [r for r in rep if not .6 < r[3] / np.median([q[3] for q in rep]) < 1.6]; print('speed vs guide: median', np.median([r[3] for r in rep]), '| to check by ear/ASR:', odd)
if '-v' in os.environ.get('V', ''): [print(*r) for r in rep]
