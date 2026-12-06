import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { indexSurface, caps, key } from '../future/summer-index.js';
import { buildTile, kit } from '../future/summer-objects.js';

const materials = { material: (name) => new T.MeshStandardMaterial({ name }) };
function mesh(points, faces) {
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(points.flat(), 3));
  g.setIndex(faces);
  return new T.Mesh(g, new T.MeshStandardMaterial());
}
const parcel = [
  [5, 7, 5],
  [65, 7, 5],
  [65, 7, 47],
  [5, 7, 47],
];
const faces = [0, 1, 2, 0, 2, 3];
test('street props stop where the detailed city terrain ends', () => {
  const tiles = new Map();
  const street = mesh([[10, 0, 10], [50, 0, 10], [50, 0, 19], [10, 0, 19]], faces);
  street.geometry.setAttribute('uv', new T.Float32BufferAttribute([0, 0, 0, 1, 1, 1, 1, 0], 2));
  indexSurface(tiles, 'shared', 'Streets', street, materials);
  const tile = tiles.get(0);
  assert.equal(buildTile(tile, [tile], 'plan', kit(null)).children.length, 0);
  const ground = mesh(parcel.map(([x, , z]) => [x, 0, z]), faces);
  indexSurface(tiles, 'shared', 'Ground', ground, materials);
  assert.ok(buildTile(tile, [tile], 'plan', kit(null)).children.length > 0);
});

test('a seven-metre warehouse keeps its footprint and gets roof equipment only in its own scenario', () => {
  const tiles = new Map(),
    m = mesh(parcel, faces);
  indexSurface(tiles, 'today', 'Seattle_roofs', m, materials);
  assert.deepEqual(Array.from(m.geometry.attributes.position.array), parcel.flat());
  assert.deepEqual(Array.from(m.geometry.index.array), faces);
  const t = tiles.get(0),
    part = t.parts[0];
  assert.equal(caps(part.source, part.list)[0].length, 4);
  const resources = kit(null);
  assert.equal(buildTile(t, [t], 'plan', resources).children.length, 0);
  const first = buildTile(t, [t], 'today', resources),
    second = buildTile(t, [t], 'today', resources);
  const boxes = first.getObjectByName('Illustrative box');
  assert.ok(boxes.count > 12);
  assert.deepEqual(boxes.instanceMatrix.array, second.getObjectByName('Illustrative box').instanceMatrix.array);
  assert.ok(first.getObjectByName('Illustrative shade').count > 4);
});
test('streamed quantized coordinates use world metres and stable roof finishes across vertex orders', () => {
  const tiles = new Map(),
    full = mesh(parcel, faces),
    stream = mesh(
      [
        [30, 0, 21],
        [0, 0, 21],
        [0, 0, 0],
        [30, 0, 0],
      ],
      [2, 3, 0, 2, 0, 1],
    );
  stream.position.set(5, 7, 5);
  stream.scale.setScalar(2);
  indexSurface(new Map(), 'shared', 'Seattle_roofs', full, materials);
  indexSurface(tiles, 'shared', 'Seattle_roofs_1', stream, materials, true);
  const p = tiles.get(0).parts[0].source.p;
  assert.equal(p.getX(0), 65);
  assert.equal(p.getY(0), 7);
  assert.equal(p.getZ(0), 47);
  for (const name of ['color', 'standingSeam'])
    assert.deepEqual(stream.geometry.attributes[name].array, full.geometry.attributes[name].array);
});
test('overview roofs have finishes without duplicate prop batches', () => {
  const tiles = new Map(),
    m = mesh(parcel, faces);
  indexSurface(tiles, 'plan', 'Rebuilt_roofs', m, materials, true, true);
  assert.equal(tiles.size, 0);
  assert.equal(m.material.name, 'roof');
  assert.ok(m.geometry.attributes.uv.array.every(Number.isFinite));
  assert.notEqual(key(-1, 1), key(1, 1));
});
test('pitched caps receive no floating flat-roof equipment', () => {
  const tiles = new Map(),
    m = mesh(
      parcel.map(([x, y, z], i) => [x, y + i, z]),
      faces,
    );
  indexSurface(tiles, 'shared', 'Rebuilt_roofs', m, materials);
  const t = tiles.get(0);
  assert.equal(buildTile(t, [t], 'today', kit(null)).children.length, 0);
});
test('courtyard voids remain clear of equipment', () => {
  const hole = [
      [20, 7, 15],
      [50, 7, 15],
      [50, 7, 37],
      [20, 7, 37],
    ],
    indices = [];
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    indices.push(i, j, j + 4, i, j + 4, i + 4);
  }
  const tiles = new Map(),
    m = mesh([...parcel, ...hole], indices);
  indexSurface(tiles, 'shared', 'Seattle_roofs', m, materials);
  const t = tiles.get(0),
    g = buildTile(t, [t], 'plan', kit(null));
  for (const mesh of g.children)
    for (let i = 0; i < mesh.count; i++) {
      const a = new T.Matrix4();
      mesh.getMatrixAt(i, a);
      const [x, y, z] = new T.Vector3().setFromMatrixPosition(a).toArray();
      assert.ok(Number.isFinite(x + y + z));
      assert.ok(!(x > 20.01 && x < 49.99 && z > 15.01 && z < 36.99));
    }
});

test('walks, crossings and unpaired terrain-cut road faces reserve space without spawning street props', () => {
  const tiles = new Map();
  for (const name of ['Paths', 'Greenways', 'Park_trails', 'Street_links', 'Local_crossings', 'Streets']) {
    indexSurface(tiles, 'plan', name, mesh(parcel, [0, 1, 2]), materials, true);
  }
  const tile = tiles.get(0);
  assert.equal(tile.parts.length, 6);
  assert.ok(tile.parts.every(({ source }) => source.kind === 'reserved'));
  assert.equal(buildTile(tile, [tile], 'plan', kit(null)).children.length, 0);
});
