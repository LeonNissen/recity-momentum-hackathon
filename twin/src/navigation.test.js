import assert from 'node:assert/strict';
import { test } from 'node:test';
import { PerspectiveCamera, Vector3 } from 'three';
import { mapNavigation, rotateAt, wheelAction } from '../future/navigation.js';

test('turning and tilting keep an off-centre point fixed on screen and limit elevation', () => {
  const camera = new PerspectiveCamera(45, 1.6, 1, 10000);
  const target = new Vector3(0, 25, 0),
    pivot = new Vector3(130, 40, -85);
  camera.position.set(200, 450, 600);
  function project() {
    camera.lookAt(target);
    camera.updateMatrixWorld();
    return pivot.clone().project(camera);
  }
  const before = project();
  for (const pitch of [0.3, -10, 10]) {
    rotateAt(camera.position, target, pivot, 0.7, pitch);
    assert(project().distanceTo(before) < 1e-9);
    const direction = target.clone().sub(camera.position).normalize();
    assert(direction.y < -0.04 && direction.y > -1);
  }
});

test('wheel detection keeps smooth pan, discrete zoom and explicit overrides separate', () => {
  const action = (event, mode = 'auto') => wheelAction({ deltaY: 120, ...event }, mode);
  assert.equal(action({}), 'zoom');
  assert.equal(action({ deltaMode: 1, deltaY: 3 }), 'zoom');
  assert.equal(action({ deltaY: 1.4 }), 'pan');
  assert.equal(action({ deltaX: 5 }), 'pan');
  assert.equal(action({}, 'pan'), 'pan');
  assert.equal(action({ deltaY: 3 }, 'zoom'), 'zoom');
  assert.equal(action({ ctrlKey: true }, 'pan'), 'zoom');
  assert.equal(action({ metaKey: true }, 'pan'), 'zoom');
});

// Use the real Three camera and input handlers, without a GPU or city assets.
function viewer(t) {
  const listeners = new Map(), frames = new Map();
  let id = 0, draws = 0;
  const previous = {};
  for (const [key, value] of Object.entries({
    window: { addEventListener() {} },
    requestAnimationFrame(fn) { frames.set(++id, fn); return id; },
    cancelAnimationFrame(id) { frames.delete(id); },
  })) {
    previous[key] = globalThis[key];
    globalThis[key] = value;
  }
  t.after(() => {
    for (const [key, value] of Object.entries(previous)) {
      if (value === undefined) delete globalThis[key];
      else globalThis[key] = value;
    }
  });
  const canvas = {
    clientWidth: 1000, clientHeight: 1000,
    getBoundingClientRect: () => ({ left: 0, top: 0 }),
    addEventListener: (type, fn) => listeners.set(type, fn),
    focus() {}, setPointerCapture() {},
  };
  const camera = new PerspectiveCamera(45, 1, 1, 240000);
  camera.position.set(0, 100, 1000);
  const draw = () => draws++;
  const controls = mapNavigation({
    canvas, camera, layers: () => [], floor: () => 3, inspect() {},
    compass: { querySelector: () => ({ style: {} }) }, render: draw, finish: draw,
  });
  controls.update();
  return {
    eye: camera.position, target: controls.target,
    send(type, y, x = 500, pointerId = 1, pointerType = 'mouse') {
      listeners.get(type)({ pointerId, pointerType, button: 0, clientX: x, clientY: y, preventDefault() {} });
    },
    paint() {
      const callbacks = [...frames.values()];
      frames.clear();
      callbacks.forEach(fn => fn());
      return draws;
    },
  };
}

test('one-pixel drags stay bounded across the horizon and reverse without drift', (t) => {
  const { eye, send } = viewer(t);
  const start = eye.clone();
  // With this pitch the horizon is at y=379.3. Ground intersections just
  // below it can be kilometres apart even for adjacent pixels.
  send('pointerdown', 410);
  for (const step of [-1, 1]) {
    for (let i = 1; i <= 50; i++) {
      const before = eye.clone();
      send('pointermove', (step < 0 ? 410 : 360) + step * i);
      assert(eye.distanceTo(before) < 4);
      assert(Math.sign(eye.z - before.z) === -step);
    }
  }
  send('pointerup', 410);
  assert(eye.distanceTo(start) < 1e-6);
});

test('rapid drags share one draw per frame and release cannot trigger a stray double-click zoom', (t) => {
  const { eye, send, paint } = viewer(t);
  send('pointerdown', 500);
  for (let x = 501; x <= 520; x++) send('pointermove', 500, x);
  assert.equal(paint(), 1);
  send('pointermove', 500, 522);
  send('pointerup', 500, 522);
  assert.equal(paint(), 2, 'release draws the final pose and cancels the pending frame');
  send('pointerdown', 500, 522);
  send('pointermove', 500, 530);
  send('pointerup', 500, 530);
  const before = eye.clone();
  send('dblclick', 500, 530);
  assert.deepEqual(eye, before);
});

test('lifting one finger after a pinch continues panning without a camera snap', (t) => {
  const { eye, target, send } = viewer(t);
  const range = eye.distanceTo(target);
  send('pointerdown', 550, 450, 1, 'touch');
  send('pointerdown', 550, 550, 2, 'touch');
  send('pointermove', 550, 600, 2, 'touch');
  assert(eye.distanceTo(target) < range);
  const before = eye.clone();
  send('pointerup', 550, 600, 2, 'touch');
  assert.deepEqual(eye, before);
  send('pointermove', 550, 451, 1, 'touch');
  assert(eye.distanceTo(before) > 0 && eye.distanceTo(before) < 4);
  send('pointercancel', 550, 451, 1, 'touch');
});
