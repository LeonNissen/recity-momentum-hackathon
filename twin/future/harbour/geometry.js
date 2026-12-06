// Author in the same east/north/up metres as future_city. One rotation at the
// root converts to Three's Y-up frame. The film exporter reads these same batches.
import * as T from 'three';

export const ivory = 0xf4efdc,
  steel = 0x61777b,
  glass = 0x224853,
  red = 0xb85438,
  timber = 0xb4875c,
  pale = 0xd2ba93,
  dark = 0x293b40,
  green = 0x19614c,
  gold = 0xdfa24c;
export const cargo = [
  0x995143, 0x984738, 0x48647a, 0x376767, 0xb46043, 0xb1aba0, 0x42617c, 0x763f35, 0x687c72, 0xbb8645,
];
export const rad = Math.PI / 180;
const up = new T.Vector3(0, 0, 1);
function prism(points) {
  const shape = new T.Shape(points.map(([x, y]) => new T.Vector2(x, y)));
  return new T.ExtrudeGeometry(shape, { depth: 1, bevelEnabled: false }).translate(0, 0, -0.5);
}
function shapes() {
  const round = (n, top = 0.5) => new T.CylinderGeometry(top, 0.5, 1, n).rotateX(Math.PI / 2);
  return {
    basin: prism([
      [-0.5, 0.5],
      [0.5, 0.5],
      [0.5, -0.42],
      [0.3, -0.5],
      [-0.5, -0.3],
    ]),
    box: new T.BoxGeometry(),
    post: round(8),
    drum: round(24),
    cone: round(10, 0.06),
    rock: new T.DodecahedronGeometry(0.5),
    ball: new T.SphereGeometry(0.5, 10, 6),
    hull: prism([
      [-0.5, -0.32],
      [-0.43, -0.49],
      [0.26, -0.5],
      [0.4, -0.34],
      [0.5, 0],
      [0.4, 0.34],
      [0.26, 0.5],
      [-0.43, 0.49],
      [-0.5, 0.32],
    ]),
    ferry: prism([
      [-0.5, -0.27],
      [-0.38, -0.5],
      [0.38, -0.5],
      [0.5, -0.27],
      [0.5, 0.27],
      [0.38, 0.5],
      [-0.38, 0.5],
      [-0.5, 0.27],
    ]),
    pier: prism([
      [-0.5, 0.5],
      [0.5, 0.5],
      [0.5, -0.5],
      [-0.32, -0.5],
    ]),
    roof: prism([
      [-0.5, -0.5],
      [0.5, -0.5],
      [0, 0.5],
    ])
      .rotateY(Math.PI / 2)
      .rotateX(Math.PI / 2),
  };
}
export function workshop() {
  const forms = shapes(),
    batches = new Map(),
    solid = new T.MeshStandardMaterial({ roughness: 0.77, flatShading: true }),
    shade = new T.MeshBasicMaterial({
      transparent: true,
      opacity: 0.31,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -1,
    }),
    groups = { shared: new T.Group(), today: new T.Group(), plan: new T.Group() };
  for (const g of Object.values(groups)) {
    g.rotation.x = -Math.PI / 2;
    g.name = 'Elliott Bay';
  }
  let seed = 2080;
  const random = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  function frame(x, y, angle = 0, phase = 'shared', z = 0) {
    const a = angle * rad,
      c = Math.cos(a),
      s = Math.sin(a),
      rot = new T.Quaternion().setFromAxisAngle(up, a);
    const point = (u, v, h) => new T.Vector3(x + c * u - s * v, y + s * u + c * v, z + h);
    function put(type, p, q, w, d, h, color, range = 0, shadow = false) {
      const key = [phase, Math.floor(p.x / 850), Math.floor(p.y / 850), type, range, shadow].join('/');
      let b = batches.get(key);
      if (!b) {
        b = { phase, type, range, shadow, items: [] };
        batches.set(key, b);
      }
      b.items.push([new T.Matrix4().compose(p, q, new T.Vector3(w, d, h)), color]);
    }
    function shape(type, u, v, h, w, d, t, color, range = 0, angle = 0, shadow = false) {
      const q = rot.clone().multiply(new T.Quaternion().setFromAxisAngle(up, angle * rad));
      put(type, point(u, v, h + t / 2), q, w, d, t, color, range, shadow);
    }
    const box = (...args) => shape('box', ...args);
    function beam(start, end, w, color, range = 0, depth = w) {
      const p = point(...start),
        q = point(...end),
        axis = q.clone().sub(p),
        len = axis.length();
      // The transverse axis stays horizontal even on sloping ramps.
      const side = new T.Vector3(-axis.y, axis.x, 0);
      if (side.lengthSq() < 1e-8) side.set(c, s, 0);
      side.normalize();
      axis.normalize();
      const basis = new T.Matrix4().makeBasis(side, axis.clone().cross(side), axis);
      put(
        'box',
        p.lerp(q, 0.5),
        new T.Quaternion().setFromRotationMatrix(basis),
        w,
        depth,
        len,
        color,
        range,
      );
    }
    const child = (u, v, h = 0, turn = 0, state = phase) => {
      const p = point(u, v, h);
      return frame(p.x, p.y, angle + turn, state, p.z);
    };
    const contact = (u, v, w, d, h = 0.055, type = 'drum') =>
      shape(type, u, v, h, w, d, 0.012, 0x102e38, 0, 0, true);
    return { shape, box, beam, child, contact, point, phase, random };
  }
  function finish() {
    const limited = [];
    for (const { phase, type, range, shadow, items } of batches.values()) {
      const m = new T.InstancedMesh(forms[type], shadow ? shade : solid, items.length);
      items.forEach(([mat, color], i) => {
        m.setMatrixAt(i, mat);
        m.setColorAt(i, new T.Color(color));
      });
      m.name = type;
      m.castShadow = !shadow && range !== 900 && type !== 'basin';
      m.receiveShadow = !shadow;
      m.userData.range = range;
      m.userData.contact = shadow;
      m.computeBoundingSphere();
      groups[phase].add(m);
      if (range) limited.push(m);
    }
    const eye = new T.Vector3();
    return {
      groups,
      update(camera) {
        eye.set(camera.position.x, -camera.position.z, camera.position.y);
        for (const m of limited) m.visible = m.boundingSphere.distanceToPoint(eye) < m.userData.range;
      },
    };
  }
  return { frame, finish, random };
}
