import * as T from 'three';

const V = T.Vector3,
  up = (p, h) => p.clone().setY(p.y + h),
  mix = (a, b, t) => a.clone().lerp(b, t);
const palette = [0xcedbd6, 0x94bdac, 0xf3df9a, 0xc0d6a6, 0x97b7a3, 0xe5ebce, 0x9fae84];

// Tilt the sprays in three dimensions. An oblique layer closes the canopy
// from above, where upright tree cards would otherwise disappear.
export function landscape(b, rand, compact) {
  function spray(p, w, h, cell, tint, overhead = false) {
    const u = (cell % 2) * 0.5,
      v = cell < 2 ? 0.5 : 0,
      angle = rand() * Math.PI;
    for (let k = 0; k < (overhead ? 3 : 2); k++) {
      const a = angle + k * 1.571,
        l = new V(Math.cos(a), 0, Math.sin(a)).multiplyScalar(w / 2);
      l.y = (rand() - 0.5) * h * 0.43;
      const rise =
        k === 2
          ? new V(-Math.sin(a) * w, h * (0.32 + rand() * 0.43), Math.cos(a) * w)
          : new V((rand() - 0.5) * w * 0.38, h, (rand() - 0.5) * w * 0.38);
      const center = k === 2 ? up(p, h * 0.56) : p.clone().addScaledVector(rise, 0.5);
      const left = center.clone().sub(l).addScaledVector(rise, -0.5),
        right = left.clone().addScaledVector(l, 2);
      b.sprays.quad(
        left,
        right,
        right.clone().add(rise),
        left.clone().add(rise),
        u + 0.003,
        v + 0.003,
        u + 0.497,
        v + 0.497,
        tint,
      );
    }
  }
  const color = () => palette[Math.floor(rand() * palette.length)];
  function tree(p, h) {
    const fork = up(p, h * 0.39);
    fork.x += (rand() - 0.5) * 0.68;
    fork.z += (rand() - 0.5) * 0.68;
    b.trunk.beam(p, fork, 0.018 * h, 5);
    const tint = color(),
      spread = 0.24 + rand() * 0.19;
    for (let j = 0; j < 7; j++) {
      const a = j * 2.4 + rand(),
        t = j / 7,
        r = h * spread * (1 - t) * (0.55 + rand() * 0.45);
      const tip = up(fork, h * (0.07 + 0.36 * t));
      tip.x += Math.cos(a) * r;
      tip.z += Math.sin(a) * r;
      b.trunk.beam(fork, tip, 0.008 * h, 4);
      spray(
        up(tip, -h * 0.15),
        h * (0.28 + rand() * 0.25),
        h * (0.29 + rand() * 0.22),
        j % 3 === 0 ? 1 : 0,
        j % 4 ? tint : color(),
        true,
      );
    }
  }
  function bed(a, c, d, e, trees = true, trail = true, maxHeight = 7.2) {
    const width = a.distanceTo(c),
      depth = a.distanceTo(d);
    const at = (t, f) => mix(mix(a, c, t), mix(d, e, t), f);
    if (compact) {
      // Secondary towers use fewer intersecting sprays and the same leaf atlas.
      const count = Math.max(2, Math.ceil(width / 3));
      for (let i = 0; i < count; i++) {
        const t = (i + 0.5) / count;
        spray(at(t, 0.32), 3.4, 1.4 + rand() * 1.7, 0, color(), true);
        if (trail && rand() < 0.64) spray(up(at(t, -0.04), -1.6), 2, 2.3, 2, color());
        if (trees && i % 2 === 0)
          spray(at(t, 0.44), 3.7, Math.min(maxHeight, 3.2 + rand() * 2.5), 1, color(), true);
      }
      return;
    }
    const phase = rand() * 6.28,
      frequency = 1 + rand() * 1.7;
    const density = (t) => 0.5 + 0.5 * Math.sin(phase + frequency * t * 6.28);
    // Plant in drifts, leaving occasional openings in the parapet.
    for (let j = 0; j < Math.ceil(width / 0.64); j++) {
      const t = rand(),
        mass = density(t),
        h = 0.9 + mass * 1.9 + rand() * 1.4;
      spray(
        up(at(t, 0.16 + rand() * 0.31), -0.16),
        1.8 + rand() * 1.9,
        h,
        rand() < 0.24 ? 1 : 0,
        color(),
        true,
      );
      spray(at(t, 0.04 + rand() * 0.12), 1.1 + rand() * 1.4, 0.6 + rand() * 1.45, 3, color());
      if (mass > 0.36) spray(at(t, 0.5 + rand() * 0.2), 2.6, h * 1.45, 1, color(), true);
      if (trail && rand() < 0.16 + mass * 0.72) {
        const length = 0.55 + rand() ** 1.3 * (1.6 + mass * 5.3);
        const p = at(t, -0.14 / depth);
        spray(up(p, -length), 0.72 + rand() * 1.85, length + 0.82, 2, color());
        if (length > 2)
          spray(
            up(at(t + 0.03, -0.18 / depth), -length * 0.76),
            0.72 + rand(),
            length * 0.76 + 0.45,
            2,
            color(),
          );
        spray(up(p, -0.34), 1.25 + rand(), 0.94 + rand(), 0, color(), true);
      }
    }
    if (trees) {
      const n = Math.max(1, Math.round(width / (3.1 + rand() * 1.5)));
      for (let j = 0; j < n; j++) {
        const t = (j + 0.08 + rand() * 0.84) / n;
        tree(at(t, 0.38 + rand() * 0.3), maxHeight * (0.54 + 0.46 * rand()));
      }
    }
  }
  return { bed };
}

// A level paved ring connects planted pockets to a glazed lift pavilion.
// Orient the pavilion with the final twisted floor, even when the twist changes.
export function roofGarden(b, land, center, rim, n, spire) {
  const east = rim(0).sub(center),
    north = rim(n / 4).sub(center);
  const radius = Math.min(east.length(), north.length()),
    scale = Math.min(1.32, radius / 12);
  east.normalize();
  north.normalize();
  const p = (x, z, h = 0) =>
    up(center, h)
      .addScaledVector(east, x * scale)
      .addScaledVector(north, z * scale);
  const ring = (j, f, h = 0) => up(mix(center, rim(j), f), h);
  const bar = (a, c, r = 0.065) => b.post.beam(a, c, r, 4);
  const face = (a, c, h) => b.stone.quad(a, c, up(c, h), up(a, h), 0, 0, a.distanceTo(c) / 3.6, 1);
  for (let j = 0; j < n; j++) {
    const a = ring(j, 1),
      c = ring(j + 1, 1);
    b.pavers.pavedTriangle(center, a, c);
    face(up(a, -0.82), up(c, -0.82), 0.94);
    b.rail.quad(up(a, 0.12), up(c, 0.12), up(c, 1.52), up(a, 1.52));
    bar(up(a, 1.52), up(c, 1.52));
    const posts = Math.ceil(a.distanceTo(c) / 2.4);
    for (let k = 0; k < posts; k++) {
      const q = mix(a, c, k / posts);
      bar(q, up(q, 1.52), 0.043);
    }
    if (j % 4 === 1) continue;
    const inside = j % 3 === 0 ? 0.69 : 0.76;
    const bed = [ring(j, 0.965), ring(j + 1, 0.965), ring(j + 1, inside), ring(j, inside)];
    for (let k = 0; k < 4; k++) face(bed[k], bed[(k + 1) % 4], 0.64);
    const [a1, c1, e1, d1] = bed.map((q) => up(q, 0.64));
    b.soil.quad(a1, c1, e1, d1);
    land.bed(a1, c1, d1, e1, j % 3 !== 1, false, Math.max(3, 5.7 * scale));
    if (j % 4 === 3 && scale > 0.65) {
      const l = ring(j, inside - 0.065, 0.46),
        r = ring(j + 1, inside - 0.065, 0.46);
      b.wood.quad(l, r, ring(j + 1, inside - 0.1, 0.46), ring(j, inside - 0.1, 0.46), 0, 0, 2, 1);
      for (const t of [0.12, 0.88]) {
        const q = mix(l, r, t);
        bar(q, up(q, -0.46), 0.1);
      }
    }
  }
  // Timber landing with seating to either side of the lift doors.
  if (scale > 0.8) {
    b.wood.quad(
      p(1.98, -4.1, 0.035),
      p(1.98, 4.1, 0.035),
      p(8.3, 4.1, 0.035),
      p(8.3, -4.1, 0.035),
      0,
      0,
      2,
      5,
    );
    for (const side of [-1, 1]) {
      const z = side * 2.45;
      for (let i = 0; i < 5; i++) {
        const t = z + side * i * 0.09;
        b.wood.quad(
          p(3, t, 0.48),
          p(6.9, t, 0.48),
          p(6.9, t + side * 0.08, 0.48),
          p(3, t + side * 0.08, 0.48),
        );
        b.wood.quad(
          p(3, z + side * 0.45, 0.56 + i * 0.09),
          p(6.9, z + side * 0.45, 0.56 + i * 0.09),
          p(6.9, z + side * 0.45, 0.64 + i * 0.09),
          p(3, z + side * 0.45, 0.64 + i * 0.09),
        );
      }
      for (const x of [3.18, 6.72]) {
        bar(p(x, z), p(x, z, 0.48), 0.075);
        bar(p(x, z + side * 0.45), p(x, z + side * 0.45, 1), 0.075);
      }
      const planter = [p(-5, side * 3.5), p(0.8, side * 3.5), p(0.8, side * 4.85), p(-5, side * 4.85)];
      for (let i = 0; i < 4; i++) face(planter[i], planter[(i + 1) % 4], 0.62);
      const top = planter.map((q) => up(q, 0.62));
      b.soil.quad(...top);
      land.bed(top[0], top[1], top[3], top[2], false, false);
    }
  }
  const h = spire ? 3.2 : 4.65;
  const corners = [p(-6, -3), p(2, -3), p(2, 3), p(-6, 3)];
  for (let i = 0; i < 4; i++) {
    const a = corners[i],
      c = corners[(i + 1) % 4];
    b.glass.quad(a, c, up(c, h), up(a, h), 0, 0, 0.25, 0.125);
    for (let k = 0; k < 5; k++) {
      const q = mix(a, c, k / 5);
      bar(q, up(q, h), 0.09);
    }
    bar(up(a, h), up(c, h), 0.12);
    if (i === 3) for (let y = 0.18; y < h; y += 0.19) b.zinc.beam(up(a, y), up(c, y), 0.086, 4);
  }
  // Double doors face the clear central terrace.
  const l = p(2.04, -1.18),
    r = p(2.04, 1.18);
  b.mullion.quad(l, r, up(r, 2.65), up(l, 2.65));
  for (const t of [0, 0.5, 1]) {
    const q = mix(l, r, t);
    bar(q, up(q, 2.65), 0.055);
  }
  for (const z of [-0.15, 0.15]) b.frame.beam(p(2.12, z, 0.92), p(2.12, z, 1.51), 0.022, 5);
  b.zinc.quad(...corners.map((q) => up(q, h)));
  // The sloping metal shade preserves the cut profile above a walkable deck.
  const shade = (x, z) => p(x, z, h + 0.42 + (x + 6.6) * 0.27 * scale);
  for (const x of [-6, 2, 5.7]) for (const z of [-3, 3]) bar(p(x, z, x === 5.7 ? 0 : h), shade(x, z), 0.12);
  for (const z of [-3, 3]) bar(shade(-6.6, z), shade(6.2, z), 0.16);
  for (let i = 0; i < 32; i++) {
    const x = -6.6 + i * 0.4;
    bar(shade(x, -3.5), shade(x, 3.5), 0.08);
    if (x < 2.4)
      for (const z of [-3.45, 0.035])
        b.zinc.quad(
          shade(x + 0.02, z),
          shade(x + 0.38, z),
          shade(x + 0.38, z + 3.415),
          shade(x + 0.02, z + 3.415),
        );
  }
}
