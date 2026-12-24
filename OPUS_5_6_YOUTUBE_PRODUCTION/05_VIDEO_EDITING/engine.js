// Deterministic video engine: seek(t) puts the whole page in its exact state for time t (seconds). No timers, no randomness.
export const TL = await (await fetch('timeline.json')).json(), FPS = 30;
export const L = (id) => TL.lines[id], M = (id) => TL.marks[id], has = (id) => !TL.lines[id].mute;
export const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
export const eo = (x) => 1 - (1 - x) ** 3, ex = (x) => (x >= 1 ? 1 : 1 - 2 ** (-10 * x)), io = (x) => (x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2), li = (x) => x, bk = (x) => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;
export const pr = (t, a, d = .5, e = eo) => e(cl((t - a) / d));
export const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
/** h('div.a.b', {style, html, ...}, ...children) */
export function h(sel, o = {}, ...kids) {
  const [tag, ...c] = sel.split('.'), e = document.createElement(tag || 'div'); if (c.length) e.className = c.join(' ');
  if (typeof o === 'string') { kids.unshift(o); o = {}; } for (const [k, v] of Object.entries(o)) k === 'html' ? (e.innerHTML = v) : k === 'style' ? (e.style.cssText = v) : e.setAttribute(k, v);
  e.append(...kids.flat().filter((x) => x != null)); return e;
}
export const tf = (e, x = 0, y = 0, s = 1, r = 0) => { e.style.transform = `translate(${x}px,${y}px) scale(${s}) rotate(${r}deg)`; }, op = (e, o) => { e.style.opacity = o; };
// ---------------------------------------------------------------- footage (frames extracted from the recordings)
const COUNT = { gA0: 240, gA20: 420, gB44: 210, gB55: 210, gB63: 450, tour: 462, day: 228, booking: 222, mobile: 374, tablet: 374, cine: 697, rec01: 283, build: 90 };
export const setCount = (o) => Object.assign(COUNT, o), pending = [];
export class Vid { constructor(name, style = 'inset:0') { this.name = name; this.img = new Image(); this.el = h('div.vid', { style }, this.img); this.cur = ''; }
  at(sec, loop) { let f = Math.floor(sec * FPS + 1e-4) + 1; const n = COUNT[this.name]; f = loop ? ((f - 1) % n) + 1 : cl(f, 1, n); const src = `/fr/${this.name}/${String(f).padStart(5, '0')}.jpg`; if (src !== this.cur) { this.cur = src; this.img.src = src; pending.push(this.img); } return this; } }
export const pic = (src, style) => { const i = new Image(); i.src = src; i.style.cssText = style || ''; stills.push(i); return i; }; export const stills = [];
// ---------------------------------------------------------------- scenes & sound cues
export const scenes = [], cues = []; export const sfx = (t, name, gain = 1, pan = 0) => cues.push({ t: +t.toFixed(3), name, gain, pan });
/** scene(from, to, build, {fade}) — build(el) returns update(t) */
export const scene = (a, b, build, o = {}) => scenes.push({ a, b, build, ...o });
const stage = document.getElementById('stage'), cap = h('div'), capBox = document.getElementById('cap'); capBox.append(cap); let capKey = '';
const words = (p) => p[2].split(' ');
function captions(t) { const c = TL.caps.find((c) => t >= c.a && t < c.b); capBox.style.display = c ? 'flex' : 'none'; if (!c) return;
  const key = c.a; if (key !== capKey) { capKey = key; cap.replaceChildren(...c.ph.flatMap((p) => { const w = words(p), tot = w.join('').length; let k = 0; return w.flatMap((x) => { const s = h('span', x); s.t = p[0] + (p[1] - p[0]) * k / tot; k += x.length; return [s, ' ']; }); })); }
  for (const s of cap.children) s.className = t >= s.t - .05 ? 'on' : ''; const k = pr(t, c.a, .16); cap.style.transform = `translateY(${(1 - k) * 14}px)`; cap.style.opacity = k; }
export const overlays = []; export const hooks = { before: [] };
export function build() { for (const s of scenes) { s.el = h('div.sc', { style: 'display:none' + (s.z ? ';z-index:' + s.z : '') }); s.up = s.build(s.el); stage.append(s.el); } }
export async function seek(t) { pending.length = 0;
  for (const s of scenes) { const on = t >= s.a - 1e-6 && t < s.b - 1e-6; if (on !== !!s.on) { s.on = on; s.el.style.display = on ? 'block' : 'none'; } if (on) { s.el.style.opacity = s.fade ? pr(t, s.a, s.fade, li) : 1; await s.up(t); } }
  captions(t); for (const f of overlays) f(t); await Promise.all(pending.map((i) => i.decode().catch(() => console.log('decode failed', i.src)))); }
