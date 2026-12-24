import * as THREE from 'three';
import { bend } from './bend.js';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// ---- geometry helpers ------------------------------------------------------
// Loft of super-ellipse sections. station = [z, halfWidth, yBottom, yTop, exponent]
export function loft(st, seg = 28, sub = 5) {
  const S = [];
  const cr = (a, b, c, d, t) => 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  for (let i = 0; i < st.length - 1; i++) for (let k = 0; k < sub; k++) {
    const A = st[Math.max(0, i - 1)], B = st[i], C = st[i + 1], D = st[Math.min(st.length - 1, i + 2)], t = k / sub;
    S.push(B.map((_, j) => (j === 0 ? B[0] + (C[0] - B[0]) * t : cr(A[j], B[j], C[j], D[j], t))));
  }
  S.push(st[st.length - 1]);
  const pos = [], idx = [];
  for (const [z, w, y0, y1, e] of S) for (let j = 0; j < seg; j++) {
    const a = (j / seg) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
    pos.push(w * Math.sign(c) * Math.abs(c) ** e, (y0 + y1) / 2 + ((y1 - y0) / 2) * Math.sign(s) * Math.abs(s) ** e, z);
  }
  for (let i = 0; i < S.length - 1; i++) for (let j = 0; j < seg; j++) {
    const a = i * seg + j, b = i * seg + ((j + 1) % seg), c = a + seg, d = b + seg; idx.push(a, b, c, b, d, c);
  }
  for (const [i, flip] of [[0, 1], [S.length - 1, 0]]) { // flat caps with their own vertices (hard edge)
    const base = pos.length / 3; const z = S[i][0], y = (S[i][2] + S[i][3]) / 2;
    pos.push(0, y, z); for (let j = 0; j < seg; j++) pos.push(...pos.slice((i * seg + j) * 3, (i * seg + j) * 3 + 3));
    for (let j = 0; j < seg; j++) { const p = base + 1 + j, q = base + 1 + ((j + 1) % seg); flip ? idx.push(base, q, p) : idx.push(base, p, q); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return g;
}
const tf = (g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { g.rotateX(rx); g.rotateY(ry); g.rotateZ(rz); g.translate(x, y, z); return g; };
const box = (w, h, d, x, y, z, r = 0.03) => tf(new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.1, h / 2.1, d / 2.1)), x, y, z);
const cyl = (r, l, x, y, z, seg = 20, r2 = r) => tf(new THREE.CylinderGeometry(r, r2, l, seg), x, y, z, 0, 0, Math.PI / 2);
const merge = (arr) => mergeGeometries(arr.map((g) => { const n = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(n.attributes)) if (k !== 'position' && k !== 'normal') n.deleteAttribute(k); return n; }));

export const M = {
  paint: (c, rough = 0.32) => bend(new THREE.MeshPhysicalMaterial({ color: c, metalness: 0.55, roughness: rough, clearcoat: 1, clearcoatRoughness: 0.06, envMapIntensity: 1.25 })),
  flat: (c, rough = 0.7, metal = 0) => bend(new THREE.MeshStandardMaterial({ color: c, roughness: rough, metalness: metal })),
  glow: (c, i = 3) => bend(new THREE.MeshStandardMaterial({ color: 0x000000, emissive: c, emissiveIntensity: i, roughness: 0.4 })),
};
const glass = bend(new THREE.MeshPhysicalMaterial({ color: 0x05070a, metalness: 0.2, roughness: 0.06, clearcoat: 1, envMapIntensity: 1.8 }));
const black = M.flat(0x0b0c0e, 0.55, 0.2), rubber = M.flat(0x101113, 0.92), alloy = M.flat(0xb9bec6, 0.28, 0.95), chrome = M.flat(0xdfe3e8, 0.15, 1);
const add = (grp, geo, mat, cast = true) => { const m = new THREE.Mesh(geo, mat); m.castShadow = cast; m.receiveShadow = false; m.frustumCulled = false; grp.add(m); return m; };

function wheel(r = 0.35, w = 0.27, side = 1) {
  const g = new THREE.Group();
  add(g, merge([cyl(r, w, 0, 0, 0, 30), tf(new THREE.TorusGeometry(r - 0.035, 0.045, 8, 30), side * w * 0.42, 0, 0, 0, Math.PI / 2)]), rubber);
  const sp = [tf(new THREE.TorusGeometry(r * 0.72, 0.022, 8, 30), side * w * 0.52, 0, 0, 0, Math.PI / 2), cyl(0.06, 0.05, side * w * 0.5, 0, 0)];
  for (let i = 0; i < 5; i++) for (const o of [-0.13, 0.13]) { const b = box(0.03, r * 0.7, 0.045, 0, r * 0.37, 0, 0.01); b.rotateX((i / 5) * Math.PI * 2 + o); b.translate(side * w * 0.5, 0, 0); sp.push(b); }
  add(g, merge(sp), alloy, false);
  add(g, cyl(r * 0.6, 0.02, side * w * 0.36, 0, 0, 20), black, false);
  return g;
}

export const brakeMat = M.glow(0xff1a12, 2.2);
export const headMat = M.glow(0xfff1d6, 3.0);
export function playerCar(color = 0xff4a1c) {
  const car = new THREE.Group(), body = new THREE.Group(); car.add(body);
  const paint = M.paint(color);
  add(body, loft([[-2.24, .62, .30, .47, .6], [-2.08, .84, .22, .56, .5], [-1.7, .93, .17, .68, .42], [-1.3, .955, .16, .755, .4], [-.8, .93, .16, .77, .42],
    [0, .915, .16, .80, .42], [.7, .94, .16, .87, .4], [1.35, .995, .17, .93, .38], [1.8, .99, .22, .93, .4], [2.1, .95, .36, .89, .42], [2.2, .9, .4, .84, .45]]), paint);
  // canopy: black glass with a body-colour roof and haunches
  add(body, loft([[-1.02, .62, .66, .74, .7], [-.62, .69, .7, .93, .62], [-.15, .70, .7, 1.12, .56], [.3, .69, .7, 1.175, .55], [.8, .66, .72, 1.12, .58], [1.3, .60, .76, 1.0, .65], [1.72, .5, .8, .93, .8]]), glass);
  add(body, loft([[-.12, .52, 1.04, 1.145, .62], [.1, .56, 1.08, 1.187, .6], [.4, .555, 1.08, 1.187, .6], [.72, .5, 1.05, 1.155, .62]]), paint);
  add(body, merge([-1, 1].flatMap((s) => [loft([[.55, .03, .84, .9, .8], [.95, .05, .86, 1.03, .8], [1.4, .055, .86, 1.0, .8], [1.85, .03, .86, .94, .8]]).translate(s * .60, 0, 0)])), paint);
  for (let i = 0; i < 4; i++) add(body, box(.72 - i * .07, .016, .05, 0, 1.055 - i * .042, 1.08 + i * .155, .006), black, false);
  // arches, sills, splitter, diffuser
  const arches = [];
  for (const s of [-1, 1]) for (const z of [-1.36, 1.36]) arches.push(tf(new THREE.TorusGeometry(.385, .05, 8, 22, Math.PI), s * .955, .36, z, 0, Math.PI / 2), cyl(.375, .3, s * .84, .36, z, 24));
  add(body, merge([...arches, box(.1, .12, 1.95, -.93, .2, 0), box(.1, .12, 1.95, .93, .2, 0), box(1.75, .05, .3, 0, .17, -2.12), box(1.1, .16, .12, 0, .31, 2.15), box(1.62, .24, .06, 0, .66, 2.19, .05),
    ...[-2, -1, 0, 1, 2].map((i) => box(.022, .12, .3, i * .22, .25, 2.08, .008)), box(.36, .16, .05, -.64, .42, -2.17), box(.36, .16, .05, .64, .42, -2.17), box(.7, .12, .05, 0, .36, -2.24)]), black);
  // wing
  add(body, merge([box(1.72, .035, .3, 0, 1.13, 2.02, .015), box(.03, .2, .34, -.87, 1.1, 2.02, .012), box(.03, .2, .34, .87, 1.1, 2.02, .012)]), paint);
  add(body, merge([box(.04, .26, .16, -.42, 1.0, 2.0, .01), box(.04, .26, .16, .42, 1.0, 2.0, .01)]), black);
  // lights
  const bar = add(body, merge([box(1.56, .035, .04, 0, .735, 2.215, .012), box(.32, .07, .04, -.63, .68, 2.215, .02), box(.32, .07, .04, .63, .68, 2.215, .02)]), brakeMat, false);
  add(body, merge([box(.3, .05, .06, -.66, .6, -2.02, .02), box(.3, .05, .06, .66, .6, -2.02, .02)].map((g) => g)), headMat, false);
  // exhausts and plate
  add(body, merge([-.3, -.16, .16, .3].map((x) => tf(new THREE.TorusGeometry(.052, .014, 8, 18), x, .43, 2.24))), chrome, false);
  const pl = add(body, new THREE.PlaneGeometry(.52, .115), bend(new THREE.MeshStandardMaterial({ map: plateTexture('أ م', 'ATLAS'), roughness: .5 })), false); pl.position.set(0, .6, 2.232);
  add(body, merge([box(.2, .1, .14, -1.0, .87, -.55, .04), box(.2, .1, .14, 1.0, .87, -.55, .04)]), paint);
  const flames = [-.23, .23].map((x) => { const f = new THREE.Mesh(new THREE.ConeGeometry(.1, 1, 14, 1, true).rotateX(Math.PI / 2).translate(0, 0, .5), bend(new THREE.MeshBasicMaterial({ color: 0x59b8ff, transparent: true, opacity: .85, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }))); f.position.set(x, .43, 2.22); f.visible = false; body.add(f); return f; });
  const wheels = [[-.86, -1.36], [.86, -1.36], [-.86, 1.36], [.86, 1.36]].map(([x, z]) => { const piv = new THREE.Group(); const w = wheel(.355, .27, Math.sign(x)); piv.position.set(x, .355, z); piv.add(w); car.add(piv); return { piv, w }; });
  return { car, body, wheels, bar, flames, paint };
}

function plateTexture(a, b) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 112; const x = c.getContext('2d');
  x.fillStyle = '#f3f3ee'; x.fillRect(0, 0, 512, 112); x.strokeStyle = '#111'; x.lineWidth = 6; x.strokeRect(5, 5, 502, 102);
  x.fillStyle = '#111'; x.font = '700 72px Alexandria, sans-serif'; x.textBaseline = 'middle'; x.textAlign = 'center'; x.fillText(b, 190, 60); x.fillText(a, 420, 54); x.fillRect(340, 8, 4, 96);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

const tail = M.glow(0xe0140c, 1.4);
function basicCar({ color, roofRack, taxi, boxy = .36, h = 1.45, w = .88, l = 2.2 }) {
  const g = new THREE.Group(), p = M.paint(color, .42);
  add(g, loft([[-l, w * .8, .34, .62, .5], [-l + .2, w * .95, .24, .72, .4], [-l + .9, w, .2, .86, boxy], [0, w, .19, .9, boxy], [l - .7, w, .2, .93, boxy], [l - .15, w * .97, .26, .9, .4], [l, w * .9, .34, .82, .45]]), p);
  add(g, loft([[-l + 1.0, w * .8, .8, .88, .6], [-l + 1.55, w * .82, .8, h - .06, .4], [0, w * .82, .8, h, .36], [l - 1.0, w * .8, .8, h - .05, .4], [l - .45, w * .74, .82, .95, .6]]), glass);
  add(g, loft([[-l + 1.5, w * .7, h - .12, h - .01, .45], [-.1, w * .78, h - .1, h + .035, .4], [l - .95, w * .7, h - .13, h - .01, .45]]), p);
  add(g, merge([box(w * 1.9, .16, .1, 0, .33, l, .04), box(w * 1.9, .16, .1, 0, .33, -l, .04)]), black);
  add(g, merge([box(.26, .13, .05, -w * .72, .7, l - .02, .03), box(.26, .13, .05, w * .72, .7, l - .02, .03)]), tail, false);
  const pl = add(g, new THREE.PlaneGeometry(.46, .1), white, false); pl.position.set(0, .55, l + .045);
  if (roofRack) add(g, merge([box(1.15, .05, 1.3, 0, h + .1, 0), box(.6, .28, .5, -.2, h + .26, .2, .05), box(.5, .2, .7, .28, h + .22, -.2, .05)]), M.flat(0x8b5a2b));
  if (taxi) { const s = add(g, new RoundedBoxGeometry(.62, .2, .2, 2, .04), taxiMat); s.position.set(0, h + .13, -.1); }
  for (const [x, z] of [[-w * .93, -l + .85], [w * .93, -l + .85], [-w * .93, l - .8], [w * .93, l - .8]]) { const wh = wheel(.32, .22, Math.sign(x)); wh.position.set(x, .32, z); g.add(wh); }
  return g;
}
const white = M.flat(0xe9e9e2, .6);
let taxiMat;
function initTaxi() {
  const c = document.createElement('canvas'); c.width = 256; c.height = 84; const x = c.getContext('2d');
  x.fillStyle = '#fff4c8'; x.fillRect(0, 0, 256, 84); x.fillStyle = '#111'; x.font = '800 56px Alexandria, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('TAXI', 128, 46);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  taxiMat = bend(new THREE.MeshStandardMaterial({ map: t, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: .7 }));
}
function truck(color) {
  const g = new THREE.Group(); const p = M.paint(color, .5);
  add(g, loft([[-4.2, 1.05, .5, 2.2, .3], [-4.05, 1.14, .42, 2.55, .24], [-2.7, 1.16, .42, 2.7, .22], [-2.6, 1.12, .5, 2.6, .24]]), p);
  add(g, box(2.36, 2.35, 6.4, 0, 2.05, 1.0, .06), M.flat(0xd8c7a0, .75));
  // painted cargo panels, as on Moroccan lorries
  const cols = [0x0f6b57, 0xc8452c, 0xe0a526], parts = cols.map(() => []);
  for (let i = 0; i < 6; i++) parts[i % 3].push(box(.34, 1.5, .03, -.93 + i * .372, 2.2, 4.215, .01));
  parts.forEach((a, i) => add(g, merge(a), M.flat(cols[i], .7), false));
  for (let k = 0; k < 2; k++) for (let i = 0; i < 8; i++) { }
  add(g, merge([box(2.4, .12, .06, 0, 3.12, 4.22, .01), box(2.4, .12, .06, 0, 1.36, 4.22, .01), box(2.3, .3, .14, 0, .72, 4.15), box(.9, .5, 7, -.7, .75, .7), box(.9, .5, 7, .7, .75, .7)]), black);
  add(g, merge([box(.3, .16, .05, -.95, .92, 4.24, .03), box(.3, .16, .05, .95, .92, 4.24, .03)]), tail, false);
  for (const z of [-3.3, 1.9, 3.1]) for (const s of [-1, 1]) { const w = wheel(.5, .34, s); w.position.set(s * 1.0, .5, z); g.add(w); }
  return g;
}
function barrier() {
  const g = new THREE.Group(), a = [], b = [];
  for (let i = 0; i < 8; i++) (i % 2 ? a : b).push(tf(new THREE.BoxGeometry(.36, .34, .07), -1.26 + i * .36, .95, .1), tf(new THREE.BoxGeometry(.36, .26, .07), -1.26 + i * .36, .5, .1));
  add(g, merge(a), M.flat(0xf4f4f0, .5)); add(g, merge(b), M.flat(0xe5341f, .5));
  add(g, merge([box(.08, 1.1, .08, -1.2, .55, 0), box(.08, 1.1, .08, 1.2, .55, 0), box(.1, .08, .9, -1.2, .05, 0), box(.1, .08, .9, 1.2, .05, 0)]), black);
  const l = add(g, merge([tf(new THREE.SphereGeometry(.12, 12, 10), -1.1, 1.25, 0), tf(new THREE.SphereGeometry(.12, 12, 10), 1.1, 1.25, 0)]), M.glow(0xffa21a, 5), false); g.userData.blink = l;
  return g;
}
function cones() {
  const g = new THREE.Group(), o = [], w = [];
  for (const [x, z] of [[-.9, 0], [0, .2], [.9, -.05]]) { o.push(tf(new THREE.ConeGeometry(.2, .72, 16), x, .4, z), box(.5, .05, .5, x, .03, z)); w.push(tf(new THREE.CylinderGeometry(.095, .135, .16, 16), x, .45, z)); }
  add(g, merge(o), M.flat(0xff5a14, .55)); add(g, merge(w), M.flat(0xffffff, .4)); return g;
}
let coinMat;
function coin() {
  const g = new THREE.Group(), r = new THREE.Group(); g.add(r); g.userData.spin = r;
  add(r, merge([tf(new THREE.TorusGeometry(.46, .07, 10, 30), 0, 0, 0), tf(new THREE.CylinderGeometry(.44, .44, .07, 30), 0, 0, 0, Math.PI / 2)]), coinMat, true);
  const st = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? .12 : .29; st[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); }
  add(r, new THREE.ExtrudeGeometry(st, { depth: .12, bevelEnabled: false }).rotateZ(Math.PI).translate(0, 0, -.06), M.flat(0xb87a10, .35, .8), false);
  r.position.y = 1.0; return g;
}
function canister(color) {
  const g = new THREE.Group(), r = new THREE.Group(); g.add(r); g.userData.spin = r;
  add(r, merge([tf(new THREE.CylinderGeometry(.26, .26, .75, 22), 0, 0, 0), tf(new THREE.SphereGeometry(.26, 20, 10), 0, .37, 0), tf(new THREE.CylinderGeometry(.07, .07, .22, 12), 0, .68, 0)]), M.paint(color, .25));
  add(r, tf(new THREE.TorusGeometry(.62, .03, 8, 40), 0, 0, 0), M.glow(color, 3), false);
  r.position.y = 1.05; r.rotation.z = .25; return g;
}
export function initModels() { initTaxi(); coinMat = bend(new THREE.MeshStandardMaterial({ color: 0xffc53a, metalness: .95, roughness: .22, emissive: 0x7a4a00, emissiveIntensity: .55 })); }
const SEDAN = [0xe8e6df, 0x24507a, 0x1c1e22, 0x6e7f5a, 0xb8bcc2];
export function entityModel(type, v) {
  switch (type) {
    case 'taxi': return basicCar({ color: v % 2 ? 0xc21a1c : 0xd8231f, taxi: true, l: 1.95, h: 1.5, roofRack: false });
    case 'sedan': return basicCar({ color: SEDAN[v], l: 2.25, h: 1.42, w: .92, roofRack: v === 0 });
    case 'truck': return truck([0x1d6fa5, 0xc23b22, 0x2c7a4b, 0xe09a1a, 0x384a9a][v]);
    case 'barrier': return barrier();
    case 'cones': return cones();
    case 'coin': return coin();
    case 'nitro': return canister(0x1f9bff);
    case 'repair': return canister(0x25c26b);
  }
}

// ---- scenery ----------------------------------------------------------------
const vc = (g, c, jitter = 0) => { const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const j = 1 + (Math.random() - .5) * jitter; a[i * 3] = k.r * j; a[i * 3 + 1] = k.g * j; a[i * 3 + 2] = k.b * j; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; };
const mergeC = (arr) => mergeGeometries(arr.map((g) => { const n = g.index ? g.toNonIndexed() : g; n.deleteAttribute('uv'); return n; }));
export const sceneryMat = () => bend(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .88, side: THREE.DoubleSide }));
export function palmGeo() {
  const parts = []; let x = 0;
  for (let i = 0; i < 9; i++) { parts.push(vc(tf(new THREE.CylinderGeometry(.17 - i * .006, .23 - i * .008, .82, 8), x, .4 + i * .78, 0), i % 2 ? 0x6b4a2e : 0x7c5836, .2)); x += .02 * i; }
  const top = 7.3;
  for (let i = 0; i < 15; i++) {
    const L = 3.1, seg = 7, g = new THREE.PlaneGeometry(.75, L, 4, seg), p = g.attributes.position;
    for (let k = 0; k < p.count; k++) { const u = (p.getY(k) + L / 2) / L, w = Math.sin(Math.min(1, u * 1.08 + .05) * Math.PI) ** .6; const px = p.getX(k) * w; p.setXYZ(k, px, u * L * .33 - u * u * 2.1 - Math.abs(px) * .75, u * L * .92); }
    g.rotateX(-(i % 3) * .3 + .12); g.rotateY((i / 15) * Math.PI * 2 + (i % 3) * .2); g.translate(x, top, 0); g.computeVertexNormals(); parts.push(vc(g, i % 3 ? 0x3f6b2c : 0x57803a, .35));
  }
  return mergeC(parts);
}
export function arganGeo() {
  const parts = [vc(tf(new THREE.CylinderGeometry(.16, .28, 1.7, 7), 0, .8, 0, 0, 0, .12), 0x6a4c33, .2)];
  for (const [x, y, z, r] of [[0, 2.6, 0, 1.35], [1, 2.3, .3, 1], [-1, 2.35, -.2, 1.05], [.2, 2.4, 1, .95], [-.2, 2.5, -1, .95]]) { const g = mergeVertices(new THREE.IcosahedronGeometry(r, 3).deleteAttribute('uv').deleteAttribute('normal')), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const n = 1 + .16 * Math.sin(p.getX(i) * 7.1 + p.getY(i) * 5.3 + p.getZ(i) * 6.7) + .07 * Math.sin(p.getX(i) * 17 + p.getZ(i) * 15 + p.getY(i) * 13); p.setXYZ(i, p.getX(i) * n, p.getY(i) * n * .72, p.getZ(i) * n); } g.computeVertexNormals(); g.translate(x, y, z); parts.push(vc(g, 0x5d7040, .3)); }
  return mergeC(parts);
}
export function rockGeo() { const g = new THREE.IcosahedronGeometry(1, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const n = 1 + .22 * Math.sin(p.getX(i) * 3.1 + 1) * Math.cos(p.getZ(i) * 4.1) + .08 * Math.sin(p.getY(i) * 9); p.setXYZ(i, p.getX(i) * n * 1.3, p.getY(i) * n * .7, p.getZ(i) * n); } const q = g.toNonIndexed(); q.computeVertexNormals(); return vc(q, 0x9c5a3c, .15); }
export function kasbahGeo() { // mud-brick tower house
  const C = 0xb8714a, D = 0x3a1f14, parts = [], tower = (x, z, w, h) => {
    const g = new THREE.CylinderGeometry(w * .62, w * .74, h, 4, 1).toNonIndexed(); g.rotateY(Math.PI / 4); g.translate(x, h / 2, z); g.computeVertexNormals(); parts.push(vc(g, C, .1));
    for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const m = new THREE.ConeGeometry(w * .1, w * .34, 4).toNonIndexed(); m.translate(x + sx * w * .38, h + w * .14, z + sz * w * .38); parts.push(vc(m, 0xc98660, .1)); }
    for (let k = 0; k < 3; k++) for (const f of [-1, 1]) parts.push(vc(new THREE.BoxGeometry(w * .1, w * .2, .08).toNonIndexed().translate(x + (k - 1) * w * .24, h * .76, z + f * w * .47), D)); };
  tower(-4, 0, 4, 9); tower(4.5, .5, 4.2, 10.5); tower(0, -4, 3.6, 7.5);
  parts.push(vc(new THREE.BoxGeometry(9, 5.4, 6).toNonIndexed().translate(0, 2.7, -1), C, .1), vc(new THREE.BoxGeometry(1.5, 2.6, .1).toNonIndexed().translate(0, 1.3, 2.05), D), vc(new THREE.BoxGeometry(9.2, .3, 6.2).toNonIndexed().translate(0, 4.4, -1), 0xa35f3b));
  return mergeC(parts);
}
export function milestoneGeo() { const a = new THREE.CapsuleGeometry(.24, .62, 6, 16); a.scale(1, 1, .6); a.translate(0, .48, 0); const b = new THREE.SphereGeometry(.255, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2); b.scale(1, 1.02, .62); b.translate(0, .79, 0); return mergeC([vc(a, 0xf3f0e6), vc(b, 0xd9a514)]); }
export function railGeo(L) { const parts = [vc(new THREE.BoxGeometry(.05, .3, L).toNonIndexed().translate(0, .62, 0), 0xb9bdc2), vc(new THREE.BoxGeometry(.09, .07, L).toNonIndexed().translate(0, .7, 0), 0xd5d8dc), vc(new THREE.BoxGeometry(.09, .07, L).toNonIndexed().translate(0, .54, 0), 0xd5d8dc)]; for (let z = -L / 2 + 1; z < L / 2; z += 4) parts.push(vc(new THREE.BoxGeometry(.1, .75, .12).toNonIndexed().translate(.04, .37, z), 0x7d8288)); return mergeC(parts); }
export function lampGeo() { return mergeC([vc(new THREE.CylinderGeometry(.07, .11, 7.4, 8).toNonIndexed().translate(0, 3.7, 0), 0x2c3036), vc(new THREE.BoxGeometry(2.3, .09, .12).toNonIndexed().translate(1.1, 7.35, 0), 0x2c3036), vc(new THREE.BoxGeometry(.75, .1, .28).toNonIndexed().translate(2.0, 7.28, 0), 0x2c3036)]); }
