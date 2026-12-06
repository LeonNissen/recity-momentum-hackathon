import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cityHref, cityRoute, clock, elapsed, hazardRows, newEvents, outlineFeature, parsePlace, resultCity, viewerFacts, resultRows, ruleLines, stepper, twinHref } from './autocity-model.js';

test('outline of a candidate becomes a polygon feature', () => {
  const f = outlineFeature({ ref: 'abc', outline: { coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]] } });
  assert.equal(f.geometry.type, 'Polygon');
  assert.equal(f.properties.ref, 'abc');
  assert.equal(outlineFeature({ ref: 'x' }), null);
});

test('multipolygon outline keeps its type', () => {
  const f = outlineFeature({ ref: 'm', outline: { coordinates: [[[[0, 0], [1, 0], [1, 1], [0, 0]]]] } });
  assert.equal(f.geometry.type, 'MultiPolygon');
});

test('result rows put today first and mark the chosen style', () => {
  const rows = resultRows({
    style: 'b',
    summary: {
      today: { total: 100 },
      styles: { a: { total: 40, moved: 70, reduction: 0.6, valid: true, mean_move_km: 1 },
                b: { total: 10, moved: 90, reduction: 0.9, valid: true, mean_move_km: 2 } },
    },
  });
  assert.deepEqual(rows.map((r) => r.name), ['Today', 'a', 'b']);
  assert.equal(rows.find((r) => r.best).name, 'b');
  assert.deepEqual(resultRows(null), []);
});

test('events are read incrementally and twin links stay relative', () => {
  assert.deepEqual(newEvents({ events: [1, 2, 3] }, 2), [3]);
  assert.equal(twinHref({ twin_url: '/?city=x&style=y&view=plan' }), './?city=x&style=y&view=plan');
  assert.equal(twinHref({}), null);
});

test('a finished run opens on its result, watched or reopened by its link', () => {
  const job = { id: 'j1', kind: 'run', state: 'done', result: { city: 'x', twin_url: '/future.html?city=x' } };
  assert.equal(resultCity(job), 'x');
  assert.equal(resultCity({ ...job, state: 'running' }), null);
  assert.equal(resultCity({ ...job, kind: 'locate' }), null);
});

test('the stepper lists every stage before it starts and counts agent calls', () => {
  const rows = stepper({ stages: [{ name: 'fetch', title: 'Agent fetches', state: 'done', seconds: 80, calls: 14 },
    { name: 'register', title: 'Harness checks', state: 'running', started: 100 }] });
  assert.deepEqual(rows.map((r) => r.state), ['done', 'running', 'pending', 'pending', 'pending']);
  assert.equal(rows[0].calls, 14);
  assert.equal(stepper(null).length, 5);
});

test('elapsed time corrects for the server clock', () => {
  // Server says now = 1000 when the browser clock reads 5000 s; 30 s later the stage started at 990 is 40 s old.
  const job = { now: 1000, receivedAt: 5_000_000 };
  assert.equal(Math.round(elapsed(990, job, 5_030_000)), 40);
  assert.equal(clock(125), '2 min 05 s');
  assert.equal(clock(9.7), '9 s');
});

test('improvements read per hazard and the accepted rules as words', () => {
  const result = { style: 'a', summary: { today: { residents_in_zones: { flood_river: 100, wildfire: 5 } },
    styles: { a: { residents_in_zones: { flood_river: 8, wildfire: 0 } } } } };
  assert.deepEqual(hazardRows(result).map((r) => [r.name, r.today, r.after]), [['River flood', 100, 8], ['Wildfire', 5, 0]]);
  assert.deepEqual(ruleLines({ shared: { margin_cells: 2 }, caps: { compact_sponge: 220 }, why: 'x' }),
    ['margin cells: 2', 'Compact sponge cap: 220 residents/ha']);
  assert.deepEqual(hazardRows(null), []);
});

test('one input carries the city and, after a comma, the country', () => {
  assert.deepEqual(parsePlace('Tacoma, US'), { name: 'Tacoma', country: 'US' });
  assert.deepEqual(parsePlace('  Kōchi  '), { name: 'Kōchi', country: null });
  assert.deepEqual(parsePlace('Portland, Oregon, United States'), { name: 'Portland, Oregon', country: 'United States' });
  assert.deepEqual(parsePlace(''), { name: '', country: null });
});

test('the viewer summary adds only what the column does not show', () => {
  const rows = [['City residents', '709,946'], ['Moves in scored plan', '240,212'], ['Residents in the five mapped zones', '0'],
    ['Walking and cycling paths', '190.86 km'], ['Residents relocating', '1,000'], ['', 'x']];
  assert.deepEqual(viewerFacts(rows), [['City residents', '709,946'], ['Walking and cycling paths', '190.86 km']]);
  assert.deepEqual(viewerFacts(null), []);
});

test('Seattle opens by default and the generator has its own route', () => {
  for (const path of ['/', '/index.html', '/seattle', '/seattle/']) {
    assert.deepEqual(cityRoute(path, ''), { city: 'seattle' });
  }
  assert.deepEqual(cityRoute('/new', ''), { pick: true });
  assert.deepEqual(cityRoute('/new', '?job=abc'), { job: 'abc' });
  assert.deepEqual(cityRoute('/', '?result=seattle_us'), { city: 'seattle_us' });
  for (const key of ['tacoma', 'seattle_us', 'new', 'api']) {
    const url = new URL(cityHref(key), 'https://example.org');
    assert.deepEqual(cityRoute(url.pathname, url.search), { city: key });
  }
});
