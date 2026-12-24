"""Puts a human (or any other) voice-over into the edit.
usage: python import_voice.py <guide_words.json> <out_dir> <audio files...>
  audio: either ONE file with the whole text, or 9 files whose names contain 01..09 (the sections of VOICE_TEXT.txt).
Finds the pauses, matches them to the 72 lines of script.py (dynamic programming on speech length + pause length), writes <out>/<id>.wav and <out>/words.json.
Lines that were not recorded (v6 for a human voice) are given with  SKIP=v6."""
import sys, os, json, re, subprocess, numpy as np, soundfile as sf; sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from script import LINES
SR = 48000; G, OUT, FILES = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3:]; SKIP = set(os.environ.get('SKIP', '').split(',')); ORDER = ['hook', 'intro', 'opus', 'game', 'cinema', 'hotel', 'compare', 'verdict', 'outro']; os.makedirs(OUT, exist_ok=True)
load = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', 'highpass=f=70', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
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
                if C[i - 1, q] >= INF: continue
                L = s[j - 1][1] - s[q][0]; pen = (np.log(L / (g[i - 1] * k))) ** 2 * 6; gap = (s[j][0] - s[j - 1][1]) if j < n else 1; inner = sum(max(0, s[r + 1][0] - s[r][1] - .45) for r in range(q, j - 1)); c = C[i - 1, q] + pen - .9 * min(gap, .8) + 1.2 * inner
                if c < C[i, j]: C[i, j], B[i, j] = c, q
    out = []; j = n
    for i in range(m, 0, -1): q = B[i, j]; out.append((ids[i - 1], s[q][0], s[j - 1][1])); j = q
    return out[::-1]
W = {}; rep = []
groups = [[l[0] for l in LINES if l[1] == o and l[0] not in SKIP] for o in ORDER]
jobs = [(FILES[0], sum(groups, []))] if len(FILES) == 1 else [(next(f for f in FILES if re.search(rf'(?<!\d)0?{i + 1}(?!\d)', os.path.basename(f))), g) for i, g in enumerate(groups)]
for p, ids in jobs:
    x = load(p)
    for id_, a, b in align(x, ids):
        a0 = max(0, a - .08); y = x[int(a0 * SR):int((b + .25) * SR)]; sf.write(f'{OUT}/{id_}.wav', y, SR); g = G[id_]; g0, g1 = g[0][0], g[-1][0] + g[-1][1]; f = (b - a) / (g1 - g0); W[id_] = [[round(a - a0 + (w[0] - g0) * f, 3), round(w[1] * f, 3), *w[2:]] for w in g]; rep.append((id_, round(a, 2), round(b, 2), round(f, 2)))
json.dump(W, open(OUT + '/words.json', 'w'), ensure_ascii=False); print(len(W), 'lines'); odd = [r for r in rep if not .6 < r[3] / np.median([q[3] for q in rep]) < 1.6]; print('speed vs guide: median', np.median([r[3] for r in rep]), '| to check by ear/ASR:', odd)
if '-v' in os.environ.get('V', ''): [print(*r) for r in rep]
