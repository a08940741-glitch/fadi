"""Where every sentence sits in each film.   usage: python timeline.py  ->  f<n>/timeline.json, ../03_FINAL/<n>.srt"""
import json, os, sys, subprocess, re; sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); V = H + '/../01_VOICE'; sys.path.insert(0, V); from script import F; TAIL = 2.3
NAMES = {1: '1_ZERO_DIRHAM', 2: '2_LMOKALAMA', 3: '3_MSE7_EXCEL', 4: '4_LKARTONA', 5: '5_CHHAL_RBE7TI'}
def pauses(f):
    """silences inside a sentence that are longer than .32 s are shortened to .2 s, so the films stay quick"""
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'silencedetect=noise=-42dB:d=0.32', '-f', 'null', '-'], capture_output=True, text=True).stderr; return list(zip(*[map(float, re.findall(p, e)) for p in (r'silence_start: ([\d.]+)', r'silence_end: ([\d.]+)')]))
def film(n):
    WD = json.load(open(f'{V}/{n}/words.json')); t, clips, L, caps, srt = 0, {}, {}, [], []; keys = list(F[n])
    for k in keys:
        d, w = WD[k], WD[k]['words']; cuts = [(a + .1, b - .1) for a, b in pauses(f"{V}/{n}/{d['file']}") if a > d['from'] + .1 and b < d['to'] - .1]; segs, p = [], d['from']
        for a, b in cuts: segs.append((round(p, 3), round(a, 3))); p = b
        segs.append((round(p, 3), d['to'])); t += F[n][k][0]; at0 = t - (w[0][0] - d['from'])
        def at(x):
            o = 0
            for a, b in segs:
                if x <= b: return at0 + o + max(0, x - a)
                o += b - a
            return at0 + o
        ww = [[round(at(a), 3), round(at(b), 3)] for a, b, _ in w]; clips[k] = {'file': d['file'], 'at': round(at0, 3), 'segs': segs}; L[k] = {'t0': ww[0][0], 't1': ww[-1][1], 'w': [q[0] for q in ww]}; t = ww[-1][1]
    TOTAL = round(round((t + TAIL) * 30) / 30, 3)
    for i, k in enumerate(keys):
        l, x = L[k], F[n][k][2]; nx = L[keys[i + 1]]['t0'] if i + 1 < len(keys) else TOTAL; srt.append((l['t0'], min(l['t1'] + .35, nx - .03), x.lstrip('*').replace('|', ' ')))
        if x[0] != '*':
            g = [q.split() for q in x.split('|')]; j = 0; assert sum(map(len, g)) == len(l['w']), (n, k, len(l['w']))
            for q in g: last = j + len(q) == len(l['w']); e = l['t1'] if last else l['w'][j + len(q)]; caps.append({'a': round(l['w'][j] - .06, 3), 'b': round(min(l['t1'] + .22, nx - .1) if last else e - .06, 3), 'ph': [[l['w'][j], e, ' '.join(q)]]}); j += len(q)
    json.dump({'film': n, 'fps': 30, 'total': TOTAL, 'clips': clips, 'lines': L, 'marks': {}, 'caps': caps}, open(f'{H}/f{n}/timeline.json', 'w'), ensure_ascii=False); open(f'{H}/f{n}/counts.json', 'w').write('{}\n')
    open(f'{H}/f{n}/film.html', 'w').write(f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>وصلة {n}</title><link rel="stylesheet" href="../kit.css"></head>\n<body><div id="stage"></div><div id="cap"></div><script type="module" src="film.js"></script></body></html>\n')
    ts = lambda s: f'{int(s // 3600):02}:{int(s // 60 % 60):02}:{int(s % 60):02},{int(round(s % 1 * 1000)) % 1000:03}'; open(f'{H}/../03_FINAL/{NAMES[n]}.srt', 'w').write(''.join(f'{i}\n{ts(a)} --> {ts(b)}\n{s}\n\n' for i, (a, b, s) in enumerate(srt, 1))); return TOTAL
if __name__ == '__main__':
    for n in F: T = film(n); print(n, T, 's', round(T * 30), 'frames', {k: v['t0'] for k, v in json.load(open(f'{H}/f{n}/timeline.json'))['lines'].items()})
