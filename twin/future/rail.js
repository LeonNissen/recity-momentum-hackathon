import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Distances along the exported guideway. The car centre and both bogies use
// this same curve, including when the rear bogie straddles the loop seam.
export function track(points, loop) {
  const p = points.map(([x, y, z]) => new T.Vector3(x, z, -y));
  const d = [0];
  for (let i = 1; i < p.length; i++) d.push(d[i - 1] + p[i].distanceTo(p[i - 1]));
  const length = d.at(-1);
  function at(s) {
    s = loop ? ((s % length) + length) % length : T.MathUtils.clamp(s, 0, length);
    let lo = 0,
      hi = p.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (d[mid] < s) lo = mid;
      else hi = mid;
    }
    return p[lo].clone().lerp(p[hi], (s - d[lo]) / (d[hi] - d[lo]));
  }
  return { length, at };
}

// One bidirectional consist per single-track stretch. Reverse the velocity
// at the terminus while keeping every carriage in its original order.
export function shuttle(length, half, stops, terminalPlatforms = false) {
  // New exports include the two turnaround platforms. Older exports
  // only list intermediate stops and still need buffer-based reversals.
  const end = length - half;
  const forward = terminalPlatforms
    ? stops
    : [half, ...stops.filter((s) => s > half + 4 && s < end - 4), end];
  if (forward.length < 2 || forward[0] < half || forward.at(-1) > end ||
      forward.some((s, i) => i && s <= forward[i - 1])) {
    throw new Error('Invalid Sky Rail stopping positions');
  }
  const route = [...forward, ...forward.slice(1, -1).reverse()];
  let period = 0;
  const legs = route.map((a, i) => {
    const b = route[(i + 1) % route.length];
    const distance = Math.abs(b - a);
    const speed = Math.min(21, Math.sqrt(distance * 1.15));
    const ramp = speed / 1.15;
    const duration = distance / speed + ramp;
    const start = period;
    period += duration + 6;
    return { a, b, speed, ramp, duration, start };
  });
  return {
    offset: (s) => legs.reduce((best, leg) => (Math.abs(leg.a - s) < Math.abs(best.a - s) ? leg : best)).start,
    at(time) {
      const t = time % period;
      const { a, b, speed, ramp, duration, start } = legs.findLast((leg) => leg.start <= t);
      const u = Math.min(duration, Math.max(0, t - start - 6));
      const distance =
        u < ramp
          ? 0.575 * u * u
          : u > duration - ramp
            ? Math.abs(b - a) - 0.575 * (duration - u) ** 2
            : speed * (u - ramp / 2);
      return a + Math.sign(b - a) * distance;
    },
  };
}

function coach(length, cab) {
  const parts = [];
  function panel(x, y, z, w, h, d, tint, radius = 0) {
    const geo = radius ? new RoundedBoxGeometry(w, h, d, 2, radius) : new T.BoxGeometry(w, h, d).toNonIndexed();
    geo.translate(x, y, z);
    const color = new T.Color(tint);
    const colors = new Float32Array(geo.attributes.position.count * 3);
    for (let i = 0; i < colors.length; i += 3) color.toArray(colors, i);
    geo.setAttribute('color', new T.BufferAttribute(colors, 3));
    parts.push(geo);
  }
  const white = 0xeeeade,
    glass = 0x17394b,
    teal = 0x147678;
  panel(0, 2.02, 0, length, 2.92, 3.04, white, 0.46);
  panel(0, 3.51, 0, length * 0.54, 0.24, 1.86, 0x879697, 0.1);
  for (let i = -6; i <= 6; i++) panel(i * 0.31, 3.64, 0, 0.12, 0.035, 1.34, 0x455862);
  for (const sign of [-1, 1]) {
    if (sign === cab) continue;
    // Flexible gangway halves meet in the coupling gap.
    panel(sign * (length / 2 + 0.29), 1.97, 0, 0.6, 2.35, 2.12, 0x344548);
    for (let i = 1; i <= 3; i++) panel(sign * (length / 2 + i * 0.15), 1.97, 0, 0.055, 2.4, 2.17, 0x596566);
  }
  for (const x of [-length * 0.32, length * 0.32]) panel(x, 0.41, 0, 2.7, 0.5, 2.05, 0x354449);
  for (const sign of [-1, 1]) {
    panel(0, 1.22, sign * 1.52, length - 0.9, 0.24, 0.025, teal);
    for (let i = -4; i <= 4; i++) {
      const x = (i * (length - 1.4)) / 9;
      const w = (length - 1.4) / 9 - 0.1;
      const door = Math.abs(i) === 3;
      if (door) panel(x, 1.94, sign * 1.523, w, 2.11, 0.035, teal);
      panel(x, 2.36, sign * 1.548, w - (door ? 0.18 : 0), 1.04, 0.04, glass);
      panel(x, 2.77, sign * 1.571, w * 0.81, 0.045, 0.012, 0xf9ce83);
      if (door) panel(x, 1.94, sign * 1.578, 0.035, 2.11, 0.01, glass);
    }
  }
  if (cab) {
    panel((cab * length) / 2, 2.38, 0, 0.09, 1.21, 2.43, glass, 0.04);
    for (const sign of [-1, 1]) panel((cab * length) / 2, 1.36, sign * 0.89, 0.07, 0.14, 0.51, 0xffdc91);
  }
  return mergeGeometries(parts);
}

export function railway(lines, focus) {
  const group = new T.Group();
  const material = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.36, metalness: 0.19 });
  const geometry = new Map();
  const updates = [];
  for (const line of lines) {
    if (!['sky', 'monorail'].includes(line.kind)) continue;
    const loop = line.kind === 'monorail';
    const path = track(line.pts, loop);
    const length = loop ? 12 : 17,
      pitch = length + 1.1,
      count = loop ? 3 : 4;
    const half = ((count - 1) * pitch + length) / 2 + 3;
    if (path.length <= half * 2) continue;
    const stops = line.stops ?? [];
    const timetable = loop ? null : shuttle(path.length, half, stops, !!line.stationIds);
    const nearest = stops.reduce(
      (best, s) => (path.at(s).distanceTo(focus) < path.at(best).distanceTo(focus) ? s : best),
      stops[0] ?? half,
    );
    const offset = timetable?.offset(nearest);
    for (let n = 0; n < (loop ? 3 : 1); n++) {
      for (let i = 0; i < count; i++) {
        const cab = i === 0 ? -1 : i === count - 1 ? 1 : 0;
        const key = length + '/' + cab;
        if (!geometry.has(key)) geometry.set(key, coach(length, cab));
        const car = new T.Mesh(geometry.get(key), material);
        car.castShadow = true;
        group.add(car);
        updates.push((time) => {
          const centre = loop ? time * 13 + (n * path.length) / 3 : timetable.at(time + offset);
          const s = centre + (i - (count - 1) / 2) * pitch;
          const a = path.at(s - length * 0.32),
            b = path.at(s + length * 0.32);
          car.position.lerpVectors(a, b, 0.5);
          const x = b.sub(a).normalize();
          const z = new T.Vector3(-x.z, 0, x.x).normalize();
          car.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(x, z.clone().cross(x), z));
        });
      }
    }
  }
  let elapsed = 0;
  return {
    group,
    step(dt) {
      elapsed += dt;
      for (const update of updates) update(elapsed);
    },
  };
}
