"""What does a speech recogniser hear in every cut line?   python asr.py <model dir> <voice dir> <k> <n>   (part k of n)"""
import sys, os, subprocess, numpy as np, sherpa_onnx, re, difflib; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script import LINES
M, V, k, n = sys.argv[1] + '/', sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M + 'turbo-encoder.int8.onnx', decoder=M + 'turbo-decoder.int8.onnx', tokens=M + 'turbo-tokens.txt', language='ar', num_threads=2)
norm = lambda s: re.sub(r'[^\w ]', '', re.sub('[أإآ]', 'ا', s).replace('ة', 'ه').replace('ى', 'ي')).split()
for i, l in enumerate(LINES):
    f = f'{V}/{l[0]}.wav'
    if i % n != k or not os.path.exists(f): continue
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout; a = np.concatenate([np.zeros(4800, 'f4'), np.frombuffer(p, 'f4'), np.zeros(8000, 'f4')])
    st = r.create_stream(); st.set_option('max_tokens_per_second', '25'); st.accept_waveform(16000, a); r.decode_stream(st); t = st.result.text.strip().replace('\n', ' '); q = difflib.SequenceMatcher(None, ' '.join(norm(l[2])), ' '.join(norm(t))).ratio(); print(f'{q:.2f} {l[0]:4} {l[2]}\n          -> {t}', flush=True)
