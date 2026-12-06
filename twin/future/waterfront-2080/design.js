import { CatmullRomCurve3, Vector3 } from 'three';
import { oval, tau } from './geometry.js';
import { shore } from './city.js';

const porcelain = 0xffecd2,
  glass = 0x125164,
  mint = 0x60ffea,
  gold = 0xffbc62,
  turf = 0x79ac60;
export const sites = [
  { x: -335, z: -118, r: 77, h: 465, lean: 69, twist: 1.3 },
  { x: -79, z: -118, r: 69, h: 419, lean: -69, twist: -1.3 },
  { x: -827, z: -232, style: 'spire', r: 62, h: 268, lean: -32, twist: 1.7 },
  { x: -1310, z: -334, style: 'terraces', r: 53, h: 162, lean: 8, twist: -0.8 },
  { x: 437, z: 32, style: 'sail', r: 66, h: 306, lean: 35, twist: 2.1 },
  { x: 742, z: 199, style: 'terraces', r: 55, h: 206, lean: 20, twist: -1 },
  { x: 1180, z: 242, style: 'spire', r: 76, h: 386, lean: -62, twist: 1.4 },
  { x: 197, z: -752, style: 'sail', r: 60, h: 332, lean: 30, twist: -1.5 },
  { x: -663, z: -927, style: 'terraces', r: 62, h: 278, lean: 16, twist: 1.1 },
];
export function tree({ green, random }, x, y, z, size = 7) {
  const h = size * (0.7 + random() * 0.65),
    r = h * 0.38;
  green.disk(x, y, z, 0.45, 0.45, h * 0.48, 0x544635, 4);
  const crown = oval(x, y + h * 0.57, z, r, r, 6, random());
  const color = [0x428956, 0x8ac34d, 0x256d59, 0xb8cd5b][Math.floor(random() * 4)];
  green.sides(oval(x, y + h * 0.29, z, r * 0.38, r * 0.38, 6), crown, color);
  green.solid(crown, oval(x, y + h, z, r * 0.22, r * 0.22, 6), color);
}
function tower(ctx, { x, z, r, h, lean, twist, style }) {
  const { towers: m, lights } = ctx;
  // Continuous swept envelope. Projecting planted floors step out beyond the
  // glass, while the outer ribs follow the same twist all the way to the crown.
  const ring = (y, extra = 0, n = 32) => {
    const t = y / h;
    const profile = {
      spire: 1 - 0.79 * t + 0.06 * Math.sin(3 * Math.PI * t),
      terraces: 1 - 0.13 * Math.floor(t * 4.99),
      sail: 0.86 - 0.5 * t + 0.19 * Math.sin(Math.PI * t),
      gateway: 0.98 - 0.37 * t - 0.26 * Math.sin(Math.PI * t),
    };
    const radius = r * profile[style ?? 'gateway'];
    return oval(x + lean * t * t, y, z, radius + extra, radius * 0.75 + extra, n, twist * t).map(
      ([a, b, c], i) => {
        const facet = style === 'sail' ? 1 + 0.17 * Math.cos((3 * tau * i) / n) : 1;
        const cx = x + lean * t * t;
        return [cx + (a - cx) * facet, b + (style === 'sail' ? (a - cx) * t * 0.95 : 0), z + (c - z) * facet];
      },
    );
  };
  const floors = Math.ceil(h / 5);
  for (let i = 0; i < floors; i++) {
    const y = (i * h) / floors,
      next = ((i + 1) * h) / floors;
    m.sides(ring(y), ring(next), i % 3 ? glass : 0x216078);
    const garden = i % 10 === 0,
      over = garden ? 11 : 2;
    if (garden || i % 2 === 0)
      m.solid(ring(y, over), ring(y + (garden ? 2.6 : 1), over), porcelain, garden ? turf : porcelain);
    if (!garden && i % 4 === 1) lights.sides(ring(y, 0.35), ring(y + 0.7, 0.35), gold);
    if (garden) {
      for (const [a, b, c] of ring(y + 2.6, 6, 25)) tree(ctx, a, b, c, 6);
      lights.sides(ring(y - 0.1, over + 0.1), ring(y + 1, over + 0.1), i % 20 ? gold : mint);
    }
  }
  const ribs = Array.from({ length: 41 }, (_, i) => ring((i * h) / 40, 3, 12));
  for (let i = 0; i < 12; i++)
    m.path(
      ribs.map((row) => row[i]),
      i % 3 ? 1.1 : 2.5,
      porcelain,
    );
  if (style === 'spire') {
    m.solid(oval(x + lean, h, z, 10, 10), oval(x + lean, h + 68, z, 0.5, 0.5), porcelain);
    lights.disk(x + lean, h + 67, z, 1, 1, 3, gold);
  }
  m.solid(ring(h, 7), ring(h + 3, 7), porcelain, turf);
  for (const [a, b, c] of ring(h + 3, -3, 24)) tree(ctx, a, b, c, 9);
  const halo = ring(h + 13, 6);
  lights.path([...halo, halo[0]], 1.5, mint);
  for (let i = 0; i < 32; i += 4) m.beam(ring(h, 6)[i], halo[i], 0.85, porcelain);
}
export function skyline(ctx) {
  for (const site of sites) tower(ctx, site);
  const { towers: m, lights } = ctx;
  // Two inhabited bridges join the leaning pair at different heights.
  for (const y of [184, 367]) {
    const a = -335 + 69 * (y / 465) ** 2,
      b = -79 - 69 * (y / 419) ** 2;
    m.beam([a, y, -118], [b, y, -118], 13, glass, 12);
    for (const dy of [-9, 9]) m.beam([a, y + dy, -118], [b, y + dy, -118], 7, porcelain, 8);
    lights.beam([a, y, -105], [b, y, -105], 1.1, gold);
    for (let x = a + 32; x < b - 29; x += 8) tree(ctx, x, y + 16, -118);
  }
}

export function waterfront(ctx) {
  const { transit: m, lights, green, random } = ctx;
  // The viaduct follows a spline over the bay. Garden stops share its actual
  // centreline, so the platforms and the trains stay aligned on bends.
  const route = new CatmullRomCurve3(
    [
      [-1710, 8, -170],
      [-1440, 41, 136],
      [-983, 45, 291],
      [-580, 52, 407],
      [-150, 48, 373],
      [220, 44, 479],
      [630, 52, 631],
      [965, 46, 870],
      [1300, 36, 990],
      [1650, 8, 921],
    ].map((p) => new Vector3(...p)),
  );
  const at = (t, dy = 0) =>
    route
      .getPointAt(t)
      .add(new Vector3(0, dy, 0))
      .toArray();
  const track = route.getSpacedPoints(220).map((p) => p.toArray());
  m.path(track, 6, porcelain, 8);
  lights.path(
    track.map(([x, y, z]) => [x, y, z + 5.8]),
    1.4,
    mint,
  );
  for (let i = 0; i <= 44; i++) {
    const [x, y, z] = at(i / 44);
    m.disk(x, -6, z, 3, 3, y - 3, porcelain, 8);
    for (const s of [-1, 1]) m.beam([x, y - 16, z], [x + s * 14, y - 4, z], 2.2, porcelain);
  }
  for (const t of [0.08, 0.29, 0.431, 0.54, 0.76, 0.92]) {
    for (let j = 0; j < 4; j++) {
      const u = t + j * 0.006;
      m.beam(at(u, 10), at(u + 0.0056, 10), 5.4, porcelain, 12);
      m.beam(
        at(u, 10).map((v, i) => (i === 2 ? v + 4 : v)),
        at(u + 0.0056, 10).map((v, i) => (i === 2 ? v + 4 : v)),
        1.8,
        glass,
      );
    }
  }
  for (const t of [0.16, 0.405, 0.66, 0.835]) {
    const [x, y, z] = at(t),
      angle = Math.atan2(route.getTangentAt(t).z, route.getTangentAt(t).x);
    m.disk(x, y - 6, z, 66, 20, 4, porcelain, 40, angle);
    m.disk(x, y + 21, z, 63, 21, 3, porcelain, 40, angle, 0x387585);
    for (const [a, , b] of oval(x, y, z, 51, 17, 12, angle))
      m.beam([a, y - 3, b], [a, y + 22, b], 1, porcelain);
    m.disk(x, 1, z, 12, 12, y - 4, glass);
    for (const dx of [-6, 0, 6]) lights.beam([x + dx, 6, z + 12], [x + dx, y - 6, z + 12], 0.7, mint);
    for (const [a, b, c] of oval(x, y - 2, z, 51, 15, 12, angle)) {
      if (Math.abs((c - z) * Math.cos(angle) - (a - x) * Math.sin(angle)) > 10) tree(ctx, a, b, c, 6);
    }
    m.beam([x, 3, shore(x) - 6], [x, 3, z], 6, porcelain, 8);
    lights.beam([x, 8, shore(x) - 6], [x, 8, z], 0.9, gold);
    // A raised footpath connects the island gardens to the station lift.
    m.path(
      [
        [x - 98, 5, z + 83],
        [x, 5, z],
        [x + 80, 5, z + 106],
        [x + 20, 5, z + 169],
      ],
      2.7,
      porcelain,
      8,
    );
    // Sheltered archipelago, with successive tidal shelves and a planted crest.
    for (const [dx, dz, a, b] of [
      [0, 0, 122, 65],
      [-98, 83, 74, 31],
      [80, 106, 104, 45],
      [20, 169, 46, 18],
    ]) {
      const island = (h, d) => oval(x + dx, h, z + dz, a + d, b + d, 40, angle - 0.26);
      green.solid(island(-6, 17), island(-2, 13), 0x41b4ad, 0x5cbbb0);
      green.solid(island(-2, 7), island(1, 4), porcelain, 0xe6be88);
      green.solid(island(1, 0), island(5, -4), 0x428763, turf);
      for (let i = 0; i < (a * b) / 68; i++) {
        const t = random() * tau,
          v = Math.sqrt(random()) * 0.8;
        const u = (a - 4) * v * Math.cos(t),
          w = (b - 4) * v * Math.sin(t),
          c = Math.cos(angle - 0.26),
          s = Math.sin(angle - 0.26);
        const p = [x + dx + u * c - w * s, 5, z + dz + u * s + w * c];
        if (Math.hypot(p[0] - x, p[2] - z) > 17) tree(ctx, ...p, 10);
      }
    }
  }
  for (let x = -1720; x < 1690; x += 9) tree(ctx, x, 0, shore(x) - 9, 10);
  for (const [x, z, angle] of [
    [-650, 815, -0.25],
    [340, 907, 0.35],
    [-1290, 507, 2.7],
    [835, 1057, 3.5],
  ]) {
    const local = (a, y, b) => [
      x + a * Math.cos(angle) - b * Math.sin(angle),
      y,
      z + a * Math.sin(angle) + b * Math.cos(angle),
    ];
    m.disk(x, -5, z, 43, 10, 7, porcelain, 24, angle);
    m.disk(x, 2, z, 33, 9, 5, glass, 24, angle);
    m.disk(x, 7, z, 34, 10, 2, porcelain, 24, angle);
    m.disk(x, 9, z, 18, 6, 3, 0x259477, 16, angle);
    for (const s of [-1, 1])
      for (let j = 0; j < 3; j++)
        m.face(
          [
            local(-32, -4.4, s * 7),
            local(-145 + j * 17, -4.4, s * (33 + j * 6)),
            local(-74, -4.4, s * (14 + j * 3)),
          ],
          0x92deda,
        );
  }
}
