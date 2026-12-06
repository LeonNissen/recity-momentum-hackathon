import * as T from 'three';
const up = (p, h) => p.clone().setY(p.y + h),
  between = (a, c, t) => a.clone().lerp(c, t);
export function structures(b, land, compact) {
  function fascia(a, c, h = 1.05) {
    b.stone.quad(up(a, -h), up(c, -h), c, a, 0, 0, a.distanceTo(c) / (4 * h), 1);
  }
  function screen(a, c, h) {
    // Deep projecting blades cast horizontal shadows over the recessed glazing.
    const v = c.clone().sub(a),
      normal = new T.Vector3(v.z, 0, -v.x).normalize().multiplyScalar(0.23);
    for (const p of [a, c]) b.post.beam(p, up(p, h), 0.15, 4);
    b.post.beam(up(a, h), up(c, h), 0.15, 4);
    const cols = Math.ceil(v.length() / 1.05);
    for (let i = 1; i < cols; i++) {
      const p = between(a, c, i / cols),
        q = p.clone().add(normal);
      b.screen.quad(p, q, up(q, h), up(p, h));
      b.post.quad(
        p,
        between(a, c, i / cols + 0.055 / v.length()),
        up(between(a, c, i / cols + 0.055 / v.length()), h),
        up(p, h),
      );
    }
    for (let y = 0.25; y < h; y += compact ? 0.85 : 0.51) {
      const p = up(a, y),
        q = up(c, y);
      b.screen.quad(p, q, q.clone().add(normal), p.clone().add(normal));
      b.screen.quad(p, q, up(q, 0.095), up(p, 0.095));
    }
  }
  function pergola(a, c, d, e, h) {
    for (const p of [a, c, d, e]) b.post.beam(p, up(p, h), 0.145, 4);
    for (const [p, q] of [
      [a, c],
      [d, e],
      [a, d],
      [c, e],
    ])
      b.post.beam(up(p, h), up(q, h), 0.18, 4);
    const n = Math.ceil(a.distanceTo(c) / 1.4);
    for (let i = 1; i < n; i++)
      b.screen.beam(up(between(a, c, i / n), h), up(between(d, e, i / n), h), 0.09, 4);
  }
  function terrace(a, c, d, e, shade, roof, first, last) {
    const h = compact ? 0.68 : 0.92;
    {
      const l = between(a, d, 0.71),
        r = between(c, e, 0.71);
      b.soil.quad(a, c, r, l);
      b.pavers.pavedTriangle(l, r, e);
      b.pavers.pavedTriangle(l, e, d);
      fascia(up(l, 0.24), up(r, 0.24), 0.24);
    }
    b.wood.quad(...[a, c, e, d].map((p) => up(p, -h)), 0, 0, a.distanceTo(c) / 5, a.distanceTo(d) / 1.6);
    fascia(a, c, h);
    if (first) fascia(d, a, h);
    if (last) fascia(c, e, h);
    for (const [p, q] of [[a, c], ...(first ? [[d, a]] : []), ...(last ? [[c, e]] : [])]) {
      b.rail.quad(p, q, up(q, 1.22), up(p, 1.22));
      b.post.beam(up(p, 1.22), up(q, 1.22), 0.055, 4);
    }
    land.bed(a, c, d, e);
    if (shade) {
      const f = 0.49;
      screen(a, between(a, c, f), compact ? 4 : 7.9);
      if (first) screen(a, between(a, d, 0.8), compact ? 4 : 7.9);
    }
    if (roof) pergola(between(a, c, 0.07), between(a, c, 0.94), between(d, e, 0.07), between(d, e, 0.94), 8);
  }
  function bridge(section) {
    for (const side of [-1, 1]) {
      const p = (j, s = 1) => up(section(j, s * side), 4.85);
      for (let j = 10; j < 38; j += 2) {
        const a = p(j),
          c = p(j + 2),
          d = p(j, 0.52),
          e = p(j + 2, 0.52);
        fascia(a, c, 0.85);
        b.soil.quad(up(a, 0.01), up(c, 0.01), up(e, 0.01), up(d, 0.01));
        land.bed(a, c, d, e, j % 4 === 2);
      }
      for (const j of [12, 32]) screen(p(j), p(j + 4), 4.4);
    }
  }
  return { terrace, bridge };
}
