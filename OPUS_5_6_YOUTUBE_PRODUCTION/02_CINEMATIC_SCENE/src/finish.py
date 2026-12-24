"""Finishing pass: temporal denoise (motion-compensated average of neighbouring frames), glow, grain, vignette, upscale, letterbox.
usage: python finish.py <render_dir> <out_dir> <shot> [first] [last]     writes 1920x1080 JPEG frames numbered on the scene timeline (env VERTICAL=1: 1080x1920, numbered from the start of the shot)"""
import sys, os, cv2, numpy as np; cv2.setNumThreads(1)
D, O, S = sys.argv[1], sys.argv[2], int(sys.argv[3]); START = {1: 0, 2: 114, 3: 240, 4: 378, 5: 558}; N = {1: 114, 2: 126, 3: 138, 4: 180, 5: 139}; A = int(sys.argv[4]) if len(sys.argv) > 4 else 0; B = int(sys.argv[5]) if len(sys.argv) > 5 else N[S]; TOTAL = 697; os.makedirs(O, exist_ok=True)
C = {}
def load(i):
    if i not in C:
        p = f'{D}/s{S}_{i:04d}.png'; x = cv2.imread(p, cv2.IMREAD_UNCHANGED) if os.path.exists(p) else None; C[i] = None if x is None else x[..., :3].astype(np.float32) / 65535
        for k in [k for k in C if k < i - 6]: del C[k]
    return C[i]
g8 = lambda x: np.clip(cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (0, 0), 1.0) ** .6 * 255, 0, 255).astype(np.uint8)
F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); VERT = bool(os.environ.get('VERTICAL')); W, H = (1080, 1920) if VERT else (1920, 804); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .34 * np.clip((((xx / W - .5) * 1.9) ** 2 + ((yy / H - .5) * 1.7) ** 2) - .35, 0, 1) ** 1.2
for i in range(A, B):
    x = load(i)
    if x is None: print('missing', S, i); continue
    g = g8(x); acc = x.copy(); wt = np.ones(x.shape[:2], np.float32); h, w = g.shape; gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); lum = cv2.GaussianBlur(x, (0, 0), 1.2)
    for d in (-2, -1, 1, 2):
        y = load(i + d) if i + d >= 0 else None
        if y is None: continue
        fl = F.calc(g, g8(y), None); z = cv2.remap(y, gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); e = np.abs(cv2.GaussianBlur(z, (0, 0), 1.2) - lum).max(2); ww = np.exp(-(e / (.035 + .10 * lum.max(2))) ** 2) * (1 if abs(d) == 1 else .75); acc += z * ww[..., None]; wt += ww   # reject what moved or changed brightness
    y = acc / wt[..., None]; y = cv2.resize(y, (W, H), interpolation=cv2.INTER_LANCZOS4); b = cv2.GaussianBlur(y, (0, 0), 1.3); y = np.clip(y + (y - b) * .55, 0, 1)
    hi = np.clip(y - .72, 0, 1); sm = cv2.resize(hi, (W // 4, H // 4), interpolation=cv2.INTER_AREA); glow = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 5) * .5 + cv2.GaussianBlur(sm, (0, 0), 20) * .7, (W, H)); y = 1 - (1 - y) * (1 - np.clip(glow, 0, 1) * .8)
    f = i if VERT else START[S] + i; r = np.random.default_rng(f); n = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), .7); L = y.mean(2); y = y * vig[..., None] + (n * .020 * (1 - .6 * L))[..., None]
    if VERT: cv2.imwrite(f'{O}/{f + 1:05d}.jpg', np.clip(y * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95]); continue
    y *= min(1, f / 15) * min(1, max(0, (TOTAL - 1 - f) / 22)); out = np.zeros((1080, W, 3), np.uint8); out[138:138 + H] = np.clip(y * 255 + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{O}/{f + 1:05d}.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, 95])
print('shot', S, A, B, 'done')
