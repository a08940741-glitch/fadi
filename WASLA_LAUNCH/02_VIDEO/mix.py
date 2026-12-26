"""narration + music + effects -> stereo master.   usage: ENGINE=... python mix.py <cues.json> <out_dir>"""
import sys, json, os, re, subprocess; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import wasla_music as M; from wasla_music import *
import soundfile as sf; from audio_synth import make_sfx; from sound import more_sfx; from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
Q, OUT = json.load(open(sys.argv[1])), sys.argv[2]; os.makedirs(OUT, exist_ok=True); TL = json.load(open(H + '/timeline.json')); N = int(TL['total'] * SR); db = lambda x: 10 ** (x / 20); rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12)
VCH = 'highpass=f=75,equalizer=f=250:t=q:w=1:g=-1,equalizer=f=3300:t=q:w=1.1:g=1.2,acompressor=threshold=0.12:ratio=2.2:attack=8:release=140:makeup=1.3'
voice = np.zeros(N)
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', H + '/../01_VOICE/VOICE_ANAS.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); x = x * (.5 / np.abs(x).max())
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', VCH, '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32).astype(float); x = x * db(-17) / rms(x[np.abs(x) > .02])
for k, c in TL['clips'].items(): y = x[int(c['from'] * SR):int(c['to'] * SR)].copy(); n = int(.02 * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); i = int(c['at'] * SR); voice[i:i + len(y)] += y[:N - i]
SFX = more_sfx(make_sfx()); miss = {c['name'] for c in Q['cues']} - set(SFX); fx = Buf(TL['total'] + 1); [fx.add(c['t'], SFX[c['name']], c.get('gain', 1) * .5, c.get('pan', 0)) for c in Q['cues'] if c['name'] in SFX]; fx = np.tanh(fx.a[:N].astype(float) * 1.1) / 1.1
mu = M.build(TL)[:N]; mu *= db(-19.5) / rms(mu[np.abs(mu).max(1) > 1e-4]); hop = 480; a = np.abs(voice[:N // hop * hop].reshape(-1, hop)).max(1) > .02; a = uniform_filter1d(maximum_filter1d(a.astype(float), 25), 12); D = np.interp(np.arange(N), np.arange(len(a)) * hop, a)
bed = filt(mu.T, 'high', 35).T * db(-12.5 * D)[:, None] + fx * db(-8.5 * D)[:, None] * .9
def master(x, name, target=-14.):
    def lufs(y): r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=y.astype(np.float32).tobytes(), capture_output=True).stderr.decode()[-900:]; return [float(re.search(p, r)[1]) for p in (r'I:\s+(-[\d.]+)', r'Peak:\s+(-?[\d.]+)')]
    def limit(y, ceil=db(-2.2)): p = np.abs(y).max(1); g = np.minimum(1, ceil / np.maximum(p, 1e-9)); w = int(.004 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return y * minimum_filter1d(np.minimum(g, 1), 3)[:, None]
    for _ in range(2): x = x * db(target - lufs(limit(x))[0])
    y = limit(x); sf.write(f'{OUT}/{name}.wav', y.astype(np.float32), SR, subtype='PCM_16'); print(name, 'LUFS, true peak:', lufs(y))
master(bed + voice[:, None], 'master'); master(bed, 'music_and_effects_no_voice', -18.); print('missing effects:', miss or 'none'); w = {}
for k, l in TL['lines'].items(): p, q = int(l['t0'] * SR), int(l['t1'] * SR); w[k] = round(float(20 * np.log10(rms(voice[p:q]) / rms(bed[p:q]))), 1)
print('voice above bed (dB):', w)
