// All sound is synthesised with WebAudio. The same functions drive the live game and the offline
// render used for the video, because every call takes an explicit start time.
export function createSound(ctx, out) {
  const master = ctx.createGain(); master.gain.value = .8;
  const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4; master.connect(comp); comp.connect(out || ctx.destination);
  const nb = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate); { const d = nb.getChannelData(0); let s = 1; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = (s / 2147483647) * 2 - 1; } }
  // engine
  const eg = ctx.createGain(); eg.gain.value = 0; const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 500; lp.Q.value = 1.2;
  const ws = ctx.createWaveShaper(); ws.curve = Float32Array.from({ length: 257 }, (_, i) => Math.tanh((i / 128 - 1) * 2.4)); 
  const osc = [['sawtooth', 1, .34, -4], ['sawtooth', 1.005, .3, 5], ['square', .5, .26, 0], ['triangle', 2.01, .14, 0]].map(([t, r, g, d]) => { const o = ctx.createOscillator(), a = ctx.createGain(); o.type = t; o.detune.value = d; a.gain.value = g; o.connect(a); a.connect(ws); o.start(); return [o, r]; });
  ws.connect(lp); lp.connect(eg); eg.connect(master);
  const wind = ctx.createBufferSource(); wind.buffer = nb; wind.loop = true; const wf = ctx.createBiquadFilter(); wf.type = 'bandpass'; wf.frequency.value = 500; wf.Q.value = .5; const wg = ctx.createGain(); wg.gain.value = 0; wind.connect(wf); wf.connect(wg); wg.connect(master); wind.start();
  const G = [0, 14, 27, 41, 54, 68, 95];
  function engine(t, v, boost, on) {
    let g = 1; while (g < 6 && v > G[g]) g++;
    const u = Math.min(1, (v - G[g - 1]) / (G[g] - G[g - 1])), rpm = 46 + g * 5 + u * 62 + (boost ? 16 : 0);
    for (const [o, r] of osc) o.frequency.setTargetAtTime(rpm * r, t, .05);
    lp.frequency.setTargetAtTime(420 + u * 900 + v * 14 + (boost ? 900 : 0), t, .06);
    eg.gain.setTargetAtTime(on ? .12 + .05 * u + (boost ? .05 : 0) : 0, t, .08);
    wg.gain.setTargetAtTime(on ? Math.min(.16, (v / 86) ** 2 * .2) : 0, t, .1); wf.frequency.setTargetAtTime(400 + v * 12, t, .1);
  }
  const env = (t, a, d, peak, node) => { const g = ctx.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(.0004, t + a + d); node.connect(g); g.connect(master); };
  const tone = (t, f, d, peak, type = 'sine', f2) => { const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + d); env(t, .005, d, peak, o); o.start(t); o.stop(t + d + .05); };
  const noise = (t, d, peak, type, f, f2, q = 1) => { const s = ctx.createBufferSource(); s.buffer = nb; s.loop = true; const b = ctx.createBiquadFilter(); b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f, t); if (f2) b.frequency.exponentialRampToValueAtTime(f2, t + d); s.connect(b); env(t, .008, d, peak, b); s.start(t, (f % 7) / 7); s.stop(t + d + .05); };
  const fx = {
    start: (t) => { tone(t, 330, .16, .2, 'triangle'); tone(t + .12, 495, .16, .2, 'triangle'); tone(t + .24, 660, .4, .25, 'triangle'); },
    coin: (t) => { tone(t, 1320, .09, .13, 'triangle'); tone(t + .06, 1980, .22, .13, 'triangle'); },
    pick: (t) => [523, 659, 784, 1046].forEach((f, i) => tone(t + i * .05, f, .2, .14, 'triangle')),
    near: (t) => { noise(t, .38, .5, 'bandpass', 2600, 500, .8); tone(t, 880, .12, .07, 'sine', 1200); },
    nitro: (t) => { noise(t, 1.1, .55, 'bandpass', 500, 3200, .7); tone(t, 90, .6, .3, 'sine', 190); },
    skid: (t) => noise(t, .5, .16, 'bandpass', 1500, 1100, 5),
    scrape: (t) => noise(t, .4, .4, 'highpass', 2400, 1500, 1),
    offroad: (t) => noise(t, .5, .3, 'lowpass', 320, 160, 1),
    crash: (t) => { noise(t, .7, 1, 'lowpass', 3800, 200, .7); noise(t, .35, .5, 'highpass', 3000, 5200, .6); tone(t, 120, .4, .8, 'sine', 38); },
    stage: (t) => [392, 494, 587, 784].forEach((f, i) => tone(t + i * .09, f, .5, .12, 'triangle')),
    over: (t) => [392, 330, 262, 196].forEach((f, i) => tone(t + .25 + i * .17, f, .5, .15, 'triangle')),
  };
  // music: a six-beat pentatonic bass figure (guembri feel) with metallic clicks
  const BASS = [55, 0, 65.4, 73.4, 0, 65.4, 55, 0, 49, 55, 0, 41.2];
  function music(t0, step) {
    const f = BASS[step % 12]; if (f) { const o = ctx.createOscillator(), l = ctx.createBiquadFilter(); o.type = 'sawtooth'; o.frequency.setValueAtTime(f * 1.02, t0); o.frequency.exponentialRampToValueAtTime(f, t0 + .05); l.type = 'lowpass'; l.frequency.setValueAtTime(900, t0); l.frequency.exponentialRampToValueAtTime(140, t0 + .22); o.connect(l); env(t0, .004, .26, .34, l); o.start(t0); o.stop(t0 + .35); }
    if (step % 3 !== 1) noise(t0, .035, step % 6 === 0 ? .16 : .09, 'bandpass', 5200, 0, 4);
    if (step % 6 === 0) tone(t0, 130, .16, .5, 'sine', 42); if (step % 6 === 3) noise(t0, .12, .2, 'bandpass', 1900, 900, .8);
  }
  return { engine, music, play: (n, t) => fx[n] && fx[n](t), master, STEP: .152 };
}
