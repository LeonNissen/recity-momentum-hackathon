import * as T from 'three';
import { seedAt, groundFinish, windowFinish } from './summer-materials.js';

export const size = 160;
export const key = (x, z) => Math.floor(x / size) * 10000 + Math.floor(z / size);
const roofs = [
  0x99958b, 0x716f69, 0xb7b4a7, 0x65676a, 0x888883, 0xc4c1b6, 0x79776f, 0x939998, 0xaba696, 0x54585b, 0xd0ccc0,
  0x797e81,
].map((v) => new T.Color(v));
const walls = [0xb29c89, 0xb9b6aa, 0xb7b1a2, 0x958276, 0xb1a9a0, 0x958d82, 0xbdc0b9, 0x9fa5a4].map(
  (v) => new T.Color(v),
);
export const point = (p, i) => [p.getX(i), p.getZ(i), p.getY(i)];

// Connected cap triangles share one finish, orientation and detail layout.
// Work on display attributes only. Source positions and topology stay intact.
function capFrames(g, kind, p) {
  const n = p.count,
    idx = g.index.array,
    root = Int32Array.from({ length: n }, (_, i) => i);
  function find(i) {
    while (root[i] !== i) {
      root[i] = root[root[i]];
      i = root[i];
    }
    return i;
  }
  for (let i = 0; i < idx.length; i += 3) {
    let a = find(idx[i]),
      b = find(idx[i + 1]),
      c = find(idx[i + 2]),
      k = Math.min(a, b, c);
    root[a] = root[b] = root[c] = k;
  }
  // Vertex order changes when the streaming packer welds and quantizes.
  // Use the footprint bounds for the palette and the longest exterior edge for seams.
  const angle = new Float32Array(n),
    longest = new Float32Array(n),
    bounds = new Map(),
    edges = new Map();
  for (let i = 0; i < n; i++) {
    const k = (root[i] = find(i)),
      x = p.getX(i),
      z = p.getZ(i);
    const b = bounds.get(k);
    if (!b) bounds.set(k, [x, z, x, z]);
    else {
      b[0] = Math.min(b[0], x);
      b[1] = Math.min(b[1], z);
      b[2] = Math.max(b[2], x);
      b[3] = Math.max(b[3], z);
    }
  }
  for (let i = 0; i < idx.length; i += 3)
    for (let j = 0; j < 3; j++) {
      const a = idx[i + j],
        b = idx[i + ((j + 1) % 3)],
        id = Math.min(a, b) * n + Math.max(a, b);
      if (!edges.delete(id)) edges.set(id, i + j);
    }
  for (const i of edges.values()) {
    const a = idx[i],
      b = idx[i % 3 === 2 ? i - 2 : i + 1],
      k = root[a],
      dx = p.getX(a) - p.getX(b),
      dz = p.getZ(a) - p.getZ(b),
      d = dx * dx + dz * dz;
    if (d > longest[k]) {
      longest[k] = d;
      angle[k] = Math.atan2(dz, dx);
    }
  }
  const seeds = new Uint32Array(n);
  for (const [k, b] of bounds) seeds[k] = seedAt(Math.round((b[0] + b[2]) / 4), Math.round((b[1] + b[3]) / 4));
  const uv = new Float32Array(n * 2),
    col = new Uint8Array(n * 3),
    garden = kind === 'garden';
  for (let i = 0; i < n; i++) {
    const k = root[i],
      x = p.getX(i),
      z = p.getZ(i),
      s = seeds[k],
      a = angle[k],
      u = Math.cos(a),
      v = Math.sin(a);
    const scale = garden ? 16 : kind === 'solar' ? 12 : 10 + (s % 6);
    uv[2 * i] = ((x - p.getX(k)) * u + (z - p.getZ(k)) * v) / scale;
    uv[2 * i + 1] = ((z - p.getZ(k)) * u - (x - p.getX(k)) * v) / scale;
    const tint = roofs[s % roofs.length];
    if (kind === 'solar') col.set([255, 255, 255], 3 * i);
    else if (garden) {
      const b = 0.51 + (s % 8) * 0.046;
      col.set([b * (s % 3 === 0 ? 237 : 179), 255 * b, b * (s % 3 === 1 ? 251 : 192)], 3 * i);
    } else col.set([255 * tint.r, 255 * tint.g, 255 * tint.b], 3 * i);
  }
  if (kind === 'roof')
    g.setAttribute(
      'standingSeam',
      new T.Uint8BufferAttribute(
        Uint8Array.from(root, (k) => (seeds[k] % 4 === 0 ? 1 : 0)),
        1,
      ),
    );
  g.setAttribute('uv', new T.BufferAttribute(uv, 2));
  g.setAttribute('color', new T.Uint8BufferAttribute(col, 3, true));
  return root;
}

export function indexSurface(tiles, phase, name, m, finishes, streamed = false, coarse = false) {
  const label = name.replace(/_\d+$/, ''); // GLTFLoader sanitizes spaces and disambiguates duplicate phase names.
  const g = m.geometry;
  let p = g.attributes.position,
    idx = g.index?.array;
  if (!idx) return;
  if (['Ground', 'Original_ground'].includes(label) && m.material.name.startsWith('USDA')) {
    groundFinish(m.material);
  }
  let kind;
  if (['Ground', 'Original_ground', 'Plan_ground'].includes(label)) kind = 'terrain';
  else if (['Seattle_roofs', 'Rebuilt_roofs'].includes(label)) kind = 'roof';
  else if (['Rebuilt_terraces', 'Roof_gardens'].includes(label)) kind = 'garden';
  else if (['Arterials', 'Streets', 'Local_streets_in_project_cells', 'Rail'].includes(label))
    kind = label === 'Rail' ? 'rail' : label === 'Arterials' ? 'arterial' : 'street';
  else if (
    /^(Low-rise_facades|Residential_siding|Office_facades|Utility_walls|Rebuilt_palette_|Brick_apartments|Timber_apartments|Apartment_fronts)/.test(
      label,
    )
  )
    kind = 'wall';
  else if (['Solar', 'Mechanical_penthouses', 'Shingle_roofs', 'Paths', 'Greenways', 'Park_trails', 'Street_links', 'Local_crossings'].includes(label)) kind = 'reserved';
  else return;
  const cap = kind === 'roof' || kind === 'garden',
    road = ['street', 'arterial', 'rail'].includes(kind);
  if (kind === 'wall' && !coarse) windowFinish(m.material);
  const junction = label === 'Street_links';
  if (coarse && (road || junction)) {
    m.material.vertexColors = false;
    m.material.color.set(kind === 'rail' ? 0x786e62 : 0x525659);
    return;
  }
  if (coarse && !cap) return;
  const unpaired = [];
  if (streamed) {
    m.updateWorldMatrix(true, false);
    const world = new T.Float32BufferAttribute(new Float32Array(p.count * 3), 3);
    const v = new T.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld);
      world.setXYZ(i, v.x, v.y, v.z);
    }
    p = world;
    if ((road || junction) && g.attributes.uv) {
      const orig = g.attributes.uv,
        map = m.material.map;
      const uv = new T.Float32BufferAttribute(new Float32Array(orig.count * 2), 2);
      for (let i = 0; i < orig.count; i++)
        uv.setXY(i, orig.getX(i) * map.repeat.x + map.offset.x, orig.getY(i) * map.repeat.y + map.offset.y);
      g.setAttribute('uv', uv);
    }
    if (road || kind === 'wall') idx = pairedIndices(p, idx, road ? unpaired : null);
  }
  if (label === 'Solar') {
    capFrames(g, 'solar', p);
    m.material = finishes.material('solar');
  }
  let root = null;
  if (cap) {
    root = capFrames(g, kind, p);
    m.material = finishes.material(kind);
  } else if (road || junction) {
    m.material = finishes.material(junction ? 'junction' : kind);
    // New maps already include the asphalt and ballast colours.
    m.material.vertexColors = false;
  }
  if (coarse) return;
  const stock = /^(Low-rise_facades|Residential_siding|Office_facades|Utility_walls)/.test(label);
  const source = { mesh: m, p, idx, uv: g.attributes.uv, kind, label, root, phase };
  register(source, cap || kind === 'reserved' || kind === 'terrain' ? 3 : 6);
  // Terrain cuts leave some single triangles. Reserve them against planting
  // and parking even though they cannot carry the usual per-quad props.
  if (unpaired.length) register({ ...source, idx: Uint32Array.from(unpaired), kind: 'reserved' }, 3);

  function register(source, stride) {
    const { idx } = source;
    const local = new Map();
    for (let i = 0; i < idx.length; i += stride) {
      const a = idx[i],
        k = cap ? root[a] : a,
        x = p.getX(k),
        z = p.getZ(k),
        id = key(x, z);
      let list = local.get(id);
      if (!list) {
        let tile = tiles.get(id);
        if (!tile) {
          tile = { x: (Math.floor(x / size) + 0.5) * size, z: (Math.floor(z / size) + 0.5) * size, parts: [] };
          tiles.set(id, tile);
        }
        list = [];
        local.set(id, list);
        tile.parts.push({ source, list });
        tile.dirty = true;
      }
      list.push(i);
      if (stock && i + 5 < idx.length) {
        const tint = walls[seedAt(x, z) % walls.length],
          color = g.attributes.color;
        for (let j = i; j < i + 6; j++) color.setXYZ(idx[j], tint.r, tint.g, tint.b);
      }
    }
  }
}
// Recover a ribbon or wall even after meshopt rotates each triangle.
export function quad({ p, idx }, i) {
  if (i + 5 >= idx.length) return null;
  const ids = [...new Set(idx.subarray(i, i + 6))];
  if (ids.length !== 4) return null;
  return ids.map((j) => point(p, j));
}
export function caps({ p, idx, root }, list) {
  const groups = new Map();
  for (const i of list) {
    const k = root[idx[i]];
    let edges = groups.get(k);
    if (!edges) {
      edges = new Map();
      groups.set(k, edges);
    }
    for (let j = 0; j < 3; j++) {
      const a = idx[i + j],
        b = idx[i + ((j + 1) % 3)],
        id = Math.min(a, b) * p.count + Math.max(a, b);
      if (!edges.delete(id)) edges.set(id, [a, b]);
    }
  }
  return Array.from(groups.values(), (edges) => Array.from(edges.values(), ([a, b]) => [point(p, a), point(p, b)]));
}

// Meshopt reorders faces in streamed tiles. Pair only triangles sharing their
// longest edge, the diagonal of a rectangular bay or road segment.
function pairedIndices(p, idx, unpaired) {
  const pending = new Map(),
    out = [];
  for (let i = 0; i < idx.length; i += 3) {
    let best = -1,
      k;
    for (let j = 0; j < 3; j++) {
      const a = idx[i + j],
        b = idx[i + ((j + 1) % 3)],
        d = (p.getX(a) - p.getX(b)) ** 2 + (p.getY(a) - p.getY(b)) ** 2 + (p.getZ(a) - p.getZ(b)) ** 2;
      if (d > best) {
        best = d;
        k = Math.min(a, b) * p.count + Math.max(a, b);
      }
    }
    const other = pending.get(k);
    if (other === undefined) pending.set(k, i);
    else {
      out.push(idx[other], idx[other + 1], idx[other + 2], idx[i], idx[i + 1], idx[i + 2]);
      pending.delete(k);
    }
  }
  if (unpaired) for (const i of pending.values()) unpaired.push(idx[i], idx[i + 1], idx[i + 2]);
  return Uint32Array.from(out);
}
