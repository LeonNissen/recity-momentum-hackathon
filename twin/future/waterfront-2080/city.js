import { ShapeUtils, Vector2 } from 'three';
import { footprint, loop, oval, tau } from './geometry.js';

export const width = 1740,
  back = -1350,
  front = 1160;
export function project([lon, lat]) {
  const east = (lon + 122.3425) * 75180,
    north = (lat - 47.6095) * 111190;
  // Rotate to put Elliott Bay along the front edge of the model.
  return [0.819152 * east - 0.573576 * north, -0.573576 * east - 0.819152 * north];
}
const coast = [
  [-width, -106],
  [-1430, -42],
  [-800, 72],
  [-340, 90],
  [-80, 99],
  [350, 220],
  [650, 349],
  [840, 479],
  [1200, 820],
  [1450, 1070],
  [width, 1110],
];
export function shore(x) {
  const i = coast.findIndex(([u], i) => i > 0 && u >= x);
  const [a, b] = coast[i - 1],
    [c, d] = coast[i];
  return b + ((d - b) * (x - a)) / (c - a);
}
export const inside = ([x, z]) => Math.abs(x) < width && z > back && z < front;
const cream = 0xffe4ba,
  steel = 0x314e64;
export function ground({ land, sea, random }) {
  footprint(land, [[[-width, back], [width, back], ...coast.slice().reverse()]], -51, 0, 0x20394b, 0x718486);
  footprint(sea, [[...coast, [width, front], [-width, front]]], -51, -5, 0x12334b, 0x146079);
  // Shallow water follows the schematic seawall. Farther out the bay darkens.
  for (let i = 1; i < coast.length; i++) {
    const [x, z] = coast[i - 1],
      [u, v] = coast[i];
    land.beam([x, 0, z], [u, 0, v], 3, cream);
    const p = (a, b, t) => [a, -4.9, Math.min(front, b + t)];
    for (const [a, b, c] of [
      [0, 42, 0x329696],
      [42, 97, 0x20828b],
      [97, 182, 0x196e80],
    ]) {
      if (z + a >= front) continue;
      const pts = [p(x, z, a), p(x, z, b), p(u, v, b), p(u, v, a)];
      sea.face(
        pts.filter((q, j) => !j || q[0] !== pts[j - 1][0] || q[2] !== pts[j - 1][2]),
        c,
      );
    }
  }
  for (let i = 0; i < 5800; i++) {
    const x = random() * 3420 - 1710,
      z = random() * 1300 - 145;
    if (z < shore(x) + 3 || z > front - 3) continue;
    const l = 1 + random() ** 3 * 25;
    sea.face(
      [
        [x - l, -4.7, z],
        [x, -4.7, z + 1.3],
        [x + l, -4.7, z],
        [x, -4.7, z - 0.8],
      ],
      random() < 0.09 ? 0x9cd5ce : 0x428998,
    );
  }
}
export function roads(ctx, tree, features) {
  const { land, lights, random } = ctx;
  for (const { geometry: g, properties: p } of features) {
    if (g.type !== 'LineString' || ['footway', 'path', 'steps', 'cycleway'].includes(p.class)) continue;
    const w = [10, 7, 5, 3][p.r] ?? 3;
    let prev;
    for (const ll of g.coordinates) {
      const next = project(ll);
      if (prev && inside(prev) && inside(next)) {
        const [x, z] = prev,
          [u, v] = next,
          dx = u - x,
          dz = v - z,
          len = Math.hypot(dx, dz);
        if (len > 0.1 && z < shore(x) && v < shore(u)) {
          const a = (w * dz) / len,
            b = (w * dx) / len;
          land.face(
            [
              [x + a, 0.12, z - b],
              [x - a, 0.12, z + b],
              [u - a, 0.12, v + b],
              [u + a, 0.12, v - b],
            ],
            0x344655,
          );
          if (w >= 5 && random() < 0.6) {
            for (let d = 8; d < len; d += 17) tree(ctx, x + (dx * d) / len + a, 0, z + (dz * d) / len - b, 9);
          }
          if (w >= 5 && random() < 0.45) lights.beam([x, 0.6, z], [u, 0.6, v], 0.45, 0xffbc72, 4);
        }
      }
      prev = next;
    }
  }
}
export function buildings({ blocks, lights, land, random }, features, sites) {
  let count = 0;
  for (const { geometry: g, properties: p } of features) {
    if (!p.c || !inside(project(p.c))) continue;
    const [x, z] = project(p.c);
    if (Math.hypot(x + 1120, z + 709) < 42 || sites.some((s) => Math.hypot(x - s.x, z - s.z) < s.r + 36))
      continue;
    for (const poly of g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates]) {
      const rings = poly.map((r) => r.slice(0, -1).map(project));
      if (!rings.flat().every(inside)) continue;
      const h = Math.max(3, Number(p.height_m) || Number(p.num_floors) * 3.2 || 10);
      const pier = z > shore(x);
      if (pier) {
        // Extend a quay beneath the waterfront sheds back to dry land.
        const xs = rings[0].map((q) => q[0]),
          end = Math.max(...rings[0].map((q) => q[1])) + 5;
        const l = Math.max(-width, Math.min(...xs) - 3),
          r = Math.min(width, Math.max(...xs) + 3);
        footprint(
          land,
          [
            [
              [l, shore(l) - 5],
              [r, shore(r) - 5],
              [r, end],
              [l, end],
            ],
          ],
          -6,
          0,
          steel,
          0xb1967b,
        );
      }
      const wall = h > 60 ? 0x35566b : [0x839499, 0x627988, 0xbba891, 0x738692][Math.floor(random() * 4)];
      footprint(blocks, rings, 0, h, wall, random() < 0.18 ? 0x649373 : 0xabb9b5);
      count++;
      // Projection flips winding. Keep facade details on the outside for either input order.
      const ring = rings[0];
      if (ShapeUtils.isClockWise(ring.map(([x, z]) => new Vector2(x, z)))) ring.reverse();
      if (h < 12) continue;
      for (let i = 0; i < ring.length; i++) {
        const [a, b] = ring[i],
          [c, d] = ring[(i + 1) % ring.length],
          len = Math.hypot(c - a, d - b);
        if (len < 8) continue;
        const point = (t, y) => [a + (c - a) * t, y, b + (d - b) * t];
        if (h > 20) blocks.beam(point(0, h + 0.25), point(1, h + 0.25), 0.56, 0xd1d4c4, 4);
        for (let y = 5; y < h - 2; y += 4.4) {
          const t = 0.04 + random() * 0.24;
          if (random() < 0.25) continue;
          lights.face(
            [point(t, y), point(0.92, y), point(0.92, y + 1.1), point(t, y + 1.1)].map(([u, v, w]) => [
              u + ((d - b) * 0.24) / len,
              v,
              w - ((c - a) * 0.24) / len,
            ]),
            random() < 0.22 ? 0xffce87 : 0x304e62,
          );
        }
      }
    }
  }
  return count;
}
export function landmarks({ icons: m, lights }) {
  // Space Needle: pinched tripod, elevator shaft, saucer and orange roof.
  const x = -1120,
    z = -709;
  m.disk(x, 0, z, 4, 4, 151, steel);
  for (let i = 0; i < 3; i++) {
    const t = (tau * i) / 3,
      p = (r, y, off = 0) => [x + r * Math.cos(t + off), y, z + r * Math.sin(t + off)];
    for (const sign of [-1, 1])
      m.path([p(23, 0, sign * 0.21), p(8, 63, sign * 0.13), p(10, 95), p(23, 143, sign * 0.24)], 1.7, cream);
    lights.beam(p(4, 8), p(4, 140), 0.65, 0xffbd61);
  }
  for (const [y, a, b, h, c] of [
    [139, 10, 27, 7, cream],
    [146, 27, 20, 2, cream],
    [148, 20, 22, 6, steel],
    [154, 29, 11, 5, 0xff7840],
    [159, 10, 3, 5, cream],
    [164, 2, 0.4, 20, cream],
  ]) {
    m.solid(oval(x, y, z, a, a, 48), oval(x, y + h, z, b, b, 48), c);
  }
  lights.disk(x, 153, z, 27, 27, 1, 0xffca76, 48);
  // Seattle Great Wheel, with a pier, twin rims, spokes and cabins.
  m.disk(205, -6, 271, 33, 68, 7, steel, 32, 0, cream);
  const ring = (r, d) => loop(48, (t) => [206 + r * Math.cos(t), 31 + r * Math.sin(t), 304 + d]);
  for (const d of [-4, 4]) {
    const rim = ring(27, d);
    lights.path([...rim, rim[0]], 0.65, 0xffbb7c);
    for (let i = 0; i < 48; i += 2) m.beam([206, 31, 304 + d], rim[i], 0.22, cream, 4);
    for (const a of [-17, 17]) m.beam([206 + a, 1, 304 + d], [206, 31, 304 + d], 1.2, cream);
  }
  for (const [a, y, b] of ring(27, 0)) m.disk(a, y - 2, b, 1.2, 2, 2, cream, 6);
}
