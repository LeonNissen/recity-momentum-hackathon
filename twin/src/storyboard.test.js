import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cameraAt, frameCount, frameState } from './film.js';
import { pixelIndex } from './raster.js';
import { boxMetres, buildShots, coreBox, densest, filmHazards, pixelCentre, zoomFor } from './storyboard.js';

const band = { width: 20, height: 10, bounds: [10, 50, 10.2, 50.1] };

test('pixelCentre is the inverse of pixelIndex', () => {
  for (const [x, y] of [[0, 0], [7, 3], [19, 9]]) {
    const [lon, lat] = pixelCentre(band, x, y);
    assert.equal(pixelIndex(band, lon, lat), y * band.width + x);
  }
});

test('densest finds the block with the most weight and nothing in an empty grid', () => {
  const weight = new Float32Array(200);
  weight[3 * 20 + 14] = 50;
  weight[3 * 20 + 15] = 60;
  weight[8 * 20 + 2] = 90; // a single heavy cell loses against two neighbours
  const spot = densest(band, weight, 2);
  assert.equal(spot.sum, 110);
  // The first 2 by 2 block that holds both cells starts at (14, 2); its centre lies on their upper edge.
  const [lon, lat] = spot.centre;
  const [lon14, lat3] = pixelCentre(band, 14, 3);
  assert.ok(Math.abs(lon - lon14) < 0.011 && Math.abs(lat - lat3) < 0.011);
  assert.equal(densest(band, new Float32Array(200), 3), null);
});

test('coreBox cuts the empty edges away', () => {
  const weight = new Float32Array(200).fill(NaN);
  for (let y = 4; y <= 6; y += 1) for (let x = 5; x <= 9; x += 1) weight[y * 20 + x] = 10;
  const [west, south, east, north] = coreBox(band, weight, 0, 1);
  assert.equal(pixelIndex(band, west, north), 4 * 20 + 5);
  assert.equal(pixelIndex(band, east, south), 6 * 20 + 9);
});

test('zoomFor: one zoom step closer shows half the ground', () => {
  const z = zoomFor(20000, 37.8, 1920);
  assert.ok(Math.abs(zoomFor(10000, 37.8, 1920) - z - 1) < 1e-9);
  assert.ok(z > 11 && z < 13, `20 km across 1920 pixels is a city zoom, got ${z}`);
  const [w, h] = boxMetres([10, 50, 10.2, 50.1]);
  assert.ok(Math.abs(w - 14311) < 20 && Math.abs(h - 11054) < 1);
});

const city = {
  id: 'testville',
  bands: ['flood_river:in_zone', 'flood_coast', 'liquefaction:in_zone', 'landslide:in_zone', 'wildfire:in_zone', 'hot_days:in_zone']
    .map((name) => ({ name, stats: { valid_cells: 10 } })),
  hazard_notes: {
    flood_river: { meets_threshold: true }, flood_coast: { meets_threshold: true }, liquefaction: { meets_threshold: true },
    landslide: { meets_threshold: true }, wildfire: { meets_threshold: false }, hot_days: { meets_threshold: true }, quake_pga: { meets_threshold: true },
  },
  numbers: {
    'flood_river.residents': { value: 100 }, 'flood_coast.residents': { value: 900 },
    'liquefaction.residents': { value: 500 }, 'landslide.residents': { value: 400 }, 'wildfire.residents': { value: 9999 },
  },
};

test('filmHazards: one hazard per family, water first, only hazards that pass the lock', () => {
  assert.deepEqual(filmHazards(city).map((h) => h.id), ['flood_coast', 'liquefaction']);
  assert.deepEqual(filmHazards(city, ['landslide', 'flood_river', 'nonsense']).map((h) => h.id), ['landslide', 'flood_river']);
});

test('buildShots: arrival, one shot per hazard, pull-back; every frame of every shot has a valid camera', () => {
  const places = {
    core: [10.02, 50.02, 10.18, 50.08],
    centre: [10.11, 50.05],
    hazards: [{ id: 'flood_coast', spot: [10.15, 50.04] }, { id: 'liquefaction', spot: [10.06, 50.06] }],
  };
  const shots = buildShots(city, places, { seconds: 2, fps: 10 });
  assert.deepEqual(shots.map((s) => s.name), ['01-arrival', '02-flood-coast', '03-liquefaction', '04-scale']);
  for (const shot of shots) {
    assert.equal(shot.city, 'testville');
    assert.equal(shot.look, 'film');
    for (let i = 0; i < frameCount(shot); i += 1) {
      const camera = cameraAt(shot, i);
      assert.ok(camera.zoom > 9 && camera.zoom < 16 && camera.pitch <= 75);
      assert.ok(camera.center[0] > 10 && camera.center[0] < 10.2);
    }
  }
  // A hazard shot starts with nothing and ends on the toolkit's worst case, unchanged.
  const flood = shots[1];
  assert.equal(frameState(flood, 0).hazard, 0);
  assert.equal(frameState(flood, frameCount(flood) - 1).hazard, 1);
  assert.equal(frameState(shots[3], 0).hazard, 1);
  assert.equal(buildShots(city, { ...places, hazards: [] }).length, 1);
});
