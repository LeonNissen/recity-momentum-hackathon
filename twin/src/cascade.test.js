import test from 'node:test';
import assert from 'node:assert/strict';
import { Batch } from '../future/cascade/batch.js';
import { pair, satellite } from '../future/cascade/towers.js';

const batches = () =>
  Object.fromEntries(
    'glass sprays wood stone pavers frame rail screen post trunk soil mullion zinc'
      .split(' ')
      .map((k) => [k, new Batch()]),
  );
function valid(b) {
  for (const [name, { p, uv, ids, colors }] of Object.entries(b)) {
    assert.equal(uv.length * 3, p.length * 2, name);
    assert.equal(colors.length, p.length, name);
    assert.ok(p.every(Number.isFinite) && uv.every(Number.isFinite), name);
    assert.ok(
      ids.every((i) => i >= 0 && 3 * i < p.length),
      name,
    );
  }
  for (const name of ['glass', 'sprays', 'pavers', 'frame', 'rail']) assert.ok(b[name].ids.length, name);
}
test('Cascade variants keep their shafts on the podium and finish with a level paved roof', () => {
  const outlines = new Set();
  for (let variant = 0; variant < 3; variant++) {
    const b = batches();
    satellite(b, { x: 120, y: 300, angle: 0.72, base: 40, height: 148, radius: 16, source: 35, variant });
    valid(b);
    const p = b.glass.p;
    for (let i = 0; i < p.length; i += 3) assert.ok(Math.hypot(p[i] - 120, p[i + 2] + 300) < 16);
    const paving = b.pavers.p.filter((_, i) => i % 3 === 1);
    assert.equal(Math.max(...paving), 188);
    outlines.add(p.slice(0, 12).join(','));
  }
  assert.equal(outlines.size, 3);
});
test('both planted crossings span the gateway gap at their intended heights', () => {
  const b = batches();
  pair(b, [89.27, 55.38], [236.79, 379.53]);
  valid(b);
  const p = b.glass.p,
    mid = [];
  for (let i = 0; i < p.length; i += 3) if (Math.abs(p[i] - 688) < 2) mid.push(p[i + 1]);
  for (const y of [236.79, 379.53])
    for (const edge of [y - 4, y + 4]) assert.ok(mid.some((z) => Math.abs(z - edge) < 0.001));
});
