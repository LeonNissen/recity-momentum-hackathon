import assert from 'node:assert/strict';
import { test } from 'node:test';
import { HEIGHT_SOURCE } from './catalogue.js';
import { colorExpression, heightExpression } from './tilebuildings.js';

test('heightExpression: height first, then floors times 3 m, then the 4 m placeholder', () => {
  assert.deepEqual(heightExpression(), [
    'case',
    ['has', 'height_m'], ['get', 'height_m'],
    ['has', 'num_floors'], ['*', ['get', 'num_floors'], 3],
    4,
  ]);
});

test('colorExpression: by source uses the three colours of the key', () => {
  const expression = colorExpression('source');
  assert.equal(expression[2], `rgb(${HEIGHT_SOURCE.height.color.join(',')})`);
  assert.equal(expression[4], `rgb(${HEIGHT_SOURCE.floors.color.join(',')})`);
  assert.equal(expression[5], `rgb(${HEIGHT_SOURCE.none.color.join(',')})`);
});

test('colorExpression: by height runs the ramp from 0 to 60 m and greys buildings without a height', () => {
  const expression = colorExpression('height');
  const ramp = expression[2];
  assert.deepEqual(ramp.slice(0, 2), ['interpolate', ['linear']]);
  assert.deepEqual([ramp[3], ramp[5], ramp[7], ramp[9]], [0, 20, 40, 60]);
  assert.equal(expression[3], `rgb(${HEIGHT_SOURCE.none.color.join(',')})`);
});

test('colorExpression: an unknown mode falls back to the source colours', () => {
  assert.deepEqual(colorExpression('layer'), colorExpression('source'));
});
