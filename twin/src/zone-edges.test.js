import test from 'node:test';
import assert from 'node:assert/strict';
import { Scene } from 'three';
import { createZoneEdges } from '../future/zone-edges.js';
import { HAZARD_COLORS } from '../future/flythrough-evidence.js';

function viewer() {
  const scene = new Scene();
  const boundaries = Object.fromEntries(Object.keys(HAZARD_COLORS).map(id => [id, [1, 2, 3, 4, 5, 6]]));
  const select = { value: '', classList: { toggle() {} } };
  const edges = createZoneEdges(scene, boundaries, select, () => {});
  const choose = value => { select.value = value; select.onchange(); };
  function visible() {
    const names = [];
    scene.traverseVisible(obj => { if (obj.geometry) names.push(obj.name); });
    return names;
  }
  return { edges, select, choose, visible };
}

test('ordinary viewer starts clear and switches between all, one and no outlines', () => {
  const { choose, visible } = viewer();
  assert.deepEqual(visible(), []);
  choose('all');
  assert.deepEqual(visible(), Object.keys(HAZARD_COLORS));
  choose('liquefaction');
  assert.deepEqual(visible(), ['liquefaction']);
  choose('');
  assert.deepEqual(visible(), []);
});

test('Hide lines clears both pitch layers and the next recorded state can restore them', () => {
  const { edges, select, choose, visible } = viewer();
  edges.set(true, 'flood_coast');
  assert.equal(select.value, 'all');
  assert.equal(visible().length, 6);
  choose('');
  assert.deepEqual(visible(), []);
  assert.equal(edges.selected, '');
  assert.equal(edges.all, false);
  edges.set(true, 'flood_river');
  assert.equal(edges.visibleZones().length, 5);
  assert.equal(edges.selected, 'flood_river');
  edges.set(false, '');
  assert.equal(select.value, '');
  assert.deepEqual(visible(), []);
});
