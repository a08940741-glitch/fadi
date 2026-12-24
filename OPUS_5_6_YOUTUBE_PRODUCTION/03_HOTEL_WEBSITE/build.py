"""Generates index.html (static, no framework). Edit the DATA block to put the hotel's real information."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
# ------------------------------------------------------------------ DATA: everything below is DEMO content
DEMO = '<span class="demo">بيان تجريبي</span>'
ROOMS = [('room1', 'غرفة الواحة', 'خشب دافئ وضوء خافت، ونافذة تفتح على خضرة الفناء.', ['سرير مزدوج', 'حتى ضيفين', 'مكتب صغير']),
         ('room2', 'جناح السفير', 'ركن جلوس منفصل وستائر ثقيلة، لمن يريد أن يطيل الإقامة.', ['صالون', 'حتى ثلاثة ضيوف', 'ركن قراءة']),
         ('room3', 'جناح الأفق', 'جدار من الزجاج وسرير منخفض، والمنظر هو اللوحة الوحيدة في الغرفة.', ['واجهة زجاجية', 'حتى أربعة ضيوف', 'حمام مفتوح'])]
DAY = [('07:30', 'patio', 'فطور تحت النخيل', 'طاولات خضراء، خبز ساخن، وقهوة لا يستعجلك أحد لإنهائها.'),
       ('12:00', 'pool', 'المسبح ساعة الظهيرة', 'ماء بارد وظل كثيف، ومظلة محجوزة باسم كتابك.'),
       ('17:00', 'spa', 'حمّام ومناشف دافئة', 'ساعة صمت كاملة قبل أن يبدأ المساء.'),
       ('20:30', 'dinner', 'العشاء', 'قائمة قصيرة تتغير مع السوق، ومائدة تطول بقدر الحديث.')]
GAL = [('hero', 'المسبح عند الغروب وانعكاس النخيل على الماء', [900, 1500], '1500/844', 'w2'), ('court', 'الفناء الداخلي بأقواسه والنافورة وسط النخيل', [560, 1000], '4/5', 'h2'), ('night', 'المسبح ليلاً وأضواء المبنى', [640, 1200], '3/2', ''), ('deck', 'كراسي الاستلقاء بجانب المسبح', [640, 1200], '3/2', ''),
       ('bed', 'ضوء الصباح يدخل إلى غرفة النوم', [640, 1200], '3/2', ''), ('facade', 'واجهة الفندق مضاءة بعد المغرب', [640, 1200], '3/2', '')]
def pic(n, alt, ws, wh, sizes, lazy=True, cls=''):
    w, h = wh; return (f'<picture><source type="image/avif" srcset="{", ".join(f"img/{n}-{x}.avif {x}w" for x in ws)}" sizes="{sizes}">'
        f'<img src="img/{n}.jpg" alt="{alt}" width="{w}" height="{h}"{" loading=lazy" if lazy else ""} decoding="async"{f" class={cls}" if cls else ""}></picture>')
MARK = '<svg viewBox="0 0 40 52" aria-hidden="true"><path d="M6 25V15C6 9 12 4 20 1c8 3 14 8 14 14v10M13 25v-9c0-3 3-6 7-8 4 2 7 5 7 8v9" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M2 28.5h36" stroke="currentColor" stroke-width="2.2"/><path d="M6 32v5c0 6 6 10 14 13 8-3 14-7 14-13v-5M13 32v5c0 3 3 5 7 7 4-2 7-4 7-7v-5" fill="none" stroke="currentColor" stroke-width="1.6" opacity=".45"/></svg>'
rooms = ''.join(f'''<article class="room" data-reveal><div class="ph">{pic(i, n + ' في فندق الامتياز، صورة توضيحية', [640, 1200], (1200, 800), "(max-width:800px) 100vw, 58vw")}</div>
<div class="tx"><h3>{n}</h3><p>{d}</p><ul>{''.join(f'<li>{x}</li>' for x in f)}</ul><p class="price">السعر يحدده الفندق {DEMO}</p><a class="link" href="#booking" data-room="{n}">اطلب هذه الغرفة</a></div></article>''' for i, n, d, f in ROOMS)
steps = ''.join(f'<li class="step" data-i="{k}"><time>{t}</time><h3>{h}</h3><p>{d}</p><div class="mini">{pic(i, h + "، صورة توضيحية", [640], (640, 800), "100vw")}</div></li>' for k, (t, i, h, d) in enumerate(DAY))
stack = ''.join(f'<div class="s{" on" if k == 0 else ""}">{pic(i, "", [640, 1000], (1000, 1250), "42vw")}</div>' for k, (t, i, h, d) in enumerate(DAY))
gal = ''.join(f'<li class="{c}"><button type="button" data-full="img/{i}-{ws[-1]}.avif" data-alt="{a}" aria-label="تكبير الصورة: {a}">{pic(i, a, ws, tuple(map(int, ar.split("/"))) if "844" in ar else ((1000, 1250) if ar == "4/5" else (1200, 800)), "(max-width:800px) 100vw, 50vw" if c == "w2" else "(max-width:800px) 50vw, 25vw")}</button></li>' for i, a, ws, ar, c in GAL)
opts = ''.join(f'<option>{r[1]}</option>' for r in ROOMS)
html = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>فندق الامتياز | غرف وأجنحة حول الماء</title>
<meta name="description" content="فندق الامتياز: غرف وأجنحة هادئة حول مسبح ونخيل. تعرّف على الغرف والخدمات ومعرض الصور، وأرسل طلب حجزك.">
<meta name="theme-color" content="#2a1733"><meta property="og:type" content="website"><meta property="og:locale" content="ar_MA"><meta property="og:title" content="فندق الامتياز"><meta property="og:description" content="غرف وأجنحة هادئة حول الماء والنخيل."><meta property="og:image" content="img/hero.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="img/icon.svg" type="image/svg+xml">
<link rel="preload" as="font" type="font/woff2" href="fonts/reem-kufi-arabic-600-normal.woff2" crossorigin><link rel="preload" as="font" type="font/woff2" href="fonts/readex-pro-arabic-300-normal.woff2" crossorigin>
<link rel="stylesheet" href="style.css">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"فندق الامتياز","inLanguage":"ar"}}</script>
</head>
<body>
<a class="skip" href="#main">انتقل إلى المحتوى</a>
<p class="notice">نموذج تصميم: النصوص والصور والأسعار توضيحية، وليست معلومات رسمية عن الفندق.</p>
<header class="bar" id="bar"><a class="logo" href="#top" aria-label="فندق الامتياز، أعلى الصفحة">{MARK}<span>الامتياز</span></a>
<nav id="nav" aria-label="التنقل الرئيسي"><a href="#about">الفندق</a><a href="#rooms">الغرف</a><a href="#day">الخدمات</a><a href="#gallery">الصور</a><a href="#contact">التواصل</a></nav>
<a class="btn small" href="#booking">اطلب حجزاً</a><button class="burger" id="burger" type="button" aria-expanded="false" aria-controls="nav" aria-label="القائمة"><i></i><i></i></button></header>
<main id="main">
<section class="hero" id="top"><picture><source media="(max-width:700px) and (orientation:portrait)" type="image/avif" srcset="img/hero-m-760.avif"><source type="image/avif" srcset="img/hero-900.avif 900w, img/hero-1500.avif 1500w, img/hero-2200.avif 2200w" sizes="100vw"><img src="img/hero.jpg" alt="مسبح الفندق عند الغروب، سماء بنفسجية ونخيل ينعكس على الماء. صورة توضيحية" width="1500" height="844" fetchpriority="high"></picture>
<div class="in"><h1>مساءٌ<br>بلا عجلة</h1><p>فندق الامتياز: ماء ساكن، نخيل، وغرف تطل على الهدوء.</p><div class="cta"><a class="btn" href="#booking">اطلب حجزاً</a><a class="link light" href="#rooms">شاهد الغرف</a></div></div></section>
<section class="about" id="about"><div class="tx" data-reveal><h2>بيتٌ كبير حول فناء</h2><p>دخلتَ من الباب، فانقطع صوت الشارع. هذا كل ما أردناه حين رسمنا الفندق: أقواس تظلل الممرات، نخيل في الوسط، وماء يُسمع قبل أن يُرى.</p><p>لا بهو صاخب ولا طوابير. يستقبلك شخص واحد، يعرف اسمك، ويمشي معك إلى غرفتك.</p>
<dl><div><dt>عدد الغرف</dt><dd>— {DEMO}</dd></div><div><dt>الاستقبال</dt><dd>— {DEMO}</dd></div></dl></div><div class="ph" data-reveal>{pic('court', 'فناء داخلي بأقواس على أربعة طوابق ونافورة بين النخيل، صورة توضيحية', [560, 1000], (1000, 1250), '(max-width:800px) 100vw, 44vw')}</div></section>
<section class="rooms" id="rooms"><h2 data-reveal>ثلاث طرق للنوم</h2>{rooms}</section>
<section class="day" id="day"><div class="head" data-reveal><h2>يومٌ في الامتياز</h2><p>خدمات الفندق كما ستعيشها، ساعة بعد ساعة. {DEMO}</p></div><div class="wrap"><div class="stack" aria-hidden="true">{stack}</div><ol>{steps}</ol></div></section>
<section class="gallery" id="gallery"><h2 data-reveal>من كل زاوية</h2><ul>{gal}</ul></section>
<section class="booking" id="booking"><div class="tx" data-reveal><h2>متى نتوقع وصولك؟</h2><p>املأ التواريخ وسنجهز لك ملخص الطلب.</p><p class="warn">هذا نموذج تجريبي غير مربوط بأي نظام حجز. لن يُرسل طلبك إلى أي جهة، ولن يُحجز أي شيء.</p></div>
<form id="form" novalidate><div class="f"><label for="in">الوصول</label><input id="in" name="in" type="date" required></div><div class="f"><label for="out">المغادرة</label><input id="out" name="out" type="date" required></div><div class="f"><label for="guests">الضيوف</label><select id="guests" name="guests"><option>1</option><option selected>2</option><option>3</option><option>4</option></select></div><div class="f"><label for="room">الغرفة</label><select id="room" name="room"><option>أي غرفة متاحة</option>{opts}</select></div><div class="f wide"><label for="name">الاسم الكامل</label><input id="name" name="name" autocomplete="name" required></div>
<p class="err" id="err" role="alert"></p><button class="btn" type="submit">جهّز ملخص الطلب</button></form><div class="done" id="done" role="status" tabindex="-1" hidden><h3>ملخص طلبك</h3><p id="sum"></p><p class="warn">لم يُرسل أي شيء: الموقع نموذج تصميم. عند ربطه بنظام الفندق سيصل هذا الملخص إلى فريق الحجز.</p><button class="link light" type="button" id="again">عدّل الطلب</button></div></section>
</main>
<footer id="contact"><div class="cols"><div><a class="logo" href="#top" aria-label="فندق الامتياز، أعلى الصفحة">{MARK}<span>الامتياز</span></a></div><div><h2>التواصل</h2><ul><li>الهاتف: <bdi>+212 5XX-XXXXXX</bdi> {DEMO}</li><li>البريد: <bdi>contact@example.com</bdi> {DEMO}</li><li>العنوان: يضاف لاحقاً {DEMO}</li></ul></div><div><h2>الصفحة</h2><ul class="lk"><li><a href="#about">الفندق</a></li><li><a href="#rooms">الغرف</a></li><li><a href="#day">الخدمات</a></li><li><a href="#gallery">الصور</a></li></ul></div></div><p class="fine">الصور من Unsplash برخصة استخدام مجانية، ولا تمثل الفندق الحقيقي.</p></footer>
<dialog id="lb" aria-label="معرض الصور"><img id="lbimg" alt=""><p id="lbcap"></p><button type="button" id="lbx" aria-label="إغلاق">✕</button><button type="button" id="lbp" aria-label="الصورة السابقة">→</button><button type="button" id="lbn" aria-label="الصورة التالية">←</button></dialog>
<script src="app.js" defer></script>
</body></html>'''
open(os.path.join(HERE, 'index.html'), 'w').write(html); print('index.html', len(html.encode()) // 1024, 'KB')
