import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { createSim, curveAt, hillAt, autopilot, MAX_SPEED } from './sim.js';
import { createWorld, radial } from './world.js';
import { initModels, playerCar, entityModel, brakeMat, headMat } from './models.js';
import { bend, uDist } from './bend.js';
import { createSound } from './audio.js';

const $ = (id) => document.getElementById(id), ui = $('ui'), q = new URLSearchParams(location.search);
const CAPTURE = q.has('capture');
const load = () => { try { return +localStorage.getItem('atlas-best') || 0; } catch { return 0; } };
const sim = createSim({ best: load(), seed: q.has('seed') ? +q.get('seed') : undefined }), S = sim.state;

await document.fonts.load('700 40px Alexandria'); await document.fonts.ready;
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: CAPTURE });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .92;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(58, 1, .1, 3600);
initModels(); const world = createWorld(scene), P = playerCar(); scene.add(P.car); P.car.add(world.head, world.head.target);
const pmrem = new THREE.PMREMGenerator(renderer);

// ---- post processing (only on machines that can afford it) ----
let quality = q.get('q') ? +q.get('q') : 2, composer;
function resize() {
  const w = innerWidth, h = innerHeight, pr = Math.min(devicePixelRatio, quality === 2 ? 1.75 : quality === 1 ? 1.15 : .75);
  renderer.setPixelRatio(pr); renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); renderer.shadowMap.enabled = quality > 0;
  composer?.dispose(); composer = null;
  if (quality === 2) {
    const rt = new THREE.WebGLRenderTarget(w * pr, h * pr, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt); composer.setPixelRatio(pr); composer.setSize(w, h);
    composer.addPass(new RenderPass(scene, cam)); composer.addPass(new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), .34, .55, .92)); composer.addPass(new OutputPass());
  }
}
addEventListener('resize', resize); resize();

// ---- particles ----
const N = 260, pg = new THREE.InstancedBufferGeometry(); { const p = new THREE.PlaneGeometry(1, 1); pg.index = p.index; pg.setAttribute('position', p.attributes.position); pg.setAttribute('uv', p.attributes.uv); }
const pA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4), pC = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); pg.setAttribute('pA', pA); pg.setAttribute('pC', pC);
const pts = new THREE.Mesh(pg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: radial() } }, vertexShader: 'attribute vec4 pA,pC; varying vec2 vu; varying vec4 vc; void main(){ vu=uv; vc=pC; vec4 m=modelViewMatrix*vec4(pA.xyz,1.); m.xy+=position.xy*pA.w; gl_Position=projectionMatrix*m; }', fragmentShader: 'uniform sampler2D t; varying vec2 vu; varying vec4 vc; void main(){ gl_FragColor=vec4(vc.rgb,vc.a*texture2D(t,vu).a); }' })); pts.frustumCulled = false; scene.add(pts);
const parts = Array.from({ length: N }, () => ({ life: 0 })); let pi = 0;
function puff(x, y, z, vx, vy, vz, size, grow, life, r, g, b, a) { Object.assign(parts[pi++ % N], { x, y, z, vx, vy, vz, size, grow, life, max: life, r, g, b, a }); }
// speed streaks
const sg = new THREE.BufferGeometry(), sN = 70, sp = new Float32Array(sN * 6), streak = Array.from({ length: sN }, (_, i) => ({ x: (i % 2 ? 1 : -1) * (8.5 + Math.random() * 9), y: .3 + Math.random() * 3.2, z: -Math.random() * 120 }));
sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); const sm = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0, depthWrite: false }); const streaks = new THREE.LineSegments(sg, sm); streaks.frustumCulled = false; scene.add(streaks);

// ---- input ----
const input = { left: false, right: false, up: false, down: false, nitro: false };
const KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'nitro' };
let snd, actx, muted = false, step = 0, nextNote = 0; const log = [];
function ensureAudio() { if (CAPTURE || snd) return; try { actx = new (window.AudioContext || window.webkitAudioContext)(); snd = createSound(actx); nextNote = actx.currentTime + .1; } catch { /* no audio device: the game still runs */ } }
const go = () => { ensureAudio(); actx?.resume(); sim.start(); clearEntities(); };
addEventListener('keydown', (e) => {
  if (e.code in KEYS) { input[KEYS[e.code]] = true; e.preventDefault(); }
  if (e.repeat) return;
  if ((e.code === 'Enter' || e.code === 'Space') && (S.mode === 'menu' || (S.mode === 'over' && e.code === 'Enter'))) { e.preventDefault(); go(); }
  if (e.code === 'KeyR' && S.mode !== 'menu') go();
  if (e.code === 'KeyP' || e.code === 'Escape') sim.pause();
  if (e.code === 'KeyM' && snd) { muted = !muted; snd.master.gain.value = muted ? 0 : .8; }
});
addEventListener('keyup', (e) => { if (e.code in KEYS) input[KEYS[e.code]] = false; });
addEventListener('blur', () => { for (const k in input) input[k] = false; if (S.mode === 'run' && !CAPTURE) sim.pause(); });
$('play').onclick = $('again').onclick = go; $('resume').onclick = () => sim.pause();
document.querySelectorAll('[data-k]').forEach((b) => { const k = b.dataset.k; b.onpointerdown = (e) => { e.preventDefault(); input[k] = true; }; b.onpointerup = b.onpointerleave = b.onpointercancel = () => { input[k] = false; }; });

// ---- entities ----
const pool = {}, live = new Map();
function clearEntities() { for (const [, o] of live) release(o); live.clear(); }
function release(o) { o.g.visible = false; (pool[o.key] ??= []).push(o); }
function syncEntities(dt) {
  const seen = new Set();
  for (const e of S.entities) {
    seen.add(e.id); let o = live.get(e.id);
    if (!o) { const key = e.type + (['taxi', 'sedan', 'truck'].includes(e.type) ? e.variant : ''); o = pool[key]?.pop() ?? { key, g: entityModel(e.type, e.variant) }; if (!o.g.parent) scene.add(o.g); o.g.visible = true; o.g.rotation.set(0, 0, 0); live.set(e.id, o); }
    const g = o.g; g.position.set(e.x, 0, -(e.z - S.dist)); if (e.steer !== undefined) g.rotation.y = -THREE.MathUtils.clamp(e.steer * .05, -.12, .12);
    if (g.userData.spin) { g.userData.spin.rotation.y = S.t * 3 + e.z; g.userData.spin.position.y = 1 + Math.sin(S.t * 3 + e.z * .3) * .1; }
    if (g.userData.blink) g.userData.blink.visible = (S.t * 2.4) % 1 < .55;
    if (e.dead && e.hit) { const s = Math.sign(e.x - S.x || 1), k = e.spin; g.position.x += s * k * 7; g.position.y = Math.max(0, k * 5 - k * k * 6); g.position.z -= k * 12; g.rotation.set(k * 2, s * k * 4, s * k * 3); }
  }
  for (const [id, o] of live) if (!seen.has(id)) { release(o); live.delete(id); }
}

// ---- HUD ----
const cache = {}; const set = (id, v) => { if (cache[id] !== v) { cache[id] = v; $(id).textContent = v; } };
function pop(t, small, color) { const d = document.createElement('div'); d.className = 'pop'; d.innerHTML = `${t}${small ? `<small>${small}</small>` : ''}`; if (color) d.style.color = color; $('pops').replaceChildren(d); if (CAPTURE) { d.style.setProperty('--ps', 'paused'); d._t = 0; } else setTimeout(() => d.remove(), 1100); }
function hud(dt) {
  if (ui.dataset.m !== S.mode) { ui.dataset.m = S.mode; ui.className = S.mode; if (S.mode === 'over') { set('oScore', Math.floor(S.score).toLocaleString('en')); set('oBest', S.newBest ? 'رقم قياسي جديد' : `أحسن نتيجة: ${S.best.toLocaleString('en')}`); set('oDist', (S.dist / 1000).toFixed(2)); set('oTop', Math.round(S.topSpeed * 3.6)); set('oNear', S.nearMisses); set('oCoin', S.coins); if (!CAPTURE) $('again').focus(); } }
  set('score', Math.floor(S.score).toLocaleString('en')); set('dist', (S.dist / 1000).toFixed(2)); set('speed', Math.round(S.speed * 3.6));
  $('arc').setAttribute('stroke-dasharray', `${Math.min(100, (S.speed / 90) * 100)} 200`); $('arc').setAttribute('stroke', S.boosting ? '#6fd8ff' : S.speed > MAX_SPEED * .85 ? '#ffd24a' : '#fff');
  $('nitro').style.setProperty('--n', S.nitro * 100 + '%'); [...$('hearts').children].forEach((h, i) => h.style.setProperty('--f', Math.max(0, Math.min(1, S.health - i)) * 100 + '%')); ui.classList.toggle('low', S.health <= 1);
  $('combo').classList.toggle('on', S.combo > 1); set('comboN', '×' + S.combo); $('combo').style.setProperty('--c', (S.comboT / 4) * 100 + '%'); $('flash').style.opacity = S.hitT / .6;
  if (CAPTURE) for (const d of $('pops').children) { d._t += dt; for (const a of d.getAnimations()) a.currentTime = d._t * 1000; if (d._t > 1.05) d.remove(); }
}

// ---- frame ----
let heading = 0, camX = 0, camY = 0, shake = 0, roll = 0, pitch = 0, prevV = 0, fov = 58, time = 0, envAt = -1, orbit = 0;
function update(dt) {
  time += dt; sim.step(dt, input);
  for (const e of sim.drainEvents()) {
    if (CAPTURE) log.push([time, e.type]); else if (snd) snd.play(e.type, actx.currentTime + .005);
    if (e.type === 'near') pop(`+${e.pts}`, 'مرور قريب', '#ffd24a'); if (e.type === 'stage') pop(`المرحلة ${e.stage}`); if (e.type === 'nitro') { shake = Math.max(shake, .25); }
    if (e.type === 'start') { pop('انطلق!'); heading = 0; }
    if (e.type === 'over') { try { localStorage.setItem('atlas-best', S.best); } catch { } }
    if (e.type === 'crash') { shake = 1; for (let i = 0; i < 46; i++) { const a = Math.random() * 6.28, v = 3 + Math.random() * 9; puff(S.x + (e.x - S.x) * .4, .7, -2.4, Math.cos(a) * v, 1 + Math.random() * 6, Math.sin(a) * v, .1 + Math.random() * .14, 0, .5 + Math.random() * .4, 4, 2.0, .5, 1); if (i < 18) puff(S.x, .7, -2, Math.cos(a) * 3, 1 + Math.random() * 2, Math.sin(a) * 3, .9, 3.5, 1.1, .32, .3, .3, .5); } }
  }
  const run = S.mode === 'run', v = S.speed;
  if (CAPTURE) log.push([time, 'E', +v.toFixed(2), S.boosting ? 1 : 0, run ? 1 : 0]); else if (snd) { snd.engine(actx.currentTime, v, S.boosting, run); while (nextNote < actx.currentTime + .15) { if (run) snd.music(nextNote, step++); nextNote += snd.STEP; } }
  const c = curveAt(S.dist), h = hillAt(S.dist); if (run) heading += c * v * dt * .0021;
  world.update(S, dt, c * .00062, h * .00016, heading);

  // car body language
  const acc = (v - prevV) / Math.max(dt, 1e-3); prevV = v; const steer = S.yaw;
  roll += ((-S.vx * .0062 - c * (v / 64) ** 2 * .03) - roll) * Math.min(1, dt * 8); pitch += (THREE.MathUtils.clamp(acc * .0016, -.045, .03) - pitch) * Math.min(1, dt * 7);
  P.car.position.set(S.x, 0, 0); P.car.rotation.y = -steer * 1.0; P.body.rotation.set(pitch, 0, roll); P.body.position.y = Math.sin(time * 38) * .003 * (v / 40) + (S.offroad ? Math.sin(time * 61) * .025 : 0);
  P.wheels.forEach(({ piv, w }, i) => { w.rotation.x -= (v * dt) / .355; if (i < 2) piv.rotation.y = -steer * 1.9; });
  brakeMat.emissiveIntensity = S.braking && run ? 9 : 2.4 + world.palette.night * 1.4; P.flames.forEach((f) => { f.visible = S.boosting; f.scale.set(1, 1, .7 + Math.random() * .6); }); P.car.visible = !(S.invuln > 0 && S.invuln < 1.3 && (time * 12) % 1 < .3 && run);
  syncEntities(dt);

  // dust & smoke
  if (run && v > 8) { const off = S.offroad; const n = off ? 3 : S.braking && v > 20 ? 2 : Math.abs(S.vx) > 7 && Math.random() < .5 ? 1 : 0; for (let i = 0; i < n; i++) for (const s of [-1, 1]) puff(S.x + s * .85, .15, 1.6, (Math.random() - .5) * 2, .6 + Math.random(), v * .55, .5, off ? 3.6 : 2.4, .7, off ? .72 : .75, off ? .45 : .73, off ? .3 : .72, off ? .5 : .16); }
  parts.forEach((p, i) => { if (p.life > 0) { p.life -= dt; p.x += p.vx * dt; p.y = Math.max(.05, p.y + p.vy * dt); p.z += p.vz * dt; if (p.grow === 0) p.vy -= 12 * dt; p.size += p.grow * dt; const k = Math.max(0, p.life / p.max); pA.setXYZW(i, p.x, p.y, p.z, p.size); pC.setXYZW(i, p.r, p.g, p.b, p.a * k); } else pA.setXYZW(i, 0, -99, 0, 0); }); pA.needsUpdate = pC.needsUpdate = true;
  sm.opacity += ((S.boosting && run ? .3 : 0) - sm.opacity) * Math.min(1, dt * 5); streak.forEach((k, i) => { k.z += v * dt * 1.5; if (k.z > 8) { k.z = -110 - Math.random() * 20; } const L = v * .06; sp.set([k.x, k.y, k.z, k.x, k.y, k.z - L], i * 6); }); sg.attributes.position.needsUpdate = true;

  // camera
  shake = Math.max(0, shake - dt * 1.7);
  if (S.mode === 'menu') { orbit += dt; const a = .62 + Math.sin(orbit * .18) * .3; cam.position.set(S.x + Math.sin(a) * 7.4, 1.4 + Math.sin(orbit * .21) * .15, Math.cos(a) * 7.4); cam.fov = 42; cam.updateProjectionMatrix(); cam.lookAt(S.x + 1.75, 1.0, 0); camX = S.x; }
  else {
    camX += (S.x * .8 - camX) * Math.min(1, dt * 6); camY += ((S.boosting ? .35 : 0) - camY) * Math.min(1, dt * 3); const sh = shake * shake * .35 + (S.boosting ? .012 : 0);
    fov += ((56 + (v / 86) ** 2 * 24) - fov) * Math.min(1, dt * 3.5); cam.fov = fov; cam.updateProjectionMatrix();
    cam.position.set(camX + (Math.random() - .5) * sh, 2.35 - camY * .5 + (Math.random() - .5) * sh, 6.35 + camY * 2); cam.lookAt(camX * .92 + S.vx * .03 + c * 1.8, 1.25, -14); cam.rotateZ(-S.vx * .0022 - c * (v / 64) ** 2 * .022);
  }
  const ek = Math.floor(S.dist / 300); if (ek !== envAt) { envAt = ek; const old = scene.environment; scene.environment = pmrem.fromScene(world.envScene, 0, 1, 5000).texture; scene.environmentIntensity = .8 - world.palette.night * .3; old?.dispose(); }
  hud(dt);
}
const render = () => (composer ? composer.render() : renderer.render(scene, cam));

// ---- loops ----
if (CAPTURE) {
  window.game = { S, sim, input, log, update, render, autopilot, frame: (dt) => { update(dt); render(); }, resize,
    sound: async (dur) => { const sr = 44100, o = new OfflineAudioContext(2, Math.ceil(dur * sr), sr), s = createSound(o); let k = 0; for (let t = 0; t < dur; t += s.STEP) { const e = log.filter((l) => l[1] === 'E' && l[0] <= t).pop(); if (e && e[4] && !q.has('nomusic')) s.music(t, k++); } for (const l of log) if (l[0] < dur) l[1] === 'E' ? s.engine(l[0], l[2], l[3], l[4]) : s.play(l[1], l[0]); const b = await o.startRendering(), n = b.length, out = new Int16Array(n * 2); for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) out[i * 2 + c] = Math.max(-1, Math.min(1, d[i])) * 32767; } const u = new Uint8Array(out.buffer); let r = ''; for (let i = 0; i < u.length; i += 32768) r += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(r); } };
  update(1 / 60); render(); window.ready = true;
} else {
  let last = performance.now(), acc = 0, frames = 0, t0 = last, cool = 0;
  const loop = (now) => {
    const dt = Math.min(.05, (now - last) / 1000); last = now; update(dt); render(); frames++;
    if (now - t0 > 1500) { const fps = (frames * 1000) / (now - t0); window.fps = Math.round(fps); if (!q.has('q') && fps < 42 && quality > 0 && document.visibilityState === 'visible' && ++cool > 1) { quality--; cool = 0; resize(); } frames = 0; t0 = now; }
    requestAnimationFrame(loop);
  };
  window.game = { S, sim, get quality() { return quality; } }; requestAnimationFrame(loop); window.ready = true;
}
