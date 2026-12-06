import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Group, Mesh, PlaneGeometry, Vector3 } from 'three';
import { fly, terrainFloor } from '../future/flight.js';

const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-7, a + ' ≠ ' + b);
function run(keys, fast = false, frames = 60) {
  const eye = new Vector3(0, 100, 0),
    target = new Vector3(100, 0, 0);
  for (let i = 0; i < frames; i++) fly(eye, target, new Set(keys), fast, 1 / frames, () => 3);
  return { eye, target };
}
test('forward follows an east-facing camera and strafing goes south at constant altitude', () => {
  near(run('w').eye.x, 68.75);
  near(run('s').eye.x, -68.75);
  near(run('a').eye.z, -68.75);
  near(run('d').eye.z, 68.75);
  near(run('w').eye.y, 100);
  near(run('w').target.x, 168.75);
  near(run('wasd').eye.x, 0);
});
test('diagonals, frame rate and boost preserve predictable speed', () => {
  const { eye } = run('wd');
  near(Math.hypot(eye.x, eye.z), 68.75);
  near(run('w', false, 144).eye.x, run('w', false, 30).eye.x);
  near(run('w', true).eye.x, 206.25);
});
test('climbing and descending preserve heading, pitch and a usable orbit pivot', () => {
  for (const key of ['q', 'e']) {
    const { eye, target } = run(key);
    assert.ok(key === 'q' ? eye.y < 100 : eye.y > 100);
    near(target.y, 0);
    near(target.x, eye.y);
    near(eye.x, 0);
  }
});
test('descending clears local terrain and uses sea level outside the tile', () => {
  const layer = new Group(),
    ground = new Group();
  ground.name = 'Plan_ground';
  const tile = new Mesh(new PlaneGeometry(100, 100).rotateX(-Math.PI / 2));
  tile.position.y = 50;
  ground.add(tile);
  layer.add(ground);
  layer.updateMatrixWorld();
  const floor = terrainFloor(() => [layer]);
  const eye = new Vector3(0, 54, 0),
    target = new Vector3(100, 0, 0);
  fly(eye, target, new Set('q'), true, 0.1, floor);
  near(eye.y, 53);
  near(floor(new Vector3(60, 0, 0)), 3);
});
