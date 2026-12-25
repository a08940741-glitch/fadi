"""Web versions of the four demo projects, ready to be hosted (the originals are only read, never changed).
usage: python build_links.py <output folder>   ->  game/ hotel/ film/ barber/"""
import sys, os, re, shutil; R = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); O = sys.argv[1]; A, S = R + '/OPUS_5_6_YOUTUBE_PRODUCTION', R + '/SHOP_CHALLENGE_YOUTUBE'
rd = lambda p: open(p, encoding='utf-8').read()
def wr(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(s)
def cp(a, b): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b)
def one(s, a, b): assert s.count(a) == 1, (s.count(a), a); return s.replace(a, b)
PUBLIC = os.environ.get('PUBLIC')      # PUBLIC=1: the version for a normal web host, with the page that lists all four
about = lambda s, x: s if PUBLIC else re.sub(r'(</title>)', lambda m: m[1] + f'\n<meta name="claude:search" content="{x}">', s, count=1)
# game: one file; no viewport-fit, the page has no padding for the phone's top bar
g = one(rd(A + '/01_CAR_GAME/dist/index.html'), ',viewport-fit=cover', ''); g = one(g, '</head>', '<style>@media(hover:none) and (pointer:coarse) and (orientation:portrait){.touch button{width:4.5em!important;height:4.5em!important}.touch [data-k=left]{left:.8em!important}.touch [data-k=right]{left:5.8em!important}.touch [data-k=up]{right:.8em!important}.touch [data-k=down]{right:5.8em!important}.touch [data-k=nitro]{right:.8em!important;bottom:7em!important}}</style></head>')   # upright phone: the four buttons no longer overlap
wr(O + '/game/index.html', about(g, 'لعبة سيارات ثلاثية الأبعاد تُلعب في المتصفح، بلوحة المفاتيح أو باللمس. سيارة حمراء على طريق صحراوي بين الطاكسيات والكاميونات، مع نيترو ونقاط ودراهم، من الغروب إلى الليل. A 3D endless highway racing game.'))
# hotel: JPEG pictures only
h = re.sub(r'<source[^>]*image/avif[^>]*>', '', rd(A + '/03_HOTEL_WEBSITE/index.html')); m = {'hero-1500.avif': 'hero.jpg'}
h = re.sub(r'data-full="img/([^"]+)\.avif"', lambda k: f'data-full="img/{re.sub(r"-[0-9]+$", "", k[1])}.jpg"', h); assert 'avif' not in h, re.findall(r'.{60}avif.{20}', h)[:3]
h = one(h, '<meta name="theme-color"', '<meta name="robots" content="noindex"><meta name="theme-color"')   # a demo must not turn up in searches for a real hotel
wr(O + '/hotel/index.html', about(h, 'موقع عربي تجريبي لفندق: غرف وأجنحة وخدمات ومعرض صور وطلب حجز يعرض ملخصاً ولا يُرسل شيئاً. صور مسبح ونخيل، وألوان تنتقل من الغروب إلى الليل. A demo hotel landing page with a gallery and a booking form.'))
for f in ('app.js', 'style.css'): cp(f'{A}/03_HOTEL_WEBSITE/{f}', f'{O}/hotel/{f}')
for f in sorted(set(re.findall(r'(?:img|fonts)/[\w.-]+', h + rd(A + '/03_HOTEL_WEBSITE/style.css')))): cp(f'{A}/03_HOTEL_WEBSITE/{f}', f'{O}/hotel/{f}')
# barber: the same rules (shop.mjs), but the diary lives in the visitor's own browser instead of the server's database
H = S + '/02_SHOP'; b = rd(H + '/public/index.html'); b = one(b, 'محل خيالي، تصاوب لفيديو على يوتيوب. ما كاين حتى دور حقيقي.', 'محل خيالي ونسخة للتجربة: الدور كيتسجل غير فالجهاز ديالك، وما كيوصل لحتى واحد.')
wr(O + '/barber/index.html', about(b, 'موقع تجريبي بالدارجة لحجز الدور عند حلاق خيالي: تختار الخدمة واليوم والوقت، وتأخذ تذكرة. زليج أخضر ولوحة حلاق وعمود يدور. A demo barber shop booking app; bookings stay in the visitor’s browser.'))
j = rd(H + '/public/app.js'); a = j.index('const api = async'); e = j.index('\n', a); wr(O + '/barber/app.js', "import { api } from './local.js';\n" + j[:a] + j[e + 1:]); cp(H + '/lib/shop.mjs', O + '/barber/shop.js'); wr(O + '/barber/local.js', rd(os.path.dirname(os.path.abspath(__file__)) + '/local.js'))
cp(H + '/public/style.css', O + '/barber/style.css')
for f in sorted(set(re.findall(r'fonts/[\w.-]+\.woff2|tiles\.svg', b + rd(H + '/public/style.css')))): cp(f'{H}/public/{f}', f'{O}/barber/{f}')
# film
cp(A + '/02_CINEMATIC_SCENE/output/THE_SPARK_1080p.mp4', O + '/film/the-spark.mp4'); cp(A + '/02_CINEMATIC_SCENE/output/shot_5.jpg', O + '/film/poster.jpg'); wr(O + '/film/index.html', rd(os.path.dirname(os.path.abspath(__file__)) + '/film.html'))
if PUBLIC:
    hub = os.path.dirname(os.path.abspath(__file__)) + '/hub'; [cp(f'{hub}/{f}', f'{O}/{f}') for f in os.listdir(hub)]; wr(O + '/.nojekyll', ''); f = O + '/film/index.html'; wr(f, re.sub(r'<meta name="claude:search"[^>]*>\n', '', rd(f)))
for d in sorted(x for x in os.listdir(O) if os.path.isdir(f'{O}/{x}')): fs = [os.path.join(p, f) for p, _, x in os.walk(f'{O}/{d}') for f in x]; print(d, len(fs), 'files', round(sum(map(os.path.getsize, fs)) / 1e6, 2), 'MB')
