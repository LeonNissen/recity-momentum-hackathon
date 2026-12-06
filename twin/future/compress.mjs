// Browser-only, lossless meshopt copies. Full GLBs stay readable by Blender and
// the independent Python geometry audit. No geometry simplification or quantize
// transform is applied: positions, colours and UVs retain their original bits.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { rename, stat } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { buildBrowserPackage } from './browser-pack.mjs';

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression])
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });

const digest = (array) => createHash('sha256')
  .update(new Uint8Array(array.buffer, array.byteOffset, array.byteLength)).digest('hex');

function hierarchy(node) {
  return {
    name: node.getName(), extras: node.getExtras(), matrix: node.getMatrix(),
    children: node.listChildren().map(hierarchy),
  };
}

function inventory(document) {
  const root = document.getRoot();
  return {
    extras: root.getExtras(),
    scenes: root.listScenes().map((scene) => ({
      name: scene.getName(), extras: scene.getExtras(), children: scene.listChildren().map(hierarchy),
    })),
    images: root.listTextures().map((texture) => ({
      name: texture.getName(), type: texture.getMimeType(), hash: digest(texture.getImage()),
    })),
    primitives: root.listMeshes().flatMap((mesh) => mesh.listPrimitives().map((primitive) => ({
      mode: primitive.getMode(), material: primitive.getMaterial()?.getName(),
      attributes: primitive.listSemantics().map((semantic) => {
        const accessor = primitive.getAttribute(semantic);
        return [semantic, accessor.getType(), accessor.getNormalized(),
          accessor.getComponentType(), digest(accessor.getArray())];
      }),
    }))),
  };
}

function checkTriangles(before, after) {
  const source = before.getRoot().listMeshes().flatMap((mesh) => mesh.listPrimitives());
  const decoded = after.getRoot().listMeshes().flatMap((mesh) => mesh.listPrimitives());
  assert.equal(source.length, decoded.length, 'Primitive count changed');
  let triangles = 0;
  for (let p = 0; p < source.length; p++) {
    const a = source[p].getIndices()?.getArray();
    const b = decoded[p].getIndices()?.getArray();
    assert.equal(a?.length, b?.length, 'Index count changed');
    if (!a) continue;
    assert.equal(source[p].getMode(), 4, 'Expected indexed triangle architecture');
    // Meshopt's triangle codec may rotate a triangle's first index. This keeps
    // exactly the same oriented face and all its vertex attributes.
    for (let i = 0; i < a.length; i += 3) {
      const same = (a[i] === b[i] && a[i+1] === b[i+1] && a[i+2] === b[i+2]) ||
        (a[i] === b[i+1] && a[i+1] === b[i+2] && a[i+2] === b[i]) ||
        (a[i] === b[i+2] && a[i+1] === b[i] && a[i+2] === b[i+1]);
      assert(same, `Triangle ${i / 3} changed in primitive ${p}`);
    }
    triangles += a.length / 3;
  }
  return triangles;
}

async function compress(folder, sourceName, targetName) {
  const start = performance.now();
  const source = join(folder, sourceName), target = join(folder, targetName);
  const original = await stat(source);
  const document = await io.read(source);
  const expected = inventory(document);
  document.createExtension(EXTMeshoptCompression).setRequired(true)
    // QUANTIZE selects the codec's unfiltered path. Quantization is a separate
    // optional transform, deliberately omitted so all attributes are lossless.
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const pending = target + '.pending.glb';
  await io.write(pending, document);
  const decoded = await io.read(pending);
  assert.deepEqual(inventory(decoded), expected, 'Decoded attributes, images or scene metadata changed');
  const triangles = checkTriangles(document, decoded);
  const latest = await stat(source);
  assert(original.size === latest.size && original.mtimeMs === latest.mtimeMs,
    'Source export changed during compression; rebuild the browser copy');
  await rename(pending, target);
  const compressed = await stat(target);
  const report = {
    source: sourceName, browser: targetName, sourceBytes: original.size, browserBytes: compressed.size,
    ratio: Number((compressed.size / original.size).toFixed(4)),
    seconds: Number(((performance.now() - start) / 1000).toFixed(2)),
    triangles, primitives: expected.primitives.length,
    positionErrorM: 0, validation: 'All attribute bytes, oriented triangles, images and scene metadata preserved',
  };
  console.log(JSON.stringify(report));
  return report;
}

const folder = resolve(process.argv[2] ?? join(dirname(fileURLToPath(import.meta.url)), '../public/data/seattle'));
await compress(folder, 'seattle-2080.glb', 'seattle-2080-browser.glb');
await compress(folder, 'seattle-today-delta.glb', 'seattle-today-browser.glb');
await buildBrowserPackage(folder);
await buildBrowserPackage(folder, { sourceName: 'seattle-today-delta.glb', manifestName: 'seattle-today-stream.json' });
