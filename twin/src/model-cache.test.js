import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cacheKey, cachedModel } from '../future/model-cache.js';

globalThis.location ??= { href: 'https://autocity.example/future.html?city=sf' };

/** Cache Storage with one store, enough for cachedModel. */
function fakeStorage() {
  const entries = new Map();
  const cache = {
    match: async (key) => (entries.has(key) ? new Response(entries.get(key)) : undefined),
    put: async (key, response) => entries.set(key, new Uint8Array(await response.arrayBuffer())),
    keys: async () => [...entries.keys()].map((url) => ({ url })),
    delete: async (request) => entries.delete(request.url),
  };
  return { entries, open: async () => cache };
}

function serve(bytes) {
  const calls = [];
  globalThis.fetch = async (href) => {
    calls.push(href);
    return new Response(bytes, { headers: { 'content-length': String(bytes.byteLength) } });
  };
  return calls;
}

const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

test('a model is downloaded once and read from the cache on the next load', async () => {
  const storage = fakeStorage();
  const calls = serve(new Uint8Array([1, 2, 3, 4]));
  const progress = [];
  const first = await cachedModel('/data/sf/sf-2080.glb', 'm1', (e) => progress.push(e.loaded), storage);
  await settle();
  const second = await cachedModel('/data/sf/sf-2080.glb', 'm1', null, storage);
  assert.deepEqual([...new Uint8Array(first)], [1, 2, 3, 4]);
  assert.deepEqual([...new Uint8Array(second)], [1, 2, 3, 4]);
  assert.equal(calls.length, 1);
  assert.equal(progress.at(-1), 4);
});

test('a rebuilt model is downloaded again and the older build leaves the cache', async () => {
  const storage = fakeStorage();
  const calls = serve(new Uint8Array([9]));
  await cachedModel('/data/sf/sf-2080.glb', 'old', null, storage);
  await settle();
  await cachedModel('/data/sf/sf-2080.glb', 'new', null, storage);
  await settle();
  assert.equal(calls.length, 2);
  assert.deepEqual([...storage.entries.keys()], [cacheKey('/data/sf/sf-2080.glb', 'new')]);
});

test('without Cache Storage, or for a blob URL, the file is simply downloaded', async () => {
  const calls = serve(new Uint8Array([7]));
  await cachedModel('/data/sf/sf-2080.glb', 'm1', null, undefined);
  const storage = fakeStorage();
  await cachedModel('blob:https://autocity.example/1234', 'm1', null, storage);
  assert.equal(calls.length, 2);
  assert.equal(storage.entries.size, 0);
});

test('a missing model is an error, not an empty one', async () => {
  globalThis.fetch = async () => new Response('no', { status: 404 });
  await assert.rejects(cachedModel('/data/sf/sf-2080.glb', 'm1', null, fakeStorage()), /HTTP 404/);
});
