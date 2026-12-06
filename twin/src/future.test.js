import assert from 'node:assert/strict';
import { test } from 'node:test';
import { corners, findCell, net } from '../future/cells.js';

const c = { x: 3304, y: 528, width: 67.5, depth: 100, angle: 0.4, before: 30.119, after: 141.495 };
test('inspection uses the rotated projected lot instead of a square bounding box', () => {
  assert.equal(findCell([c], 3304, 528), c);
  assert.equal(findCell([c], 3345, 570), undefined);
  for (const [x, y] of corners(c)) assert.equal(findCell([c], (x * 99 + c.x) / 100, (y * 99 + c.y) / 100), c);
});
test('population overlay distinguishes arrivals, departures and rounding noise', () => {
  assert.equal(net(c), 111.376);
  assert.equal(net({ ...c, after: 0 }), -30.119);
  assert.equal(net({ ...c, after: 30.1194 }), 0);
});
