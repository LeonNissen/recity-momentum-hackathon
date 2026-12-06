import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { buildHarbour, cleanLegacy, installHarbour } from '../future/harbour/index.js';

const h = buildHarbour();
test('the bay is instanced, bounded and finite in each scenario', () => {
  const m = new T.Matrix4();
  for (const g of Object.values(h.groups)) {
    let instances = 0;
    for (const b of g.children) {
      assert.ok(b.isInstancedMesh && b.boundingSphere.radius > 0);
      instances += b.count;
      for (let i = 0; i < b.count; i++) {
        b.getMatrixAt(i, m);
        assert.ok(m.elements.every(Number.isFinite) && m.determinant() > 0);
      }
    }
    assert.ok(instances > g.children.length * 5);
  }
});
test('only Today fills the surveyed marina apron and uses Smith Cove for cruise berthing', () => {
  const has = (group, name, x, y) =>
    group.children.some(
      (m) =>
        m.name === name &&
        Array.from({ length: m.count }, (_, i) => i).some((i) => {
          const t = new T.Matrix4();
          m.getMatrixAt(i, t);
          return Math.hypot(t.elements[12] - x, t.elements[13] - y) < 1;
        }),
    );
  for (const [phase, g] of Object.entries(h.groups)) {
    assert.equal(has(g, 'basin', -3752, 2333), phase === 'today');
    assert.equal(has(g, 'hull', -3178, 2247), phase === 'today');
    assert.equal(has(g, 'hull', -601, 335), phase === 'shared');
  }
});
test('the old straight seawall stays in Today and proposed landings reach the inland path', () => {
  // Probe inside the decks in local east/north/elevation coordinates. Checking
  // the entire span catches a gap between the floating landing and the bank.
  function decks(group) {
    const inverse = [];
    for (const mesh of group.children) {
      if (mesh.name !== 'box' || mesh.userData.contact) continue;
      for (let i = 0; i < mesh.count; i++) {
        const m = new T.Matrix4();
        mesh.getMatrixAt(i, m);
        inverse.push(m.invert());
      }
    }
    return (x, y, z) =>
      inverse.some((m) => {
        const p = new T.Vector3(x, y, z).applyMatrix4(m);
        return Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) <= 0.501;
      });
  }
  const plan = decks(h.groups.plan);
  assert.ok(decks(h.groups.today)(-1970, 1698.5, 1.2));
  assert.ok(!decks(h.groups.shared)(-1970, 1698.5, 1.2));
  assert.ok(!plan(-1970, 1698.5, 1.2));
  for (let d = 12; d <= 338; d += 2) {
    const z = 2.6 - (0.92 * Math.max(0, d - 310.4)) / 28;
    assert.ok(plan(-3810 + 0.156434 * d, 2154 + 0.987688 * d, z), 'Smith Cove at ' + d);
  }
  for (let d = -30; d <= 82; d += 2) {
    assert.ok(plan(-652 + 0.642788 * d, 454 + 0.766044 * d, 3.3), 'Bell Harbor at ' + d);
  }
});
test('near detail drops out at bay scale and returns on approach', () => {
  const camera = new T.PerspectiveCamera(),
    meshes = h.groups.shared.children;
  camera.position.set(-8000, 6500, 1300);
  h.update(camera);
  assert.ok(meshes.filter((m) => m.userData.range).every((m) => !m.visible));
  assert.ok(meshes.filter((m) => !m.userData.range).every((m) => m.visible));
  camera.position.set(-45, 65, 155);
  h.update(camera);
  assert.ok(meshes.some((m) => m.userData.range === 900 && m.visible));
});
test('legacy cleanup preserves the Needle and nearby geometry even in translated tiles', () => {
  const g = new T.BufferGeometry(),
    m = new T.Mesh(g);
  m.position.set(-37, 0, 156);
  g.setAttribute(
    'position',
    new T.Float32BufferAttribute(
      [
        0, 0, 0, 1, 1, 1, 2, 0, 1, -520, 0, -1580, -521, 0, -1580, -520, 1, -1581, 18, 0, 0, 19, 0, 0, 20, 1,
        0,
      ],
      3,
    ),
  );
  g.setIndex([0, 1, 2, 3, 4, 5, 6, 7, 8]);
  cleanLegacy('Rebuilt_roofs', m);
  assert.deepEqual([...g.index.array], [3, 4, 5, 6, 7, 8]);
  cleanLegacy('Seattle_landmarks', m);
  assert.deepEqual([...g.index.array], [3, 4, 5]);
});
test('new exports retain the source water material for unrelated surfaces', () => {
  const groups = Object.fromEntries(['shared', 'plan', 'today'].map((k) => [k, new T.Group()]));
  const bay = installHarbour(groups, false),
    material = new T.MeshStandardMaterial(),
    water = new T.Mesh(new T.BoxGeometry(), material);
  bay.register('Lakes_and_Sound', water);
  assert.notEqual(water.material, material);
  const ground = new T.Mesh(water.geometry, material);
  bay.register('Ground', ground);
  assert.equal(ground.material, material);
});

test('Pier 57 has one set of 42 upright glazed cabins', () => {
  const matrix = new T.Matrix4(),
    heights = [];
  for (const mesh of h.groups.shared.children) {
    if (mesh.name !== 'drum') continue;
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, matrix);
      const e = matrix.elements;
      if (Math.hypot(e[12] + 45, e[13] + 156) > 26 || Math.abs(e[10] - 1.35) > 0.001) continue;
      assert.equal(Math.hypot(e[8], e[9]), 0);
      heights.push(e[14]);
    }
  }
  assert.equal(heights.length, 42);
  assert.ok(Math.min(...heights) > 3 && Math.max(...heights) > 54);
});

test('moored and moving hull envelopes stay separate within each scenario', () => {
  // Conservative oriented rectangles around waterline hulls, ignoring their
  // paint bands, raised decks and shadow decals.
  const hulls = [];
  for (const [phase, g] of Object.entries(h.groups))
    for (const mesh of g.children) {
      if (!['hull', 'ferry'].includes(mesh.name) || mesh.userData.contact) continue;
      for (let i = 0; i < mesh.count; i++) {
        const m = new T.Matrix4();
        mesh.getMatrixAt(i, m);
        const e = m.elements;
        if (
          e[14] - e[10] / 2 >= 0 &&
          !(phase === 'today' && e[13] > 2200 && e[12] < -3400 && e[14] - e[10] / 2 < 1)
        )
          continue;
        hulls.push({
          phase,
          p: new T.Vector2(e[12], e[13]),
          axes: [
            new T.Vector2(e[0], e[1]).multiplyScalar(0.5),
            new T.Vector2(e[4], e[5]).multiplyScalar(0.5),
          ],
        });
      }
    }
  const extent = (shape, n) => Math.abs(shape.axes[0].dot(n)) + Math.abs(shape.axes[1].dot(n));
  assert.ok(hulls.length > 300);
  for (let i = 0; i < hulls.length; i++)
    for (const b of hulls.slice(i + 1)) {
      const a = hulls[i];
      if (a.phase !== b.phase && a.phase !== 'shared' && b.phase !== 'shared') continue;
      const delta = a.p.clone().sub(b.p);
      assert.ok(
        [...a.axes, ...b.axes].some((n) => Math.abs(delta.dot(n)) >= extent(a, n) + extent(b, n)),
        JSON.stringify([a.p, b.p]),
      );
    }
});
