import * as T from 'three';
const V = T.Vector3,
  tau = 2 * Math.PI;
export class Batch {
  p = [];
  uv = [];
  ids = [];
  colors = [];
  quad(a, b, c, d, u = 0, v = 0, s = 1, t = 1, color = 0xffffff) {
    const k = this.p.length / 3,
      col = new T.Color(color);
    for (const p of [a, b, c, d]) {
      this.p.push(p.x, p.y, p.z);
      this.colors.push(col.r, col.g, col.b);
    }
    this.uv.push(u, v, s, v, s, t, u, t);
    this.ids.push(k, k + 1, k + 2, k, k + 2, k + 3);
  }
  pavedTriangle(a, b, c) {
    const k = this.p.length / 3;
    for (const p of [a, b, c]) {
      this.p.push(p.x, p.y, p.z);
      this.uv.push(p.x / 3.2, p.z / 3.2);
      this.colors.push(1, 1, 1);
    }
    this.ids.push(k, k + 1, k + 2);
  }
  beam(a, b, r, n = 6) {
    const axis = b.clone().sub(a).normalize(),
      u = new V().crossVectors(axis, Math.abs(axis.y) > 0.98 ? new V(1, 0, 0) : new V(0, 1, 0)).normalize(),
      v = new V().crossVectors(axis, u);
    const off = (i) =>
      u
        .clone()
        .multiplyScalar(r * Math.cos((tau * i) / n))
        .addScaledVector(v, r * Math.sin((tau * i) / n));
    for (let i = 0; i < n; i++) {
      const l = off(i),
        h = off(i + 1);
      this.quad(a.clone().add(l), a.clone().add(h), b.clone().add(h), b.clone().add(l));
    }
  }
}
