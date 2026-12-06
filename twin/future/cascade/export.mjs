import { openSync, closeSync, readFileSync, writeFileSync } from 'node:fs';
import { Color } from 'three';
import { Batch } from './batch.js';
import { pair, satellite } from './towers.js';

function finish(hex, rough, metal, map, opacity = 1) {
  return { color: [...new Color(hex).toArray(), opacity], rough, metal, baseColorTexture: map };
}
const palette = {
  glass: { ...finish(0xc1d0d4, 0.9, 0.36, 'glass.jpg'), metallicRoughnessTexture: 'rough.png' },
  sprays: finish(0xffffff, 0.94, 0, 'sprays.png'),
  wood: finish(0x96714f, 0.66, 0.08, 'wood.jpg'),
  stone: finish(0xe4e1d7, 0.89, 0, 'stone.jpg'),
  pavers: finish(0xffffff, 0.82, 0, 'pavers.jpg'),
  frame: finish(0xb3b7af, 0.28, 0.52),
  rail: finish(0x9cbbc0, 0.2, 0.24, undefined, 0.29),
  screen: finish(0x81573f, 0.48, 0.34),
  post: finish(0x453831, 0.53, 0.31),
  trunk: finish(0x72563c, 0.9, 0),
  soil: finish(0x55613e, 0.92, 0),
  mullion: finish(0x34414a, 0.34, 0.55),
  zinc: finish(0x596268, 0.52, 0.48),
};
const layout = JSON.parse(readFileSync(0, 'utf8')),
  out = openSync(process.argv[2], 'w');
const keys = Object.keys(palette),
  b = Object.fromEntries(keys.map((k) => [k, new Batch()]));
writeFileSync(out, JSON.stringify(palette) + '\n');
function flush() {
  for (const [i, key] of keys.entries()) {
    const { p, uv, colors, ids } = b[key];
    if (!ids.length) continue;
    for (let j = 0; j < p.length; j += 3) {
      const y = p[j + 1];
      p[j + 1] = -p[j + 2];
      p[j + 2] = y;
    }
    for (let j = 1; j < uv.length; j += 2) uv[j] = 1 - uv[j];
    const rgb = Uint8Array.from(colors, (c) =>
      Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)),
    );
    for (const data of [
      new Uint32Array([i, p.length / 3, ids.length]),
      new Float32Array(p),
      new Float32Array(uv),
      rgb,
      new Uint32Array(ids),
    ])
      writeFileSync(out, data);
    b[key] = new Batch();
  }
}
pair(b, layout.roofs, layout.bridges);
flush();
for (const [i, site] of layout.towers.entries()) {
  satellite(b, site);
  if (i % 12 === 11) flush();
}
flush();
closeSync(out);
