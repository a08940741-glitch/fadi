"""Collects the REAL material shown on screen (code, test names, distances) into data.json."""
import json, re, os
H = os.path.dirname(os.path.abspath(__file__)); P = H + '/..'; SC = os.environ['SC']; rd = lambda f: open(f, encoding='utf-8').read()
cut = lambda s, n: '\n'.join(l[:n] + ('…' if len(l) > n else '') for l in s.split('\n'))
sim = rd(P + '/01_CAR_GAME/src/sim.js').split('\n'); sc = rd(P + '/02_CINEMATIC_SCENE/src/scene.py').split('\n')
dist = lambda f: [int(x) for x in re.search(r'distances \(m\): ([\d ]+)', rd(f)).group(1).split()]
i = next(k for k, l in enumerate(sim) if 'function drive(' in l); v = next(k for k, l in enumerate(sc) if l.startswith('def village')); la = next(k for k, l in enumerate(sc) if l.startswith('def lantern'))
hotel = [l[5:].split('  (')[0].strip() for l in rd(SC + '/ev_hotel_test2.txt').split('\n') if l.startswith('PASS')]
d = dict(sim=cut('\n'.join(sim[0:34]), 86), drive=cut('\n'.join(l[2:] for l in sim[i:i + 14]), 92), scene=cut('\n'.join(sc[la:la + 16] + sc[v:v + 26]), 96), fail=dist(SC + '/ev_fairness_fail.txt'), ok=dist(SC + '/ev_game_final.txt'), hotel=hotel,
  files=[[f, os.path.getsize(P + '/01_CAR_GAME/' + f)] for f in ('src/sim.js', 'tests/sim.test.mjs', 'src/models.js', 'src/world.js', 'src/audio.js', 'src/main.js', 'src/index.html', 'build.mjs')], lines={k: rd(P + '/' + f).count('\n') + 1 for k, f in dict(scene='02_CINEMATIC_SCENE/src/scene.py').items()})
json.dump(d, open(H + '/data.json', 'w'), ensure_ascii=False); print({k: (len(v) if hasattr(v, '__len__') else v) for k, v in d.items()}, d['files'], d['hotel'])
