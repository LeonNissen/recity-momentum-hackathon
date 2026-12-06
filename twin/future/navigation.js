import { Box3, MathUtils, Plane, Quaternion, Raycaster, Vector2, Vector3 } from 'three';

const up = new Vector3(0, 1, 0);
const arrows = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

// WheelEvent has no device identifier. Keep an explicit override for mice with
// smooth wheels and trackpads that send the same integer steps as a mouse.
export function wheelAction(e, mode) {
  if (e.ctrlKey || e.metaKey) return 'zoom';
  if (mode !== 'auto') return mode;
  if (e.deltaMode) return 'zoom';
  if (e.deltaX || !Number.isInteger(e.deltaY)) return 'pan';
  const step = Math.abs(e.deltaY);
  return step && (step % 100 === 0 || step % 120 === 0) ? 'zoom' : 'pan';
}

// Apply the very same rigid transform to eye and aim. The picked point
// keeps its screen coordinates even when it is far from the optical axis.
export function rotateAt(eye, target, pivot, yaw, pitch) {
  const look = target.clone().sub(eye).normalize();
  const elevation = Math.asin(MathUtils.clamp(-look.y, -1, 1));
  const tilt = elevation - MathUtils.clamp(elevation - pitch, 0.045, Math.PI / 2 - 0.001);
  const right = look.cross(up).normalize();
  const q = new Quaternion().setFromAxisAngle(up, yaw).multiply(new Quaternion().setFromAxisAngle(right, tilt));
  for (const p of [eye, target]) p.sub(pivot).applyQuaternion(q).add(pivot);
}

export function mapNavigation({ floor, canvas, camera, layers, compass, mode, inspect, render, finish }) {
  const target = new Vector3();
  const eye = camera.position;
  const ray = new Raycaster();
  const pointers = new Map();
  let drag, wheel, timer, gesture, frame;
  let lastTap = false, doubleTap = false;
  const center = () => new Vector2(canvas.clientWidth / 2, canvas.clientHeight / 2);
  function cast(p) {
    ray.setFromCamera(new Vector2((2 * p.x) / canvas.clientWidth - 1, 1 - (2 * p.y) / canvas.clientHeight), camera);
    return ray.ray;
  }
  function pick(p) {
    cast(p);
    // Most city meshes already have local bounds from glTF. Reject missed
    // tiles before testing triangles, and stop behind the first visible hit.
    const candidates = [], box = new Box3(), entry = new Vector3();
    for (const layer of layers()) {
      layer.traverseVisible((mesh) => {
        if (!mesh.isMesh) return;
        const bounds = mesh.geometry.boundingBox;
        let near = 0;
        if (bounds && !mesh.isInstancedMesh && !mesh.isSkinnedMesh && !mesh.morphTargetInfluences) {
          box.copy(bounds).applyMatrix4(mesh.matrixWorld);
          if (!box.containsPoint(eye)) {
            if (!ray.ray.intersectBox(box, entry)) return;
            near = eye.distanceTo(entry);
          }
        }
        candidates.push({ mesh, near });
      });
    }
    candidates.sort((a, b) => a.near - b.near);
    let hit;
    for (const { mesh, near } of candidates) {
      if (hit && near > hit.distance) break;
      const first = ray.intersectObject(mesh, false)[0];
      if (first && (!hit || first.distance < hit.distance)) hit = first;
    }
    return hit?.point;
  }
  function planePoint(p, height) {
    return cast(p).intersectPlane(new Plane(up, -height), new Vector3());
  }
  function anchor(p) {
    return pick(p) ?? planePoint(p, target.y) ?? target.clone();
  }
  function heading() {
    const look = target.clone().sub(eye);
    return Math.atan2(look.x, -look.z);
  }
  function syncCamera() {
    camera.lookAt(target);
    camera.updateMatrixWorld();
    const degrees = MathUtils.radToDeg(heading());
    compass.querySelector('svg').style.transform = 'rotate(' + -degrees + 'deg)';
    compass.title = 'Face north · Heading ' + ((Math.round(degrees) + 360) % 360) + '°';
  }
  function change(fn) {
    const oldEye = eye.clone(),
      oldTarget = target.clone();
    fn();
    if (eye.y < floor(eye)) {
      eye.copy(oldEye);
      target.copy(oldTarget);
    }
    syncCamera();
    // Several input events can arrive before a single display refresh. Keep the
    // camera current for picking, but draw the city only once per frame.
    frame ??= requestAnimationFrame(() => {
      frame = undefined;
      render();
    });
  }
  function pan(from, to, height) {
    const a = planePoint(from, height),
      b = planePoint(to, height);
    const distance = eye.distanceTo(target);
    // Ground intersections diverge at the horizon. Fade into a heading-aligned
    // pan as the ground displacement per pixel grows. A fixed world-distance
    // cutoff lets tiny moves jump kilometres and depends on event frequency.
    const scale = (2 * distance * Math.tan(MathUtils.degToRad(camera.fov / 2))) / canvas.clientHeight;
    const delta = new Vector3(from.x - to.x, 0, from.y - to.y).applyAxisAngle(up, -heading()).multiplyScalar(scale);
    if (a && b && height < eye.y && delta.lengthSq()) {
      // Use the steeper of the two projection gains for both axes, so a
      // slight change in drag direction cannot switch the pan speed.
      const gain = Math.max(eye.distanceToSquared(a), eye.distanceToSquared(b)) / ((eye.y - height) * distance);
      if (gain < 7) delta.lerp(a.sub(b), 1 - MathUtils.smoothstep(gain, 3, 7));
    }
    eye.add(delta);
    target.add(delta);
  }
  function zoom(pivot, factor) {
    const distance = eye.distanceTo(target);
    const k = MathUtils.clamp(distance * factor, 30, 65000) / distance;
    for (const p of [eye, target]) p.sub(pivot).multiplyScalar(k).add(pivot);
  }
  function end() {
    clearTimeout(timer);
    wheel = null;
    if (frame != null) cancelAnimationFrame(frame);
    frame = undefined;
    finish();
  }
  function settle() {
    clearTimeout(timer);
    timer = setTimeout(end, 160);
  }
  compass.onclick = () => {
    rotateAt(eye, target, target.clone(), heading(), 0);
    // A hill on the new bearing must not prevent the north reset.
    eye.y = Math.max(eye.y, floor(eye));
    syncCamera();
    end();
  };
  function point(e) {
    const rect = canvas.getBoundingClientRect();
    return new Vector2(e.clientX - rect.left, e.clientY - rect.top);
  }
  function fingers() {
    const [a, b] = pointers.values();
    const v = b.clone().sub(a);
    return { p: a.clone().lerp(b, 0.5), length: Math.max(1, v.length()), angle: v.angle() };
  }
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    if (pointers.size >= 2) return;
    clearTimeout(timer);
    wheel = null;
    canvas.focus({ preventScroll: true });
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, point(e));
    const state = pointers.size === 2 ? fingers() : { p: point(e) };
    const hit = pick(state.p);
    drag = {
      ...state,
      hit,
      pivot: hit ?? planePoint(state.p, target.y) ?? target.clone(),
      rotate: e.button === 2 || e.metaKey || e.ctrlKey || e.shiftKey,
      tap: pointers.size === 1 && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey,
    };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!pointers.has(e.pointerId)) return;
    const p = point(e);
    pointers.set(e.pointerId, p);
    if (pointers.size === 2) {
      const next = fingers();
      change(() => {
        pan(drag.p, next.p, drag.pivot.y);
        const pivot = drag.pivot;
        rotateAt(eye, target, pivot, drag.angle - next.angle, 0);
        zoom(pivot, drag.length / next.length);
      });
      Object.assign(drag, next);
      return;
    }
    if (drag.tap && drag.p.distanceTo(p) < (e.pointerType === 'mouse' ? 1 : 4)) return;
    drag.tap = false;
    const scale = Math.PI / canvas.clientHeight;
    change(() =>
      drag.rotate
        ? rotateAt(eye, target, drag.pivot, (p.x - drag.p.x) * scale, (p.y - drag.p.y) * scale)
        : pan(drag.p, p, drag.pivot.y),
    );
    drag.p = p;
  });
  function release(e) {
    if (!pointers.delete(e.pointerId)) return;
    if (pointers.size) {
      const [p] = pointers.values();
      drag = { p, pivot: anchor(p), tap: false, rotate: false };
    } else {
      const tap = drag.tap && e.type === 'pointerup';
      doubleTap = lastTap && tap;
      lastTap = tap;
      if (tap) inspect(drag.hit);
      drag = null;
      end();
    }
  }
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(type, release);
  canvas.addEventListener('dblclick', (e) => {
    e.preventDefault();
    // Browsers can emit dblclick after two quick drags with pointer capture.
    if (!doubleTap) return;
    const pivot = anchor(point(e));
    change(() => zoom(pivot, 0.5));
    end();
  });
  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      if (gesture) return;
      const p = point(e),
        action = wheelAction(e, mode.value);
      if (!wheel || wheel.action !== action || wheel.p.distanceTo(p) > 2) wheel = { p, action, pivot: anchor(p) };
      const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? canvas.clientHeight : 1;
      change(() => {
        if (action === 'zoom') {
          const speed = e.ctrlKey || e.metaKey ? 0.012 : 0.0025;
          zoom(wheel.pivot, Math.exp(MathUtils.clamp(e.deltaY * unit * speed, -1, 1)));
        } else {
          pan(p, p.clone().sub(new Vector2(e.deltaX, e.deltaY).multiplyScalar(unit)), wheel.pivot.y);
        }
      });
      settle();
    },
    { passive: false },
  );
  // Safari exposes a trackpad pinch as a GestureEvent instead of Ctrl+wheel.
  canvas.addEventListener('gesturestart', (e) => {
    e.preventDefault();
    if (pointers.size < 2) gesture = { pivot: anchor(point(e)), scale: 1 };
  });
  canvas.addEventListener('gesturechange', (e) => {
    e.preventDefault();
    if (!gesture || !(e.scale > 0)) return;
    change(() => zoom(gesture.pivot, gesture.scale / e.scale));
    gesture.scale = e.scale;
  });
  canvas.addEventListener('gestureend', (e) => {
    e.preventDefault();
    gesture = null;
    end();
  });
  window.addEventListener('keydown', (e) => {
    if (
      !document.documentElement.classList.contains('ready') ||
      !Object.hasOwn(arrows, e.key) ||
      e.altKey ||
      e.ctrlKey ||
      e.metaKey ||
      e.defaultPrevented ||
      document.querySelector('dialog[open]') ||
      e.target.closest('input,select,textarea,[contenteditable]')
    )
      return;
    e.preventDefault();
    const p = center();
    change(() => pan(p, p.clone().sub(new Vector2(...arrows[e.key]).multiplyScalar(64)), target.y));
    settle();
  });
  return {
    target,
    update() {
      wheel = null;
      syncCamera();
    },
  };
}
