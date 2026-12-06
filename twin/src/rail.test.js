import test from 'node:test';
import assert from 'node:assert/strict';
import { Vector3 } from 'three';
import { railway, shuttle, track } from '../future/rail.js';

test('loop wraps both bogies continuously across the seam', () => {
  const route = track(
    [
      [0, 0, 0],
      [100, 0, 0],
      [100, 100, 0],
      [0, 0, 0],
    ],
    true,
  );
  assert.ok(route.at(-3).distanceTo(route.at(route.length - 3)) < 1e-8);
  assert.ok(route.at(route.length + 3).distanceTo(route.at(3)) < 1e-8);
});

test('shuttle dwells at a platform and stays inside both buffers through reversals', () => {
  const service = shuttle(500, 40, [150, 350]);
  const arrival = service.offset(150);
  assert.equal(service.at(arrival + 5), 150);
  let previous = service.at(0);
  for (let i = 1; i < 12000; i++) {
    const current = service.at(i / 20);
    assert.ok(current >= 40 && current <= 460);
    assert.ok(Math.abs(current - previous) <= 21 / 20 + 1e-8);
    previous = current;
  }
});

test('all four cars retain spacing and orientation when the shuttle reverses', () => {
  const { group, step } = railway(
    [
      {
        kind: 'sky',
        pts: [
          [0, 0, 0],
          [240, 0, 0],
        ],
        stops: [120],
      },
    ],
    new Vector3(),
  );
  assert.equal(group.children.length, 4);
  for (let i = 0; i < 400; i++) {
    step(0.5);
    const cars = group.children;
    for (let j = 1; j < cars.length; j++) {
      assert.ok(Math.abs(cars[j].position.x - cars[j - 1].position.x - 18.1) < 1e-7);
      assert.equal(cars[j].quaternion.w, 1);
    }
  }
});

test('terminal platforms are the only reversal points in a fitted service', () => {
  const service = shuttle(500, 39, [47, 210, 455], true);
  for (const stop of [47, 210, 455]) {
    const t = service.offset(stop);
    assert.equal(service.at(t + 5), stop);
  }
  const positions = Array.from({ length: 12000 }, (_, i) => service.at(i / 20));
  assert.equal(Math.min(...positions), 47);
  assert.equal(Math.max(...positions), 455);
  assert.throws(() => shuttle(500, 39, [20, 455], true));
});
