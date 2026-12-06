import { Box3, MathUtils, Raycaster, Vector3 } from 'three';

const movement = new Set(['w', 'a', 's', 'd', 'q', 'e']);
const up = new Vector3(0, 1, 0);

// The local terrain is static. Only raycast tiles that could reach the camera.
export function terrainFloor(layers) {
  const bounds = new WeakMap();
  const ray = new Raycaster(new Vector3(), new Vector3(0, -1, 0));
  return (eye) => {
    let floor = 3;
    ray.ray.origin.set(eye.x, 10000, eye.z);
    for (const layer of layers()) {
      for (const group of layer.children) {
        if (!/^(Ground|Original_ground|Plan_ground|Cascades|Cascades_edge|Lakes_and_Sound|Sound_beyond_city|Proposed_water|Proposed_lakes)$/.test(group.name)) continue;
        for (const tile of group.children) {
          if (!bounds.has(tile)) bounds.set(tile, new Box3().setFromObject(tile));
          const { min, max } = bounds.get(tile);
          if (eye.y > max.y + 3 || eye.x < min.x || eye.x > max.x || eye.z < min.z || eye.z > max.z) continue;
          const hit = ray.intersectObject(tile, false)[0];
          if (hit) floor = Math.max(floor, hit.point.y + 3);
        }
      }
    }
    return floor;
  };
}

export function fly(eye, target, keys, fast, seconds, floor) {
  const look = target.clone().sub(eye);
  const distance = look.length();
  look.normalize();
  const right = look.clone().cross(up).normalize();
  const forward = up.clone().cross(right);
  const direction = forward
    .multiplyScalar(keys.has('w') - keys.has('s'))
    .addScaledVector(right, keys.has('d') - keys.has('a'));
  direction.y = keys.has('e') - keys.has('q');
  if (!direction.lengthSq()) return;

  const speed = MathUtils.clamp(eye.y * 0.6875, 22.5, 11250) * (fast ? 3 : 1);
  eye.addScaledVector(direction.normalize(), speed * seconds);
  eye.y = Math.max(floor(eye), Math.min(60000, eye.y));

  // Keep the orbit pivot on the original focus plane when climbing or descending.
  const range = look.y < -0.01 ? (target.y - eye.y) / look.y : distance;
  target.copy(eye).addScaledVector(look, MathUtils.clamp(range, 30, 65000));
}

export function keyboardFlight({ eye, target, floor, update, finish }) {
  const keys = new Set();
  let frame, last, fast;
  const blocked = () =>
    document.querySelector('dialog[open]') ||
    document.activeElement?.closest('input,select,textarea,[contenteditable]');

  function advance(now) {
    const seconds = MathUtils.clamp((now - last) / 1000, 0, 0.1);
    last = now;
    if (!seconds) return;
    fly(eye, target, keys, fast, seconds, floor);
    update();
  }
  function stop() {
    if (!frame) return;
    cancelAnimationFrame(frame);
    frame = null;
    keys.clear();
    finish();
  }
  function tick() {
    if (blocked()) return stop();
    advance(performance.now());
    frame = requestAnimationFrame(tick);
  }
  window.addEventListener('keydown', (event) => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.key === 'Escape') return stop();
    if (event.defaultPrevented || event.isComposing || blocked()) return;
    fast = event.shiftKey;
    const key = event.key.toLowerCase();
    if (!movement.has(key)) return;
    event.preventDefault();
    if (event.repeat) return;
    keys.add(key);
    if (!frame) {
      last = performance.now();
      frame = requestAnimationFrame(tick);
    }
  });
  window.addEventListener('keyup', (event) => {
    fast = event.shiftKey;
    const key = event.key.toLowerCase();
    if (!keys.has(key)) return;
    if (!blocked()) advance(performance.now()); // Include taps shorter than one frame.
    keys.delete(key);
    if (!keys.size) stop();
  });
  window.addEventListener('blur', stop);
  document.addEventListener('visibilitychange', stop);
  document.addEventListener('focusin', () => {
    if (blocked()) stop();
  });
}
