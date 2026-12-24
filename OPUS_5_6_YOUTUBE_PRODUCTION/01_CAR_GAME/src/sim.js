// Pure game simulation: no DOM, no WebGL. Everything here runs in Node, so it is unit-tested.
export const LANES = [-5.4, -1.8, 1.8, 5.4];
export const ROAD_HALF = 7.4;       // asphalt half width (m)
export const RAIL = 9.2;            // guard rail (m)
export const VIEW = 320;            // spawn distance ahead (m)
export const MAX_SPEED = 64;        // m/s  (230 km/h)
export const NITRO_SPEED = 86;      // m/s  (310 km/h)
export const STAGE_LEN = 1500;      // metres per stage

export const TYPES = {
  taxi:    { w: 1.75, l: 3.9, traffic: true },
  sedan:   { w: 1.85, l: 4.5, traffic: true },
  truck:   { w: 2.5,  l: 8.5, traffic: true },
  barrier: { w: 2.9,  l: 0.8 },
  cones:   { w: 2.4,  l: 1.0, soft: true },
  coin:    { w: 1.5,  l: 1.5, pickup: true },
  nitro:   { w: 1.6,  l: 1.4, pickup: true },
  repair:  { w: 1.6,  l: 1.4, pickup: true },
};
const PLAYER = { w: 1.9, l: 4.4 };
// One cruising speed per lane: cars in the same lane never drive through each other.
const LANE_SPEED = [30, 26, 23, 19];

export function rng(seed) {          // mulberry32
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Road curvature (signed) and slope as smooth functions of distance.
export function curveAt(d) {
  const ease = Math.min(1, Math.max(0, (d - 120) / 500));
  return ease * (0.55 * Math.sin(d / 310) + 0.45 * Math.sin(d / 137 + 1.3));
}
export function hillAt(d) {
  const ease = Math.min(1, d / 400);
  return ease * (0.6 * Math.sin(d / 260 + 0.4) + 0.4 * Math.sin(d / 113));
}

export function createSim(opts = {}) {
  const seed = opts.seed ?? (Date.now() & 0xffff);
  let rand = rng(seed);
  const s = { mode: 'menu', best: opts.best ?? 0, events: [] };
  let nextId = 1;

  function reset() {
    rand = rng(opts.seed ?? (Date.now() & 0xffff));
    Object.assign(s, {
      t: 0, dist: 0, speed: 0, x: LANES[1], vx: 0, yaw: 0, health: 3, nitro: 0.5, boosting: false,
      score: 0, combo: 1, comboT: 0, coins: 0, nearMisses: 0, invuln: 0, offroad: false,
      stage: 1, topSpeed: 0, entities: [], nextRow: 170, lastFree: 1, hitT: 0, newBest: false,
    });
  }
  reset();

  const emit = (type, data = {}) => s.events.push({ type, ...data });

  function spawnRow(z) {
    const diff = Math.min(1, s.dist / 7000);
    // The open lane moves at most one lane between rows, so a path always exists.
    const free = Math.max(0, Math.min(3, s.lastFree + (Math.floor(rand() * 3) - 1)));
    s.lastFree = free;
    const others = [0, 1, 2, 3].filter((l) => l !== free);
    const count = rand() < 0.22 + diff * 0.42 ? 2 : 1;
    for (let i = others.length - 1; i > 0; i--) {
      const j = Math.floor(rand() * (i + 1)); [others[i], others[j]] = [others[j], others[i]];
    }
    for (const lane of others.slice(0, count)) {
      const r = rand();
      let type;
      if (r < 0.34) type = 'taxi';
      else if (r < 0.62) type = 'sedan';
      else if (r < 0.78 && lane >= 2) type = 'truck';
      else if (r < 0.9) type = 'cones';
      else type = 'barrier';
      add(type, lane, z + (rand() - 0.5) * 10);
    }
    const p = rand();
    if (p < 0.5) for (let i = 0; i < 5; i++) add('coin', free, z - 16 + i * 8);
    else if (p < 0.64) add('nitro', free, z);
    else if (p < 0.7 && s.health < 3) add('repair', free, z);
  }

  function add(type, lane, z) {
    const T = TYPES[type];
    // Keep static hazards clear of traffic already in that lane.
    if (s.entities.some((e) => e.lane === lane && Math.abs(e.z - z) < (T.l + TYPES[e.type].l) / 2 + 9)) return null;
    const e = { id: nextId++, type, lane, x: LANES[lane], z, v: T.traffic ? LANE_SPEED[lane] : 0,
      variant: Math.floor(rand() * 5), dead: false, passed: false, spin: 0 };
    s.entities.push(e);
    return e;
  }

  // Traffic is not on rails: it follows the car ahead, changes lane before road works,
  // and brakes behind the player instead of ramming from behind.
  function drive(e, dt) {
    const L = TYPES[e.type].l;
    let want = LANE_SPEED[e.lane];
    for (const o of s.entities) {
      if (o === e || o.dead || TYPES[o.type].pickup || o.lane !== e.lane || o.z <= e.z) continue;
      const gap = o.z - e.z - (L + TYPES[o.type].l) / 2;
      if (!TYPES[o.type].traffic && gap < 48 && Math.abs(e.x - LANES[e.lane]) < 0.4) {
        const free = [e.lane - 1, e.lane + 1].find((l) => l >= 0 && l <= 3
          && !s.entities.some((q) => q !== e && !q.dead && !TYPES[q.type].pickup && q.lane === l && q.z - e.z > -20 && q.z - e.z < 40)
          && !(Math.abs(LANES[l] - s.x) < 2.6 && s.dist - e.z > -14 && s.dist - e.z < 14 + Math.max(0, s.speed - e.v) * 1.2));
        if (free !== undefined) { e.lane = free; continue; }
      }
      if (gap < 26) want = Math.min(want, Math.max(0, o.v + (gap - 9) * 0.9));
    }
    const gapP = s.dist - e.z - (L + PLAYER.l) / 2;
    if (gapP > -1 && gapP < 24 && Math.abs(e.x - s.x) < 2.6) want = Math.min(want, Math.max(0, s.speed + (gapP - 7) * 0.9));
    e.v += Math.max(-32 * dt, Math.min(9 * dt, want - e.v));
    const dx = LANES[e.lane] - e.x; e.x += Math.sign(dx) * Math.min(Math.abs(dx), 3.4 * dt); e.steer = dx;
  }

  function start() { reset(); s.mode = 'run'; emit('start'); }
  function pause() { if (s.mode === 'run') s.mode = 'pause'; else if (s.mode === 'pause') s.mode = 'run'; }

  function hurt(e, dmg) {
    s.health -= dmg; s.combo = 1; s.comboT = 0; s.invuln = 1.6; s.hitT = 0.6;
    s.speed *= e.type === 'cones' ? 0.8 : 0.42;
    emit('crash', { kind: e.type, x: e.x, hard: dmg >= 1 });
    if (s.health <= 0) {
      s.health = 0; s.mode = 'over';
      s.newBest = s.score > s.best; s.best = Math.max(s.best, Math.floor(s.score));
      emit('over');
    }
  }

  function step(dt, input = {}) {
    if (s.mode !== 'run') return s;
    dt = Math.min(dt, 0.05);
    s.t += dt;
    const top = s.boosting ? NITRO_SPEED : MAX_SPEED;

    // nitro
    const wantBoost = !!input.nitro && s.nitro > 0.02 && s.speed > 12;
    if (wantBoost && !s.boosting) emit('nitro');
    s.boosting = wantBoost;
    s.nitro = s.boosting ? Math.max(0, s.nitro - dt * 0.28) : Math.min(1, s.nitro + dt * 0.012);

    // longitudinal
    const thr = input.up ? 1 : 0, brk = input.down ? 1 : 0;
    const acc = (s.boosting ? 34 : 17) * (1 - s.speed / (top * 1.06));
    s.speed += (thr || s.boosting ? Math.max(acc, s.speed > top ? -14 : 0) : -5) * dt;
    if (brk) { if (s.speed > 25 && !s.braking) emit('skid'); s.speed -= 36 * dt; }
    s.braking = !!brk;
    if (s.offroad) s.speed -= Math.max(0, s.speed - 26) * 1.5 * dt;
    s.speed = Math.max(0, s.speed);

    // lateral: steering authority fades slightly with speed, curves push outwards
    const steer = (input.right ? 1 : 0) - (input.left ? 1 : 0);
    const grip = Math.min(1, s.speed / 14);
    const target = steer * (12.5 - s.speed * 0.045) * grip;
    s.vx += (target - s.vx) * Math.min(1, dt * 7.5);
    const drift = curveAt(s.dist) * (s.speed / MAX_SPEED) ** 2 * 2.1;
    s.x += (s.vx - drift) * dt;
    s.yaw += (steer * 0.16 * grip - s.yaw) * Math.min(1, dt * 8);
    const wall = RAIL - PLAYER.w / 2;
    if (Math.abs(s.x) > wall) {
      s.x = Math.sign(s.x) * wall; s.vx *= -0.35;
      if (s.speed > 18 && s.invuln <= 0) { s.speed *= 0.86; s.invuln = 0.5; emit('scrape'); }
    }
    const off = Math.abs(s.x) > ROAD_HALF - 0.4;
    if (off && !s.offroad) emit('offroad');
    s.offroad = off;

    // progress
    const adv = s.speed * dt;
    s.dist += adv;
    s.topSpeed = Math.max(s.topSpeed, s.speed);
    s.score += adv * 0.5 * s.combo * (s.boosting ? 1.5 : 1);
    s.invuln = Math.max(0, s.invuln - dt); s.hitT = Math.max(0, s.hitT - dt);
    if (s.comboT > 0 && (s.comboT -= dt) <= 0) { s.combo = 1; }
    const st = 1 + Math.floor(s.dist / STAGE_LEN);
    if (st !== s.stage) { s.stage = st; emit('stage', { stage: st }); }

    // spawn
    while (s.nextRow < s.dist + VIEW) {
      spawnRow(s.nextRow);
      const diff = Math.min(1, s.dist / 7000);
      s.nextRow += 46 - diff * 12 + rand() * 22;
    }

    // entities
    for (const e of s.entities) {
      if (e.dead) { e.spin += dt; continue; }
      const T = TYPES[e.type];
      if (T.traffic) drive(e, dt);
      e.z += e.v * dt;
      const rel = e.z - s.dist, dx = Math.abs(e.x - s.x);
      const hitZ = Math.abs(rel) < (T.l + PLAYER.l) / 2 * (T.pickup ? 1 : 0.94);
      const hitX = dx < (T.w + PLAYER.w) / 2 * (T.pickup ? 1 : 0.9);
      if (hitZ && hitX) {
        if (T.pickup) {
          e.dead = true;
          if (e.type === 'coin') { s.coins++; s.score += 25 * s.combo; emit('coin'); }
          if (e.type === 'nitro') { s.nitro = Math.min(1, s.nitro + 0.45); emit('pick'); }
          if (e.type === 'repair') { s.health = Math.min(3, s.health + 1); emit('pick'); }
        } else if (s.invuln <= 0) {
          e.dead = true; e.hit = true; hurt(e, T.soft ? 0.5 : 1);
          if (s.mode !== 'run') return s;
        }
      } else if (!T.pickup && !e.passed && rel < -(T.l + PLAYER.l) / 2) {
        e.passed = true;
        if (T.traffic && dx < 3.1 && s.speed > 36) {
          s.nearMisses++; s.combo = Math.min(8, s.combo + 1); s.comboT = 4;
          s.nitro = Math.min(1, s.nitro + 0.06);
          const pts = 100 * s.combo; s.score += pts; emit('near', { pts, x: e.x });
        }
      }
    }
    s.entities = s.entities.filter((e) => e.z > s.dist - 40 && !(e.dead && e.spin > 1.5) && !(e.dead && TYPES[e.type].pickup));
    return s;
  }

  function drainEvents() { const ev = s.events; s.events = []; return ev; }
  return { state: s, start, pause, step, reset, drainEvents, add };
}

// Simple driver used by the tests (and by the capture script, through real key presses).
export function autopilot(s) {
  const laneCost = LANES.map((lx, l) => {
    let c = Math.abs(lx - s.x) * 1.4;
    for (const e of s.entities) {
      if (e.dead) continue;
      const T = TYPES[e.type], rel = e.z - s.dist;
      if (rel < -7) continue;
      const near = Math.abs(e.x - lx) < 2.4;
      const closing = Math.max(2, s.speed - e.v), tta = Math.max(0, rel - 4) / closing;
      if (T.pickup) { if (near && rel > 0 && tta < 2) c -= 5; continue; }
      if (near && tta < 3.2) c += 260 / (0.35 + tta);
      // do not cut across a car that is alongside
      if (rel < 9 && rel > -7 && (e.x - s.x) * (lx - s.x) > 0 && Math.abs(e.x - s.x) < Math.abs(lx - s.x) + 1.5) c += 900;
    }
    return c;
  });
  const best = laneCost.indexOf(Math.min(...laneCost));
  const dx = LANES[best] - (s.x + s.vx * 0.12);
  let danger = 9;
  for (const e of s.entities) {
    if (e.dead || TYPES[e.type].pickup) continue;
    const rel = e.z - s.dist;
    if (rel > 0 && Math.abs(e.x - s.x) < 2.3) danger = Math.min(danger, (rel - 5) / Math.max(1, s.speed - e.v));
  }
  return { left: dx < -0.35, right: dx > 0.35, up: danger > 1.1, down: danger < 0.62, nitro: danger > 3.4 && s.nitro > 0.55 };
}
