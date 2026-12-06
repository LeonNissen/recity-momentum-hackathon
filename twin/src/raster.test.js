import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  buildingHeight,
  colorize,
  colorizeClasses,
  dominantClass,
  drawRange,
  pixelIndex,
  rampColor,
  sampleBand,
} from './raster.js';

const band = { bounds: [10, 50, 11, 51], width: 4, height: 2 };

test('pixelIndex: corners, and -1 outside', () => {
  assert.equal(pixelIndex(band, 10.01, 50.99), 0);
  assert.equal(pixelIndex(band, 10.99, 50.01), 7);
  assert.equal(pixelIndex(band, 9.99, 50.5), -1);
  assert.equal(pixelIndex(band, 10.5, 51.01), -1);
});

test('pixelIndex: rows are linear in Mercator, so the middle latitude falls in the upper row', () => {
  // On a Mercator grid the row border lies north of the middle latitude.
  assert.equal(pixelIndex(band, 10.01, 50.5), 4);
  assert.equal(pixelIndex(band, 10.01, 50.51), 0);
});

test('sampleBand: empty cells and outside are null', () => {
  const data = new Float32Array([1, 2, 3, 4, NaN, 6, 7, 8]);
  assert.equal(sampleBand(band, data, 10.3, 50.9), 2);
  assert.equal(sampleBand(band, data, 10.01, 50.1), null);
  assert.equal(sampleBand(band, data, 12, 50.1), null);
});

test('rampColor: ends, middle, clamped', () => {
  const stops = [[0, 0, 0], [100, 200, 50]];
  assert.deepEqual(rampColor(stops, 0), [0, 0, 0]);
  assert.deepEqual(rampColor(stops, 0.5), [50, 100, 25]);
  assert.deepEqual(rampColor(stops, 7), [100, 200, 50]);
});

test('drawRange: shares 0..1, values on percentiles, flat bands widened', () => {
  assert.deepEqual(drawRange({ unit: 'share', stats: { p02: 0.2, p98: 0.4 } }), [0, 1]);
  assert.deepEqual(drawRange({ unit: 'm', stats: { p02: 1, p98: 9, min: 0, max: 30 } }), [1, 9]);
  assert.deepEqual(drawRange({ unit: 'g', stats: { p02: 2, p98: 2, min: 2, max: 2 } }), [2, 3]);
  assert.deepEqual(drawRange({ unit: 'm', stats: { valid_cells: 0 } }), [0, 1]);
});

test('colorize: empty and hidden zero cells stay transparent', () => {
  const pixels = colorize(new Float32Array([NaN, 0, 10]), [[0, 0, 0], [255, 255, 255]], [0, 10], {
    hideZero: true,
  });
  assert.deepEqual([...pixels], [0, 0, 0, 0, 0, 0, 0, 0, 255, 255, 255, 255]);
});

test('dominantClass and colorizeClasses', () => {
  const classes = dominantClass([new Float32Array([0.2, 0, NaN]), new Float32Array([0.8, 0, NaN])]);
  assert.deepEqual([...classes], [1, -1, -1]);
  const pixels = colorizeClasses(classes, [[1, 2, 3], [4, 5, 6]], 200);
  assert.deepEqual([...pixels.slice(0, 8)], [4, 5, 6, 200, 0, 0, 0, 0]);
});

test('buildingHeight: height first, then floors, then the placeholder', () => {
  assert.deepEqual(buildingHeight({ height_m: 21.5, num_floors: 2 }), { height: 21.5, source: 'height' });
  assert.deepEqual(buildingHeight({ num_floors: 4 }), { height: 12, source: 'floors' });
  assert.deepEqual(buildingHeight({}), { height: 4, source: 'none' });
});
