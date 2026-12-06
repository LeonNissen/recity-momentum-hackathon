// Bake the same instances for offline GLB/film consumers without a JS runtime.
// Each record carries phase, vertex and index counts, then ENU f32 positions,
// sRGB bytes, and u32 indices. Translucent contact decals are browser only.
import { Matrix4, Vector3, Color } from 'three';
import { writeFileSync } from 'node:fs';
import { buildHarbour } from './index.js';
const { groups } = buildHarbour(),
  chunks = [];
const matrix = new Matrix4(),
  v = new Vector3(),
  c = new Color();
for (const [phase, key] of ['shared', 'today', 'plan'].entries()) {
  for (const mesh of groups[key].children) {
    if (mesh.userData.contact) continue;
    const g = mesh.geometry,
      p = g.attributes.position,
      n = p.count,
      m = g.index?.count ?? n;
    const xyz = new Float32Array(3 * n * mesh.count),
      rgb = new Uint8Array(xyz.length),
      indices = new Uint32Array(m * mesh.count);
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, matrix);
      mesh.getColorAt(i, c);
      const color = c.getHex();
      for (let j = 0; j < n; j++) {
        const offset = 3 * (i * n + j);
        v.fromBufferAttribute(p, j).applyMatrix4(matrix).toArray(xyz, offset);
        rgb[offset] = color >> 16;
        rgb[offset + 1] = color >> 8;
        rgb[offset + 2] = color;
      }
      for (let j = 0; j < m; j++) indices[i * m + j] = i * n + (g.index?.getX(j) ?? j);
    }
    for (const a of [new Uint32Array([phase, xyz.length / 3, indices.length]), xyz, rgb, indices])
      chunks.push(Buffer.from(a.buffer));
  }
}
writeFileSync(process.argv[2], Buffer.concat(chunks));
