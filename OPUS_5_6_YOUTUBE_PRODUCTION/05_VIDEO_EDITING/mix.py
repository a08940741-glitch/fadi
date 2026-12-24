"""voice + music + effects + game sound + the scene's own score -> final stereo master (and a stem without voice, for a human voice-over).
usage: python mix.py <voice_dir> <cues.json> <game_dir> <out_dir>"""
import sys, json, os; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, H + '/../02_CINEMATIC_SCENE/src')
import numpy as np, soundfile as sf, subprocess, io, hashlib, time
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
from audio_synth import SR, Buf, make_sfx, filt
V, CUES, GAME, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); TL = json.load(open(H + '/timeline.json')); Q = json.load(open(CUES)); N = int(TL['total'] * SR); L = TL['lines']; db = lambda x: 10 ** (x / 20)
def cache(name, key, fn):
    p = f"{OUT}/{name}.{hashlib.md5(json.dumps(key).encode()).hexdigest()[:10]}.npy"
    if os.path.exists(p): return np.load(p)
    x = fn().astype(np.float32); np.save(p, x); return x
def ff(path, af=None, start=None, dur=None, ch=2):
    c = ['ffmpeg', '-v', 'error'] + (['-ss', str(start)] if start is not None else []) + (['-t', str(dur)] if dur else []) + ['-i', path] + (['-af', af] if af else []) + ['-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-']; return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).astype(np.float64)
rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12)
# ---- voice: every line gated to its own timing, same loudness for all lines
VCH = 'highpass=f=75,equalizer=f=250:t=q:w=1:g=-1,equalizer=f=3300:t=q:w=1.1:g=1,acompressor=threshold=0.12:ratio=2:attack=8:release=140:makeup=1.3'     # the recording is already mastered: light touch only
def vline(k):
    p = next(f'{V}/{k}.{e}' for e in ('wav', 'mp3', 'm4a') if os.path.exists(f'{V}/{k}.{e}')); l = L[k]; x = ff(p, VCH, ch=1)[:, 0]; a = max(0, l['lead'] - .06); x = x[int(a * SR):int((l['lead'] + l['t1'] - l['t0'] + .22) * SR)].copy(); n = int(.012 * SR); m = int(.10 * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); act = np.abs(x) > .02; return k, x * (db(-17.5) / rms(x[act] if act.any() else x)), l['t0'] - (l['lead'] - a)
voice = np.zeros(N)
with ThreadPoolExecutor(4) as ex:
    for k, x, t in ex.map(vline, [k for k in L if 'mute' not in L[k]]): i = int(t * SR); x = x[:N - i]; voice[i:i + len(x)] += x
# ---- game sound, exactly under the shots that show it
game = np.zeros((N, 2)); gain = np.zeros(N)
for name, a, b, off, cap, base in Q['game']:
    s = base + off; pre = max(0, -s); x = ff(f'{GAME}/game{cap}/sound.wav', None, max(0, s), b - a - pre); i = int((a + pre) * SR); x = x[:min(N, int(b * SR)) - i]; e = np.ones(len(x)); m = int(.05 * SR); e[:m] = np.linspace(0, 1, m); e[-m:] = np.linspace(1, 0, m); game[i:i + len(x)] += x * e[:, None]
g0, g1 = Q['game'][0][1], Q['game'][-1][2]; game *= db(-24) / rms(game[int(g0 * SR):int(g1 * SR)])
# ---- effects
SFX = make_sfx(); fx = Buf(TL['total']); miss = set()
for c in Q['cues']: fx.add(c['t'], SFX[c['name']], c.get('gain', 1) * .5, c.get('pan', 0)) if c['name'] in SFX else miss.add(c['name'])
fx = fx.a[:N].astype(np.float64); fx = np.tanh(fx * 1.1) / 1.1
import music; from score import score
mu = cache('music', [TL['marks'], L, open(H + '/music.py').read()], lambda: music.build(TL)).astype(np.float64)[:N]; mu *= db(-21.5) / rms(mu)
c0, c1 = TL['marks']['post_c8']; ci = cache('cine', open(H + '/../02_CINEMATIC_SCENE/src/score.py').read(), score).astype(np.float64); i = int(c0 * SR); cine = np.zeros((N, 2)); cine[i:i + len(ci)] = ci[:N - i] * .80
# ---- ducking: music and game go down while somebody talks
hop = 480; act = np.abs(voice[:N // hop * hop].reshape(-1, hop)).max(1) > .02; act = maximum_filter1d(act.astype(float), 45); act = uniform_filter1d(act, 24); D = np.interp(np.arange(N), np.arange(len(act)) * hop, act)
seg = lambda a, b, v, r=.35: 1 + (v - 1) * np.clip(np.minimum((np.arange(N) / SR - a) / r, (b - np.arange(N) / SR) / r), 0, 1)
mg = db(-10.5 * D) * seg(g0, g1, db(-3.5)) * seg(L['c8']['t0'] + .1, c1 + .1, 0, .8); mu = filt(mu.T, 'high', 35).T * mg[:, None]; gm = game * (db(3.5) * db(-10.0 * D))[:, None]
bed = mu + gm + fx * db(-4.5 * D)[:, None] * .95 + cine
def master(x, name, target=-14.0):
    import re
    def lufs(y): sf.write(f'{OUT}/_t.wav', y.astype(np.float32), SR, subtype='FLOAT'); r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'{OUT}/_t.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr[-900:]; return float(re.search(r'I:\s+(-[\d.]+)', r)[1]), float(re.search(r'LRA:\s+([\d.]+)', r)[1]), float(re.search(r'Peak:\s+(-?[\d.]+)', r)[1])
    def limit(y, ceil=db(-2.2)): p = np.abs(y).max(1); g = np.minimum(1, ceil / np.maximum(p, 1e-9)); w = int(.004 * SR); g = minimum_filter1d(g, 2 * w + 1); g = uniform_filter1d(g, w); return y * minimum_filter1d(np.minimum(g, 1), 3)[:, None]
    y = x
    for _ in range(2): I, R, P = lufs(limit(y)); y = y * db(target - I)
    y = limit(y); I, R, P = lufs(y); os.remove(f'{OUT}/_t.wav'); sf.write(f'{OUT}/{name}.wav', y.astype(np.float32), SR, subtype='PCM_16'); print(name, 'LUFS', I, 'LRA', R, 'true peak', P); return y
vs = np.stack([voice, voice], 1); full = master(bed + vs, 'master'); master(bed, 'music_and_effects_no_voice', -20.0)
va = np.abs(voice) > .02; speak = D > .9; print('voice', round(20 * np.log10(rms(voice[va])), 1), 'dB; bed under voice', round(20 * np.log10(rms(bed[speak])), 1), 'dB; bed in gaps', round(20 * np.log10(rms(bed[D < .1])), 1), 'dB; missing sfx', miss)
w = {}; 
for s in ('hook', 'intro', 'opus', 'game', 'cinema', 'hotel', 'compare', 'verdict', 'outro'): k = [l for l in L.values() if l['sec'] == s and 'mute' not in l]; a, b = int(k[0]['t0'] * SR), int(k[-1]['t1'] * SR); m = np.zeros(N, bool); m[a:b] = speak[a:b]; w[s] = round(20 * np.log10(rms(voice[m]) / rms(bed[m])), 1)
print('voice above bed per section (dB):', w)
e = [float(rms(ci[int(j / 118 * len(ci)):int((j + 1) / 118 * len(ci))])) for j in range(118)]; m = max(e); s = open(H + '/media.js').read(); import re; s = re.sub(r'export const AMP = .*?;\n', 'export const AMP = ' + json.dumps([round(v / m, 3) for v in e]) + ';\n', s, flags=re.S); open(H + '/media.js', 'w').write(s)
