const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
document.documentElement.classList.add('js');
const bar = $('#bar'), burger = $('#burger');
// header + evening mode: from the "20:30" step to the end of the page the site turns to night
const menu = (o) => { bar.classList.toggle('open', o); burger.setAttribute('aria-expanded', o); };
burger.onclick = () => menu(!bar.classList.contains('open'));
$$('#nav a').forEach((a) => (a.onclick = () => menu(false)));
addEventListener('keydown', (e) => { if (e.key === 'Escape' && bar.classList.contains('open')) { menu(false); burger.focus(); } });
const steps = $$('.step'), stack = $$('.stack .s'), secs = $$('main section[id]'), links = $$('#nav a');
function onScroll() {
  bar.classList.toggle('solid', scrollY > innerHeight * .72);
  const mid = innerHeight * .55; let cur = 0;
  steps.forEach((s, i) => { if (s.getBoundingClientRect().top < mid) cur = i; });
  steps.forEach((s, i) => s.classList.toggle('on', i === cur)); stack.forEach((s, i) => s.classList.toggle('on', i === cur));
  document.body.classList.toggle('night', steps[3].getBoundingClientRect().top < mid);
  let sec = ''; for (const s of secs) if (s.getBoundingClientRect().top < mid) sec = s.id;
  links.forEach((a) => a.classList.toggle('on', a.hash === '#' + sec));
}
addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll); onScroll();
const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -12% 0px' });
$$('[data-reveal]').forEach((e) => io.observe(e));
// gallery
const lb = $('#lb'), items = $$('.gallery button'); let k = 0;
const show = (i) => { k = (i + items.length) % items.length; $('#lbimg').src = items[k].dataset.full; $('#lbimg').alt = items[k].dataset.alt; $('#lbcap').textContent = `${items[k].dataset.alt} (${k + 1}/${items.length})`; };
items.forEach((b, i) => (b.onclick = () => { show(i); lb.showModal(); }));
$('#lbx').onclick = () => lb.close(); $('#lbn').onclick = () => show(k + 1); $('#lbp').onclick = () => show(k - 1);
lb.onclick = (e) => { if (e.target === lb) lb.close(); }; lb.onclose = () => items[k].focus();
lb.onkeydown = (e) => { if (e.key === 'ArrowLeft') show(k + 1); if (e.key === 'ArrowRight') show(k - 1); };
// booking request: validates and summarises on the page. Nothing is sent anywhere (see README to connect a real service).
const f = $('#form'), iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10), today = iso(new Date());
f.in.min = f.out.min = today; f.in.onchange = () => { if (f.in.value) { const d = new Date(f.in.value + 'T12:00'); d.setDate(d.getDate() + 1); f.out.min = iso(d); if (f.out.value && f.out.value < f.out.min) f.out.value = f.out.min; } };
$$('[data-room]').forEach((a) => a.addEventListener('click', () => { f.room.value = a.dataset.room; }));
f.onsubmit = (e) => {
  e.preventDefault(); const bad = (el, m) => { $('#err').textContent = m; el.setAttribute('aria-invalid', 'true'); el.focus(); };
  $$('[aria-invalid]', f).forEach((x) => x.removeAttribute('aria-invalid')); $('#err').textContent = '';
  if (!f.in.value) return bad(f.in, 'اختر تاريخ الوصول.'); if (f.in.value < today) return bad(f.in, 'تاريخ الوصول مضى، اختر يوماً قادماً.');
  if (!f.out.value) return bad(f.out, 'اختر تاريخ المغادرة.'); if (f.out.value <= f.in.value) return bad(f.out, 'المغادرة يجب أن تكون بعد الوصول.');
  if (f.name.value.trim().length < 2) return bad(f.elements.name, 'اكتب اسمك.');
  const n = Math.round((new Date(f.out.value) - new Date(f.in.value)) / 864e5), nights = n === 1 ? 'ليلة واحدة' : n === 2 ? 'ليلتان' : n <= 10 ? `${n} ليالٍ` : `${n} ليلة`;
  $('#sum').textContent = `${f.elements.name.value.trim()}، ${f.room.value}، ${nights} من ${f.in.value} إلى ${f.out.value}، عدد الضيوف: ${f.guests.value}.`;
  f.hidden = true; $('#done').hidden = false; $('#done').focus();
};
$('#again').onclick = () => { $('#done').hidden = true; f.hidden = false; f.in.focus(); };
