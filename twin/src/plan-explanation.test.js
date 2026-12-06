import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { cellCentre, cellIdAt, evidenceIndex, explanation, modelPopulationDiffers } from './plan-explanation.js';

const data = JSON.parse(readFileSync(new URL('../../data/plan-explanations/seattle.json', import.meta.url)));
const index = evidenceIndex(data);

test('3D display population mismatch is explicit, with tolerance for model rounding', () => {
  const cell = index.get('r144c142');
  assert.equal(modelPopulationDiffers(cell, {before: 20.478, after: 189.978}), false);
  assert.equal(modelPopulationDiffers(cell, {before: 20.478, after: 300}), true);
  assert.equal(modelPopulationDiffers(cell), false);
});

test('cell lookup inverts the source affine and preserves boundaries', () => {
  for (const cell of index.values()) assert.equal(cellIdAt(data, ...cellCentre(data, cell)), cell.id);
  assert(!index.has(cellIdAt(data, 0, 0)));
});
test('emptied landslide reason is the adopted hard rule, with district flows only', () => {
  const e = explanation(data, index.get('r121c125'));
  assert.equal(e.decision, 'Emptied of residents');
  assert.match(e.rules[0].text, /hard rule empties/);
  assert.match(e.land, /root forest/);
  assert(e.flows.every(f => f.origin_district === e.cell.district));
  assert(e.rules.some(r => /cell-specific ranking.*not saved/.test(r.text)));
});
test('receiving cells show incoming district flows and independently sourced capacity', () => {
  const e = explanation(data, index.get('r144c142'));
  assert.equal(e.decision, 'Receives residents');
  assert(e.flows.every(f => f.destination_district === e.cell.district));
  assert(e.capacity.eight_storey_capacity_m2 >= e.capacity.floor_area_needed_m2);
  assert.match(e.rules[0].text, /built-up share/);
});
test('unchanged heritage cell does not invent a binding reason or household move', () => {
  const e = explanation(data, index.get('r149c139'));
  assert.equal(e.decision, 'Residents kept');
  assert.match(e.rules[0].text, /does not identify/);
  assert.equal(e.flows.length, 0);
  assert(e.rules.some(r => /Heritage rule/.test(r.text)));
  assert(e.rules.some(r => /prevents arrivals.*does not by itself force departures/.test(r.text)));
  assert(e.rules.some(r => /preserves total residents near rail/.test(r.text)));
});
test('missing hazard evidence stays unknown', () => {
  const cell = structuredClone(index.get('r149c139'));
  cell.zoneShares = data.hazards.map(() => null);
  const e = explanation(data, cell);
  assert.deepEqual(e.exposed, []);
  assert.match(e.rules[0].text, /does not identify/);
});
