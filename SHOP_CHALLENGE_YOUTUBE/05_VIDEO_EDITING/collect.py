"""Grades the finished Blender frames into the footage folder and counts every clip.   usage: python collect.py <footage folder> <blender frames folder>
Shots that are still rendering are filled with their nearest finished frame, and reported."""
import sys, os, glob, json, subprocess, shutil; FR, AD = sys.argv[1:3]; H = os.path.dirname(os.path.abspath(__file__)); FIN = H + '/../03_AD/src/finish.py'; LEN = {1: 126, 2: 138, 3: 108, 4: 198}
have = {s: {int(p[-8:-4]): p for p in glob.glob(f'{AD}/s{s}_????.png')} for s in LEN}; miss = 0
def fill(name, shots):
    global miss; os.makedirs(f'{FR}/{name}', exist_ok=True); n = 1
    for s in shots:
        todo = []
        for f in range(LEN[s]):
            out = f'{FR}/{name}/{n:05d}.jpg'; src = have[s].get(f)
            if src and (not os.path.exists(out) or os.path.islink(out) or os.path.getmtime(out) < max(os.path.getmtime(src), os.path.getmtime(FIN))): todo.append((n, src))
            n += 1
        for i in range(0, len(todo), 60):
            c = todo[i:i + 60]; t = f'{FR}/_t'; shutil.rmtree(t, ignore_errors=True); subprocess.run([sys.executable, FIN, t, '1', *[p for _, p in c]], check=True, stdout=subprocess.DEVNULL); [((os.path.lexists(q := f'{FR}/{name}/{k:05d}.jpg') and os.remove(q)), os.replace(f'{t}/{j:05d}.jpg', q)) for j, (k, _) in enumerate(c, 1)]
        base = n - LEN[s]; ok = sorted(have[s])
        for f in range(LEN[s]):
            out = f'{FR}/{name}/{base + f:05d}.jpg'
            if f not in have[s]:
                miss += 1; near = f'{FR}/{name}/{base + min(ok, key=lambda x: abs(x - f)):05d}.jpg' if ok else H + ('/stills/crowd_wait.jpg' if s == 4 else '/stills/crowd_answer.jpg'); os.path.lexists(out) and os.remove(out); os.symlink(near, out)
fill('ad', [1, 2, 3]); fill('hook', [4]); shutil.rmtree(FR + '/_t', ignore_errors=True)
C = {d: len(glob.glob(f'{FR}/{d}/*.jpg')) for d in sorted(os.listdir(FR)) if os.path.isdir(f'{FR}/{d}')}; m = {k: json.load(open(f'{FR}/{k}.marks.json')) for k in ('phone', 'clash', 'diary') if os.path.exists(f'{FR}/{k}.marks.json')}
json.dump(C, open(H + '/counts.json', 'w')); json.dump({'marks': {k: dict(reversed(v)) for k, v in m.items()}, 'fill': json.load(open(FR + '/fill.json')), **json.load(open(FR + '/clash.who.json'))}, open(H + '/footage.json', 'w')); print(C, 'missing Blender frames:', miss)
