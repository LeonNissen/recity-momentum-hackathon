import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {liveStatus} from './live-water.js';
import {iterationRows} from './forecast-iteration.js';

const data = JSON.parse(readFileSync(new URL('../../hazard_ml/live/latest.json', import.meta.url)));
const issue = Date.parse(data.issued_utc);
test('fresh real snapshot and strict three-hour expiry, including an already-open page', () => {
  assert.equal(liveStatus(data, issue), 'live');
  const lastInput = Date.parse(data.last_input_utc);
  assert.equal(liveStatus(data, lastInput + 3 * 3600000), 'live');
  assert.equal(liveStatus(data, lastInput + 3 * 3600000 + 1), 'stale');
  assert.equal(liveStatus(data, issue + 3 * 3600000 + 1), 'stale');
});
test('a recent issue cannot make old observations live', () => {
  assert.equal(liveStatus({...data, issued_utc: new Date(issue + 4 * 3600000).toISOString()}, issue + 4 * 3600000), 'stale');
});
test('missing snapshot, corrupt values, invalid time and reversed range unavailable', () => {
  assert.equal(liveStatus(null, issue), 'unavailable');
  assert.equal(liveStatus({...data, issued_utc: 'bad'}, issue), 'unavailable');
  assert.equal(liveStatus({...data, forecasts: []}, issue), 'unavailable');
  const changed = structuredClone(data); changed.forecasts[0].lower_m = 999;
  assert.equal(liveStatus(changed, issue), 'unavailable');
});
test('frozen follow-up exposes five candidates for all 18 selections', () => {
  const replay = JSON.parse(readFileSync(new URL('../../hazard_ml/extreme_water/iteration_results/replay.json', import.meta.url)));
  for (const horizon of [1,6,24]) for (const threshold of ['minor','moderate','major']) for (const policy of ['unaltered','development_q90']) {
    assert.equal(iterationRows(replay, horizon, threshold, policy).length, 5);
  }
});
