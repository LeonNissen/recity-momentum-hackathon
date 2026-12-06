import * as T from 'three';
import { random, seedAt } from './summer-materials.js';
import { caps, point, quad } from './summer-index.js';
const tau = Math.PI * 2;
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
const mid = (a, b) => a.map((x, i) => (x + b[i]) / 2);
const angle = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]);
const shift = ([x, z, h], a, u, v, y = 0) => [
  x + u * Math.cos(a) - v * Math.sin(a),
  z + u * Math.sin(a) + v * Math.cos(a),
  h + y,
];
function inside(edges, [x, z], margin = 0) {
  let yes = false;
  for (const [[ax, az], [bx, bz]] of edges) {
    if (az > z !== bz > z && x < ((bx - ax) * (z - az)) / (bz - az) + ax) yes = !yes;
    if (margin) {
      const dx = bx - ax,
        dz = bz - az,
        t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
      if ((x - ax - t * dx) ** 2 + (z - az - t * dz) ** 2 < margin * margin) return false;
    }
  }
  return yes;
}
// Match the existing multi-view canopy atlas, including the overhead crown.
function canopy() {
  const xyz = [],
    uv = [],
    indices = [];
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 3,
      x = Math.cos(a) / 2,
      z = Math.sin(a) / 2,
      j = 4 * i;
    if (i === 3) xyz.push(-0.45, 0.1, -0.45, 0.45, 0.1, -0.45, 0.45, 0.16, 0.45, -0.45, 0.16, 0.45);
    else xyz.push(-x, -0.5, -z, x, -0.5, z, x, 0.5, z, -x, 0.5, -z);
    const v = i === 3 ? 0.5 : 0;
    uv.push(0.001, v + 0.499, 0.499, v + 0.499, 0.499, v + 0.001, 0.001, v + 0.001);
    indices.push(j, j + 1, j + 2, j, j + 2, j + 3);
  }
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(xyz, 3));
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2));
  g.setIndex(indices);
  return g;
}
export function kit(contact) {
  const geometry = {
    box: new T.BoxGeometry(),
    round: new T.CylinderGeometry(0.5, 0.5, 1, 10),
    leaf: canopy(),
    shade: new T.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
  };
  const solid = new T.MeshStandardMaterial({ roughness: 0.76, flatShading: true });
  const shade = new T.MeshBasicMaterial({
    map: contact,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
    toneMapped: false,
  });
  const foliage = new T.MeshStandardMaterial({ side: T.DoubleSide, alphaTest: 0.29, flatShading: true, roughness: 1 });
  return { geometry, solid, shade, foliage };
}
class Batch {
  data = { box: [], round: [], leaf: [], shade: [] };
  add(p, a, w, d, h, color, type = 'box', slope = 0) {
    const c = Math.cos(a),
      s = Math.sin(a);
    const matrix = new T.Matrix4().set(
      c * w,
      0,
      -s * d,
      p[0],
      slope * w,
      h,
      0,
      p[2] + h / 2,
      s * w,
      0,
      c * d,
      p[1],
      0,
      0,
      0,
      1,
    );
    this.data[type].push([matrix, color]);
  }
  ao(p, a, w, d, slope = 0) {
    this.add(shift(p, a, 0, 0, 0.032), a, w, d, 0.001, 0xffffff, 'shade', slope);
  }
  finish(kit) {
    const group = new T.Group(),
      color = new T.Color();
    for (const [type, items] of Object.entries(this.data)) {
      if (!items.length) continue;
      const shadow = type === 'shade',
        mesh = new T.InstancedMesh(
          kit.geometry[type],
          shadow ? kit.shade : type === 'leaf' ? kit.foliage : kit.solid,
          items.length,
        );
      items.forEach(([matrix, tint], i) => {
        mesh.setMatrixAt(i, matrix);
        if (!shadow) mesh.setColorAt(i, color.set(tint));
      });
      mesh.castShadow = mesh.receiveShadow = !shadow;
      mesh.raycast = () => {};
      mesh.name = 'Illustrative ' + type;
      group.add(mesh);
    }
    return group;
  }
}
function plant(b, p, r, small = false) {
  const h = small ? 0.45 + r() * 0.55 : 3.7 + r() * 4,
    w = h * (0.55 + r() * 0.25);
  b.ao(p, 0, w * 1.65, w * 1.5);
  const tint = [0xcfdcb3, 0xddd3a7, 0xb1c7a3, 0xd9e4b3, 0xc3d7af][Math.floor(r() * 5)];
  b.add(p, r() * tau, small ? 1.5 : w * 1.35, small ? 1.5 : w * 1.35, small ? h * 1.6 : h * 1.25, tint, 'leaf');
}
function equipment(b, p, a, type, r) {
  const box = (u, v, y, w, d, h, c, t) => b.add(shift(p, a, u, v, y), a, w, d, h, c, t);
  if (type === 'vent') {
    b.ao(p, a, 1.65, 1.65);
    box(0, 0, 0, 0.68, 0.68, 0.16, 0x535556);
    box(0, 0, 0.15, 0.42, 0.42, 0.63, 0xb9b9ae, 'round');
    box(0, 0, 0.76, 0.64, 0.64, 0.14, 0x747b7b, 'round');
  } else if (type === 'light') {
    b.ao(p, a, 4.6, 2.6);
    box(0, 0, 0, 3, 1.36, 0.25, 0x5e6364);
    box(0, 0, 0.24, 2.88, 1.25, 0.15, 0xa8c5cd);
    for (const x of [-1.42, 0, 1.42]) box(x, 0, 0.38, 0.06, 1.27, 0.04, 0xebe5d4);
  } else if (type === 'solar') {
    b.ao(p, a, 6.8, 4.7);
    for (let i = 0; i < 3; i++)
      for (let j = 0; j < 2; j++) {
        const x = (i - 1) * 1.59,
          z = (j - 0.5) * 1.09;
        box(x, z, 0, 1.51, 1.02, 0.23, 0x919696);
        box(x, z, 0.23, 1.46, 0.98, 0.035, 0x21394e);
        box(x, z, 0.266, 0.018, 0.97, 0.005, 0x6f8e9c);
      }
  } else {
    b.ao(p, a, 6, 4);
    box(0, 0, 0, 3.18, 1.95, 0.23, 0x464945);
    box(0, 0, 0.22, 3.05, 1.82, 1.04, r() < 0.5 ? 0xbcb9a9 : 0x939c9a);
    box(0, 0, 1.25, 3.13, 1.91, 0.09, 0xd2cfc2);
    for (const x of [-0.75, 0.75]) {
      box(x, 0, 1.34, 1.1, 1.1, 0.07, 0x454d4d, 'round');
      box(x, 0, 1.41, 0.23, 0.23, 0.05, 0x90948e, 'round');
      for (let j = 0; j < 3; j++) b.add(shift(p, a, x, 0, 1.412), a + (j * Math.PI) / 3, 1, 0.035, 0.025, 0x747e7a);
    }
    for (let j = 0; j < 4; j++) box(0, -0.919, 0.46 + j * 0.13, 2.65, 0.035, 0.055, 0x525855);
    box(0, 1.24, 0.23, 0.79, 0.8, 0.49, 0x878d89);
    box(0, 1.58, 0, 0.81, 0.18, 0.6, 0x777e7d);
    // Galvanized return duct, flanged joints and a weather hood.
    box(-0.72, 1.59, 0.18, 2.06, 0.53, 0.46, 0xb3b5af);
    for (const x of [-1.66, -0.96, -0.27]) box(x, 1.59, 0.16, 0.055, 0.59, 0.51, 0x717977);
    box(-1.7, 1.59, 0, 0.62, 0.58, 0.64, 0x959b96);
  }
}
function roof(b, edges, garden, reserved) {
  if (edges.length < 3) return;
  const [p, q] = edges.reduce((a, e) => (dist(...e) > dist(...a) ? e : a));
  if (edges.some(([v]) => Math.abs(v[2] - p[2]) > 0.12)) return;
  const a = angle(p, q),
    r = random(seedAt(...p)),
    u = Math.cos(a),
    v = Math.sin(a);
  let x0 = 0,
    x1 = 0,
    z0 = 0,
    z1 = 0;
  for (const [k, l] of edges) {
    const dx = k[0] - p[0],
      dz = k[1] - p[1],
      x = dx * u + dz * v,
      z = dz * u - dx * v;
    x0 = Math.min(x, x0);
    x1 = Math.max(x, x1);
    z0 = Math.min(z, z0);
    z1 = Math.max(z, z1);
    const w = dist(k, l),
      t = angle(k, l),
      m = mid(k, l);
    if (w < 0.25) continue;
    b.add(m, t, w + 0.045, 0.18, garden ? 0.28 : 0.44, garden ? 0x827c6e : 0x777974);
    b.add(shift(m, t, 0, 0, garden ? 0.28 : 0.44), t, w + 0.07, 0.25, 0.065, 0xb9b8aa);
    b.ao(m, t, w * 1.35, 1.25);
  }
  const width = x1 - x0,
    depth = z1 - z0,
    large = width * depth > 530;
  const pitch = large ? 8 : 6,
    nx = Math.max(1, Math.floor(width / pitch)),
    nz = Math.max(1, Math.floor(depth / pitch));
  const style = r(),
    row = Math.floor(r() * nz);
  let access = false;
  for (let i = 0; i < nx; i++)
    for (let j = 0; j < nz; j++) {
      const m = shift(p, a, x0 + ((i + 0.5) * width) / nx, z0 + ((j + 0.5) * depth) / nz);
      const f = r();
      if (large && !access && j === row && inside(edges, m, 3.5) && !reserved(m, 3.5)) {
        access = true;
        b.ao(m, a, 7.4, 5.7);
        b.add(m, a, 4.1, 3.2, 2.46, 0x92948c);
        b.add(shift(m, a, 0, 0, 2.46), a, 4.32, 3.42, 0.17, 0xbcbcb1);
        b.add(shift(m, a, -0.85, -1.61, 0.04), a, 1.04, 0.055, 2.1, 0x46545b);
        b.add(shift(m, a, -0.85, -2.06, 0.02), a, 1.6, 0.95, 0.09, 0xb5afa2);
        equipment(b, shift(m, a, 1, 0.53, 2.64), a, 'vent', r);
        continue;
      }
      if (garden) {
        if (!inside(edges, m, 2.7) || reserved(m, 2.7)) continue;
        // Cluster equipment on a service strip, keeping the rest of the planted roof open.
        if (j === row && i % 3 === 0) {
          b.add(m, a, 4.5, 4, 0.08, 0x999486);
          equipment(b, shift(m, a, 0, 0, 0.09), a, 'hvac', r);
          continue;
        }
        if (f < 0.09) {
          equipment(b, m, a, 'light', r);
          continue;
        }
        if (f > 0.39) continue;
        if (f > 0.29) {
          b.add(m, a, 4.2, 3.1, 0.12, 0xa98a67);
          for (const z of [-1, 1]) {
            b.add(shift(m, a, 0, z, 0.12), a, 2.3, 0.49, 0.41, 0x765843);
            b.add(shift(m, a, 0, z, 0.52), a, 2.4, 0.54, 0.09, 0xc19c70);
          }
          continue;
        }
        b.add(m, a, 3.8, 2.4, 0.07, 0xb3a993);
        b.add(m, a, 2.6, 1, 0.34, 0x867965);
        for (let t = -1; t <= 1; t++) plant(b, shift(m, a, t * 0.8, 0, 0.31), r, true);
        if (f < 0.18) plant(b, shift(m, a, 0, 0, 0.34), r);
        continue;
      }
      let type;
      if (large && style < 0.24 && j < nz * 0.55) type = 'solar';
      else if (large && style < 0.64 && j % 2 === 0 && i % 2 === 0) type = 'light';
      else if (j === row && i % 3 === 0 && f < 0.79) type = 'hvac';
      else if (f < 0.16) type = 'vent';
      else if (!large && f < 0.33) type = 'light';
      else continue;
      const margin = { hvac: 2.65, vent: 0.9, light: 2, solar: 3.2 }[type];
      if (inside(edges, m, margin) && !reserved(m, margin)) equipment(b, m, a, type, r);
    }
}
function facade(b, points, label, ground) {
  const bottom = Math.min(...points.map((p) => p[2])),
    top = Math.max(...points.map((p) => p[2]));
  const base = points.filter((p) => p[2] < bottom + 0.05);
  if (base.length !== 2) return;
  const [p, q] = base,
    w = dist(p, q),
    h = top - bottom;
  if (w < 6 || h < 3) return;
  const a = angle(p, q),
    m = mid(p, q),
    r = random(seedAt(...m));
  // Thin through-wall trim works on either winding and leaves the source envelope unchanged.
  const grade = ground(m);
  const entry = grade != null && grade > bottom - 1 && grade < top - 3 ? grade : bottom;
  const foot = [m[0], m[1], entry + 0.07];
  b.ao(foot, a, w * 1.48, 3.8);
  if (w > 11 && r() < 0.56 && grade != null && bottom < grade + 1.5) {
    const door = shift(foot, a, (r() - 0.5) * w * 0.52, 0, 0.03),
      industrial = w > 26 && h < 13,
      d = industrial ? 4.1 : 2.2,
      dh = industrial ? 3.5 : 2.7;
    b.add(door, a, d + 0.32, 0.36, dh + 0.2, 0x777770);
    b.add(door, a, d, 0.38, dh, industrial ? 0x747b79 : 0x283a40);
    b.add(shift(door, a, 0, 0, dh + 0.19), a, d + 0.8, 2, 0.16, 0x515856);
    if (industrial) for (let i = 1; i < 8; i++) b.add(shift(door, a, 0, 0, i * 0.41), a, d, 0.39, 0.04, 0x575c59);
    else b.add(door, a, 0.085, 0.41, dh, 0xaba897);
  }
  // Projecting piers and lintels leave the existing glazed bays recessed.
  if (w > 9 && w < 90 && r() < 0.55) {
    const spacing =
      label === 'Low-rise_facades'
        ? 17 / 6
        : label === 'Residential_siding'
          ? 16 / 6
          : label === 'Office_facades'
            ? 2.5
            : 2;
    for (let x = spacing; x < w - 0.3; x += spacing * 2)
      b.add(shift(p, a, x, 0, 0.12), a, 0.17, 0.43, h - 0.12, 0xa69e8e);
    b.add(shift(m, a, 0, 0, h - 0.25), a, w, 0.49, 0.2, 0xbfb6a4);
  }
  if (h < 6 || w > 100) return;
  const balcony = /Residential|apartments|Timber|Warm_brick|Pale_render/.test(label) && r() < 0.42;
  const floors = Math.min(24, Math.round(h / 3.2)),
    step = h / floors;
  for (let j = 1; j < floors; j++) {
    const y = j * step + 0.3;
    if (balcony) {
      for (let x = 3; x < w - 1.7; x += 7.2) {
        const t = shift(p, a, x, 0, y);
        b.add(t, a, 3.15, 2.65, 0.18, 0xc7beaa);
        for (const z of [-1.28, 1.28]) {
          b.add(shift(t, a, 0, z, 0.18), a, 3.1, 0.065, 0.76, 0x647775);
          b.add(shift(t, a, 0, z, 0.94), a, 3.15, 0.09, 0.07, 0x353e40);
        }
      }
    } else if (j % 2 === 1) b.add(shift(m, a, 0, 0, y), a, w, 0.29, 0.14, 0xa49d8c);
  }
}
function car(b, p, a, r) {
  const colors = [0xc7c9c4, 0x303639, 0xe2e0d4, 0x5b6974, 0x813d34, 0x385369, 0x94958e],
    color = colors[Math.floor(r() * colors.length)];
  b.ao(p, a, 6.6, 3.3);
  b.add(shift(p, a, 0, 0, 0.18), a, 4.35, 1.82, 0.78, color);
  b.add(shift(p, a, -0.13, 0, 0.96), a, 2.55, 1.65, 0.53, 0x27343b);
  b.add(shift(p, a, -0.13, 0, 1.48), a, 2.15, 1.61, 0.08, color);
  for (const x of [-1.38, 1.38]) for (const z of [-0.84, 0.84]) b.add(shift(p, a, x, z), a, 0.64, 0.22, 0.59, 0x232623);
  for (const z of [-0.62, 0.62]) b.add(shift(p, a, -2.18, z, 0.54), a, 0.04, 0.4, 0.15, 0xa53929);
}
function street(b, points, kind, uv, ids, clear, ground, surveyed, reserved) {
  const right = [],
    left = [];
  points.forEach((p, i) => (uv.getX(ids[i]) > 0.5 ? right : left).push(p));
  if (right.length !== 2 || left.length !== 2) return;
  if (dist(right[0], left[0]) > dist(right[0], left[1])) left.reverse();
  const p = mid(left[0], right[0]),
    q = mid(left[1], right[1]),
    w = dist(left[0], right[0]),
    l = dist(p, q);
  if (l < 3 || w < 3 || w > 30) return;
  const a = angle(p, q),
    m = mid(p, q),
    slope = (q[2] - p[2]) / l,
    r = random(seedAt(...m));
  if (Math.abs(slope) > 0.14) return;
  if (kind === 'rail') {
    for (const sign of [-1, 1])
      b.add(shift(m, a, 0, sign * w * 0.209, 0.035), a, l, 0.095, 0.115, 0x8c8980, 'box', slope);
    return;
  }
  const service = w < 5.3;
  for (const sign of [-1, 1]) {
    const side = sign * (w / 2 + 0.79);
    // Proposal footways are continuous terrain meshes. Extra boxes would
    // cover crossings and leave floating fragments at changes of slope.
    if (surveyed && !service) {
      // Leave gaps where driveways or intersecting streets cross the sidewalk.
      const count = Math.ceil(l / 3.2),
        step = l / count;
      for (let j = 0; j < count; j++) {
        const x = (j + 0.5) * step,
          t = shift(p, a, x, side, x * slope);
        if (!clear(t, 0.42) || ground(t) == null) continue;
        b.add(shift(t, a, 0, 0, -0.09), a, step - 0.022, 1.6, 0.19, 0xaaa699, 'box', slope);
        b.add(shift(t, a, 0, -sign * 0.79, -0.07), a, step, 0.16, 0.21, 0xc9c4b5, 'box', slope);
      }
    }
    if (l < 9) continue;
    for (let x = 6; !service && x < l - 3; x += 13) {
      const t = shift(p, a, x, side, 0.12 + x * slope);
      // Context streets can continue under coarse regional relief. Stop
      // placing lamps and parked cars when detailed terrain ends.
      if (ground(t) == null) continue;
      if (r() < 0.22 && clear(t, 0.45)) {
        b.add(t, a, 0.15, 0.15, 6.4, 0x494e4d, 'round');
        b.add(shift(t, a, 0, -sign * 0.66, 6.34), a, 0.09, 1.4, 0.09, 0x4e5351);
        b.add(shift(t, a, 0, -sign * 1.44, 6.27), a, 0.33, 0.64, 0.16, 0x727978);
      } else if (r() < 0.56) {
        const verge = shift(t, a, 0, sign * 1.8),
          y = ground(verge);
        if (y != null && Math.abs(y - t[2]) < 1.3 && clear(verge, 1.45)) {
          verge[2] = y + 0.02;
          plant(b, verge, r);
          for (let j = -1; j <= 1; j++) plant(b, shift(verge, a, j * 0.85, 0), r, true);
        }
      }
      if (w > 7.2 && kind === 'street' && r() < 0.68) {
        const bay = shift(p, a, x, sign * (w / 2 - 1.36), 0.03 + x * slope);
        if (!reserved(bay, 2.5)) car(b, bay, a + (sign > 0 ? 0 : Math.PI), r);
      }
    }
    // Only use clear, nearly level land alongside a local street for a parking bay.
    if (l < 16 || Math.abs(slope) > 0.035 || r() > (service ? 0.8 : 0.58)) continue;
    const lot = shift(m, a, 0, sign * (w / 2 + 7), 0.11);
    const samples = [];
    for (const x of [-8, -4, 0, 4, 8]) for (const z of [-4, 0, 4]) samples.push(shift(lot, a, x, z, x * slope));
    if (
      !samples.every((t) => {
        const y = ground(t, true);
        return y != null && Math.abs(y - t[2]) < 1.25 && clear(t, 1.6);
      })
    )
      continue;
    const levels = samples.map((t) => ground(t) - t[2]);
    if (Math.max(...levels) - Math.min(...levels) > 0.36) continue;
    lot[2] = Math.max(...samples.map((t) => ground(t) - t[2] + lot[2])) + 0.025;
    b.add(shift(lot, a, 0, 0, -0.18), a, 16.8, 10.6, 0.21, 0x62635f, 'box', slope);
    for (let i = -3; i <= 3; i++) {
      const x = i * 2.62;
      b.add(shift(lot, a, x, sign * 2, 0.04 + x * slope), a, 0.09, 5.1, 0.018, 0xd9d6c8);
      if (i < 3 && r() < 0.72) car(b, shift(lot, a, x + 1.31, sign * 2, 0.06 + (x + 1.31) * slope), a + Math.PI / 2, r);
    }
  }
}

// Broad-phase occupancy for nearby decoration. Never use these visual props
// for picking, simulation, floor height or routing.
function occupancy(parts, tile) {
  const cells = new Map(),
    id = (x, z) => x * 10000 + z;
  for (const { source: s, list } of parts) {
    if (s.kind === 'wall') continue;
    const { idx, p } = s;
    const ribbon = ['street', 'arterial', 'rail'].includes(s.kind);
    for (const start of list)
      for (let i = start; i < Math.min(idx.length, start + (ribbon ? 6 : 3)); i += 3) {
        const a = point(p, idx[i]),
          b = point(p, idx[i + 1]),
          c = point(p, idx[i + 2]);
        const x0 = Math.min(a[0], b[0], c[0]),
          x1 = Math.max(a[0], b[0], c[0]),
          z0 = Math.min(a[1], b[1], c[1]),
          z1 = Math.max(a[1], b[1], c[1]);
        if (x0 > tile.x + 180 || x1 < tile.x - 180 || z0 > tile.z + 180 || z1 < tile.z - 180) continue;
        const item = { x0, x1, z0, z1, h: a[2], kind: s.kind, paved: s.label !== 'Plan_ground', a, b, c };
        for (let x = Math.floor(x0 / 16); x <= Math.floor(x1 / 16); x++)
          for (let z = Math.floor(z0 / 16); z <= Math.floor(z1 / 16); z++) {
            const k = id(x, z);
            if (!cells.has(k)) cells.set(k, []);
            cells.get(k).push(item);
          }
      }
  }
  function ground([x, z], paved = false) {
    for (const o of cells.get(id(Math.floor(x / 16), Math.floor(z / 16))) || []) {
      if (o.kind !== 'terrain' || (paved && !o.paved) || x < o.x0 || x > o.x1 || z < o.z0 || z > o.z1) continue;
      const { a, b, c } = o,
        dx = b[0] - a[0],
        dz = b[1] - a[1],
        ex = c[0] - a[0],
        ez = c[1] - a[1],
        det = dx * ez - dz * ex;
      if (Math.abs(det) < 1e-8) continue;
      const u = ((x - a[0]) * ez - (z - a[1]) * ex) / det,
        v = (dx * (z - a[1]) - dz * (x - a[0])) / det;
      if (u >= -1e-5 && v >= -1e-5 && u + v <= 1.00001) return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]);
    }
    return null;
  }
  function occupied([x, z, h], d, roofOnly = false) {
    for (let i = Math.floor((x - d) / 16); i <= Math.floor((x + d) / 16); i++)
      for (let j = Math.floor((z - d) / 16); j <= Math.floor((z + d) / 16); j++) {
        for (const o of cells.get(id(i, j)) || []) {
          if (o.kind === 'terrain') continue;
          if (
            roofOnly &&
            (!(o.kind === 'reserved' || (o.kind === 'garden' && o.h > h + 0.05)) || Math.abs(o.h - h) > 4)
          )
            continue;
          if (x + d <= o.x0 || x - d >= o.x1 || z + d <= o.z0 || z - d >= o.z1) continue;
          const tri = [
            [o.a, o.b],
            [o.b, o.c],
            [o.c, o.a],
          ];
          if (inside(tri, [x, z])) return true;
          for (const [a, b] of tri) {
            const dx = b[0] - a[0],
              dz = b[1] - a[1],
              t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1)));
            if ((x - a[0] - t * dx) ** 2 + (z - a[1] - t * dz) ** 2 < d * d) return true;
          }
        }
      }
    return false;
  }
  return { occupied, ground };
}
export function buildTile(tile, neighbors, phase, resources) {
  const applies = ({ source: s }) => s.phase === 'shared' || s.phase === phase;
  const parts = tile.parts.filter(applies),
    b = new Batch();
  const { occupied, ground } = occupancy(
    neighbors.flatMap((t) => t.parts.filter(applies)),
    tile,
  );
  const reserved = (p, r) => occupied(p, r, true),
    clear = (p, r) => !occupied(p, r);
  for (const { source: s, list } of parts) {
    if (s.root) {
      for (const edges of caps(s, list)) roof(b, edges, s.kind === 'garden', reserved);
      continue;
    }
    if (s.kind === 'reserved' || s.kind === 'terrain') continue;
    for (const i of list) {
      const points = quad(s, i);
      if (!points) continue;
      if (s.kind === 'wall') facade(b, points, s.label, ground);
      else if (s.uv) street(b, points, s.kind, s.uv, [...new Set(s.idx.subarray(i, i + 6))], clear, ground, phase === 'today', reserved);
    }
  }
  return b.finish(resources);
}
