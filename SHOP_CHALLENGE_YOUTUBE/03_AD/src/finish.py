"""Grades Blender frames: soft glow around the lights, vignette, a little contrast, very light grain; writes 1920x1080 JPEGs named 00001.jpg...
usage: python finish.py <out folder> <first number> <png> [png ...]"""
import sys, os, numpy as np, cv2; from concurrent.futures import ThreadPoolExecutor
OUT, N0, F = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; os.makedirs(OUT, exist_ok=True); W, H = 1920, 1080; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); V = 1 - .30 * np.clip(((xx / W - .5) ** 2 * 1.15 + (yy / H - .5) ** 2) * 2 - .12, 0, 1)[..., None]
G = [np.random.default_rng(i).normal(0, .0055, (H, W, 1)).astype(np.float32) for i in range(6)]; cv2.setNumThreads(1)
def one(a):
    i, f = a; x = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype(np.float32)[..., :3] / 65535; x = cv2.resize(x, (W, H), interpolation=cv2.INTER_LANCZOS4) if x.shape[1] != W else x; x = np.clip(x, 0, 1)
    if x.shape[1] == W: s = cv2.GaussianBlur(x, (0, 0), 1.3); x = np.clip(x + (x - s) * .45, 0, 1)
    lum = x.max(2, keepdims=True); hot = x * np.clip((lum - .72) / .28, 0, 1); q = cv2.resize(hot, (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = sum(cv2.resize(cv2.GaussianBlur(q, (0, 0), s), (W, H)) * k for s, k in ((4, .20), (14, .17), (40, .12))); x = 1 - (1 - x) * (1 - np.clip(g, 0, 1))
    x = x * V; x = x * .72 + .28 * x * x * (3 - 2 * x); m = x.mean(2, keepdims=True); x = m + (x - m) * 1.07; x = np.clip(x + G[i % 6], 0, 1); cv2.imwrite(f'{OUT}/{N0 + i:05d}.jpg', (x * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
with ThreadPoolExecutor(3) as ex: list(ex.map(one, enumerate(F)))
print(len(F), 'frames ->', OUT)
