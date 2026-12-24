// Records the real hotel page, one browser frame at a time (30 fps), so slow machines still give smooth footage.
// usage: node record_site.mjs <tour|day|booking|mobile|tablet> <out.mp4>     The orange cursor is drawn for viewers; the clicks are real.
import http from 'http'; import fs from 'fs'; import path from 'path'; import { spawn } from 'child_process'; import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , kind, out] = process.argv, root = path.join(import.meta.dirname, '../03_HOTEL_WEBSITE');
const T = { html: 'text/html', css: 'text/css', js: 'text/javascript', avif: 'image/avif', jpg: 'image/jpeg', woff2: 'font/woff2' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); r.end(d); }); }).listen(0);
await new Promise((r) => srv.on('listening', r));
const V = { mobile: [390, 844, 2.4], tablet: [768, 1024, 1.6] }[kind] || [1440, 810, 4 / 3];
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: V[0], height: V[1] }, deviceScaleFactor: V[2], isMobile: kind === 'mobile', hasTouch: kind === 'mobile' });
await p.goto(`http://localhost:${srv.address().port}/`); await p.waitForLoadState('networkidle');
const H = await p.evaluate(async () => { document.documentElement.style.scrollBehavior = 'auto'; for (const i of document.images) i.loading = 'eager'; await Promise.all([...document.images].map((i) => i.decode().catch(() => 0)));
  window.__tick = (ms) => { for (const a of document.getAnimations()) { if (a.playState === 'running') a.pause(); if (a.playState === 'paused') { a.currentTime = (a.currentTime || 0) + ms; const e = a.effect.getComputedTiming().endTime; if (a.currentTime >= e && isFinite(e)) a.finish(); } } };
  const c = document.createElement('div'); c.id = '__c'; c.style.cssText = 'position:fixed;z-index:99999;width:26px;height:26px;border-radius:50%;background:#ff9d2e;border:3px solid #fff;box-shadow:0 2px 10px #0006;pointer-events:none;left:-60px;top:0;transform:translate(-50%,-50%)'; document.body.append(c);
  const s = document.createElement('style'); s.textContent = '::-webkit-scrollbar{display:none}'; document.head.append(s);
  return { max: document.documentElement.scrollHeight - innerHeight, at: Object.fromEntries([...document.querySelectorAll('section[id],footer')].map((e) => [e.id, e.offsetTop])) }; });
const even = (x) => Math.round(x / 2) * 2, W = even(V[0] * V[2]), HH = even(V[1] * V[2]);
const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-vf', `scale=${W}:${HH}`, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
let y = 0, cx = -60, cy = 0, n = 0; const ease = (t) => (t < .5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
async function frame() { await p.evaluate(async ([y, cx, cy]) => { scrollTo(0, y); const c = document.getElementById('__c'); c.style.left = cx + 'px'; c.style.top = cy + 'px'; await new Promise((r) => requestAnimationFrame(() => r())); __tick(33.33); }, [y, cx, cy]);
  const buf = await p.screenshot({ type: 'jpeg', quality: 95, animations: 'allow', caret: 'initial' }); if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); n++; }
const hold = async (s) => { for (let i = 0; i < s * 30; i++) await frame(); };
const go = async (to, s, fn = ease) => { const a = y, k = Math.round(s * 30); to = Math.min(to, H.max); for (let i = 1; i <= k; i++) { y = a + (to - a) * fn(i / k); await frame(); } };
const point = async (sel, s) => { const r = await p.locator(sel).first().boundingBox(), a = [cx, cy], k = Math.round(s * 30), t = [r.x + r.width / 2, r.y + r.height / 2]; for (let i = 1; i <= k; i++) { const e = ease(i / k); cx = a[0] + (t[0] - a[0]) * e; cy = a[1] + (t[1] - a[1]) * e; await frame(); } };
if (kind === 'tour' || kind === 'mobile' || kind === 'tablet') { const f = kind === 'tour' ? 1 : .8; await hold(1.3 * f); for (const [id, d, h] of [['about', 1.2, .8], ['rooms', 1.2, 1], ['day', 1.2, .6]]) { await go(H.at[id] - 40, d * f); await hold(h * f); } await go(H.at.gallery - 30, 3 * f, (t) => t); await hold(.9 * f); await go(H.at.booking - 20, 1.3 * f); await hold(.9 * f); await go(H.max, 1.2 * f); await hold(.8 * f); }
if (kind === 'day') { y = H.at.day - 60; await hold(.5); await go(H.at.gallery - 200, 6.5, (t) => t); await hold(.6); }
if (kind === 'booking') { y = H.at.booking - 20; for (const i of [1]) await hold(.4); cx = 1100; cy = 700; const day = (k) => new Date(Date.now() + k * 864e5).toISOString().slice(0, 10);
  await point('#in', .5); await p.fill('#in', day(10)); await hold(.25); await point('#out', .4); await p.fill('#out', day(13)); await p.locator('#out').dispatchEvent('change'); await hold(.25); await point('#name', .4); await p.click('#name'); for (const c of 'زائر تجريبي') { await p.keyboard.insertText(c); await hold(.07); }
  await point('#form .btn', .5); await hold(.15); await p.evaluate(() => document.querySelector('#form .btn').click()); cx = -60; await hold(.3); const dy = await p.evaluate(() => { const r = document.getElementById('done').getBoundingClientRect(); return scrollY + r.top + r.height / 2 - innerHeight / 2; }); await go(dy, .7); await hold(2.4); }
ff.stdin.end(); await new Promise((r) => ff.on('close', r)); console.log(kind, n, 'frames', (n / 30).toFixed(1) + 's', JSON.stringify(H)); await b.close(); srv.close();
