import assert from 'node:assert/strict';
import { test } from 'node:test';
import { caption, levelAt, nextStop, notchOf, interpolate, numberRows, position, snap, weights } from '../future/severity.js';

const step = (value, today, plan, label) => ({ value, today, plan, buildingsToday: today, buildingsPlan: plan, label, is_: label });
const sea = {
  label: 'Sea level and storm tide',
  unit: 'm',
  scale: { min: 0, max: 3.517 },
  steps: [step(0, 0, 0, '+0.00 m'), step(0.5, 897, 0, '+0.50 m'), step(0.976, 954, 0, '+0.98 m'), step(3.517, 2727, 934, '+3.52 m')],
};
const river = {
  label: 'River flood',
  unit: 'notch',
  scale: { min: 0, max: 10 },
  steps: [step(3, 5494, 8, '1 in 10 years'), step(7, 9303, 8, '1 in 100 years'), step(10, 11872, 8, '1 in 500 years')],
};
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);

test('sea: 0-10 is linear from 0 m to the worst case and back', () => {
  near(levelAt(sea, 10), 3.517);
  near(levelAt(sea, 5), 1.7585);
  near(notchOf(sea, levelAt(sea, 2.3)), 2.3);
});

test('a computed run shows its own numbers, both cities', () => {
  const c = caption(sea, notchOf(sea, 0.976));
  assert.equal(c.kind, 'computed');
  assert.deepEqual([c.numbers.today, c.numbers.plan], [954, 0]);
  const top = caption(river, 10);
  assert.deepEqual([top.numbers.today, top.numbers.plan], [11872, 8]);
});

test('between two runs the picture blends, the numbers are the last run below and say so', () => {
  const c = caption(river, 5);
  assert.equal(c.kind, 'between');
  assert.equal(c.numbers.today, 5494);
  assert.match(c.note, /last run below/);
  assert.deepEqual(weights(river, 5), [0.5, 0.5, 0]);
  near(position(sea, notchOf(sea, 0.738)).index, 1.5);
});

test('below the first river run nothing is counted and the water rises from dry ground', () => {
  const c = caption(river, 1.5);
  assert.equal(c.kind, 'drawn');
  assert.equal(c.numbers, null);
  assert.deepEqual(weights(river, 1.5), [0.5, 0, 0]);
  assert.equal(caption(river, 0).kind, 'off');
  assert.deepEqual(weights(river, 0), [0, 0, 0]);
});

test('at a computed run the weights stand on that run alone', () => {
  assert.deepEqual(weights(river, 7), [0, 1, 0]);
  assert.deepEqual(weights(river, 10), [0, 0, 1]);
  assert.equal(position(sea, 10).index, 3);
});

test('the slider snaps onto a run near it, the [ ] keys jump between runs', () => {
  near(snap(sea, 2.7), notchOf(sea, 0.976));
  assert.equal(snap(river, 6.9), 7);
  assert.equal(snap(river, 6.5), 6.5);
  assert.equal(nextStop(river, 0, 1), 3);
  assert.equal(nextStop(river, 3, 1), 7);
  assert.equal(nextStop(river, 5, -1), 3);
  assert.equal(nextStop(river, 3, -1), 0);
  assert.equal(nextStop(river, 10, 1), 10);
});

test('number rows mark the scenario on screen and add the fixed context rows', () => {
  const step = { rows: [['Residents in water today', '9,303', 'today'], ['Residents in water, new city', '8', 'plan'], ['Rain', '4 mm', null]] };
  const rows = numberRows(step, 'plan', [['Residents in the zone today', '1', 'today']]);
  assert.deepEqual(rows.map((r) => r[1]), ['9,303', '8', '4 mm', '1']);
  assert.deepEqual(rows.map((r) => r[2]), [false, true, false, false]);
  assert.deepEqual(numberRows(null, 'plan'), []);
});

test('the ground threshold follows its table between notches', () => {
  const table = [[0, 5], [3, 3.5], [6, 2.5], [10, 1.5]];
  assert.equal(interpolate(table, 0), 5);
  assert.equal(interpolate(table, 3), 3.5);
  assert.equal(interpolate(table, 4.5), 3);
  assert.equal(interpolate(table, 10), 1.5);
  assert.equal(interpolate(table, 12), 1.5);
  assert.equal(interpolate(undefined, 3), null);
});
