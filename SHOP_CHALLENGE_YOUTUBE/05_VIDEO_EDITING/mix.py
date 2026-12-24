"""voice + music + the advert's own theme + effects -> final stereo master (and a stem without voice).
usage: python mix.py <voice_dir> <cues.json> <out_dir>      env NOVOICE=1 = dry run with silent lines"""
import sys, json, os, re, io, hashlib, subprocess; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
from audio_synth import SR, Buf, make_sfx, filt
from sound import more_sfx
import music
V, CUES, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); TL = json.load(open(H + '/timeline.json')); Q = json.load(open(CUES)); N = int(TL['total'] * SR); L = TL['lines']; db = lambda x: 10 ** (x / 20); rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12); DRY = os.environ.get('NOVOICE')
def cache(name, key, fn):
    p = f"{OUT}/{name}.{hashlib.md5(json.dumps(key).encode()).hexdigest()[:10]}.npy"
    if os.path.exists(p): return np.load(p)
    x = fn().astype(np.float32); np.save(p, x); return x
VCH = 'highpass=f=75,equalizer=f=250:t=q:w=1:g=-1,equalizer=f=3300:t=q:w=1.1:g=1,acompressor=threshold=0.12:ratio=2:attack=8:release=140:makeup=1.3'
def vline(k):
    """one line, cut to its own time, same loudness for all lines"""
    l = L[k]; a = max(0, l['lead'] - .06); d = l['lead'] + l['t1'] - l['t0'] + .22
    if DRY: n = int((d - a) * SR); t = np.arange(n) / SR; x = filt(np.random.default_rng(1).standard_normal(n), 'band', [200, 3000]) * (.6 + .4 * np.sin(2 * np.pi * 4 * t))
    else: p = next(f'{V}/{k}.{e}' for e in ('wav', 'mp3', 'm4a') if os.path.exists(f'{V}/{k}.{e}')); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', VCH, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64)[int(a * SR):int(d * SR)].copy()
    n, m = int(.012 * SR), int(.10 * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); act = np.abs(x) > .02; return x * (db(-17.5) / rms(x[act] if act.any() else x)), l['t0'] - (l['lead'] - a)
voice = np.zeros(N)
with ThreadPoolExecutor(4) as ex:
    for x, t in ex.map(vline, list(L)): i = int(t * SR); x = x[:N - i]; voice[i:i + len(x)] += x
SFX = more_sfx(make_sfx()); fx = Buf(TL['total']); miss = {c['name'] for c in Q['cues']} - set(SFX); [fx.add(c['t'], SFX[c['name']], c.get('gain', 1) * .5, c.get('pan', 0)) for c in Q['cues'] if c['name'] in SFX]; fx = np.tanh(fx.a[:N].astype(np.float64) * 1.1) / 1.1
src = [open(f'{H}/{f}.py').read() for f in ('music', 'sound', 'audio_synth')]
mu = cache('music', [TL['marks'], L, src], lambda: music.build(TL)).astype(np.float64)[:N]; mu *= db(-21.5) / rms(mu[np.abs(mu).max(1) > 1e-4])
a0, a1 = TL['marks']['ad']; am = cache('advert', src, music.advert).astype(np.float64); am *= db(-17.5) / rms(am); i = int(a0 * SR); ad = np.zeros((N, 2)); ad[i:i + len(am)] = am[:N - i]
hop = 480; act = np.abs(voice[:N // hop * hop].reshape(-1, hop)).max(1) > .02; act = uniform_filter1d(maximum_filter1d(act.astype(float), 45), 24); D = np.interp(np.arange(N), np.arange(len(act)) * hop, act)
bed = filt(mu.T, 'high', 35).T * db(-10.5 * D)[:, None] + filt(ad.T, 'high', 35).T * db(-9 * D)[:, None] + fx * db(-4.5 * D)[:, None] * .95
def master(x, name, target=-14.0):
    def lufs(y):
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=y.astype(np.float32).tobytes(), capture_output=True).stderr.decode()[-900:]; return [float(re.search(p, r)[1]) for p in (r'I:\s+(-[\d.]+)', r'LRA:\s+([\d.]+)', r'Peak:\s+(-?[\d.]+)')]
    def limit(y, ceil=db(-2.2)): p = np.abs(y).max(1); g = np.minimum(1, ceil / np.maximum(p, 1e-9)); w = int(.004 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return y * minimum_filter1d(np.minimum(g, 1), 3)[:, None]
    y = x
    for _ in range(2): y = y * db(target - lufs(limit(y))[0])
    y = limit(y); I, R, P = lufs(y); sf.write(f'{OUT}/{name}.wav', y.astype(np.float32), SR, subtype='PCM_16'); return f'{name}: {I} LUFS, LRA {R}, true peak {P}'
if __name__ == '__main__':
    q = np.zeros((int(1.0 * SR), 2)); am1 = am[:int(15.4 * SR)].copy()
    adv = np.zeros((len(am1), 2)); j = int(a0 * SR); k = min(len(am1), N - j); adv[:k] = (bed + voice[:, None])[j:j + k]
    with ThreadPoolExecutor(3) as ex: [print(r) for r in ex.map(lambda a: master(*a), [(bed + voice[:, None], 'master'), (bed, 'music_and_effects_no_voice', -20.0), (adv, 'advert')])]
    speak = D > .9; va = np.abs(voice) > .02; print('voice', round(20 * np.log10(rms(voice[va])), 1), 'dB; bed under voice', round(20 * np.log10(rms(bed[speak])), 1), 'dB; bed in gaps', round(20 * np.log10(rms(bed[D < .1])), 1), 'dB; missing effects', miss or 'none')
    w = {}
    for s in dict.fromkeys(l['sec'] for l in L.values()): k = [l for l in L.values() if l['sec'] == s]; m = np.zeros(N, bool); a, b = int(k[0]['t0'] * SR), int(k[-1]['t1'] * SR); m[a:b] = speak[a:b]; w[s] = round(20 * np.log10(rms(voice[m]) / rms(bed[m])), 1)
    print('voice above bed per section (dB):', w); e = np.sqrt((bed[:N // SR * SR].reshape(-1, SR * 2) ** 2).mean(1)); print('quiet seconds of the bed:', [int(i) for i in np.where(e < 1e-3)[0]])
