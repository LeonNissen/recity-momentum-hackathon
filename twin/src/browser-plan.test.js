import assert from 'node:assert/strict';
import { test } from 'node:test';
import { browserPlan } from '../future/browser-stream.js';

function browserGlobals(t, window = {}) {
  for (const [key, value] of Object.entries({ window, location: { search: '' } })) {
    const previous = Object.getOwnPropertyDescriptor(globalThis, key);
    Object.defineProperty(globalThis, key, { configurable: true, value });
    t.after(() => {
      if (previous) Object.defineProperty(globalThis, key, previous);
      else delete globalThis[key];
    });
  }
}

test('autocity loads its own plan without requesting a Seattle manifest', async (t) => {
  t.mock.method(globalThis, 'fetch', async (url) => {
    assert.equal(url, '/data/portland/portland-plan.json');
    return Response.json({ city: 'Portland', planId: 'portland-plan' });
  });
  const result = await browserPlan(name => '/data/portland/' + name, 'portland');
  assert.equal(result.plan.city, 'Portland');
  assert.equal(result.manifest, undefined);
});

test('Seattle streams its matching compressed plan', async (t) => {
  browserGlobals(t);
  const manifest = { schema: 1, plan: 'plan.json.gz', planId: 'p', modelId: 'm' };
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === 'seattle-browser.json') return Response.json(manifest);
    assert.equal(url, 'plan.json.gz');
    return Response.json({ planId: 'p', modelId: 'm' }, { headers: { 'Content-Encoding': 'gzip' } });
  });
  const result = await browserPlan(name => name);
  assert.deepEqual(result.manifest, manifest);
  assert.equal(result.plan.modelId, 'm');
});

test('Seattle rejects a stale streaming plan', async (t) => {
  browserGlobals(t);
  t.mock.method(globalThis, 'fetch', async (url) => Response.json(
    url === 'seattle-browser.json'
      ? { schema: 1, plan: 'plan.json.gz', planId: 'p', modelId: 'm' }
      : { planId: 'p', modelId: 'old' },
    { headers: { 'Content-Encoding': 'gzip' } },
  ));
  await assert.rejects(browserPlan(name => name), /Browser model and population data differ/);
});

test('portable Seattle loads the embedded raw plan', async (t) => {
  browserGlobals(t, { seattleAsset() {} });
  t.mock.method(globalThis, 'fetch', async (url) => {
    assert.equal(url, 'embedded:seattle-plan.json');
    return Response.json({ planId: 'portable' });
  });
  assert.equal((await browserPlan(name => 'embedded:' + name)).plan.planId, 'portable');
});
