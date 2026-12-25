"""Makes the missing frame between two rendered neighbours by following the motion both ways (slow camera moves only).
usage: python between.py <frames dir> <shot> <count>            fills s<shot>_XXXX.png where both neighbours were rendered
       python between.py <frames dir> <shot> <count> test       rebuilds frames that exist and reports how close they come (PSNR), next to the difference made by render noise alone"""
import sys, os, glob, numpy as np, cv2
D, S, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); TEST = len(sys.argv) > 4; P = lambda f: f'{D}/s{S}_{f:04d}.png'; rd = lambda f: cv2.imread(P(f), cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)
gray = lambda x: cv2.cvtColor(np.clip(x / 257, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0)
def mid(a, b):
    ga, gb = gray(a), gray(b); h, w = ga.shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); f, g = dis.calc(ga, gb, None), dis.calc(gb, ga, None)
    wa = cv2.remap(a, X - f[..., 0] / 2, Y - f[..., 1] / 2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); wb = cv2.remap(b, X - g[..., 0] / 2, Y - g[..., 1] / 2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return np.clip((wa + wb) / 2, 0, 65535), float(np.percentile(np.hypot(f[..., 0], f[..., 1]), 95))
psnr = lambda a, b: 20 * np.log10(65535 / np.sqrt(((a - b) ** 2).mean()))
if __name__ == '__main__':
    for f in range(1, N):
        if TEST and all(os.path.exists(P(k)) for k in (f - 1, f, f + 1)): m, v = mid(rd(f - 1), rd(f + 1)); t = rd(f); d = np.abs(m - t).max(2) / 257; print(f'frame {f}: {psnr(m, t):.1f} dB, blurred {psnr(cv2.GaussianBlur(m, (0, 0), 1.5), cv2.GaussianBlur(t, (0, 0), 1.5)):.1f} dB, 99.9% of pixels within {np.percentile(d, 99.9):.0f}/255, motion {v:.1f} px')
        elif not TEST and not os.path.exists(P(f)) and os.path.exists(P(f - 1)):
            b = f + 1 if os.path.exists(P(f + 1)) else None; out = mid(rd(f - 1), rd(b))[0] if b else rd(f - 1); cv2.imwrite(P(f), out.astype(np.uint16)); print('made', f, 'between' if b else 'copy of the last frame')
