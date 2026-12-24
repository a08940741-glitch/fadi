"""Downloads the stock photos (Unsplash License: free for commercial use) and writes light responsive versions."""
import sys, io, os, urllib.request, concurrent.futures as cf
from PIL import Image
OUT = sys.argv[1]
P = {'hero': ('1551882547-ff40c63fe5fa', 16/9, [900, 1500, 2200]), 'hero-m': ('1551882547-ff40c63fe5fa', 3/4, [760]), 'court': ('1535827841776-24afc1e255ac', 4/5, [560, 1000]),
 'facade': ('1564501049412-61c2a3083791', 3/2, [640, 1200]), 'room1': ('1611892440504-42a792e24d32', 3/2, [640, 1200]), 'room2': ('1590490360182-c33d57733427', 3/2, [640, 1200]), 'room3': ('1578683010236-d716f9a3f461', 3/2, [640, 1200]),
 'dinner': ('1414235077428-338989a2e8c0', 4/5, [640, 1000]), 'pool': ('1576013551627-0cc20b96c2a7', 4/5, [640, 1000]), 'spa': ('1540555700478-4be289fbecef', 4/5, [640, 1000]), 'patio': ('1522798514-97ceb8c4f1c8', 4/5, [640, 1000]),
 'night': ('1571896349842-33c89424de2d', 3/2, [640, 1200]), 'deck': ('1566073771259-6a8506099945', 3/2, [640, 1200]), 'bed': ('1582719478250-c89cae4dc85b', 3/2, [640, 1200])}
def get(it):
    n, (pid, ar, ws) = it; w = max(ws); h = round(w / ar)
    if n.startswith('hero'):  # crop away the service corner on the left of the original photo
        d = urllib.request.urlopen(f'https://images.unsplash.com/photo-{pid}?w=3000&q=90&fm=jpg', timeout=60).read(); im = Image.open(io.BytesIO(d)).convert('RGB'); W, H = im.size
        cw = W * (.735 if n == 'hero' else .42); ch = cw / ar; x0 = W * (.265 if n == 'hero' else .28); y0 = H * (.95 if n != 'hero' else .93) - ch; im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((w, h), Image.LANCZOS)
    else: d = urllib.request.urlopen(f'https://images.unsplash.com/photo-{pid}?w={w}&h={h}&fit=crop&crop=entropy&q=88&fm=jpg', timeout=60).read(); im = Image.open(io.BytesIO(d)).convert('RGB')
    r = []
    for x in ws:
        j = im.resize((x, round(x / ar)), Image.LANCZOS); j.save(f'{OUT}/{n}-{x}.avif', quality=54, speed=5)
        if x == ws[min(1, len(ws) - 1)]: j.save(f'{OUT}/{n}.jpg', quality=74, optimize=True, progressive=True)
        r.append(f'{x}x{round(x / ar)}:{os.path.getsize(f"{OUT}/{n}-{x}.avif") // 1024}K')
    return n, r
with cf.ThreadPoolExecutor(4) as ex:
    for r in ex.map(get, [i for i in P.items() if len(sys.argv) < 3 or i[0].startswith(sys.argv[2])]): print(*r)
