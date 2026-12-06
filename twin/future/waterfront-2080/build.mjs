import { readFile, writeFile } from 'node:fs/promises';
import { Group } from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { Parts } from './geometry.js';
import { ground, roads, buildings, landmarks } from './city.js';
import { sites, skyline, waterfront, tree } from './design.js';

const dir = new URL('../../public/data/seattle/', import.meta.url);
const features = async (name) => JSON.parse(await readFile(new URL(name + '.geojson', dir), 'utf8')).features;
let seed = 2080;
const random = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
const layers = {
  land: new Parts('Streets and quays'),
  sea: new Parts('Elliott Bay'),
  blocks: new Parts('Seattle footprints'),
  icons: new Parts('Space Needle and Great Wheel'),
  towers: new Parts('Sky gardens'),
  green: new Parts('Tidal parks'),
  transit: new Parts('Bay line and ferries'),
  lights: new Parts('Architectural lighting', false),
};
const ctx = { ...layers, random };
ground(ctx);
roads(ctx, tree, await features('roads'));
const count = buildings(ctx, await features('buildings_city'), sites);
if (!count) throw Error('No Seattle footprints found');
landmarks(ctx);
skyline(ctx);
waterfront(ctx);

const model = new Group();
model.name = 'Seattle 2080';
model.userData = {
  description:
    'Speculative waterfront design on simplified Seattle geometry. Flat terrain and illustrative shoreline. No hazard predictions.',
  source: 'PangeAI toolkit Seattle buildings and roads from the city explorer',
  originLonLat: [-122.3425, 47.6095],
  northXZ: [-0.573576, -0.819152],
  footprints: count,
};
for (const layer of Object.values(layers)) model.add(layer.mesh());

// The binary, texture-free exporter reads Blobs via the browser FileReader API.
globalThis.FileReader ??= class {
  async readAsArrayBuffer(blob) {
    this.result = await blob.arrayBuffer();
    this.onloadend();
  }
};
const bytes = await new GLTFExporter().parseAsync(model, { binary: true });
await writeFile(new URL('../waterfront-2080/waterfront-2080.glb', dir), new Uint8Array(bytes));
console.log(
  `Seattle 2080: ${count} footprints, ${model.children.reduce((n, m) => n + m.geometry.index.count / 3, 0)} triangles, ${bytes.byteLength} bytes`,
);
