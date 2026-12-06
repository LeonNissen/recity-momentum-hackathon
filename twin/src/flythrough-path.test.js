import test from 'node:test';
import assert from 'node:assert/strict';
import { frameStarts, pathDuration, samplePath, validatePath } from '../future/flythrough-path.js';

const frame = (position, overrides = {}) => ({ position, heading: 0, tilt: 35, duration: 4, hold: 0, easing: 'linear', ...overrides });
const path = (keyframes) => validatePath({ version: 1, name: 'Test flight', city: 'seattle', coordinates: 'local-enu', keyframes });
const close = (a, b, tolerance = 1e-7) => assert.ok(Math.abs(a - b) < tolerance, `${a} differs from ${b}`);
const heading = (sample) => Math.atan2(sample.target[0] - sample.position[0], sample.target[1] - sample.position[1]) * 180 / Math.PI;

test('both frame scenarios can be recorded, played and held on the plan endpoint', () => {
  for (const id of ['wildfire_spread', 'earthquake_loss']) {
    const p = path([frame([0, 0, 1000], { hold: 20, state: { phase: 'plan', simulation: { id, time: 1, playing: false } } })]);
    assert.deepEqual(samplePath(p, 100).state.simulation, { id, time: 1, playing: false });
  }
});

test('normalises a complete independent state and heading/tilt into a target', () => {
  const raw = frame([10, 20, 200]);
  const p = path([raw]);
  assert.deepEqual(p.keyframes[0].state, { phase: 'plan', layers: { moves: false, zones: false, ring: false, photos: true, court: true }, markers: '', hazard: '', simulation: { id: 'off', time: 0, playing: false }, weather: 'sunny', allHazards: false, moveLights: false });
  assert.equal(p.keyframes[0].duration, 0);
  close(p.keyframes[0].target[0], 10);
  close(p.keyframes[0].target[1], 20 + 1000 * Math.cos(35 * Math.PI / 180));
  assert.ok(p.keyframes[0].target[2] < 200);
  raw.position[0] = 999;
  assert.equal(p.keyframes[0].position[0], 10);
});

test('holds precede travel, final hold counts, and arrival switches discrete state', () => {
  const p = path([frame([0, 0, 100], { hold: 2 }), frame([40, 0, 100], { hold: 3, caption: 'Storm', state: { phase: 'today', simulation: { id: 'river', time: 1, playing: true } } })]);
  assert.deepEqual(frameStarts(p), [0, 6]);
  assert.equal(pathDuration(p), 9);
  assert.deepEqual(samplePath(p, 1).position, [0, 0, 100]);
  close(samplePath(p, 4).position[0], 20);
  assert.equal(samplePath(p, 5.9999).state.phase, 'plan');
  assert.equal(samplePath(p, 6).index, 1);
  assert.equal(samplePath(p, 6).caption, 'Storm');
  assert.equal(samplePath(p, 1000).state.simulation.id, 'river');
  assert.equal(samplePath(p, 1000).state.simulation.playing, true);
});

test('every keyframe endpoint is exact and a single zero-duration frame is stable', () => {
  const p = path([frame([11, 22, 300]), frame([44, 55, 400]), frame([77, 88, 500])]);
  for (const [i, start] of frameStarts(p).entries()) {
    assert.deepEqual(samplePath(p, start).position, p.keyframes[i].position);
    assert.deepEqual(samplePath(p, start).target, p.keyframes[i].target);
  }
  assert.deepEqual(samplePath(p, -2).position, [11, 22, 300]);
  const single = path([frame([0, 0, 120])]);
  assert.equal(pathDuration(single), 0);
  assert.deepEqual(samplePath(single, 100).position, [0, 0, 120]);
});

test('rotation crosses north along its shortest arc and remains continuous at arrival', () => {
  const p = path([frame([0, 0, 1000], { heading: 350 }), frame([100, 100, 1100], { heading: 10, tilt: 50 })]);
  close(heading(samplePath(p, 2)), 0);
  const before = samplePath(p, 4 - 1e-7), arrived = samplePath(p, 4);
  close(heading(before), heading(arrived), 1e-5);
  for (let axis = 0; axis < 3; axis++) close(before.target[axis], arrived.target[axis], 1e-4);
});

test('bounded spline never overshoots any segment, even at reversals or duplicate coordinates', () => {
  const p = path([frame([0, 0, 500]), frame([100, 30, 200]), frame([100, -100, 200]), frame([-500, 300, 900])]);
  const starts = frameStarts(p);
  for (let i = 0; i < p.keyframes.length - 1; i++) {
    const a = p.keyframes[i].position, b = p.keyframes[i + 1].position;
    for (let j = 0; j <= 100; j++) {
      const sample = samplePath(p, starts[i] + j / 100 * 4);
      sample.position.forEach((n, axis) => assert.ok(Number.isFinite(n) && n >= Math.min(a[axis], b[axis]) && n <= Math.max(a[axis], b[axis])));
      sample.target.forEach((n) => assert.ok(Number.isFinite(n)));
    }
  }
});

test('duplicate positions can rotate in place and interpolate field of view', () => {
  const p = path([frame([0, 0, 250], { heading: 0, fov: 30 }), frame([0, 0, 250], { heading: 90, fov: 70 })]);
  const middle = samplePath(p, 2);
  assert.deepEqual(middle.position, [0, 0, 250]);
  close(heading(middle), 45);
  close(middle.fov, 50);
});

test('smooth and smoother easing slow down at departure and arrival', () => {
  const a = path([frame([0, 0, 250]), frame([100, 0, 250])]);
  const b = path([frame([0, 0, 250], { easing: 'smooth' }), frame([100, 0, 250])]);
  const c = path([frame([0, 0, 250], { easing: 'smoother' }), frame([100, 0, 250])]);
  assert.ok(samplePath(c, 0.4).position[0] < samplePath(b, 0.4).position[0]);
  assert.ok(samplePath(b, 0.4).position[0] < samplePath(a, 0.4).position[0]);
  close(samplePath(b, 2).position[0], 50);
});

test('samples cannot mutate the stored state and invalid sample times are rejected', () => {
  const p = path([frame([0, 0, 100])]);
  samplePath(p, 0).state.layers.ring = true;
  assert.equal(samplePath(p, 0).state.layers.ring, false);
  for (const bad of [NaN, Infinity, '1', null]) assert.throws(() => samplePath(p, bad), /finite/);
});

test('source hazard selection survives validation and switches only at arrival', () => {
  const p = path([frame([0, 0, 200], { state: { hazard: 'landslide', layers: { zones: true } } }), frame([100, 0, 200], { state: { hazard: 'flood_river' } })]);
  assert.equal(samplePath(p, 3.9).state.hazard, 'landslide');
  assert.equal(samplePath(p, 4).state.hazard, 'flood_river');
  assert.throws(() => path([frame([0, 0, 200], { state: { hazard: 'unknown' } })]), /state.hazard/);
});

test('physical runout is an independent selectable simulation and retains its playback state', () => {
  const p = path([frame([0, 0, 200], { state: { simulation: { id: 'landslide', time: 1, playing: false } } }),
    frame([100, 0, 200], { state: { simulation: { id: 'runout', time: 0.25, playing: true } } })]);
  assert.equal(samplePath(p, 3.99).state.simulation.id, 'landslide');
  assert.deepEqual(samplePath(p, 4).state.simulation, { id: 'runout', time: 0.25, playing: true });
});

test('explicit targets preserve their original focus distances', () => {
  const p = path([{ position: [0, 0, 500], target: [0, 0, 0], duration: 10 }, { position: [100, 100, 600], target: [100, 100, 0] }]);
  const halfway = samplePath(p, 5);
  close(Math.hypot(...halfway.target.map((n, i) => n - halfway.position[i])), 550);
  close(halfway.target[0], halfway.position[0]);
  close(halfway.target[1], halfway.position[1]);
});

test('rejects malformed paths, nonfinite vectors, unsupported state and unsafe ranges', () => {
  const raw = { version: 1, coordinates: 'local-enu', keyframes: [frame([0, 0, 100])] };
  const badPaths = [null, [], {}, { ...raw, version: 2 }, { ...raw, coordinates: 'wgs84' }, { ...raw, keyframes: [] }, { ...raw, keyframes: Array(1001).fill(raw.keyframes[0]) }, { ...raw, city: '../seattle' }];
  for (const bad of badPaths) assert.throws(() => validatePath(bad));
  const badFrames = [frame([NaN, 0, 100]), frame([0, Infinity, 100]), frame([0, 0]), frame([0, 0, 100], { target: [0, 0, 0] }), { position: [0, 0, 0], target: [0, 0, 0] }, frame([0, 0, 100], { fov: 180 }), frame([0, 0, 100], { hold: -1 }), frame([0, 0, 100], { easing: 'bounce' }), frame([0, 0, 100], { state: { phase: 'future' } }), frame([0, 0, 100], { state: { layers: { ring: 'yes' } } }), frame([0, 0, 100], { state: { simulation: { id: 'tsunami' } } }), frame([0, 0, 100], { state: { simulation: { time: 2 } } }), frame([0, 0, 100], { caption: '<'.repeat(2001) })];
  for (const bad of badFrames) assert.throws(() => validatePath({ ...raw, keyframes: [bad] }));
  assert.throws(() => path([frame([0, 0, 100], { duration: 0 }), frame([1, 0, 100])]), /greater than zero/);
});
