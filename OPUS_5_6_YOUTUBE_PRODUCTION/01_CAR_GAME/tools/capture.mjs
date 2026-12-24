// Records the real game frame by frame. This machine has no GPU, so real-time screen capture would stutter:
// instead the same game code is stepped 1/30 s at a time while real key events are sent to the page.
// usage: node tools/capture.mjs <seed> <outDir> <t0-t1,t0-t1,...|dry> [width height] [crashAt]
import { createRequire } from 'node:module'; import { spawn } from 'node:child_process'; import path from 'node:path'; import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [seed, out, spec, W = 1920, H = 1080, crashAt = 0, q = 2] = process.argv.slice(2); const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +W, height: +H } }); p.on('pageerror', (e) => console.log('ERR', e.message));
await p.goto(`file://${root}/dist/index.html?capture=1&seed=${seed}&q=${spec === 'dry' ? 0 : q}`); await p.waitForFunction('window.ready');
const wins = spec === 'dry' ? [] : spec.split(',').map((s) => s.split('-').map(Number)), FPS = 30, held = new Set(), marks = [];
const K = { left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown', nitro: 'Space' };
await p.evaluate(() => { window.driver = (crash) => { // show-off driver: autopilot that leans towards traffic to earn near misses
  const s = game.S, a = game.autopilot(s); if (s.mode !== 'run') return {};
  if (crash) { const t = s.entities.filter((e) => !e.dead && ['taxi', 'sedan', 'truck', 'barrier'].includes(e.type) && e.z > s.dist).sort((x, y) => x.z - y.z)[0]; const dx = t ? t.x - s.x : 0; return { up: true, left: dx < -.4, right: dx > .4 }; }
  const lanes = [-5.4, -1.8, 1.8, 5.4], home = lanes.reduce((m, l) => (Math.abs(l - s.x) < Math.abs(m - s.x) ? l : m)), leaving = (a.left && s.x < home - .1) || (a.right && s.x > home + .1);
  if (a.up && (!leaving || Math.abs(s.x - home) < 1.25)) { const t = s.entities.filter((e) => !e.dead && ['taxi', 'sedan', 'truck'].includes(e.type) && e.z - s.dist > -5 && e.z - s.dist < 26 && Math.abs(e.x - home) > 2.9 && Math.abs(e.x - home) < 4.4).sort((x, y) => x.z - y.z)[0];
    const ahead = s.entities.some((e) => !e.dead && !['coin', 'nitro', 'repair'].includes(e.type) && Math.abs(e.x - home) < 1.5 && e.z - s.dist > 0 && (e.z - s.dist - 5) / Math.max(1, s.speed - e.v) < 1.5);
    if (t && !ahead) { const w = t.type === 'truck' ? 2.9 : 2.65, dx = t.x - Math.sign(t.x - home) * w - (s.x + s.vx * .1); a.left = dx < -.1; a.right = dx > .1; } }
  return a; }; });
let ff, cur = -1, T = 0; const end = spec === 'dry' ? 75 : Math.max(...wins.map((w) => w[1])), t00 = Date.now(); let n = 0;
const MENU = 3.2; let over = 0;
for (let f = 0; T < end; f++, T = f / FPS) {
  const st = await p.evaluate((c) => ({ d: driver(c), m: game.S.mode, dist: game.S.dist, nm: game.S.nearMisses, c: game.S.combo, hp: game.S.health, v: game.S.speed }), crashAt > 0 && T > +crashAt);
  if (st.m === 'menu' && T >= MENU) await p.keyboard.press('Enter');
  if (st.m === 'over') { over ||= T; if (T > over + 3.2) { await p.keyboard.press('Enter'); over = 0; } }
  for (const k in K) { const want = st.m === 'run' && !!st.d[k]; if (want !== held.has(k)) { await p.keyboard[want ? 'down' : 'up'](K[k]); want ? held.add(k) : held.delete(k); } }
  if (f % 30 === 0) marks.push([+T.toFixed(1), st.m, Math.round(st.dist), Math.round(st.v * 3.6), 'near ' + st.nm, 'x' + st.c, 'hp ' + st.hp]);
  const wi = wins.findIndex(([a, z]) => T >= a - 1e-6 && T < z - 1e-6);
  if (wi !== cur) { if (ff) { ff.stdin.end(); await new Promise((r) => ff.on('close', r)); ff = null; } cur = wi; if (wi >= 0) ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', path.join(out, `game_${String(wins[wi][0]).padStart(3, '0')}.mp4`)], { stdio: ['pipe', 'inherit', 'inherit'] }); }
  await p.evaluate(([d, r]) => (r ? game.frame(d) : game.update(d)), [1 / FPS, wi >= 0]);
  if (wi >= 0) { ff.stdin.write(await p.screenshot({ type: 'jpeg', quality: 95 })); n++; if (n % 60 === 0) console.log(n, 'frames', ((Date.now() - t00) / n / 1000).toFixed(2) + 's/f', 'T', T.toFixed(1)); }
}
if (ff) { ff.stdin.end(); await new Promise((r) => ff.on('close', r)); }
fs.writeFileSync(path.join(out, 'marks.json'), JSON.stringify(marks)); fs.writeFileSync(path.join(out, 'events.json'), JSON.stringify(await p.evaluate(() => game.log.filter((l) => l[1] !== 'E'))));
if (spec === 'dry') { const m = marks.map((x) => x.join(' ')); console.log(m.filter((_, i) => i % 3 === 0).join('\n')); }
else { const raw = Buffer.from(await p.evaluate((d) => game.sound(d), end), 'base64'); fs.writeFileSync(path.join(out, 'sound.raw'), raw); spawn('ffmpeg', ['-v', 'error', '-y', '-f', 's16le', '-ar', '44100', '-ac', '2', '-i', path.join(out, 'sound.raw'), path.join(out, 'sound.wav')]).on('close', () => fs.unlinkSync(path.join(out, 'sound.raw'))); }
await b.close(); console.log('done', ((Date.now() - t00) / 1000).toFixed(0) + 's');
