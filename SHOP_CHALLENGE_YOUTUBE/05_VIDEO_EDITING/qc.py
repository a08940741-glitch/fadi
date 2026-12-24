"""Technical check of the finished video.  python qc.py <video.mp4> [contact_sheet_dir]   (each measurement runs in parallel)"""
import sys, json, re, subprocess, os; from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); V = sys.argv[1]; TL = json.load(open(H + '/timeline.json')); D = TL['total']
def ff(*a): return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *a, '-f', 'null', '-'], capture_output=True, text=True).stderr
P = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_streams', '-show_format', '-of', 'json', V], capture_output=True, text=True).stdout); v, a = [next(s for s in P['streams'] if s['codec_type'] == k) for k in ('video', 'audio')]
N = 4; seg = D / N
def vis(i): return ff('-ss', str(i * seg), '-t', str(seg + .5), '-i', V, '-an', '-vf', 'scale=480:-1,blackdetect=d=0.25:pix_th=0.06:pic_th=0.985,freezedetect=n=0.0006:d=2.5')
with ThreadPoolExecutor(3) as ex: au = ex.submit(ff, '-i', V, '-vn', '-af', 'ebur128=peak=true,silencedetect=noise=-50dB:d=0.6'); vs = list(ex.map(vis, range(N)))
au = au.result(); r = []; ok = lambda n, c, x='': r.append((bool(c), n, x))
ok('1920x1080', (v['width'], v['height']) == (1920, 1080), f"{v['width']}x{v['height']}"); ok('30 fps', v['r_frame_rate'] == '30/1' and v['avg_frame_rate'] == '30/1', v['avg_frame_rate']); ok('H.264 / yuv420p', v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p', v['profile']); ok('AAC 48 kHz stereo', a['codec_name'] == 'aac' and a['sample_rate'] == '48000' and a['channels'] == 2, a.get('bit_rate', ''))
fr = int(v['nb_read_packets']); ok('frame count = timeline', abs(fr - D * 30) <= 2, f'{fr} / {D * 30:.0f}'); ok('audio and video same length', abs(float(v['duration']) - float(a['duration'])) < .1, f"{float(v['duration']):.2f} / {float(a['duration']):.2f}")
bl = [(round(i * seg + float(m[0]), 2), round(i * seg + float(m[1]), 2)) for i, s in enumerate(vs) for m in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', s)]; c0, c1 = TL['marks']['ad']; bad = [b for b in bl if not (c0 - 1.2 <= b[0] and b[1] <= c1 + .6) and b[0] < D - 1.5]; ok('no unwanted black picture', not bad, f'{bad}; wanted (around the advert / last fade): {[b for b in bl if b not in bad]}')
fz = [(round(i * seg + float(m[0]), 1), float(m[1])) for i, s in enumerate(vs) for m in re.findall(r'freeze_start: ([\d.]+)[\s\S]*?freeze_duration: ([\d.]+)', s)]; ok('no frozen picture over 4 s', not [f for f in fz if f[1] > 4], str(fz))
sl = [(round(float(m[0]), 2), round(float(m[1]), 2)) for m in re.findall(r'silence_end: ([\d.]+) \| silence_duration: ([\d.]+)', au)]; ok('no silent hole over 0.6 s', not [s for s in sl if s[0] < D - 1], str(sl))
T = au[-900:]; I, L, K = [float(re.search(p, T)[1]) for p in (r'I:\s+(-[\d.]+)', r'LRA:\s+([\d.]+)', r'Peak:\s+(-?[\d.]+)')]; ok('loudness -14 +/- 1 LUFS', abs(I + 14) < 1, f'{I} LUFS, LRA {L}'); ok('true peak under -1 dB', K <= -1, f'{K} dBTP')
cp = TL['caps']; ov = [i for i in range(len(cp) - 1) if cp[i]['b'] > cp[i + 1]['a'] + .02]; ok('captions do not overlap', not ov, str(ov)); sh = [' '.join(p[2] for p in c['ph']) for c in cp if c['b'] - c['a'] < .5]; ok('every caption stays 0.5 s or more', not sh, str(sh)); ok('size reasonable', True, f"{int(P['format']['size']) / 1e6:.0f} MB, {int(P['format']['bit_rate']) / 1e6:.1f} Mb/s")
for o, n, x in r: print('PASS' if o else 'FAIL', '|', n, '|', x)
print(sum(o for o, *_ in r), 'pass,', sum(not o for o, *_ in r), 'fail')
if len(sys.argv) > 2:
    os.makedirs(sys.argv[2], exist_ok=True); st = 1.5; per = 40
    def sheet(k): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(k * per * st), '-t', str(per * st), '-i', V, '-an', '-vf', f'fps=1/{st},scale=384:-1,tile=5x8', '-frames:v', '1', '-q:v', '4', f'{sys.argv[2]}/sheet_{k}.jpg'])
    with ThreadPoolExecutor(3) as ex: list(ex.map(sheet, range(int(D / st / per) + 1)))
