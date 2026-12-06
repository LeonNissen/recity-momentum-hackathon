// World coordinates here are east, up, south. The exporter converts to the
// city's east, north, up convention once, including the rotated bridge axis.
import { Vector3 as V } from 'three';
import { landscape, roofGarden } from './landscape.js';
import { structures } from './structure.js';

const tau = 2 * Math.PI,
  up = (p, h) => p.clone().setY(p.y + h);
function random(seed) {
  return () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
}
const variants = [
  {
    sides: 12,
    turn: 78,
    spacing: 3,
    depth: 0.2,
    tint: 0xe7f3ff,
    frame: 0xffffff,
    profile: (t, a) => 0.96 - 0.28 * t + 0.055 * Math.sin(t * tau) + 0.035 * Math.cos(3 * a),
  },
  {
    sides: 8,
    turn: 42,
    spacing: 6,
    depth: 0.23,
    tint: 0xfff3de,
    frame: 0xe2be99,
    profile: (t, a) => (0.94 - 0.18 * t) * (0.95 + 0.05 * Math.cos(4 * a)),
  },
  {
    sides: 12,
    turn: 102,
    spacing: 4,
    depth: 0.19,
    tint: 0xd9f1e7,
    frame: 0xe1ece4,
    profile: (t, a) => 0.96 - 0.16 * t - 0.12 * Math.sin(Math.PI * t) + 0.04 * Math.cos(3 * a),
  },
];
const gateway = {
  sides: 12,
  turn: 80,
  spacing: 2,
  frame: 0xffffff,
  tint: 0xffffff,
  profile: (t, a) => 1 - 0.47 * t + 0.09 * Math.sin(t * tau) + 0.07 * Math.cos(3 * a),
};

function shaft(b, land, { origin, angle, base, height, radius, sign, lean = 0, variant, roof }) {
  const compact = variant !== undefined,
    style = compact ? variants[variant] : gateway;
  const n = style.sides,
    floors = Math.round(height / 4.15),
    r = compact ? radius * 0.76 : radius;
  const { terrace } = structures(b, land, compact);
  const world = (x, y, z) =>
    new V(
      origin.x + x * Math.cos(angle) - z * Math.sin(angle),
      y,
      origin.z + x * Math.sin(angle) + z * Math.cos(angle),
    );
  const axis = (y) => world(lean * ((y - base) / height) ** 2, y, 0);
  function at(i, j, extra = 0) {
    const t = i / floors,
      a = (tau * j) / n,
      turn = ((sign * style.turn * Math.PI) / 180) * t,
      f = r * style.profile(t, a);
    const x = (f + extra) * Math.cos(a),
      z = ((compact ? 0.88 : 0.76) * f + extra) * Math.sin(a);
    return world(
      lean * t * t + x * Math.cos(turn) - z * Math.sin(turn),
      base + height * t,
      x * Math.sin(turn) + z * Math.cos(turn),
    );
  }
  for (let i = 0; i < floors; i++) {
    const band = i - (i % 8),
      span = Math.min(8, floors - band);
    for (let j = 0; j < n; j++) {
      const a = at(i, j),
        c = at(i, j + 1),
        d = at(i + 1, j + 1),
        e = at(i + 1, j);
      const bays = Math.max(2, Math.round(at(band, j).distanceTo(at(band, j + 1)) / 1.65));
      const u = ((j * 7 + band * 3 + sign + 16) % 16) / 16,
        v = (i % 8) / 8;
      b.glass.quad(
        a,
        c,
        d,
        e,
        u,
        v,
        u + bays / 16,
        v + 1 / 8,
        compact ? style.tint : [0xffffff, 0xc2d2de, 0xe1eaeb, 0x99b1c5][j % 4],
      );
      const p = at(i, j, 0.22),
        q = at(i, j + 1, 0.22);
      b.frame.quad(up(p, -0.22), up(q, -0.22), q, p, 0, 0, 1, 1, style.frame);
      if (!compact) {
        b.wood.quad(up(p, -0.22), up(a, -0.22), up(c, -0.22), up(q, -0.22));
        b.zinc.quad(p, q, c, a);
        for (let k = 0; k < bays; k++) {
          const t = k / bays,
            front = (level, s) => at(level, j, 0.16).lerp(at(level, j + 1, 0.16), s);
          const l = front(i, t),
            h = front(i + 1, t);
          b.mullion.quad(a.clone().lerp(c, t), l, h, e.clone().lerp(d, t));
          b.mullion.quad(l, front(i, t + 0.055 / bays), front(i + 1, t + 0.055 / bays), h);
        }
      }
      if (j % 2 === (band / 8) % 2)
        for (const delta of [-1, 1]) {
          const point = (k, offset = 0) =>
            at(i + k, j, 0.48).lerp(at(i + k, j + delta, 0.48), (i + k - band) / span + offset);
          if (compact) {
            const w = 0.3 / Math.max(2, a.distanceTo(c));
            b.frame.quad(point(0, -w), point(0, w), point(1, w), point(1, -w), 0, 0, 1, 1, style.frame);
          } else b.frame.beam(point(0), point(1), 0.43);
        }
    }
    if (i >= 4 && i <= floors - 3 && (i - 4) % style.spacing === 0) {
      const level = (i - 4) / style.spacing,
        first = sign * Math.floor(level / (compact ? (variant === 1 ? 1 : 3) : 6));
      const width = variant === 1 ? 3 : 2,
        depth = compact ? radius * style.depth : 6.4;
      for (const opposite of [0, n / 2])
        for (let k = 0; k < width; k++) {
          const j = first + opposite + k;
          terrace(
            at(i, j, depth),
            at(i, j + 1, depth),
            at(i, j, -0.15),
            at(i, j + 1, -0.15),
            k === 0 && (!compact || level % 2 === 0),
            !compact && level % 6 === 5,
            k === 0,
            k === width - 1,
          );
        }
    }
  }
  roofGarden(b, land, axis(base + height), (j) => at(floors, j, 0.12), n, false);
  if (!compact)
    for (let j = 0; j < n; j++) {
      const foot = (k) => world(15 * Math.cos((tau * k) / n), roof - 0.2, 13 * Math.sin((tau * k) / n));
      b.glass.quad(foot(j), foot(j + 1), at(0, j + 1), at(0, j), j / 4, 0, (j + 1) / 4, (base - roof) / 32);
      if (j % 3 === 0) b.frame.beam(foot(j), at(0, j), 0.35);
    }
  return axis;
}
export function satellite(b, site) {
  shaft(b, landscape(b, random(site.source), true), {
    ...site,
    origin: new V(site.x, 0, -site.y),
    angle: -site.angle,
    sign: site.source % 2 ? 1 : -1,
  });
}
export function pair(b, roofs, bridges) {
  const left = new V(619.29, 0, -1275.19),
    right = new V(757.66, 0, -1286.31);
  const angle = Math.atan2(right.z - left.z, right.x - left.x),
    base = Math.max(...roofs) + 4;
  const land = landscape(b, random(706), false);
  const west = shaft(b, land, {
    origin: left,
    angle,
    base,
    height: 363,
    radius: 40,
    sign: 1,
    lean: 34,
    roof: roofs[0],
  });
  const east = shaft(b, land, {
    origin: right,
    angle,
    base,
    height: 325,
    radius: 37,
    sign: -1,
    lean: -34,
    roof: roofs[1],
  });
  const normal = new V(-Math.sin(angle), 0, Math.cos(angle));
  for (const y of bridges) {
    if (y - 5 < base || y + 7 > base + 325) throw Error('Bridge outside occupied floors');
    const section = (j, s) =>
      west(y)
        .lerp(east(y), j / 48)
        .addScaledVector(normal, s * 8);
    structures(b, land, false).bridge(section);
    for (let j = 0; j < 48; j++) {
      for (const side of [-1, 1]) {
        const p = section(j, side),
          q = section(j + 1, side);
        b.glass.quad(up(p, -4), up(q, -4), up(q, 4), up(p, 4), j / 12, 0, (j + 1) / 12, 0.25);
        for (const dy of [-4.8, 4])
          if (dy < 0 || j < 10 || j >= 38)
            b.frame.quad(up(p, dy), up(q, dy), up(q, dy + 0.85), up(p, dy + 0.85));
        if (j % 4 === 0) b.frame.beam(up(p, j % 8 ? 4 : -4), up(section(j + 4, side), j % 8 ? -4 : 4), 0.4);
        if (j % 2 === 0) b.frame.beam(up(p, -4), up(p, 4), 0.09);
        b.rail.quad(up(p, 4.85), up(q, 4.85), up(q, 6), up(p, 6));
      }
      for (const dy of [4.84, -4.8])
        b.wood.quad(
          ...[section(j, -1), section(j, 1), section(j + 1, 1), section(j + 1, -1)].map((p) => up(p, dy)),
          0,
          j / 3,
          3,
          (j + 1) / 3,
        );
    }
  }
}
