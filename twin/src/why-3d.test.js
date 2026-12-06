import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { evidenceIndex } from './plan-explanation.js';
import { WHY_STOPS, whyContent, whyPose } from '../future/why-content.js';

const data = JSON.parse(readFileSync(new URL('../../data/plan-explanations/seattle.json', import.meta.url)));
const cells = evidenceIndex(data);
test('three native camera links use committed emptied, receiving and kept-heritage evidence', () => {
  const [slope, receiving, heritage] = ['landslide', 'receiving', 'heritage'].map(id => whyContent(data, cells.get(WHY_STOPS[id].cell)));
  assert.equal(slope.cell.after, 0);
  assert(slope.cell.today > 0);
  assert.equal(slope.cell.measure, 'root forest with terraces');
  assert.match(slope.why, /adopted rule/);
  assert(receiving.cell.after > receiving.cell.today);
  assert(receiving.hazards.every(h => h.share === 0));
  assert.match(receiving.why, /8-floor planning cap/);
  assert(heritage.cell.held);
  assert.equal(heritage.cell.after, heritage.cell.today);
  assert.match(heritage.why, /heritage rule/);
});
test('the headline reason is one sentence and the short hazard list has five rows', () => {
  for (const stop of Object.values(WHY_STOPS)) {
    const c = whyContent(data, cells.get(stop.cell));
    assert.equal(c.hazards.length, 5);
    assert.equal(c.why.match(/\.(?:\s|$)/g)?.length, 1);
    assert(c.flows.length <= 2);
  }
  assert.equal(whyContent(data, cells.get(WHY_STOPS.landslide.cell)).hazards.find(h => h.id === 'landslide').value, 'moderate');
});
test('camera bookmarks use model cell east/north/up and never modify the source cell', () => {
  const cell = Object.freeze({x: 30, y: -20, z: 11});
  const pose = whyPose(cell, WHY_STOPS.heritage);
  assert.deepEqual(pose.target, [30, -20, 23]);
  assert(pose.eye[2] > pose.target[2]);
});
test('unknown hazards and non-diagnostic optimiser reasons remain explicit', () => {
  const cell = structuredClone(cells.get(WHY_STOPS.heritage.cell));
  cell.held = false; cell.zoneShares[3] = null;
  const c = whyContent(data, cell);
  assert.equal(c.hazards[3].status, 'Not modelled');
  assert.match(c.why, /not recorded/);
});
test('empty historic ground does not imply residents are outside a hazard zone', () => {
  const cell = structuredClone(cells.get(WHY_STOPS.heritage.cell));
  cell.today = cell.after = 0; cell.zoneShares[3] = 1;
  const c = whyContent(data, cell);
  assert.match(c.why, /no residents/);
  assert.doesNotMatch(c.why, /outside/);
});
