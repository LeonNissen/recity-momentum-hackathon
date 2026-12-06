import * as T from 'three';
import { finishes } from './summer-materials.js';
import { indexSurface, key, size } from './summer-index.js';
import { buildTile, kit } from './summer-objects.js';

// Only build visible nearby blocks. Reuse their instance buffers while orbiting
// and release them on long flights. The original city remains visible at all scales.
export function summer(scene, camera, canvas, renderer, draw) {
  const maps = finishes(),
    resources = kit(maps.contact),
    tiles = new Map(),
    cache = new Map();
  const layer = new T.Group();
  layer.name = 'Illustrative street and roof details';
  scene.add(layer);
  const frustum = new T.Frustum(),
    matrix = new T.Matrix4(),
    sphere = new T.Sphere(new T.Vector3(), 210);
  let queue = [],
    frame = 0,
    last = '',
    dirty = false;
  function invalidate(k) {
    for (const phase of ['today', 'plan']) {
      const id = phase + k,
        g = cache.get(id);
      if (!g) continue;
      layer.remove(g);
      for (const m of g.children) m.dispose();
      cache.delete(id);
    }
  }
  function pump() {
    frame = 0;
    const start = performance.now();
    while (queue.length && performance.now() - start < 9) {
      const { id, t, phase } = queue.shift(),
        neighbors = [];
      for (let i = -1; i <= 1; i++)
        for (let j = -1; j <= 1; j++) {
          const n = tiles.get(key(t.x + i * size, t.z + j * size));
          if (n) neighbors.push(n);
        }
      const g = buildTile(t, neighbors, phase, resources);
      layer.add(g);
      cache.set(id, g);
      dirty = true;
    }
    if (queue.length) frame = requestAnimationFrame(pump);
    else {
      delete canvas.dataset.detailPending;
      if (dirty) renderer.shadowMap.needsUpdate = true;
      dirty = false;
    }
    draw();
  }
  return {
    owns: maps.owns,
    register(phase, name, m, streamed, coarse) {
      if (!resources.foliage.map && m.material.name.startsWith('foliage') && m.material.map) {
        const atlas = m.material.map.clone();
        atlas.offset.set(0, 0);
        atlas.repeat.set(1, 1);
        atlas.needsUpdate = true;
        resources.foliage.map = atlas;
        resources.foliage.needsUpdate = true;
      }
      indexSurface(tiles, phase, name, m, maps, streamed, coarse);
      if (!coarse) last = '';
    },
    release(layers) {
      const meshes = new Set();
      for (const l of layers) l.traverse((m) => meshes.add(m));
      for (const [id, t] of tiles) {
        const parts = t.parts.filter(({ source }) => !meshes.has(source.mesh));
        if (parts.length === t.parts.length) continue;
        t.parts = parts;
        invalidate(id);
        if (!parts.length) tiles.delete(id);
      }
      last = '';
    },
    update(phase, hidden) {
      camera.updateMatrixWorld();
      const pos = camera.position;
      const tag = [
        phase,
        hidden,
        Math.round(pos.x / 22),
        Math.round(pos.z / 22),
        Math.round(pos.y / 22),
        ...camera.quaternion.toArray().map((x) => Math.round(x * 35)),
        camera.aspect,
      ].join('/');
      if (tag === last) return;
      last = tag;
      frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
      const wanted = [];
      if (!hidden && pos.y < 1450) {
        for (let i = -8; i <= 8; i++)
          for (let j = -8; j <= 8; j++) {
            const k = key(pos.x + i * size, pos.z + j * size),
              t = tiles.get(k);
            if (!t) continue;
            if (t.dirty) {
              invalidate(k);
              t.dirty = false;
            }
            const d = Math.hypot(t.x - pos.x, t.z - pos.z, Math.max(0, pos.y - 100));
            sphere.center.set(t.x, 80, t.z);
            if (d < 860 && frustum.intersectsSphere(sphere)) wanted.push({ id: phase + k, t, d, phase });
          }
      }
      wanted.sort((a, b) => a.d - b.d);
      for (const g of cache.values()) g.visible = false;
      queue = [];
      for (const item of wanted) {
        const g = cache.get(item.id);
        if (g) {
          g.visible = true;
          cache.delete(item.id);
          cache.set(item.id, g);
        } else queue.push(item);
      }
      for (const [id, g] of cache) {
        if (cache.size <= 72) break;
        if (g.visible) continue;
        layer.remove(g);
        for (const m of g.children) m.dispose();
        cache.delete(id);
      }
      if (queue.length) {
        canvas.dataset.detailPending = '';
        if (!frame) frame = requestAnimationFrame(pump);
      } else delete canvas.dataset.detailPending;
    },
  };
}
