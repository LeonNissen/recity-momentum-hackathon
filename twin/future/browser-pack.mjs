// Browser derivatives only. The source, film GLB and Blender exports are never written here.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir, rename, stat } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { Document, Format, Logger, NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTTextureWebP, KHRTextureTransform } from '@gltf-transform/extensions';
import { compactPrimitive, copyToDocument, createDefaultPropertyResolver, meshopt, prune, simplifyPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const silent = new Logger(Logger.Verbosity.ERROR);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder,
}).setLogger(silent);
const triangleCount = doc => doc.getRoot().listMeshes().reduce((n, mesh) => n + mesh.listPrimitives()
  .reduce((n, p) => n + (p.getIndices()?.getCount() ?? 0) / 3, 0), 0);

function simplifyNonempty(primitive, options) {
  // A tiny roof needs no reduction. Widely separated thin structures can also
  // collapse entirely under a relative error bound; retain their original mesh.
  if (Math.floor(primitive.getIndices().getCount() * options.ratio / 3) < 1) return false;
  const original = primitive.clone();
  simplifyPrimitive(primitive, options);
  const collapsed = primitive.getIndices().getCount() === 0;
  if (collapsed) primitive.copy(original);
  original.dispose();
  return collapsed;
}

export async function buildBrowserPackage(folder, { sourceName = 'seattle-2080.glb', manifestName = 'seattle-browser.json' } = {}) {
  await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
  const began = performance.now();
  const sourcePath = join(folder, sourceName);
  const sourceStat = await stat(sourcePath);
  const sourceBytes = await readFile(sourcePath);
  const planBytes = await readFile(join(folder, 'seattle-plan.json'));
  const version = hash(Buffer.concat([Buffer.from(hash(sourceBytes) + hash(planBytes)), await readFile(fileURLToPath(import.meta.url))]));
  const manifestPath = join(folder, manifestName);
  try {
    const old = JSON.parse(await readFile(manifestPath, 'utf8'));
    if (old.version === version) {
      await Promise.all(old.files.map(name => stat(join(folder, name))));
      console.log('Browser stream unchanged: ' + old.totalBytes + ' bytes');
      return old;
    }
  } catch (error) { if (error.code !== 'ENOENT') throw error; }
  const directory = 'browser-' + version.slice(0, 12);
  const out = join(folder, directory);
  await mkdir(out, { recursive: true });
  const document = await io.readBinary(sourceBytes);
  const plan = JSON.parse(planBytes);
  assert.equal(document.getRoot().getExtras().planId, plan.planId);
  assert.equal(document.getRoot().getExtras().modelId, plan.modelId);
  const files = new Map();
  async function save(name, bytes) {
    await writeFile(join(out, name), bytes);
    files.set(directory + '/' + name, bytes.byteLength);
    return directory + '/' + name;
  }
  // Keep all inspection/scoring rows; the 208k-building export audit table is not needed by the viewer.
  const { architecture: unused, ...browserPlan } = plan;
  const planURL = await save('plan.json.gz', gzipSync(JSON.stringify(browserPlan), { level: 6 }));
  // One shared texture per content hash, fetched and cached across every spatial tile and LOD.
  for (const texture of document.getRoot().listTextures()) {
    const image = texture.getImage();
    const regional = /^(Copernicus|Cascade glass)/.test(texture.getName());
    const bytes = await sharp(image).resize({ width: regional ? 2048 : 512, height: regional ? 2048 : 512,
      fit: 'inside', withoutEnlargement: true }).webp({ quality: 86, alphaQuality: 100 }).toBuffer();
    texture.setImage(bytes).setMimeType('image/webp').setURI('texture-' + hash(bytes).slice(0, 16) + '.webp');
  }
  const contextNames = new Set(['Proposed lakes', 'Proposed water', 'Cascades', 'Cascades edge', 'Sound beyond city', 'Lakes and Sound', 'Seattle landmarks', 'Rain court study']);
  const tiles = new Map(), context = [];
  let sourceTriangles = 0;
  for (const layer of document.getRoot().getDefaultScene().listChildren()) {
    layer.traverse(node => {
      const mesh = node.getMesh();
      if (!mesh) return;
      assert.deepEqual(node.getWorldMatrix(), [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1], 'Expected source in world coordinates');
      const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
      for (const p of mesh.listPrimitives()) {
        const a = p.getAttribute('POSITION');
        const lo = a.getMin([]), hi = a.getMax([]);
        for (let i = 0; i < 3; i++) { min[i] = Math.min(min[i], lo[i]); max[i] = Math.max(max[i], hi[i]); }
        sourceTriangles += p.getIndices().getCount() / 3;
      }
      // The viewer reconstructs these from the same instanced recipe. Keep the
      // baked version in download/film exports, out of both streamed LODs.
      if (layer.getName() === 'Elliott Bay') return;
      const item = { mesh, layer: layer.getName(), extras: layer.getExtras(), min, max };
      if (contextNames.has(layer.getName())) context.push(item);
      else {
        // The exporter already assigns each triangle to exactly one 3.6km tile.
        const x = Math.floor((min[0] + max[0]) / 2 / 3600), z = Math.floor((min[2] + max[2]) / 2 / 3600);
        const key = x + '_' + z;
        if (!tiles.has(key)) tiles.set(key, []);
        tiles.get(key).push(item);
      }
    });
  }
  assert.equal(sourceTriangles, triangleCount(document), 'Every source triangle must belong to one tile or context');
  async function writeAsset(name, items, coarse) {
    const doc = new Document().setLogger(silent);
    doc.getRoot().setExtras({ planId: plan.planId, modelId: plan.modelId });
    const scene = doc.createScene();
    const resolver = createDefaultPropertyResolver(doc, document), layers = new Map(), meshRoles = new Map();
    for (const item of items) {
      if (coarse && /^(Cascade (mullion|screen|rail|trunk)|Solar|Meadow flowers|Sedges|Park habitat|Rebuilt (frames|reveals|shopfronts|living screens))$/.test(item.layer)) continue;
      const copied = copyToDocument(doc, document, [item.mesh], resolver).get(item.mesh);
      meshRoles.set(copied, item.layer);
      if (!layers.has(item.layer)) {
        const layer = doc.createNode(item.layer).setExtras(item.extras);
        scene.addChild(layer);
        layers.set(item.layer, layer);
      }
      layers.get(item.layer).addChild(doc.createNode(item.layer).setMesh(copied));
    }
    // Normalize repeated UVs per primitive, then restore their range in the material.
    // This lets meshopt use 16-bit UVs even when a street/facade repeats thousands of times.
    const transforms = doc.createExtension(KHRTextureTransform);
    for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
      const materialName = p.getMaterial().getName();
      const texturedOverview = /^(Copernicus|USDA NAIP|foliage|Cascade (glass|sprays))/.test(materialName);
      if (coarse && !texturedOverview) {
        const material = p.getMaterial().clone();
        material.setName(materialName + ' distant');
        material.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null);
        material.setMetallicFactor(0).setRoughnessFactor(.85);
        p.setMaterial(material).setAttribute('TEXCOORD_0', null);
        // Browser overview merges projection and colour seams before simplification.
        // This changes shading only; original outlines and high-detail UVs remain in the detail tile.
        const positions = p.getAttribute('POSITION').getArray();
        const remap = MeshoptSimplifier.generatePositionRemap(positions, 3);
        p.getIndices().setArray(Uint32Array.from(p.getIndices().getArray(), index => remap[index]));
        compactPrimitive(p);
      }
      const uv = p.getAttribute('TEXCOORD_0');
      if (!uv) continue;
      const min = uv.getMin([]), max = uv.getMax([]), span = max.map((v,i) => Math.max(v-min[i], 1e-6));
      const array = uv.getArray().slice();
      for (let i = 0; i < array.length; i++) array[i] = (array[i] - min[i%2]) / span[i%2];
      p.setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(array));
      const material = p.getMaterial().clone();
      material.setName(material.getName() + ' uv ' + hash(Buffer.from(JSON.stringify([min,span]))).slice(0,10));
      p.setMaterial(material);
      for (const info of [material.getBaseColorTextureInfo(), material.getNormalTextureInfo(),
        material.getMetallicRoughnessTextureInfo(), material.getOcclusionTextureInfo(), material.getEmissiveTextureInfo()]) {
        if (info) info.setExtension('KHR_texture_transform', transforms.createTransform().setOffset(min).setScale(span));
      }
    }
    // Keep terrain seams and narrow path entrances intact even in overview tiles.
    // Coarse building meshes retain geometric edges; no omitted buildings or random triangle sampling.
    const permissive = { ...MeshoptSimplifier, simplify(indices, positions, stride, count, error, flags) {
      return MeshoptSimplifier.simplify(indices, positions, stride, count, error, [...flags, 'Permissive']);
    } };
    await doc.transform(weld());
    let restored = 0;
    for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
      if (simplifyNonempty(p, { simplifier: permissive, ratio: coarse ? .06 : .65, error: coarse ? .0006 : .00001,
        lockBorder: !coarse || /^(Ground|Plan ground|Original ground|Cascades|Cascades edge|Lakes and Sound|Paths|Greenways|Park trails|Street links|Local crossings|Proposed lakes|Proposed water|Shore banks|Foundation walls)$/.test(meshRoles.get(mesh)) })) restored++;
    }
    if (restored) console.log(`Browser LOD ${name}: restored ${restored} collapsed primitives`);
    // Restored/replaced attributes leave unused accessors. Do not pass zero-count
    // remnants to the meshopt writer, whose byte stride would become 0 / 0.
    await doc.transform(prune({ propertyTypes: [PropertyType.ACCESSOR], keepAttributes: true, keepIndices: true }));
    await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium',
      quantizePosition: 16, quantizeTexcoord: 16, quantizeColor: 8 }));
    if (doc.getRoot().listTextures().length) doc.createExtension(EXTTextureWebP).setRequired(true);
    const triangles = triangleCount(doc);
    const { json, resources } = await io.writeJSON(doc, { format: Format.GLTF, basename: name });
    // Embed mesh buffers in GLB, keep textures external, so geometry needs one HTTP request per tile.
    const bufferEntry = Object.keys(resources).find(k => k.endsWith('.bin'));
    assert(bufferEntry, 'Expected compressed geometry');
    delete json.buffers[0].uri;
    for (const [uri, bytes] of Object.entries(resources)) if (uri !== bufferEntry && !files.has(directory + '/' + uri)) await save(uri, bytes);
    let text = Buffer.from(JSON.stringify(json));
    text = Buffer.concat([text, Buffer.alloc((4 - text.length % 4) % 4, 32)]);
    const bin = Buffer.from(resources[bufferEntry]);
    const data = Buffer.concat([bin, Buffer.alloc((4 - bin.length % 4) % 4)]);
    const head = Buffer.alloc(20), chunk = Buffer.alloc(8);
    head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4);
    head.writeUInt32LE(28 + text.length + data.length, 8);
    head.writeUInt32LE(text.length, 12); head.writeUInt32LE(0x4e4f534a, 16);
    chunk.writeUInt32LE(data.length); chunk.writeUInt32LE(0x004e4942, 4);
    const path = await save(name + '.glb', Buffer.concat([head, text, chunk, data]));
    return { path, triangles, bytes: files.get(path) };
  }
  const backdrop = context.length ? await writeAsset('context', context, true) : null;
  const entries = [];
  for (const [key, items] of tiles) {
    const min = [0,1,2].map(i => Math.min(...items.map(m => m.min[i])));
    const max = [0,1,2].map(i => Math.max(...items.map(m => m.max[i])));
    const coarse = await writeAsset('tile-' + key + '-coarse', items, true);
    const detail = await writeAsset('tile-' + key + '-detail', items, false);
    entries.push({ key, min, max, coarse, detail });
    console.log(`Browser tile ${entries.length}/${tiles.size}: ${key}, ${coarse.bytes}/${detail.bytes} bytes`);
  }
  const latest = await stat(sourcePath);
  assert.equal(latest.mtimeMs, sourceStat.mtimeMs, 'Source changed during packaging');
  assert.equal(latest.size, sourceStat.size);
  const manifest = { schema: 1, version, planId: plan.planId, modelId: plan.modelId, sourceBytes: sourceStat.size,
    sourceTriangles, plan: planURL, context: backdrop, tiles: entries,
    totalBytes: [...files.values()].reduce((a,b) => a+b, 0),
    coarseBytes: (backdrop?.bytes ?? 0) + entries.reduce((n, t) => n + t.coarse.bytes, 0),
    coarseTriangles: (backdrop?.triangles ?? 0) + entries.reduce((n,t) => n+t.coarse.triangles, 0),
    files: [...files.keys()], seconds: (performance.now() - began) / 1000 };
  await writeFile(manifestPath + '.pending', JSON.stringify(manifest));
  await rename(manifestPath + '.pending', manifestPath);
  console.log(JSON.stringify({ ...manifest, files: manifest.files.length, tiles: manifest.tiles.length }));
  return manifest;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await buildBrowserPackage(resolve(process.argv[2] ?? join(dirname(fileURLToPath(import.meta.url)), '../public/data/seattle')));
}
