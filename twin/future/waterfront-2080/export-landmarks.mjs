// Extract pieces from the preserved source, never maintain a second generator.
// The temporary in-memory module exposes the private tower and exact waterfront
// sections. Originals remain byte-identical to c6c098f4 (build.mjs: paths only).
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { Box3, Group, Vector3 } from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { Parts } from './geometry.js';

const output = new URL('../../public/landmarks/waterfront-2080/', import.meta.url);
await mkdir(output, { recursive: true });
const design = await readFile(new URL('./design.js', import.meta.url), 'utf8');
const city = await readFile(new URL('./city.js', import.meta.url), 'utf8');
const between = (text, start, end) => {
  const a = text.indexOf(start), b = text.indexOf(end, a);
  if (a < 0 || b < 0) throw Error(`Historical source section missing: ${start}`);
  return text.slice(a, b);
};
const route = between(design, '  const route =', '  const track =');
const rail = between(design, '  const track =', '  for (const t of [0.16');
const stationHead = between(design, '  for (const t of [0.16', '    m.disk(x, y - 6');
const station = between(design, '    m.disk(x, y - 6', '    // Sheltered archipelago');
const islands = between(design, '    // Sheltered archipelago', '  for (let x = -1720');
const wheel = city.slice(city.indexOf('  // Seattle Great Wheel'));
const excerpt = `
export { tower };
export function railStation(ctx) {
  const { transit: m, lights, green, random } = ctx;
${route}
${rail.replace('route.getSpacedPoints(220).map', 'route.getSpacedPoints(220).slice(70, 111).map')
    .replace('let i = 0; i <= 44', 'let i = 14; i <= 22')
    .replace('[0.08, 0.29, 0.431, 0.54, 0.76, 0.92]', '[0.431]')}
${stationHead.replace('[0.16, 0.405, 0.66, 0.835]', '[0.405]')}
${station}
  }
}
export function island(ctx) {
  const { green, random } = ctx;
${route}
${stationHead.replace('[0.16, 0.405, 0.66, 0.835]', '[0.405]')}
${islands.replace('      [-98, 83, 74, 31],', '').replace('      [80, 106, 104, 45],', '').replace('      [20, 169, 46, 18],', '')}
}
export function pierRing({icons: m, lights}) {
  const steel = 0x314e64, cream = 0xffe4ba;
${wheel}
export function stationOrigin() {
${route}
  return at(0.405);
}
`;
const moduleSource = (design + excerpt).replace("from 'three'", `from '${import.meta.resolve('three')}'`).replace("{ oval, tau }", "{ oval, tau, loop }").replace(/from '(\.\/[^']+)'/g,
  (_, path) => `from '${new URL(path, import.meta.url).href}'`);
const generator = await import('data:text/javascript;base64,' + Buffer.from(moduleSource).toString('base64'));
const sourceHash = createHash('sha256').update(design).digest('hex');

globalThis.FileReader ??= class {
  async readAsArrayBuffer(blob) { this.result = await blob.arrayBuffer(); this.onloadend(); }
};
const manifest = {
  sourceCommit: 'c6c098f4', designSha256: sourceHash, units: 'metres', up: 'Y',
  pivot: 'horizontal AABB centre at minimum Y; translate source by negative sourceOffset',
  materials: 'Original vertex colours; named lit structure/planting and unlit lighting layers',
  assets: [],
};
function context() {
  let seed = 2080;
  const ctx = { random: () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296 };
  for (const name of ['towers', 'green', 'transit', 'icons', 'lights'])
    ctx[name] = new Parts(name, name !== 'lights');
  return ctx;
}
async function save(id, build, metadata) {
  const ctx = context(); build(ctx);
  const model = new Group(); model.name = id;
  for (const name of ['towers', 'green', 'transit', 'icons', 'lights']) {
    if (!ctx[name].indices.length) continue;
    const mesh = ctx[name].mesh();
    mesh.material.name = `waterfront.${name}.${name === 'lights' ? 'unlit-glow' : 'vertex-colours'}`;
    model.add(mesh);
  }
  const box = new Box3().setFromObject(model), centre = box.getCenter(new Vector3());
  const offset = [centre.x, box.min.y, centre.z];
  for (const mesh of model.children) mesh.geometry.translate(-offset[0], -offset[1], -offset[2]);
  const bounds = new Box3().setFromObject(model);
  model.userData = { sourceCommit: 'c6c098f4', units: 'metres', up: 'Y', sourceOffset: offset, ...metadata };
  const bytes = new Uint8Array(await new GLTFExporter().parseAsync(model, { binary: true }));
  await writeFile(new URL(`${id}.glb`, output), bytes);
  const record = {
    id, file: `${id}.glb`, bytes: bytes.length,
    sha256: createHash('sha256').update(bytes).digest('hex'),
    triangles: model.children.reduce((n, m) => n + m.geometry.index.count / 3, 0),
    bounds: { min: bounds.min.toArray(), max: bounds.max.toArray() }, sourceOffset: offset, ...metadata,
  };
  manifest.assets.push(record);
  console.log(`${record.file}: ${record.bytes} bytes, ${record.triangles} triangles`);
}
for (const [i, site] of generator.sites.entries()) {
  const style = site.style ?? 'gateway';
  await save(`tower-${i + 1}-${style}`, ctx => generator.tower(ctx, site), {
    kind: 'tower', site: i + 1, parameters: { ...site, style, floors: Math.ceil(site.h / 5) },
  });
}
await save('gateway-pair-bridges', ctx => {
  // skyline() reads the exported array; retain exactly the first leaning pair.
  const rest = generator.sites.splice(2);
  try { generator.skyline(ctx); } finally { generator.sites.push(...rest); }
}, { kind: 'paired towers', bridgesY: [184, 367], sites: [1, 2] });
const at = generator.stationOrigin();
await save('bay-line-station', generator.railStation, {
  kind: 'elevated rail segment and station', stationT: 0.405, sourceStation: at,
  routeSampleRange: [70, 110], routeSampleCount: 220,
});
await save('tidal-island', generator.island, {
  kind: 'island', stationT: 0.405, sourceCentre: [at[0], at[2]], radii: [122, 65],
  note: 'Original shelves and seeded planting; standalone seed starts at 2080',
});
await save('pier-ring-great-wheel', generator.pierRing, {
  kind: 'pier ring', sourceCentre: [206, 31, 304], radius: 27,
  note: 'Historical source identifies this as Seattle Great Wheel, not a separate sculpture',
});
manifest.totalBytes = manifest.assets.reduce((n, a) => n + a.bytes, 0);
if (manifest.totalBytes > 30_000_000) throw Error('Landmark assets exceed 30 MB; retain towers only before shipping');
await writeFile(new URL('manifest.json', output), JSON.stringify(manifest, null, 2) + '\n');
console.log(`Total: ${manifest.assets.length} assets, ${manifest.totalBytes} bytes`);
