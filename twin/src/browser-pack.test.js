import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { gunzipSync } from 'node:zlib';
import { Document, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
import { buildBrowserPackage } from '../future/browser-pack.mjs';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const indices = new Uint16Array([
  0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7,
  0, 1, 5, 0, 5, 4, 3, 7, 6, 3, 6, 2,
  0, 4, 7, 0, 7, 3, 1, 2, 6, 1, 6, 5,
]);
const cube = x => new Float32Array([
  x, 0, 100, x + 12, 0, 100, x + 12, 0, 112, x, 0, 112,
  x, 20, 100, x + 12, 20, 100, x + 12, 20, 112, x, 20, 112,
]);
const uvRange = new Float32Array([2, -3, 12, -3, 12, 17, 2, 17, 2, -3, 12, -3, 12, 17, 2, 17]);

async function fixture(t, { today = false, context = true, tinyRoof = false, distantPiers = false } = {}) {
  const folder = await mkdtemp(join(tmpdir(), 'seattle-browser-pack-test-'));
  t.after(() => rm(folder, { recursive: true }));
  const document = new Document();
  document.createBuffer();
  const scene = document.createScene();
  document.getRoot().setDefaultScene(scene);
  document.getRoot().setExtras({ planId: 'synthetic-plan', modelId: 'synthetic-model', filmGroupContract: ['Shared', 'Today', 'Proposed'] });
  const image = await sharp({ create: { width: 2, height: 2, channels: 4, background: '#b3b39cff' } }).png().toBuffer();
  const texture = document.createTexture('brick albedo').setImage(image).setMimeType('image/png');
  const material = document.createMaterial('brick').setBaseColorTexture(texture).setDoubleSided(true);
  function add(name, phase, positions, faces, uv) {
    const primitive = document.createPrimitive().setMaterial(material)
      .setIndices(document.createAccessor().setType('SCALAR').setArray(faces))
      .setAttribute('POSITION', document.createAccessor().setType('VEC3').setArray(positions))
      .setAttribute('COLOR_0', document.createAccessor().setType('VEC4').setNormalized(true)
        .setArray(new Uint8Array(positions.length / 3 * 4).fill(180)));
    if (uv) primitive.setAttribute('TEXCOORD_0', document.createAccessor().setType('VEC2').setArray(uv));
    const mesh = document.createMesh(name).addPrimitive(primitive);
    scene.addChild(document.createNode(name).setExtras({ phase })
      .addChild(document.createNode(name + ' tile').setMesh(mesh)));
  }
  add(today ? 'Original ground' : 'Rebuilt masonry', today ? 'today' : 'plan', cube(100), indices, uvRange);
  if (!today) add('Rebuilt timber', 'plan', cube(5000), indices, uvRange);
  if (tinyRoof) add('Rebuilt roofs', 'plan', new Float32Array([100, 22, 100, 104, 22, 100, 100, 22, 104]),
    new Uint16Array([0, 1, 2]));
  if (distantPiers) {
    const positions = [], faces = [];
    for (const x of [0, 3000, 6000]) {
      const offset = positions.length / 3;
      positions.push(x, 6, 100, x + 1.3, 6, 100, x + 1.3, -6, 100, x, -6, 100);
      faces.push(offset, offset + 1, offset + 2, offset, offset + 2, offset + 3);
    }
    add('Bridge piers', 'shared', new Float32Array(positions), new Uint16Array(faces));
  }
  if (context) add('Cascades', 'shared', new Float32Array([-100, -5, 0, 100, -5, 0, 100, -5, 200, -100, -5, 200]),
    new Uint16Array([0, 1, 2, 0, 2, 3]));
  const sourceName = today ? 'seattle-today-delta.glb' : 'seattle-2080.glb';
  const manifestName = today ? 'seattle-today-stream.json' : 'seattle-browser.json';
  await io.write(join(folder, sourceName), document);
  const plan = { planId: 'synthetic-plan', modelId: 'synthetic-model', fields: ['id', 'before', 'after'],
    cells: [['one', 12, 15], ['two', 20, 17]], summary: { population: 32, moved: 3 },
    architecture: { fields: ['source', 'cell'], buildings: [[1, 'one']] },
    views: [{ name: 'Skyline', eye: [-100, 100, 100], target: [100, 100, 10] }] };
  await writeFile(join(folder, 'seattle-plan.json'), JSON.stringify(plan));
  await writeFile(join(folder, 'seattle-2080-film.glb'), 'untouched full-detail film fixture');
  await writeFile(join(folder, 'Seattle-2080.blend'), 'untouched Blender fixture');
  return { folder, sourceName, manifestName, plan, sourceHash: digest(await readFile(join(folder, sourceName))) };
}

test('browser package preserves source and film files, inspection rows, phases and complete triangle assignment', async t => {
  const f = await fixture(t);
  const manifest = await buildBrowserPackage(f.folder);
  assert.equal(manifest.planId, f.plan.planId);
  assert.equal(manifest.modelId, f.plan.modelId);
  assert.equal(manifest.sourceTriangles, 26);
  assert.equal(manifest.tiles.length, 2);
  assert(manifest.context);
  assert.equal(digest(await readFile(join(f.folder, f.sourceName))), f.sourceHash);
  assert.equal(await readFile(join(f.folder, 'seattle-2080-film.glb'), 'utf8'), 'untouched full-detail film fixture');
  assert.equal(await readFile(join(f.folder, 'Seattle-2080.blend'), 'utf8'), 'untouched Blender fixture');
  const compactPlan = JSON.parse(gunzipSync(await readFile(join(f.folder, manifest.plan))));
  assert.deepEqual(compactPlan.cells, f.plan.cells);
  assert.deepEqual(compactPlan.summary, f.plan.summary);
  assert.deepEqual(compactPlan.fields, f.plan.fields);
  assert.equal(compactPlan.architecture, undefined);
  const assetPaths = [manifest.context.path, ...manifest.tiles.flatMap(tile => [tile.coarse.path, tile.detail.path])];
  for (const path of assetPaths) {
    const decoded = await io.read(join(f.folder, path));
    assert.equal(decoded.getRoot().getExtras().planId, f.plan.planId);
    assert.equal(decoded.getRoot().getExtras().modelId, f.plan.modelId);
    assert(decoded.getRoot().listScenes()[0].listChildren().every(node => ['plan', 'shared'].includes(node.getExtras().phase)));
    assert(decoded.getRoot().listMeshes().length > 0);
  }
  const sizes = await Promise.all(manifest.files.map(async path => (await stat(join(f.folder, path))).size));
  assert.equal(manifest.totalBytes, sizes.reduce((a, b) => a + b, 0));
  const cached = await buildBrowserPackage(f.folder);
  assert.deepEqual(cached, manifest);
});

test('a stale model identity is rejected before publishing a browser manifest', async t => {
  const f = await fixture(t);
  await writeFile(join(f.folder, 'seattle-plan.json'), JSON.stringify({ ...f.plan, modelId: 'stale-model' }));
  await assert.rejects(buildBrowserPackage(f.folder), { name: 'AssertionError' });
  await assert.rejects(stat(join(f.folder, 'seattle-browser.json')), { code: 'ENOENT' });
  assert.equal(digest(await readFile(join(f.folder, f.sourceName))), f.sourceHash);
});

test('detail tiles load external WebP maps and restore UVs that repeat outside the unit square', async t => {
  const f = await fixture(t);
  const manifest = await buildBrowserPackage(f.folder);
  for (const tile of manifest.tiles) {
    const bytes = await readFile(join(f.folder, tile.detail.path));
    const json = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
    assert(json.extensionsUsed.includes('EXT_texture_webp'));
    assert(json.extensionsRequired.includes('EXT_texture_webp'));
    const document = await io.read(join(f.folder, tile.detail.path));
    const primitive = document.getRoot().listMeshes()[0].listPrimitives()[0];
    const uv = primitive.getAttribute('TEXCOORD_0');
    assert(uv.getMinNormalized([]).every(value => value >= 0));
    assert(uv.getMaxNormalized([]).every(value => value <= 1));
    const material = primitive.getMaterial();
    const transform = material.getBaseColorTextureInfo().getExtension('KHR_texture_transform');
    assert.deepEqual(transform.getOffset(), [2, -3]);
    assert.deepEqual(transform.getScale(), [10, 20]);
    const restored = Array.from({ length: uv.getCount() }, (_, i) => uv.getElement(i, [])
      .map((value, axis) => value * transform.getScale()[axis] + transform.getOffset()[axis]));
    for (const [u, v] of restored) {
      assert(Math.min(Math.abs(u - 2), Math.abs(u - 12)) < .001);
      assert(Math.min(Math.abs(v + 3), Math.abs(v - 17)) < .001);
    }
    const texture = material.getBaseColorTexture();
    assert.equal(texture.getMimeType(), 'image/webp');
    assert.equal((await sharp(texture.getImage()).metadata()).format, 'webp');
    assert.match(texture.getURI(), /^texture-[a-f0-9]+\.webp$/);
    assert(manifest.files.some(path => path.endsWith('/' + texture.getURI())));
  }
});

test('Today packages support one tile and no regional context without modifying Proposed', async t => {
  const f = await fixture(t, { today: true, context: false });
  await writeFile(join(f.folder, 'seattle-2080.glb'), 'separate proposed source');
  const manifest = await buildBrowserPackage(f.folder, { sourceName: f.sourceName, manifestName: f.manifestName });
  assert.equal(manifest.context, null);
  assert.equal(manifest.tiles.length, 1);
  assert.equal(manifest.sourceTriangles, 12);
  assert.equal(manifest.coarseBytes, manifest.tiles[0].coarse.bytes);
  assert.equal(await readFile(join(f.folder, 'seattle-2080.glb'), 'utf8'), 'separate proposed source');
  assert.equal(digest(await readFile(join(f.folder, f.sourceName))), f.sourceHash);
  assert.equal(JSON.parse(await readFile(join(f.folder, f.manifestName), 'utf8')).version, manifest.version);
  for (const asset of [manifest.tiles[0].coarse, manifest.tiles[0].detail]) {
    const document = await io.read(join(f.folder, asset.path));
    assert(document.getRoot().listScenes()[0].listChildren().every(node => node.getExtras().phase === 'today'));
  }
});

test('tiny occupied roof primitives survive both LODs with nonempty encoder attributes', async t => {
  const f = await fixture(t, { tinyRoof: true, distantPiers: true });
  const manifest = await buildBrowserPackage(f.folder);
  assert.equal(manifest.sourceTriangles, 33);
  const tile = manifest.tiles.find(tile => tile.key === '0_0');
  for (const asset of [tile.coarse, tile.detail]) {
    const document = await io.read(join(f.folder, asset.path));
    const roof = document.getRoot().listScenes()[0].listChildren().find(node => node.getName() === 'Rebuilt roofs');
    assert(roof, 'Occupied roof must not disappear from either LOD');
    assert.equal(roof.listChildren()[0].getMesh().listPrimitives()[0].getIndices().getCount(), 3);
    const piers = document.getRoot().listScenes()[0].listChildren().find(node => node.getName() === 'Bridge piers');
    assert(piers, 'Widely spaced thin bridge piers must not collapse away');
    assert(piers.listChildren()[0].getMesh().listPrimitives()[0].getIndices().getCount() > 0);
    assert(document.getRoot().listAccessors().every(accessor => accessor.getCount() > 0));
  }
  assert.equal(digest(await readFile(join(f.folder, f.sourceName))), f.sourceHash);
  assert.equal(await readFile(join(f.folder, 'seattle-2080-film.glb'), 'utf8'), 'untouched full-detail film fixture');
});
