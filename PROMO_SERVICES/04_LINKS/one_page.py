"""One Claude page holding the four projects: each opens inside it, in a frame (#hotel #game #barber #film open one directly).
usage: PUBLIC=1 python build_links.py <folder> && python one_page.py <folder>"""
import sys, os
f = sys.argv[1] + '/index.html'; s = open(f, encoding='utf-8').read()
def one(s, a, b): assert s.count(a) == 1, a; return s.replace(a, b)
s = one(s, '</title>', '</title>\n<meta name="claude:search" content="صفحة تجمع أربعة مشاريع تجريبية تُفتح داخلها: موقع فندق، ولعبة سيارات ثلاثية الأبعاد، وموقع حجز عند حلاق، وفيلم قصير. بطاقات ملونة بصور كبيرة على خلفية كحلية. A portfolio page with four working demos.">')
s = one(s, '</style>', '''#v{position:fixed;inset:0;display:none;flex-direction:column;background:var(--ink);z-index:9}
#v.on{display:flex}#v p{display:flex;align-items:center;gap:14px;padding:6px 12px;font-size:16px}
#v button{font:600 16px/1 Alexandria,system-ui,sans-serif;min-height:44px;padding:0 18px;border:0;border-radius:22px;background:var(--sun);color:var(--ink);cursor:pointer}
#v button:focus-visible{outline:3px solid var(--cream);outline-offset:2px}#v iframe{flex:1;width:100%;border:0;background:#000}
</style>''')
s = one(s, '</body>', '''<div id="v" role="dialog" aria-modal="true" aria-labelledby="vt"><p><button id="back" type="button">رجوع</button><span id="vt"></span></p></div>
<script>{
const v = document.getElementById('v'), t = document.getElementById('vt'), back = document.getElementById('back'), cards = {};
let last = null;
for (const a of document.querySelectorAll('main a')) cards[a.getAttribute('href').split('/')[0]] = a;
const show = () => {
  const k = location.hash.slice(1), a = Object.hasOwn(cards, k) ? cards[k] : null, old = v.querySelector('iframe');
  if (old) old.remove();                       // closing a project also stops its sound
  v.classList.toggle('on', !!a); document.body.style.overflow = a ? 'hidden' : '';
  if (!a) { if (last) last.focus(); last = null; return; }
  last = a; t.textContent = a.querySelector('h2').textContent;
  const f = document.createElement('iframe'); f.title = t.textContent; f.allow = 'fullscreen; autoplay'; f.allowFullscreen = true; f.src = a.getAttribute('href');
  f.onload = () => f.focus(); v.append(f); back.focus();   // the game needs the keyboard
};
for (const k in cards) cards[k].addEventListener('click', (e) => { e.preventDefault(); location.hash = k; });
back.addEventListener('click', () => { location.hash = ''; });
addEventListener('hashchange', show); show();
}</script></body>''')
open(f, 'w', encoding='utf-8').write(s)
# a lighter film for phones: 7 MB instead of 31, same picture size
import subprocess
m = sys.argv[1] + '/film/the-spark.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', m, '-c:v', 'libx264', '-crf', '25', '-maxrate', '5M', '-bufsize', '8M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', m + '.tmp.mp4'], check=True); os.replace(m + '.tmp.mp4', m)
