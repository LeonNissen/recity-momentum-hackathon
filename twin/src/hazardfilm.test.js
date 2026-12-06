import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  REVEALS,
  arrivalAtOnce,
  arrivalByClass,
  arrivalByOrder,
  depthStrength,
  stagedDepth,
  strengthAt,
  strengthPixels,
  zoneStrength,
} from './hazardfilm.js';

const f32 = (...values) => Float32Array.from(values);
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, `${a} is not ${b}`);

test('stagedDepth is dry at 0, each stage grid at its step and the worst case at 1', () => {
  const stages = [f32(0, 1, NaN), f32(0.5, 2, 1), f32(1.5, 4, 3)];
  assert.deepEqual([...stagedDepth(stages, 0)], [0, 0, 0]);
  [...stagedDepth(stages, 1 / 3)].forEach((value, i) => near(value, [0, 1, 0][i]));
  [...stagedDepth(stages, 2 / 3)].forEach((value, i) => near(value, [0.5, 2, 1][i]));
  assert.deepEqual([...stagedDepth(stages, 1)], [1.5, 4, 3]);
  // Half way between the second and the third grid.
  [...stagedDepth(stages, 5 / 6)].forEach((value, i) => near(value, [1, 3, 2][i]));
});

test('stagedDepth with the worst case alone rises from 0 to it', () => {
  assert.deepEqual([...stagedDepth([f32(2, 0)], 0.5)], [1, 0]);
});

test('arrivalByOrder fills the zone from the smallest order value, by rank', () => {
  const zone = f32(1, 0, 0.5, 1, NaN);
  const elevation = f32(30, 1, 2, 10, 0);
  const arrival = arrivalByOrder(zone, elevation);
  assert.equal(arrival[2], 0); // lowest ground in the zone
  assert.equal(arrival[3], 0.5);
  assert.equal(arrival[0], 1);
  assert.ok(Number.isNaN(arrival[1]) && Number.isNaN(arrival[4]), 'cells outside the zone never arrive');
});

test('arrivalByClass brings the most severe class first', () => {
  const zone = f32(1, 1, 1, 0);
  const classes = Int8Array.from([4, 3, 2, 4]);
  const arrival = arrivalByClass(zone, classes, { first: 0.1, last: 0.9 });
  near(arrival[0], 0.1);
  near(arrival[1], 0.5);
  near(arrival[2], 0.9);
  assert.ok(Number.isNaN(arrival[3]));
  // One class only: everything at the first step.
  near(arrivalByClass(f32(1, 1), Int8Array.from([3, 3]))[1], 0.1);
});

test('strengthAt shows nothing at amount 0 and everything at amount 1', () => {
  for (const arrival of [0, 0.3, 1]) {
    assert.equal(strengthAt(arrival, 0), 0);
    assert.equal(strengthAt(arrival, 1), 1);
  }
  assert.equal(strengthAt(NaN, 1), 0);
  assert.equal(strengthAt(0.5, 0.4), 0);
  const edge = strengthAt(0.5, 0.5);
  assert.ok(edge > 0 && edge < 1, 'a soft edge, not a pop');
});

test('zoneStrength at amount 1 is the zone exactly: every zone cell shown, no other', () => {
  const zone = f32(1, 0, 0.2, NaN);
  const full = zoneStrength(zone, arrivalAtOnce(zone), 1, 1);
  assert.ok(full[0] > 0 && full[2] > 0);
  assert.equal(full[1], 0);
  assert.equal(full[3], 0);
  assert.ok(full[0] > full[2], 'a cell fully in the zone shows stronger than one partly in it');
});

test('depthStrength leaves a film of water undrawn and saturates at the full depth', () => {
  const strength = depthStrength(f32(0, 0.02, 1.5, 9), 3);
  assert.equal(strength[0], 0);
  assert.equal(strength[1], 0);
  near(strength[2], 0.625);
  assert.equal(strength[3], 1);
});

test('strengthPixels is transparent where nothing shows', () => {
  const pixels = strengthPixels(f32(0, 1), [10, 20, 30], { minAlpha: 50, maxAlpha: 200 });
  assert.deepEqual([...pixels], [0, 0, 0, 0, 10, 20, 30, 200]);
});

test('every reveal names what is ours on screen', () => {
  for (const [id, spec] of Object.entries(REVEALS)) {
    assert.ok(spec.note.length > 20, `${id} has no note`);
    assert.ok(['stages', 'order', 'classes', 'fade'].includes(spec.reveal));
  }
  assert.equal(REVEALS.flood_river.stages.length, REVEALS.flood_river.stageLabels.length);
});
