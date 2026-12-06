// The hazards of the severity panel (#i124, #i125), built from seattle-hazards.json and .bin
// (tools/model3d/future_hazards.py). Sea level: one plane at the level, masked per 20 m cell by the first
// computed level that floods it. River flood: a mesh on the scene's terrain vertices with one depth set per
// toolkit map, blended by morph weights. Earthquake and landslide: a thin overlay on the terrain whose
// toolkit class shows above a threshold; the quake shakes the camera (illustrative), the landslide shows
// its slopes coloured by the storm day's order, with rain as recorded that day. Each hazard is on or off
// on its own. Which run backs which notch: ./severity.js.
import * as T from 'three';
import { interpolate, levelAt, position as where, weights } from './severity.js';

const ARRAYS = { uint8: Uint8Array, uint32: Uint32Array, float32: Float32Array };
const view = (buffer, entry) => new ARRAYS[entry.type](buffer, entry.offset, entry.length);

function water(color, extra = {}) {
  return new T.MeshStandardMaterial({
    color,
    roughness: 0.12,
    metalness: 0.05,
    transparent: true,
    opacity: 0.86,
    side: T.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
    ...extra,
  });
}

function seaPlane(layer, buffer) {
  const { mask, plane } = layer;
  const n = plane.segments + 1;
  const xy = view(buffer, plane.xy);
  const position = new Float32Array(n * n * 3),
    uv = new Float32Array(n * n * 2);
  for (let i = 0; i < n * n; i++) {
    position.set([xy[2 * i], 0, -xy[2 * i + 1]], 3 * i);
    uv.set([(i % n) / plane.segments, Math.floor(i / n) / plane.segments], 2 * i);
  }
  const index = [];
  for (let r = 0; r < plane.segments; r++)
    for (let c = 0; c < plane.segments; c++) {
      const a = r * n + c;
      index.push(a, a + n, a + 1, a + 1, a + n, a + n + 1);
    }
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(position, 3));
  geometry.setAttribute('uv', new T.BufferAttribute(uv, 2));
  geometry.setAttribute('normal', new T.BufferAttribute(new Float32Array(n * n * 3).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  geometry.setIndex(index);
  const texture = new T.DataTexture(view(buffer, mask.data), mask.width, mask.height, T.RGFormat, T.UnsignedByteType);
  texture.magFilter = texture.minFilter = T.NearestFilter;
  texture.generateMipmaps = false;
  texture.needsUpdate = true;
  const uniforms = {
    hzMask: { value: texture },
    hzIndex: { value: 0 },
    hzLevel: { value: 0 },
    hzElev: { value: new T.Vector2(mask.elevFrom, mask.elevStep) },
  };
  const material = water(0x2f6f8c);
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec2 vHz;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvHz = uv;');
    // At a computed level i a cell is wet when level i floods it in the model. Between i and i + 1 a cell
    // that level i + 1 floods shows once the water passes its elevation: drawn, not computed.
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        '#include <common>\nvarying vec2 vHz;\nuniform sampler2D hzMask;\nuniform float hzIndex, hzLevel;\nuniform vec2 hzElev;',
      )
      .replace(
        'void main() {',
        `void main() {
  vec2 hz = floor(texture2D(hzMask, vHz).rg * 255.0 + 0.5);
  float hzAt = floor(hzIndex + 1e-4);
  bool hzSea = abs(hz.x - 253.0) < 0.5;
  bool hzLake = hz.x > 127.5 && hz.x < 252.5;
  float hzK = hzLake ? hz.x - 128.0 : hz.x;
  bool hzWet = hzSea || (hzLake && hzK <= hzAt + 0.5) ||
    (!hzLake && hz.x < 127.5 && (hzK <= hzAt + 0.5 || (hzK < hzAt + 1.5 && hz.y < 254.5 && hzElev.x + hz.y * hzElev.y < hzLevel)));
  if (!hzWet) discard;
  // Open water fades out away from land into the scene's own water.
  float hzFade = hzSea || hzLake ? 1.0 - smoothstep(8.0, 20.0, hz.y) : 1.0;
  if (hzFade <= 0.0) discard;`,
      )
      .replace('#include <alphatest_fragment>', '#include <alphatest_fragment>\n  diffuseColor.a *= hzFade;');
  };
  const mesh = new T.Mesh(geometry, material);
  mesh.renderOrder = 1;
  mesh.frustumCulled = false;
  return {
    object: mesh,
    set(notch) {
      const level = levelAt(layer, notch);
      uniforms.hzIndex.value = where(layer, notch).index;
      uniforms.hzLevel.value = level;
      mesh.position.y = level;
      // At 0 m the plane would lie on the scene's own sea.
      mesh.visible = level > 0.04;
    },
  };
}

function riverMesh(layer, buffer) {
  const { mesh: m } = layer;
  const source = view(buffer, m.position);
  const count = source.length / 3;
  const position = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) position.set([source[3 * i], source[3 * i + 2] - m.dryBelow, -source[3 * i + 1]], 3 * i);
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(position, 3));
  geometry.setAttribute('normal', new T.BufferAttribute(new Float32Array(count * 3).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  geometry.setIndex(new T.BufferAttribute(view(buffer, m.index), 1));
  geometry.morphTargetsRelative = true;
  geometry.morphAttributes.position = m.levels.map((entry) => {
    const rise = view(buffer, entry);
    const delta = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) delta[3 * i + 1] = rise[i];
    return new T.BufferAttribute(delta, 3);
  });
  const mesh = new T.Mesh(geometry, water(0x2f6f8c, { opacity: 0.88 })); // the same water blue as the sea
  mesh.morphTargetInfluences = m.levels.map(() => 0);
  mesh.renderOrder = 1;
  mesh.frustumCulled = false;
  return {
    object: mesh,
    set(notch) {
      const w = weights(layer, notch);
      w.forEach((value, i) => (mesh.morphTargetInfluences[i] = value));
      mesh.visible = w.some((value) => value > 0.001);
    },
  };
}

function groundOverlay(layer, buffer) {
  const { overlay: o } = layer;
  const source = view(buffer, o.position);
  const count = source.length / 3;
  const position = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) position.set([source[3 * i], source[3 * i + 2], -source[3 * i + 1]], 3 * i);
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(position, 3));
  geometry.setAttribute('rank', new T.BufferAttribute(view(buffer, o.rank), 1));
  geometry.setIndex(new T.BufferAttribute(view(buffer, o.index), 1));
  const uniforms = {
    hzThreshold: { value: 9 },
    hzColors: { value: layer.colors.map((c) => new T.Color(c)) },
    hzPulse: { value: 0 },
  };
  const material = new T.MeshBasicMaterial({
    transparent: true,
    opacity: 0.5,
    depthWrite: false,
    side: T.DoubleSide,
    polygonOffset: true,
    polygonOffsetFactor: -4,
    polygonOffsetUnits: -4,
    fog: true,
  });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float rank;\nvarying float vRank;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRank = rank;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vRank;\nuniform float hzThreshold, hzPulse;\nuniform vec3 hzColors[5];')
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
  if (vRank < hzThreshold) discard;
  int hzI = int(clamp(floor(vRank + 0.5), 0.0, 4.0));
  vec3 hzC = hzColors[0];
  for (int i = 1; i < 5; i++) if (i == hzI) hzC = hzColors[i];
  diffuseColor.rgb = hzC;
  // Fade in over half a class from the threshold, so the edge is soft; stronger ground glows more.
  diffuseColor.a *= smoothstep(hzThreshold, hzThreshold + 0.5, vRank) * (0.55 + 0.12 * vRank) * (1.0 + 0.35 * hzPulse);`,
      );
  };
  material.customProgramCacheKey = () => 'hazard-ground-1';
  const mesh = new T.Mesh(geometry, material);
  mesh.renderOrder = 1;
  mesh.frustumCulled = false;
  return { mesh, uniforms };
}

function slopeMarkers(layer) {
  const group = new T.Group();
  const markers = layer.slopes.map((s) => {
    const ring = new T.Mesh(
      new T.RingGeometry(s.radius * 0.72, s.radius, 40),
      new T.MeshBasicMaterial({ transparent: true, opacity: 0.85, depthWrite: false, side: T.DoubleSide, fog: false }),
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(s.x, s.z + 3, -s.y);
    const beam = new T.Mesh(
      new T.CylinderGeometry(6, 6, 120, 10, 1, true),
      new T.MeshBasicMaterial({ transparent: true, opacity: 0.55, depthWrite: false, fog: false }),
    );
    beam.position.set(s.x, s.z + 60, -s.y);
    group.add(ring, beam);
    return [ring, beam];
  });
  return {
    group,
    color(hex, pulse) {
      for (const [ring, beam] of markers) {
        ring.material.color.set(hex);
        beam.material.color.set(hex);
        ring.material.opacity = 0.55 + 0.4 * pulse;
        beam.material.opacity = 0.3 + 0.5 * pulse;
      }
    },
  };
}

const DROPS = 6000;
const held = new T.Quaternion(); // the camera's turn while a shaken frame renders, reused
function rainField() {
  const position = new Float32Array(DROPS * 6);
  const seed = new Float32Array(DROPS * 3).map(() => Math.random());
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(position, 3));
  const lines = new T.LineSegments(
    geometry,
    new T.LineBasicMaterial({ color: 0xbfd6e2, transparent: true, opacity: 0.55, depthWrite: false, fog: false }),
  );
  lines.frustumCulled = false;
  return {
    object: lines,
    /** Drops in a box around the camera, as many as the day's rain asks for, falling with time. */
    update(camera, mm, time) {
      const count = Math.round(Math.min(1, mm / 50) * DROPS);
      geometry.setDrawRange(0, count * 2);
      const size = Math.min(1600, Math.max(160, camera.position.y * 1.2));
      const c = camera.position;
      for (let i = 0; i < count; i++) {
        const x = c.x + (seed[3 * i] - 0.5) * size,
          z = c.z + (seed[3 * i + 1] - 0.5) * size;
        const fall = (seed[3 * i + 2] * size + time * size * 0.9) % size;
        const y = c.y + size * 0.35 - fall,
          o = 6 * i;
        position[o] = x;
        position[o + 1] = y;
        position[o + 2] = z;
        position[o + 3] = x + size * 0.002;
        position[o + 4] = y - size * 0.02;
        position[o + 5] = z;
      }
      geometry.attributes.position.needsUpdate = true;
      lines.visible = count > 0;
    },
  };
}

/**
 * Reads the hazard list (small) at once; the water and ground overlays (a few MB) are fetched when a
 * hazard is first switched on. Null when the city has no hazard file. `set(id, notch)` draws one hazard
 * at a notch, `set(id, null)` switches it off; others stay as they are. `draw(camera, render)` wraps a
 * frame with the quake's camera shake; `animating()` says whether frames should keep coming.
 */
export async function hazardScene(scene, url, name) {
  const response = await fetch(await url(name + '-hazards.json')).catch(() => null);
  // A city without hazard layers (an Autocity city) has no file; a server that answers with a page is no file either.
  if (!response?.ok || !response.headers.get('content-type')?.includes('json')) return null;
  const info = await response.json();
  let buffer;
  const group = new T.Group();
  group.name = 'Hazards';
  scene.add(group);
  const built = new Map();
  const state = new Map(); // id -> notch while on
  let shakeUntil = 0,
    shakeStrength = 0,
    rain = null;
  async function make(layer) {
    buffer ??= fetch(await url(info.bin)).then((r) => {
      if (!r.ok) throw Error('Missing ' + info.bin);
      return r.arrayBuffer();
    });
    const bytes = await buffer;
    if (built.has(layer.id)) return built.get(layer.id);
    let part;
    if (layer.kind === 'plane') part = seaPlane(layer, bytes);
    else if (layer.kind === 'mesh') part = riverMesh(layer, bytes);
    else {
      const ground = groundOverlay(layer, bytes);
      const slopes = layer.slopes && slopeMarkers(layer);
      const object = new T.Group();
      object.add(ground.mesh);
      if (slopes) object.add(slopes.group);
      part = {
        object,
        set(notch) {
          ground.uniforms.hzThreshold.value = interpolate(layer.threshold, notch);
          object.visible = notch > 0;
          if (slopes) {
            const day = where(layer, notch).below ?? layer.steps[0];
            part.day = day;
            slopes.group.visible = notch > 0;
            // A static colour per order: nothing here asks for frames on its own.
            const strength = { none: 0, advisory: 0.5, watch: 0.75, evacuate: 1 }[day.tier] ?? 0;
            slopes.color(layer.tiers[day.tier], strength);
            ground.uniforms.hzPulse.value = strength;
          }
        },
      };
    }
    group.add(part.object);
    built.set(layer.id, part);
    return part;
  }
  return {
    info,
    layers: info.hazards,
    /** Draws one hazard at a notch (null or 0 switches it off); the others keep their state. */
    async set(id, notch) {
      const layer = info.hazards.find((h) => h.id === id);
      if (!layer) return null;
      if (!notch) {
        state.delete(id);
        if (built.has(id)) built.get(id).object.visible = false;
      } else {
        state.set(id, notch);
        const part = await make(layer);
        if (!state.has(id)) return layer; // switched off while loading
        part.set(notch);
      }
      if (layer.shake) {
        // A burst of shaking each time the quake changes, stronger with the notch (illustrative).
        shakeStrength = (state.get(id) ?? 0) / 10;
        shakeUntil = shakeStrength ? performance.now() + 3500 : 0;
      }
      if (layer.rainField) {
        const day = state.has(id) ? built.get(id)?.day : null;
        if (day?.rain) {
          rain ??= rainField();
          if (!rain.object.parent) group.add(rain.object);
        }
        if (rain) rain.mm = day?.rain ?? 0;
      }
      return layer;
    },
    /** Whether frames should keep coming: only while the camera shakes or rain falls, and the tab is visible. */
    animating() {
      if (document.hidden) return false;
      return performance.now() < shakeUntil || Boolean(state.has('landslide') && rain?.mm);
    },
    /** One frame: rain and pulse follow the clock, the quake turns the camera a little for this frame only. */
    draw(camera, render) {
      const now = performance.now();
      const time = now / 1000;
      if (rain) rain.update(camera, state.has('landslide') ? rain.mm : 0, time);
      const left = shakeUntil - now;
      if (left <= 0) return render();
      const fade = Math.min(1, left / 1500);
      const a = 0.006 * shakeStrength * fade;
      const saved = held.copy(camera.quaternion);
      camera.rotateX(a * Math.sin(time * 37) * Math.sin(time * 5.3));
      camera.rotateY(a * Math.sin(time * 29 + 1.7));
      camera.rotateZ(a * 0.6 * Math.sin(time * 23 + 0.4));
      camera.updateMatrixWorld();
      render();
      camera.quaternion.copy(saved);
      camera.updateMatrixWorld();
    },
  };
}
