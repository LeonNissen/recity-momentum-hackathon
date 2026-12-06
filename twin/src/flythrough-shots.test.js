import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { frameStarts, pathDuration, samplePath, validatePath, playbackDelta } from '../future/flythrough-path.js';
import { pitchEvidence, pairMoveCells, sampleMoveLights, lightPosition, currentScenarioPath } from '../future/flythrough-evidence.js';

const readJSON = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const pitch = validatePath(readJSON('../shots/seattle-pitch-2080.json'));
const film = validatePath(readJSON('../shots/seattle-film-2080.json'));

test('three unattended acts leave six seconds of headroom and all worst cases on', () => {
  assert.equal(pathDuration(pitch), 174); assert.equal(pathDuration(film), 60);
  assert.equal(samplePath(pitch, 0).act, 1); assert.equal(samplePath(pitch, 0).state.phase, 'today');
  assert.equal(samplePath(pitch, 48).act, 2); assert.equal(samplePath(pitch, 48).state.phase, 'plan');
  assert.equal(samplePath(pitch, 110).act, 3);
  const invalid = readJSON('../shots/seattle-pitch-2080.json'); invalid.keyframes[0].act = 1.5;
  assert.throws(() => validatePath(invalid), /integer/);
  assert.deepEqual([...new Set(pitch.keyframes.map((k) => k.act))], [1, 2, 3]);
  for (const t of [110, 125, 150, 174, 900]) {
    assert.equal(samplePath(pitch, t).state.phase, 'plan'); assert.equal(samplePath(pitch, t).state.allHazards, true);
  }
  for (const path of [pitch, film]) {
    const final = samplePath(path, pathDuration(path));
    assert.equal(final.state.simulation.id, 'physical_river'); assert.equal(final.state.simulation.time, 1);
    assert.equal(final.state.hazard, 'flood_river');
    assert.deepEqual(samplePath(path, pathDuration(path) + 600), final);
    assert(path.keyframes.at(-1).hold >= 3); assert(path.keyframes.every((k) => k.position[2] >= 600));
  }
});

test('presentation clock includes slow frames and scenario loading instead of stretching the pitch', () => {
  assert.equal(playbackDelta(4.8, 1, true), 4.8); assert.equal(playbackDelta(4.8, 1, false), .1);
  let time = 0;
  for (const elapsed of [16, 32, 22, 20, 20, 18, 18, 28]) time += playbackDelta(elapsed, 1, true);
  assert.equal(time, pathDuration(pitch)); assert.equal(samplePath(pitch, time).act, 3);
});

test('physical scenarios stay distinct from the toolkit scored map in both routes', () => {
  const river = readJSON('../../data/hazards/seattle/river_flood.json');
  assert.equal(river.steps.at(-1).return_period_years, 500);
  for (const path of [pitch, film]) {
    const arrival = path.keyframes.findIndex((key) => key.state.simulation.id === 'physical_river');
    const source = path.keyframes.findIndex((key) => key.state.simulation.id === 'river' && key.state.simulation.time === 1);
    assert(arrival >= 0 && source > arrival);
    assert.match(path.keyframes[arrival].caption, /hydraulic/);
    assert.match(path.keyframes[arrival].caption, /assumed/);
    assert.match(path.keyframes[source].caption, /500-year/);
    assert.match(path.keyframes.at(-1).caption, /scoring reference/);
  }
  const coast = pitch.keyframes.find((key) => key.state.simulation.id === 'physical_coast');
  assert.match(coast.caption, /closed Ballard Locks/);
});

test('a revised plan cannot silently reuse stale hydraulic plan fields', () => {
  const hash = createHash('sha256').update(readFileSync(new URL('../../data/styles/seattle-compact_sponge.geojson', import.meta.url))).digest('hex');
  const scenarios = { physical_river: readJSON('../../data/hazards/seattle/physical_river.json'), physical_coast: readJSON('../../data/hazards/seattle/physical_coast.json') };
  const resolved = validatePath(currentScenarioPath(pitch, hash, scenarios));
  assert.equal(pathDuration(resolved), 174); assert.deepEqual(frameStarts(resolved), frameStarts(pitch));
  const stale = scenarios.physical_river.inputs.style_sha256 !== hash;
  assert.equal(resolved.keyframes.at(-1).state.simulation.id, stale ? 'river' : 'physical_river');
  if (stale) assert.match(resolved.keyframes.at(-1).caption, /awaits a current-plan rerun/);
  assert.equal(pitch.keyframes.at(-1).state.simulation.id, 'physical_river', 'never mutates the requested shot file');
  const fresh = Object.fromEntries(Object.keys(scenarios).map((id) => [id, { inputs: { style_sha256: hash } }]));
  assert.equal(currentScenarioPath(pitch, hash, fresh).keyframes.at(-1).state.simulation.id, 'physical_river');
});

test('scoreboard follows committed results and retains each exact receipt', () => {
  const numbers = readJSON('../../results/numbers.json'), evidence = pitchEvidence(numbers);
  assert.equal(evidence.rows.length, 5);
  const csv = readFileSync(new URL('../../results/exposure.csv', import.meta.url), 'utf8').trim().split(/\r?\n/);
  const header = csv.shift().split(',');
  for (const row of evidence.rows) {
    const raw = Object.fromEntries(csv.find((line) => line.startsWith(`seattle,compact_sponge,${row.id},`)).split(',').map((v, i) => [header[i], v]));
    for (const [name, field] of [['today', 'residents_today'], ['plan', 'residents_after'], ['buildingsToday', 'buildings_today'], ['buildingsPlan', 'buildings_after']]) {
      assert.equal(row[name].value, Number(raw[field])); assert.equal(row[name].receipt, raw['receipt_' + field]);
    }
  }
  const changed = structuredClone(numbers); changed.hazards[0].residents_after.value += 17;
  assert.equal(pitchEvidence(changed).rows[0].plan.value, evidence.rows[0].plan.value + 17);
  delete changed.hazards[0].buildings_after.receipt; assert.throws(() => pitchEvidence(changed), /receipt/);
  assert(!pitch.keyframes.some((key) => /6,052|55,215|220,858|0\.46|100a3899/.test(key.caption)));
});

test('light allocation conserves resident groups and ends only at real receiving cells', () => {
  const cells = [{ id: 'a', x: 0, y: 0, z: 10, before: 20, after: 0 },
    { id: 'b', x: 100, y: 0, z: 20, before: 2, after: 12 }, { id: 'c', x: 0, y: 200, z: 30, before: 0, after: 10 }];
  const allocation = pairMoveCells(cells); assert.equal(allocation.total, 20); assert.equal(allocation.paired, 20);
  assert.deepEqual(allocation.flows.map((f) => [f.from.id, f.to.id, f.residents]), [['a', 'b', 10], ['a', 'c', 10]]);
  assert.equal(cells[1].room, undefined);
  const lights = sampleMoveLights(allocation, 20); assert.equal(lights.reduce((n, light) => n + light.weight, 0), 20);
  for (const flow of lights) {
    assert.deepEqual(lightPosition(flow, 0), [flow.from.x, flow.from.z + 35, -flow.from.y]);
    const end = lightPosition(flow, 1); assert.equal(end[0], flow.to.x); assert.equal(end[2], -flow.to.y);
  }
  assert.throws(() => pairMoveCells(cells.slice(0, 2)), /not conserved/);
  const starts = frameStarts(pitch);
  assert(pitch.keyframes.some((key, i) => key.state.moveLights && starts[i] >= 48 && starts[i] < 110));
});

test('owner review copies preserve source assets and analytical context matches the plan', () => {
  const manifest = readJSON('../../data/presentation/seattle-caption-inputs.json');
  assert.equal(manifest.status, 'owner review pending');
  for (const entry of Object.values(manifest.files)) {
    const bytes = readFileSync(new URL('../../' + entry.source, import.meta.url));
    const copy = readFileSync(new URL('../../' + entry.review_copy, import.meta.url));
    assert.equal(createHash('sha256').update(bytes).digest('hex'), entry.source_sha256);
    assert.deepEqual(copy, bytes, 'owner camera, timing, text and state unchanged');
  }
  const numbers = readJSON('../../results/numbers.json');
  const landslide = numbers.hazards.find((row) => row.hazard === 'landslide');
  assert.equal(manifest.plan_numbers.landslide_residents, landslide.residents_after.value);
  assert.equal(manifest.plan_numbers.landslide_reduction, Math.round(100 * (1 - landslide.residents_after.value / landslide.residents_today.value)));
  const rows = readFileSync(new URL('../../data/phasing/seattle.csv', import.meta.url), 'utf8').trim().split(/\r?\n/);
  const header = rows.shift().split(',');
  const yearTen = rows.map((line) => line.split(',')).find((row) => row[header.indexOf('year')] === '2036');
  assert.equal(manifest.plan_numbers.year10_moved, Number(yearTen[header.indexOf('moved_cumulative')]));
  const land = readJSON('../../data/landcarbon/seattle.json');
  assert.equal(manifest.plan_numbers.freed_ha, land.styles.compact_sponge.emptied.freed_built_ha);
});
