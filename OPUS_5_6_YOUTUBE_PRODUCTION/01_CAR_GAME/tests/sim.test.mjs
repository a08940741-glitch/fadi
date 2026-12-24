import test from 'node:test';
import assert from 'node:assert/strict';
import { createSim, autopilot, LANES, TYPES, MAX_SPEED, NITRO_SPEED } from '../src/sim.js';
const DT = 1 / 60;
const run = (sim, sec, input) => { for (let i = 0; i < sec * 60; i++) sim.step(DT, typeof input === 'function' ? input(sim.state) : input); };

test('game starts from the menu and the car accelerates', () => {
  const g = createSim({ seed: 1 }); assert.equal(g.state.mode, 'menu');
  run(g, 1, { up: true }); assert.equal(g.state.dist, 0, 'nothing moves in the menu');
  g.start(); run(g, 2, { up: true });
  assert.equal(g.state.mode, 'run'); assert.ok(g.state.speed > 15 && g.state.dist > 15);
});
test('left / right steering moves the car the right way', () => {
  for (const [key, sign] of [['left', -1], ['right', 1]]) {
    const g = createSim({ seed: 2 }); g.start(); run(g, 1.5, { up: true }); const x = g.state.x;
    run(g, 0.4, { up: true, [key]: true }); assert.ok((g.state.x - x) * sign > 1, key);
  }
});
test('brake slows down, speed limits hold, nitro is faster than normal', () => {
  const g = createSim({ seed: 3 }); g.start(); g.state.nextRow = 1e9;
  const hold = (extra) => (s) => ({ up: true, left: s.x > 0.4, right: s.x < -0.4, ...extra });
  run(g, 25, hold()); const v = g.state.speed; assert.ok(v > MAX_SPEED * 0.9 && v <= MAX_SPEED * 1.07);
  g.state.nitro = 1; run(g, 2.5, hold({ nitro: true })); assert.ok(g.state.speed > v + 5 && g.state.speed <= NITRO_SPEED * 1.07);
  run(g, 1, { down: true }); assert.ok(g.state.speed < v);
});
test('curves push the car outwards: without steering it ends on the slow shoulder', () => {
  const g = createSim({ seed: 3 }); g.start(); g.state.nextRow = 1e9; run(g, 20, { up: true });
  assert.ok(g.state.offroad && g.state.speed < 40);
});
test('car cannot leave the road', () => {
  const g = createSim({ seed: 4 }); g.start(); g.state.nextRow = 1e9; run(g, 8, { up: true, right: true });
  assert.ok(Math.abs(g.state.x) < 9.2);
});
test('collision costs health, three crashes end the game, restart resets everything', () => {
  const g = createSim({ seed: 5 }); g.start(); g.state.nextRow = 1e9;
  for (let k = 0; k < 3; k++) { run(g, 3, { up: true }); g.state.x = LANES[1]; g.state.vx = 0; g.add('barrier', 1, g.state.dist + 12);
    for (let i = 0; i < 120 && g.state.health === 3 - k; i++) { g.state.x = LANES[1]; g.step(DT, { up: true }); }
    assert.equal(g.state.health, 2 - k); }
  assert.equal(g.state.mode, 'over'); assert.ok(g.state.best > 0);
  const best = g.state.best; g.start();
  assert.deepEqual([g.state.mode, g.state.score, g.state.dist, g.state.health, g.state.best], ['run', 0, 0, 3, best]);
});
test('coins score, near misses build a combo', () => {
  const g = createSim({ seed: 6 }); g.start(); g.state.nextRow = 1e9; run(g, 8, { up: true });
  g.state.x = LANES[1]; g.state.vx = 0; const c = g.add('coin', 1, g.state.dist + 8); c.x = g.state.x; run(g, 0.4, { up: true }); assert.equal(g.state.coins, 1);
  g.add('taxi', 2, g.state.dist + 10); run(g, 1.5, (s) => { s.x = LANES[2] - 2.5; return { up: true }; });
  assert.equal(g.state.nearMisses, 1); assert.equal(g.state.combo, 2);
});
test('pause freezes the world', () => {
  const g = createSim({ seed: 7 }); g.start(); run(g, 2, { up: true }); g.pause(); const d = g.state.dist; run(g, 1, { up: true });
  assert.equal(g.state.dist, d); g.pause(); run(g, 0.5, { up: true }); assert.ok(g.state.dist > d);
});
test('two cars never overlap in a lane', () => {
  const g = createSim({ seed: 8 }); g.start();
  run(g, 60, (s) => { s.health = 3; const m = s.entities.filter((e) => !e.dead && TYPES[e.type].traffic);
    for (const a of m) for (const b of m) if (a.id < b.id && a.lane === b.lane) assert.ok(Math.abs(a.z - b.z) > (TYPES[a.type].l + TYPES[b.type].l) / 2);
    return autopilot(s); });
});
test('stopping on the road is safe: traffic brakes behind the player', () => {
  const g = createSim({ seed: 9 }); g.start(); g.state.nextRow = 1e9; g.state.x = LANES[1];
  const e = g.add('taxi', 1, g.state.dist - 38); run(g, 1.5, {}); // stationary player
  g.state.entities.forEach((q) => { if (q === e) assert.ok(q.v < 14); }); run(g, 6, {});
  assert.equal(g.state.health, 3);
});
test('traffic changes lane before road works instead of driving through them', () => {
  const g = createSim({ seed: 10 }); g.start(); g.state.nextRow = 1e9; g.state.x = LANES[3];
  g.add('barrier', 1, 120); const e = g.add('sedan', 1, 60); let min = 99;
  run(g, 6, () => { if (Math.abs(e.z - 120) < 2.4) min = Math.min(min, Math.abs(e.x - LANES[1])); return { up: true }; });
  assert.notEqual(e.lane, 1); assert.ok(min > 2.3, `side gap ${min}`);
});
test('fairness: a simple driver covers 2 km on every one of 30 random roads', () => {
  const dist = [];
  for (let seed = 1; seed <= 30; seed++) { const g = createSim({ seed: seed * 77 }); g.start();
    for (let i = 0; i < 60 * 150 && g.state.mode === 'run' && g.state.dist < 6000; i++) g.step(DT, autopilot(g.state));
    dist.push(Math.round(g.state.dist)); }
  console.log('   distances (m):', dist.sort((a, b) => a - b).join(' '));
  assert.ok(dist[0] >= 2000, `shortest run ${dist[0]} m`);
});
