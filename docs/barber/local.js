// Demo version of the booking server: same rules (shop.js), diary kept in this browser only.
import { SHOP, service, weekday, localNow, addDays } from './shop.js';
const KEY = 'hallaq-diary'; let mem = [];
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return mem; } }, save = (l) => { mem = l; try { localStorage.setItem(KEY, JSON.stringify(l)); } catch {} };
const fail = (code) => { throw { code }; };
const open = (day, len) => { const w = weekday(day), n = localNow(Date.now()); if (w < 0 || day < n.day || day > addDays(n.day, SHOP.daysAhead)) return []; const out = []; for (const [a, b] of SHOP.hours[w]) for (let t = a; t + len <= b; t += SHOP.step) if (day > n.day || t > n.min) out.push(t); return out; };
const slots = (day, sid) => { const s = service(sid) || fail('service'), l = load().filter((x) => x.day === day); return open(day, s.min).map((t) => ({ t, chairs: SHOP.chairs.map((_, c) => c).filter((c) => !l.some((x) => x.chair === c && x.start < t + s.min && t < x.start + x.len)) })).filter((x) => x.chairs.length); };
function book({ day, start, service: sid, name, phone }) {
  const s = service(sid) || fail('service'), n = localNow(Date.now()), l = load(); if (!open(day, s.min).includes(start)) fail('closed');
  if (l.filter((x) => x.phone === phone && (x.day > n.day || (x.day === n.day && x.start >= n.min))).length >= SHOP.maxPerPhone) fail('limit');
  const free = slots(day, sid).find((x) => x.t === start); if (!free) fail('taken');
  const k = { token: crypto.randomUUID(), day, start, chair: free.chairs[0], service: sid }; save([...l.filter((x) => x.day >= n.day), { ...k, len: s.min, phone, name: String(name).trim() }]); return k;
}
const cancel = ({ token }) => { const l = load(); if (!l.some((x) => x.token === token)) fail('unknown'); save(l.filter((x) => x.token !== token)); return { ok: true }; };
export const api = async (url, body) => { const u = new URL(url, 'http://demo'); return { '/api/shop': () => ({ ...SHOP, now: localNow(Date.now()) }), '/api/slots': () => slots(u.searchParams.get('day'), u.searchParams.get('service')), '/api/book': () => book(body), '/api/cancel': () => cancel(body) }[u.pathname](); };
