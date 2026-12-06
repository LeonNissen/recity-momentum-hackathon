// Model coordinates are metres, Y up. Batch by architectural layer so a GLB
// editor can hide or move the district pieces without thousands of draw calls.
import * as T from 'three';

export const tau = 2 * Math.PI;
export const loop = (n, fn) => Array.from({ length: n }, (_, i) => fn((tau * i) / n, i));
export const oval = (x, y, z, a, b, n = 32, angle = 0) =>
  loop(n, (t) => {
    const u = a * Math.cos(t),
      v = b * Math.sin(t),
      c = Math.cos(angle),
      s = Math.sin(angle);
    return [x + u * c - v * s, y, z + u * s + v * c];
  });
export const lift = (ring, y) => ring.map(([x, , z]) => [x, y, z]);
const palette = new Map();
function rgba(hex) {
  if (!palette.has(hex))
    palette.set(hex, [...new T.Color(hex).toArray().map((v) => Math.round(v * 255)), 255]);
  return palette.get(hex);
}

export class Parts {
  positions = [];
  colors = [];
  indices = [];
  constructor(name, lit = true) {
    this.name = name;
    this.lit = lit;
  }
  vertices(points, color) {
    const offset = this.positions.length / 3,
      col = rgba(color);
    for (const p of points) {
      this.positions.push(...p);
      this.colors.push(...col);
    }
    return offset;
  }
  face(points, color) {
    const k = this.vertices(points, color);
    for (let i = 2; i < points.length; i++) this.indices.push(k, k + i - 1, k + i);
  }
  sides(bottom, top, color) {
    const n = bottom.length,
      k = this.vertices([...bottom, ...top], color);
    for (let i = 0; i < n; i++) {
      const a = k + i,
        b = k + ((i + 1) % n);
      this.indices.push(a, a + n, b, b, a + n, b + n);
    }
  }
  solid(bottom, top, color, roof = color) {
    this.sides(bottom, top, color);
    this.face(bottom, color);
    this.face([...top].reverse(), roof);
  }
  disk(x, y, z, a, b, h, color, n = 32, angle = 0, roof = color) {
    const ring = oval(x, y, z, a, b, n, angle);
    this.solid(ring, lift(ring, y + h), color, roof);
  }
  beam(a, b, r, color, n = 6) {
    const d = new T.Vector3(...a).sub(new T.Vector3(...b)).normalize();
    const u = new T.Vector3(...(Math.abs(d.y) > 0.95 ? [1, 0, 0] : [0, 1, 0])).cross(d).normalize();
    const v = d.clone().cross(u);
    const ring = (p) =>
      loop(n, (t) =>
        new T.Vector3(...p)
          .addScaledVector(u, r * Math.cos(t))
          .addScaledVector(v, r * Math.sin(t))
          .toArray(),
      );
    this.solid(ring(a), ring(b), color);
  }
  path(points, r, color, n = 6) {
    for (let i = 1; i < points.length; i++) this.beam(points[i - 1], points[i], r, color, n);
  }
  mesh() {
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.Float32BufferAttribute(this.positions, 3));
    g.setAttribute('color', new T.Uint8BufferAttribute(this.colors, 4, true));
    g.setIndex(this.indices);
    // glTF specifies flat face normals when NORMAL is absent.
    const Material = this.lit ? T.MeshStandardMaterial : T.MeshBasicMaterial;
    const mesh = new T.Mesh(g, new Material({ vertexColors: true, side: T.DoubleSide }));
    mesh.name = this.name;
    return mesh;
  }
}

// Concave footprints and interior courtyards require triangulation on both caps.
export function footprint(part, rings, base, height, wall, roof) {
  const contours = rings.map((r) => r.map(([x, z]) => new T.Vector2(x, z)));
  contours.forEach((r, i) => {
    if (T.ShapeUtils.isClockWise(r) !== i > 0) r.reverse();
  });
  const faces = T.ShapeUtils.triangulateShape(contours[0], contours.slice(1));
  const flat = contours.flat().map((p) => [p.x, base, p.y]);
  const low = part.vertices(flat, wall),
    high = part.vertices(lift(flat, height), roof);
  for (const [a, b, c] of faces) part.indices.push(low + a, low + b, low + c, high + c, high + b, high + a);
  for (const ring of contours) {
    const points = ring.map((p) => [p.x, base, p.y]);
    part.sides(points, lift(points, height), wall);
  }
}
