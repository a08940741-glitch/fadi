// Plays the built game in a real Chromium with real key presses (real-time loop, not the capture mode).
import { createRequire } from 'node:module'; import path from 'node:path'; import assert from 'node:assert/strict';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..'), url = 'file://' + root + '/dist/index.html';
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const p = await b.newPage({ viewport: { width: 960, height: 540 } }); const errors = [];
p.on('pageerror', (e) => errors.push(e.message)); p.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
const st = () => p.evaluate(() => ({ mode: game.S.mode, x: game.S.x, v: game.S.speed, d: game.S.dist, hp: game.S.health, score: game.S.score, cls: document.getElementById('ui').className }));
const ok = (n, c, extra = '') => { console.log((c ? 'PASS ' : 'FAIL ') + n + (extra ? '  (' + extra + ')' : '')); if (!c) process.exitCode = 1; };
const until = (f, ms = 25000) => p.waitForFunction(f, null, { timeout: ms }).then(() => true, () => false);
await p.goto(url + '?q=0&seed=5'); await p.waitForFunction('window.ready');
ok('opens on the start menu', (await st()).mode === 'menu' && await p.isVisible('#play'));
await p.click('#play'); ok('start button launches the race', (await st()).mode === 'run');
await p.keyboard.down('ArrowUp'); ok('Arrow Up accelerates', await until('game.S.speed > 12'));
let a = await st(); await p.keyboard.down('ArrowRight'); await until(`game.S.x > ${a.x + 1}`); await p.keyboard.up('ArrowRight'); let c = await st(); ok('Arrow Right moves right', c.x > a.x + .8, `x ${a.x.toFixed(1)} -> ${c.x.toFixed(1)}`);
await p.keyboard.down('ArrowLeft'); await until(`game.S.x < ${c.x - 1}`); await p.keyboard.up('ArrowLeft'); let d = await st(); ok('Arrow Left moves left', d.x < c.x - .8, `x ${c.x.toFixed(1)} -> ${d.x.toFixed(1)}`);
await until('game.S.speed > 25'); await p.keyboard.down('Space'); ok('Space fires nitro', await until('game.S.boosting')); await p.keyboard.up('Space');
await p.keyboard.up('ArrowUp'); const v = (await st()).v; await p.keyboard.down('ArrowDown'); ok('Arrow Down brakes', await until(`game.S.speed < ${v - 6}`)); await p.keyboard.up('ArrowDown');
ok('score and HUD update', (await st()).score > 0 && (await p.textContent('#dist')) !== '0.00');
await p.keyboard.press('KeyP'); const q1 = (await st()).d; await p.waitForTimeout(400); ok('P pauses', (await st()).mode === 'pause' && (await st()).d === q1); await p.keyboard.press('KeyP');
await p.evaluate(() => { game.S.health = 1; game.S.speed = 40; game.S.invuln = 0; game.sim.add('barrier', 0, game.S.dist + 30); const e = game.S.entities.at(-1); e.x = game.S.x; });
ok('crash ends the race and shows the result screen', await until("game.S.mode === 'over'") && await p.isVisible('#again'));
await p.waitForTimeout(150); await p.click('#again'); c = await st(); ok('replay button restarts cleanly', c.mode === 'run' && c.hp === 3 && c.d < 5);
const fps = {}; for (const q of [0, 1, 2]) { await p.goto(url + `?q=${q}&seed=5`); await p.waitForFunction('window.ready'); await p.keyboard.press('Enter'); await p.keyboard.down('ArrowUp'); await until('window.fps > 0', 20000); await p.waitForTimeout(1800); fps[q] = await p.evaluate('window.fps'); await p.keyboard.up('ArrowUp'); }
console.log('INFO  software rendering (no GPU, 4 CPU cores, 960x540), frames/s:', JSON.stringify({ low: fps[0], medium: fps[1], high: fps[2] }));
for (const [w, h] of [[390, 844], [844, 390], [1920, 1080]]) { await p.setViewportSize({ width: w, height: h }); await p.goto(url + '?q=0'); await p.waitForFunction('window.ready'); const o = await p.evaluate(() => { const r = document.getElementById('play').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && r.top >= 0; }); ok(`menu fits ${w}x${h}`, o); }
ok('no runtime errors', errors.length === 0, errors[0]?.slice(0, 200)); await b.close();
