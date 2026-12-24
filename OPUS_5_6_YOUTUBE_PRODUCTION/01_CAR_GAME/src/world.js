import * as THREE from 'three';
import { bend, uBend, uDist, uTime } from './bend.js';
import * as MD from './models.js';
import { ROAD_HALF, RAIL, STAGE_LEN, rng } from './sim.js';

// Time of day: one palette per stage, blended while driving.
const P = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, typeof v === 'number' && v > 255 ? new THREE.Color(v) : v]));
const PALETTES = [
  P({ top: 0x2f5f97, mid: 0xf0a264, low: 0xffd9a0, sun: 0xffe2b0, sunEl: .13, light: 0xffb377, li: 3.6, hemiS: 0xbfd0ea, hemiG: 0xa05a3a, hi: .95, fog: 0xf2b98a, night: .0 + 1e-9 }),
  P({ top: 0x2b2a5e, mid: 0xc4587a, low: 0xff9a62, sun: 0xffb27a, sunEl: .05, light: 0xff8a5c, li: 2.6, hemiS: 0x9a90d0, hemiG: 0x7a4040, hi: .85, fog: 0xc87a78, night: .35 }),
  P({ top: 0x070b1f, mid: 0x1c2a55, low: 0x3f4f86, sun: 0xdfe8ff, sunEl: .22, light: 0x9db8ff, li: 1.15, hemiS: 0x4a62a8, hemiG: 0x2a2030, hi: .75, fog: 0x1d2847, night: 1 }),
  P({ top: 0x39669a, mid: 0xf3b9a0, low: 0xffe6c4, sun: 0xfff0cf, sunEl: .1, light: 0xffc9a0, li: 3.2, hemiS: 0xc9dcf5, hemiG: 0x9a6a4a, hi: 1.0, fog: 0xf0c9ac, night: .1 }),
];
export function paletteAt(dist) {
  const f = dist / STAGE_LEN, i = Math.floor(f), t = THREE.MathUtils.smoothstep(f - i, .62, 1);
  const a = PALETTES[i % 4], b = PALETTES[(i + 1) % 4], o = {};
  for (const k in a) o[k] = a[k].isColor ? a[k].clone().lerp(b[k], t) : a[k] + (b[k] - a[k]) * t;
  return o;
}

const NOISE = `
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=p*2.03+17.1; a*=.5; } return s; }`;

export function createWorld(scene) {
  const w = {};
  // ---- sky ----
  const skyU = { top: { value: new THREE.Color() }, mid: { value: new THREE.Color() }, low: { value: new THREE.Color() }, sun: { value: new THREE.Color() }, dir: { value: new THREE.Vector3() }, night: { value: 0 }, uTime };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2800, 40, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: 'varying vec3 d; void main(){ d=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec3 d; uniform vec3 top,mid,low,sun,dir; uniform float night,uTime; ${NOISE}
    void main(){ vec3 v=normalize(d); float h=max(v.y,0.);
      vec3 c=mix(low,mid,smoothstep(0.,.13,h)); c=mix(c,top,smoothstep(.06,.55,h));
      float s=max(dot(v,dir),0.); c+=sun*(pow(s,900.)*mix(6.,1.6,night)+pow(s,60.)*.45*(1.-night*.82)+pow(s,7.)*.3*(1.-night));
      vec2 q=v.xz/(v.y+.18); float cl=smoothstep(.5,.86,fbm(q*vec2(.55,1.7)+vec2(uTime*.004,0.)))*smoothstep(.02,.16,v.y);
      c=mix(c,mix(low*1.12,sun,.4+.4*pow(s,3.)),cl*.62*(1.-night*.8));
      vec2 g=vec2(atan(v.x,v.z)*160.,v.y*190.); vec2 id=floor(g); float r=h21(id); vec2 o=fract(g)-.5; float st=smoothstep(.13,.0,length(o))*step(.965,r)*(.5+.5*sin(uTime*2.+r*90.));
      c+=st*night*smoothstep(.03,.2,v.y)*vec3(.9,.95,1.); gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>

    }` }));
  sky.renderOrder = -10; sky.frustumCulled = false; scene.add(sky);
  // sky copy for reflections
  w.envScene = new THREE.Scene(); const skyEnv = new THREE.Mesh(sky.geometry, sky.material); w.envScene.add(skyEnv);
  const envGround = new THREE.Mesh(new THREE.CircleGeometry(2500, 24).rotateX(-Math.PI / 2).translate(0, -40, 0), new THREE.MeshBasicMaterial({ color: 0x2a1b16 })); w.envScene.add(envGround);

  // ---- High Atlas ridge lines ----
  const ridges = new THREE.Group(); scene.add(ridges); const ridgeU = [];
  [[2300, 430, 0.0062, .62, 3], [1750, 250, .0095, .38, 11], [1300, 120, .015, .12, 29]].forEach(([R, H, f, snow, sd], k) => {
    const seg = 700, pos = [], hh = [], idx = [];
    const n1 = (x) => { let s = 0, a = .55, q = x; for (let i = 0; i < 6; i++) { s += a * (1 - Math.abs(Math.sin(q * 1.0 + sd * i * 1.7 + Math.sin(q * .37 + i) * 1.3))); q *= 2.07; a *= .5; } return s; };
    for (let i = 0; i <= seg; i++) { const a = (i / seg) * Math.PI * 2, x = Math.cos(a) * R, z = Math.sin(a) * R, h = H * (.25 + .85 * n1(a * R * f * .5)); pos.push(x, -60, z, x, h, z); hh.push(0, h / H); if (i < seg) { const j = i * 2; idx.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('hh', new THREE.Float32BufferAttribute(hh, 1)); g.setIndex(idx);
    const u = { fogC: { value: new THREE.Color() }, lightC: { value: new THREE.Color() }, amt: { value: [.62, .44, .2][k] }, snow: { value: snow }, dark: { value: 1 }, H: { value: H }, off: { value: 0 } }; ridgeU.push(u);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u, fog: false,
      vertexShader: 'attribute float hh; varying float v; varying vec3 wp; uniform float off; void main(){ v=hh; wp=position; vec4 p=modelViewMatrix*vec4(position,1.); p.y+=off; gl_Position=projectionMatrix*p; }',
      fragmentShader: `varying float v; varying vec3 wp; uniform vec3 fogC,lightC; uniform float amt,snow,dark,H; ${NOISE}
      void main(){ float a=atan(wp.z,wp.x)*40.; float n=fbm(vec2(a*2.2,wp.y*.02)); float rid=fbm(vec2(a*3.2+wp.y*.018+n*2.5,wp.y*.03-a*1.1)); vec3 rock=mix(vec3(.24,.15,.15),vec3(.5,.3,.24),rid);
        float s=smoothstep(1.02-snow*.55,1.12-snow*.45,wp.y/H+(n-.5)*.55); vec3 c=mix(rock,vec3(.95,.95,1.),s*step(.2,snow))*(.42+.85*smoothstep(.35,.7,rid))*lightC*dark;
        c=mix(c,fogC,clamp(amt+(1.-smoothstep(0.,H*.55,wp.y))*.55,0.,1.)); gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>

      }` })); m.frustumCulled = false; m.renderOrder = -9 + k; ridges.add(m);
  });

  // ---- lights ----
  const sunL = new THREE.DirectionalLight(0xffffff, 3); sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048); sunL.shadow.bias = -.0006; sunL.shadow.normalBias = .03;
  Object.assign(sunL.shadow.camera, { left: -26, right: 26, top: 30, bottom: -42, near: 1, far: 190 }); scene.add(sunL, sunL.target);
  const hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1); scene.add(hemi);
  const headL = new THREE.SpotLight(0xffe8c4, 0, 95, .42, .7, 1.1); headL.position.set(0, 1.1, -1.8); headL.target.position.set(0, -.4, -40); w.head = headL;
  scene.fog = new THREE.Fog(0xffffff, 90, 760);

  // ---- terrain ----
  const TER = `${NOISE}
  float terr(vec2 p){ float side=abs(p.x); float r=smoothstep(11.,70.,side); float n=fbm(p*.012+3.)*2.-1.; float d=fbm(p*.045)*2.-1.; return -.12 + r*(n*15.+4.+d*2.6)+smoothstep(10.,22.,side)*d*.7 + smoothstep(90.,260.,side)*26.*fbm(p*.006); }`;
  const tg = new THREE.PlaneGeometry(1, 1, 130, 110).rotateX(-Math.PI / 2); { const p = tg.attributes.position; for (let i = 0; i < p.count; i++) { const u = p.getX(i) * 2; p.setX(i, Math.sign(u) * (Math.abs(u) ** 1.9) * 420); const v = .5 - p.getZ(i); p.setZ(i, 30 - (v ** 1.5) * 800); } }
  const ter = new THREE.Mesh(tg, bend(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .97 }), (sh) => {
    sh.vertexShader = 'varying vec3 vW; varying float vH;\n' + sh.vertexShader.replace('#include <common>', '#include <common>\n' + TER)
      .replace('#include <beginnormal_vertex>', `vec2 wp=vec2(position.x,-position.z+uDist); float e=1.2; float h0=terr(wp); vec3 objectNormal=normalize(vec3(h0-terr(wp+vec2(e,0.)),e,-(h0-terr(wp+vec2(0.,e)))));`)
      .replace('#include <begin_vertex>', 'vec3 transformed=vec3(position.x,h0,position.z); vW=vec3(wp.x,h0,wp.y); vH=h0;');
    sh.fragmentShader = 'varying vec3 vW; varying float vH;\n' + sh.fragmentShader.replace('#include <common>', '#include <common>\n' + NOISE)
      .replace('#include <color_fragment>', `{ float a=fbm(vW.xz*.05), b=fbm(vW.xz*.6), c2=vn(vW.xz*4.); vec3 red=vec3(.52,.23,.12), sand=vec3(.76,.47,.27), grn=vec3(.27,.29,.13);
        vec3 c=mix(red,sand,smoothstep(.3,.72,a+b*.25)); c=mix(c,grn,smoothstep(.55,.72,fbm(vW.xz*.11+9.))*smoothstep(.42,.6,b)*.75); c*=.78+.34*b+.12*c2; float gr=1.-smoothstep(9.2,11.5,abs(vW.x)+b*1.2); c=mix(c,vec3(.55,.42,.33)*(.7+.5*c2),gr*.8); diffuseColor.rgb=c; }`);
  }));
  ter.receiveShadow = true; ter.frustumCulled = false; scene.add(ter);

  // ---- road ----
  const roadM = bend(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .82 }), (sh) => {
    sh.vertexShader = 'varying vec2 vR;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vR=vec2(position.x,-position.z+uDist);');
    sh.fragmentShader = 'varying vec2 vR;\n' + sh.fragmentShader.replace('#include <common>', '#include <common>\n' + NOISE + `
      float ln(float x,float c,float w){ float a=fwidth(x)*1.1+.004; return 1.-smoothstep(w-a,w+a,abs(x-c)); }`)
      .replace('#include <color_fragment>', `float grain=vn(vR*28.)*.6+vn(vR*9.)*.4; float pat=fbm(vR*vec2(.35,.05)); float worn=0.; for(int i=0;i<4;i++){ float lx=-5.4+float(i)*3.6; worn+=exp(-pow((abs(vR.x-lx)-.85)/.42,2.)); }
        vec3 as=mix(vec3(.105,.105,.115),vec3(.17,.165,.165),grain*.6+pat*.4); as*=1.-worn*.16; float jn=1.-smoothstep(.03,.05+fwidth(vR.y),abs(mod(vR.y,37.)-18.)); as*=1.-jn*.35; float ptch=smoothstep(.62,.63,vn(vR*vec2(.28,.045)+7.)); as*=1.-ptch*.13;
        float fz=fwidth(vR.y); float ds=mod(vR.y,12.); float dash=mix(smoothstep(0.,.12+fz,ds)*(1.-smoothstep(4.4,4.5+fz,ds)),.37,clamp(fz*.35,0.,1.));
        float m=max(ln(abs(vR.x),3.6,.075)*dash, ln(vR.x,0.,.075)*dash); m=max(m,ln(abs(vR.x),7.15,.09)); m*=.72+.28*vn(vR*14.);
        diffuseColor.rgb=mix(as,vec3(.86,.85,.8),m);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(roughness-.22*worn*.5-.1*pat,.5,m*.6);');
  });
  const road = new THREE.Mesh(new THREE.PlaneGeometry(ROAD_HALF * 2 + .8, 820, 6, 170).rotateX(-Math.PI / 2).translate(0, .015, -380), roadM); road.receiveShadow = true; road.frustumCulled = false; scene.add(road);

  // ---- instanced scenery: every item owns a fixed world position that wraps ahead ----
  const mat = MD.sceneryMat(), SPAN = 720, R = rng(4242), sets = [], D = new THREE.Object3D();
  function field(geo, n, place, cast = true, material = mat) {
    const m = new THREE.InstancedMesh(geo, material, n); m.frustumCulled = false; m.castShadow = cast; scene.add(m);
    const items = Array.from({ length: n }, (_, i) => place(i, n)); sets.push({ m, items }); return m;
  }
  const side = () => (R() < .5 ? -1 : 1);
  field(MD.palmGeo(), 74, (i, n) => { const s = i % 2 ? 1 : -1, near = i % 3 !== 2; return { x: s * (near ? 12.5 + R() * 3 : 22 + R() * 60), z: (i / n) * SPAN + R() * 5, y: near ? 0 : 1.5, s: .85 + R() * .5, r: R() * 6.28 }; });
  field(MD.arganGeo(), 70, (i, n) => ({ x: side() * (17 + R() ** 1.5 * 110), z: (i / n) * SPAN, y: 0, s: .9 + R() * .9, r: R() * 6.28, ground: true }));
  field(MD.rockGeo(), 90, (i, n) => ({ x: side() * (12 + R() ** 1.4 * 70), z: (i / n) * SPAN, y: 0, s: .25 + R() ** 3 * 2.2, r: R() * 6.28, ground: true }));
  field(MD.kasbahGeo(), 5, (i, n) => ({ x: (i % 2 ? 1 : -1) * (36 + R() * 26), z: (i / n) * SPAN + 60, y: 1.0, s: 1.05 + R() * .5, r: (i % 2 ? -1 : 1) * (.3 + R() * .5), ground: true }));
  field(MD.milestoneGeo(), 12, (i, n) => ({ x: 9.9, z: (i / n) * SPAN, y: 0, s: 1, r: 0 }));
  field(MD.railGeo(12), 122, (i) => ({ x: (i % 2 ? 1 : -1) * RAIL, z: Math.floor(i / 2) * (SPAN / 61), y: 0, s: 1, r: i % 2 ? 0 : Math.PI, sz: SPAN / 61 / 12 }));
  field(MD.lampGeo(), 24, (i) => ({ x: (i % 2 ? 1 : -1) * 9.9, z: Math.floor(i / 2) * 60, y: 0, s: 1, r: i % 2 ? Math.PI : 0 }));
  const lampGlow = bend(new THREE.MeshStandardMaterial({ color: 0, emissive: 0xffc27a, emissiveIntensity: 0 }));
  field(new THREE.BoxGeometry(.6, .05, .22).translate(2.0, 7.21, 0), 24, (i) => ({ x: (i % 2 ? 1 : -1) * 9.9, z: Math.floor(i / 2) * 60, y: 0, s: 1, r: i % 2 ? Math.PI : 0 }), false, lampGlow);
  const poolM = bend(new THREE.MeshBasicMaterial({ map: radial(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, color: 0xffb060, opacity: 0, fog: false }));
  field(new THREE.PlaneGeometry(13, 17, 4, 6).rotateX(-Math.PI / 2).translate(3.2, .05, 0), 24, (i) => ({ x: (i % 2 ? 1 : -1) * 9.9, z: Math.floor(i / 2) * 60, y: 0, s: 1, r: i % 2 ? Math.PI : 0 }), false, poolM);

  // same noise as the terrain shader, so trees and houses stand on the ground
  const fr = (x) => x - Math.floor(x), h21 = (x, y) => { let a = fr(x * 123.34), b = fr(y * 456.21); const d = a * (a + 45.32) + b * (b + 45.32); a += d; b += d; return fr(a * b); };
  const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); const l = (a, b, t) => a + (b - a) * t; return l(l(h21(i, j), h21(i + 1, j), f), l(h21(i, j + 1), h21(i + 1, j + 1), f), g); };
  const fbm = (x, y) => { let a = .5, s = 0; for (let i = 0; i < 4; i++) { s += a * vn(x, y); x = x * 2.03 + 17.1; y = y * 2.03 + 17.1; a *= .5; } return s; };
  const sm = THREE.MathUtils.smoothstep;
  const terr = (x, z) => { const s = Math.abs(x), n = fbm(x * .012 + 3, z * .012 + 3) * 2 - 1, d = fbm(x * .045, z * .045) * 2 - 1; return -.12 + sm(s, 11, 70) * (n * 15 + 4 + d * 2.6) + sm(s, 10, 22) * d * .7 + sm(s, 90, 260) * 26 * fbm(x * .006, z * .006); };

  let first = true;
  w.update = (s, dt, bx, by, heading) => {
    uBend.value.set(bx, by); uDist.value = s.dist; uTime.value += dt;
    for (const { m, items } of sets) {
      items.forEach((it, i) => { const k = Math.ceil((s.dist - 25 - it.z) / SPAN), z = it.z + k * SPAN; if (it.k !== k) { it.k = k; it.gy = it.ground || Math.abs(it.x) > 11.5 ? terr(it.x, z) - .1 : 0; }
        D.position.set(it.x, it.y * 0 + it.gy, -(z - s.dist)); D.rotation.set(0, it.r, 0); D.scale.set(it.s, it.s, it.s * (it.sz || 1)); D.updateMatrix(); m.setMatrixAt(i, D.matrix); });
      m.instanceMatrix.needsUpdate = true;
    }
    const p = paletteAt(s.dist); w.palette = p; const az = heading * .55 + .34;
    skyU.dir.value.set(Math.sin(az) * Math.cos(p.sunEl), Math.sin(p.sunEl), -Math.cos(az) * Math.cos(p.sunEl)).normalize();
    for (const k of ['top', 'mid', 'low', 'sun']) skyU[k].value.copy(p[k]); skyU.night.value = p.night;
    ridges.rotation.y = -heading * .55; ridgeU.forEach((u, i) => { u.fogC.value.copy(p.low).lerp(p.mid, .35 + i * .1); u.lightC.value.copy(p.light).lerp(new THREE.Color(1, 1, 1), .25); u.dark.value = 1.25 - p.night * .95; u.off.value = by * 9000; });
    // the key light comes from the sun side but higher, so shadows stay readable
    sunL.color.copy(p.light); sunL.intensity = p.li; const e = .5; sunL.position.set(Math.sin(az + .55) * 90, 90 * e, -Math.cos(az + .55) * 60 - 12); sunL.target.position.set(0, 0, -12);
    hemi.color.copy(p.hemiS); hemi.groundColor.copy(p.hemiG); hemi.intensity = p.hi; scene.fog.color.copy(p.fog); scene.fog.near = 90; scene.fog.far = 760 - p.night * 160;
    lampGlow.emissiveIntensity = p.night * 9; poolM.opacity = p.night * .34; headL.intensity = p.night * 190; first = false;
  };
  return w;
}
export function radial(inner = 'rgba(255,255,255,1)') { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, inner); g.addColorStop(.4, 'rgba(255,255,255,.42)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); }
