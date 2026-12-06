import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cameraAt, frameCount } from './film.js';

const shot = {
  seconds: 1,
  fps: 30,
  from: { center: [-122.4, 37.79], zoom: 14, pitch: 60, bearing: -20 },
  to: { center: [-122.39, 37.8], zoom: 15, pitch: 50, bearing: -10 },
};

test('frameCount is seconds times frames per second, at least one', () => {
  assert.equal(frameCount(shot), 30);
  assert.equal(frameCount({ seconds: 60, fps: 30 }), 1800);
  assert.equal(frameCount({ seconds: 0, fps: 30 }), 1);
});

test('cameraAt starts at from and ends at to', () => {
  assert.deepEqual(cameraAt(shot, 0), shot.from);
  const end = cameraAt(shot, 29);
  assert.deepEqual(end.center, shot.to.center);
  assert.equal(end.zoom, 15);
  assert.equal(end.pitch, 50);
  assert.equal(end.bearing, -10);
});

test('cameraAt moves in equal steps when linear', () => {
  const a = cameraAt(shot, 10).bearing - cameraAt(shot, 9).bearing;
  const b = cameraAt(shot, 20).bearing - cameraAt(shot, 19).bearing;
  assert.ok(Math.abs(a - b) < 1e-9);
  assert.ok(Math.abs(a - 10 / 29) < 1e-9);
});

test('cameraAt with inout starts slowly and still reaches the end', () => {
  const eased = { ...shot, ease: 'inout' };
  assert.ok(cameraAt(eased, 1).zoom - 14 < cameraAt(shot, 1).zoom - 14);
  assert.equal(cameraAt(eased, 29).zoom, 15);
});

test('cameraAt turns the short way round and holds still without a to', () => {
  const turn = { ...shot, from: { ...shot.from, bearing: 170 }, to: { ...shot.to, bearing: -170 } };
  assert.ok(Math.abs(cameraAt(turn, 29).bearing - 190) < 1e-9);
  const still = { seconds: 1, fps: 30, from: shot.from };
  assert.deepEqual(cameraAt(still, 15), shot.from);
});

test('cameraAt rejects an unknown ease', () => {
  assert.throws(() => cameraAt({ ...shot, ease: 'bounce' }, 3), /unknown ease/);
});

// ---- paths with several keys, tracks, frame state

import { cameraKeys, frameState, trackAt } from './film.js';

const path = {
  seconds: 4,
  fps: 30,
  keys: [
    { center: [10, 50], zoom: 11, pitch: 40, bearing: 350 },
    { center: [10.1, 50.05], zoom: 13, pitch: 55, bearing: 10 },
    { center: [10.15, 50.2], zoom: 14, pitch: 60, bearing: 40 },
  ],
};

test('keys without a time are spread evenly and bearings never take the long way round', () => {
  const keys = cameraKeys(path);
  const span = (frameCount(path) - 1) / path.fps;
  assert.deepEqual(keys.map((k) => k.t), [0, span / 2, span]);
  assert.deepEqual(keys.map((k) => k.bearing), [350, 370, 400]);
});

test('a path passes through every key', () => {
  const last = frameCount(path) - 1;
  const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);
  const start = cameraAt(path, 0);
  close(start.zoom, 11);
  close(start.center[0], 10);
  const end = cameraAt(path, last);
  close(end.zoom, 14);
  close(end.center[1], 50.2);
  close(end.bearing, 400);
  // 119 frames: the middle key lies between two frames, so check the frames around it bracket it.
  const before = cameraAt(path, Math.floor(last / 2));
  const after = cameraAt(path, Math.ceil(last / 2));
  assert.ok(before.zoom <= 13 + 1e-9 && after.zoom >= 13 - 1e-9);
});

test('a path moves without a jump between frames', () => {
  let previous = cameraAt(path, 0);
  for (let i = 1; i < frameCount(path); i += 1) {
    const now = cameraAt(path, i);
    assert.ok(Math.abs(now.zoom - previous.zoom) < 0.08, `zoom jumps at frame ${i}`);
    assert.ok(Math.abs(now.bearing - previous.bearing) < 1.2, `bearing jumps at frame ${i}`);
    assert.ok(now.pitch >= 0 && now.pitch <= 75);
    previous = now;
  }
});

test('keys with times hold the camera where two keys are equal', () => {
  const held = { seconds: 2, fps: 10, keys: [
    { t: 0, center: [1, 1], zoom: 10, pitch: 30, bearing: 0 },
    { t: 1, center: [2, 2], zoom: 12, pitch: 30, bearing: 0 },
    { t: 1.9, center: [2, 2], zoom: 12, pitch: 30, bearing: 0 },
  ] };
  assert.equal(cameraAt(held, 10).zoom, 12);
  assert.equal(cameraAt(held, 19).zoom, 12);
});

test('trackAt holds before and after its keys and moves smoothly between', () => {
  const track = [[1, 0], [3, 1]];
  assert.equal(trackAt(track, 0), 0);
  assert.equal(trackAt(track, 1), 0);
  assert.equal(trackAt(track, 2), 0.5);
  assert.equal(trackAt(track, 3), 1);
  assert.equal(trackAt(track, 9), 1);
  assert.ok(trackAt(track, 1.2) < 0.1, 'starts at rest');
  assert.equal(trackAt(0.3, 5), 0.3);
  assert.equal(trackAt(undefined, 5, 0.7), 0.7);
});

test('frameState gives camera, time and every track, and a shot without tracks gets the defaults', () => {
  const shot = { ...path, hazard: { layer: 'flood_river' }, tracks: { hazard: [[0, 0], [4, 1]], scene: 0.4 } };
  const state = frameState(shot, 60);
  assert.equal(state.time, 2);
  assert.equal(state.hazard, 0.5);
  assert.equal(state.scene, 0.4);
  assert.equal(state.hud, 1);
  assert.deepEqual(state.camera, cameraAt(shot, 60));
  assert.equal(frameState(path, 0).hazard, 0);
  assert.equal(frameState({ ...path, hazard: { layer: 'landslide' } }, 0).hazard, 1);
});

test('a camera path: cues add up over time and a simulation runs at its rate', async () => {
  const { cameraAtTime, cueState, scalePath, stopAt } = await import('./film.js');
  const path = {
    seconds: 100,
    fps: 30,
    keys: [
      { t: 0, name: 'start', center: [0, 0], zoom: 10, pitch: 30, bearing: 0 },
      { t: 100, name: 'end', center: [1, 2], zoom: 12, pitch: 50, bearing: 20 },
    ],
    cues: [{ t: 10, sim: 'river', step: 2 }, { t: 20, plan: 'plan' }, { t: 30, sim: 'evacuation', rate: 60 }, { t: 40, side: 'design' }, { t: 50, sim: null }],
  };
  assert.deepEqual(cameraAtTime(path, 50), { center: [0.5, 1], zoom: 11, pitch: 40, bearing: 10 });
  assert.equal(cueState(path, 5).sim, null);
  assert.deepEqual([cueState(path, 15).sim, cueState(path, 15).step, cueState(path, 15).plan], ['river', 2, 'today']);
  const evacuation = cueState(path, 45);
  assert.deepEqual([evacuation.sim, evacuation.step, evacuation.plan, evacuation.side, evacuation.simTime], ['evacuation', undefined, 'plan', 'design', 900]);
  assert.deepEqual([cueState(path, 60).sim, cueState(path, 60).plan, cueState(path, 60).simTime], [null, 'plan', 0]);
  assert.deepEqual([stopAt(path, 0), stopAt(path, 99), stopAt(path, 100)], ['start', 'start', 'end']);
  const short = scalePath(path, 50);
  assert.deepEqual([short.seconds, short.keys[1].t, short.cues[2].t, short.cues[2].rate], [50, 50, 15, 120]);
  assert.equal(cueState(short, 22.5).simTime, 900);
});

test('a replay shot gives every frame its hour, from the first to the last', async () => {
  const { frameState } = await import('./film.js');
  const replayShot = { ...shot, replay: { from: 10, to: 70 } };
  assert.equal(frameState(replayShot, 0).replay, 10);
  assert.equal(frameState(replayShot, 29).replay, 70);
  assert.equal(frameState(shot, 0).replay, null);
});
