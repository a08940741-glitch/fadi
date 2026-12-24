"""Sound of the short: voice-over lines + new music arrangement + effects + game sound.   python mix_short.py <voice_dir> <cues.json> <capture_dir> <out.wav>"""
import sys, json, os, re, subprocess; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H + '/../05_VIDEO_EDITING', H + '/../02_CINEMATIC_SCENE/src']
import numpy as np, soundfile as sf; from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
from audio_synth import SR, Buf, make_sfx, filt, reverb, pad, kick, guembri, kalimba; import music
V, CUES, CAP, OUT = sys.argv[1:5]; TL = json.load(open(H + '/timeline.json')); Q = json.load(open(CUES)); L = TL['lines']; N = int(TL['total'] * SR); db = lambda x: 10 ** (x / 20); rms = lambda x: np.sqrt((x ** 2).mean() + 1e-12); T = lambda k: L[k]['t0'] - .1
VCH = 'highpass=f=75,equalizer=f=250:t=q:w=1:g=-1,equalizer=f=3300:t=q:w=1.1:g=1,acompressor=threshold=0.12:ratio=2:attack=8:release=140:makeup=1.3'
def ff(path, af=None, start=0, dur=None, ch=2): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start)] + (['-t', str(dur)] if dur else []) + ['-i', path] + (['-af', af] if af else []) + ['-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, dtype=np.float32).reshape(-1, ch).astype(np.float64)
voice = np.zeros(N)
for k, l in L.items():
    x = ff(f'{V}/{k}.wav', VCH, ch=1)[:, 0]; a = max(0, l['lead'] - .06); x = x[int(a * SR):int((l['lead'] + l['t1'] - l['t0'] + .10) * SR)].copy(); n, m = int(.012 * SR), int(.08 * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); x *= db(-17.5) / rms(x[np.abs(x) > .02]); i = max(0, int((l['t0'] - (l['lead'] - a)) * SR)); x = x[:N - i]; voice[i:i + len(x)] += x
game = np.zeros((N, 2))
for _, a, b, off, cap, base in Q['game']:
    x = ff(f'{CAP}/{cap}/sound.wav', None, base + off, b - a); i = int(a * SR); x = x[:min(N - i, int((b - a) * SR))].copy(); m = int(.05 * SR); x[:m] *= np.linspace(0, 1, m)[:, None]; x[-m:] *= np.linspace(1, 0, m)[:, None]; game[i:i + len(x)] += x * db(-21) / rms(x)
S = make_sfx(); fx = Buf(TL['total']); [fx.add(c['t'], S[c['name']], c['gain'] * .5, c['pan']) for c in Q['cues']]; fx = np.tanh(fx.a[:N].astype(np.float64) * 1.1) / 1.1
b, r = Buf(TL['total']), Buf(TL['total']); s = lambda a, z, p, v=1.0, fill=True: music.section(b, r, a, z, p, v, fill); cr = Q['game'][1][1]; f = music.f
s(0, T('h6'), 'KCQSGOP', 1.05); s(T('h6'), cr, 'SPG', .9, False); s(cr, T('g13'), 'P', 1.1, False); s(T('g13'), T('g15'), 'KQSGP'); s(T('g15'), T('g17'), 'SWLP', .95); s(T('g17'), T('g18'), 'KQSGP'); s(T('g18'), T('v1') - .15, 'KCQSGOP', 1.1); z = L['v1']['t1'] + .22; s(T('v1') - .15, z, 'P', 1.1, False)
r.add(z, pad([f(m) for m in (38, 50, 57, 62, 65, 69)], 2.3, 1, 5, .02, 1.6), .5); b.add(z, kick(.9), .8); b.add(z, guembri(f(38), 1.8, 1), .8); [r.add(z + .15 + i * .09, kalimba(f(m), 1.5, 1), .28) for i, m in enumerate((74, 77, 81, 86))]
n = N; mu = reverb(b.a[:n].astype(float), .7, .10, 5000)[:n] + reverb(r.a[:n].astype(float), 1.9, .30, 4500)[:n]; mu *= db(-20.5) / rms(mu)
hop = 480; act = np.abs(voice[:N // hop * hop].reshape(-1, hop)).max(1) > .02; act = uniform_filter1d(maximum_filter1d(act.astype(float), 25), 14); D = np.interp(np.arange(N), np.arange(len(act)) * hop, act)
bed = filt(mu.T, 'high', 35).T * db(-12 * D)[:, None] + game * db(-12 * D)[:, None] + fx * db(-6.5 * D)[:, None]; e = np.ones(N); m = int(.5 * SR); e[-m:] = np.linspace(1, 0, m); y = (bed + voice[:, None]) * e[:, None]
def lufs(y): sf.write(OUT + '.t.wav', y.astype(np.float32), SR, subtype='FLOAT'); q = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', OUT + '.t.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr[-900:]; os.remove(OUT + '.t.wav'); return [float(re.search(p, q)[1]) for p in (r'I:\s+(-[\d.]+)', r'LRA:\s+([\d.]+)', r'Peak:\s+(-?[\d.]+)')]
def limit(y, ceil=db(-2.2)): g = np.minimum(1, ceil / np.maximum(np.abs(y).max(1), 1e-9)); w = int(.004 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return y * minimum_filter1d(np.minimum(g, 1), 3)[:, None]
for _ in range(2): y = y * db(-14 - lufs(limit(y))[0])
y = limit(y); print('LUFS, LRA, true peak', lufs(y)); sf.write(OUT, y.astype(np.float32), SR, subtype='PCM_16'); sp = D > .9; print('voice above bed (dB)', {k: round(float(20 * np.log10(rms(voice[int(l['t0'] * SR):int(l['t1'] * SR)]) / rms(bed[int(l['t0'] * SR):int(l['t1'] * SR)]))), 1) for k, l in L.items()})
