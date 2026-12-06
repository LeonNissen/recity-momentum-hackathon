// Whole-city models (an Autocity city's <key>-2080.glb, several hundred MB) kept in the browser's Cache Storage, so a
// reload of the viewer or of the Autocity frame reads them from disk instead of downloading them again.
// The browser's own HTTP cache does not keep files this large. The key carries the model's id from the plan file:
// a rebuilt model gets a new id, and the copies of older builds of the same file are dropped.
// Cache Storage exists only on https and localhost; elsewhere, and on any cache error, the file is downloaded as before.

const STORE = 'twin-models';

export function cacheKey(href, modelId) {
  const url = new URL(href, location.href);
  url.searchParams.set('model', modelId || 'none');
  return url.href;
}

/** The file's bytes, from the cache when this build of it is there. onProgress gets {loaded, total, lengthComputable}. */
export async function cachedModel(href, modelId, onProgress, storage = globalThis.caches) {
  const key = cacheKey(href, modelId);
  const web = /^https?:$/.test(new URL(href, location.href).protocol); // blob: and data: URLs are not cacheable
  const cache = web ? await storage?.open(STORE).catch(() => null) : null;
  const hit = await cache?.match(key).catch(() => null);
  if (hit) {
    const bytes = await hit.arrayBuffer();
    onProgress?.({ loaded: bytes.byteLength, total: bytes.byteLength, lengthComputable: true });
    return bytes;
  }
  const response = await fetch(href);
  if (!response.ok) throw Error(`${href}: HTTP ${response.status}`);
  if (cache) {
    const base = new URL(href, location.href);
    base.search = '';
    for (const old of await cache.keys().catch(() => [])) {
      const url = new URL(old.url);
      url.search = '';
      if (url.href === base.href && old.url !== key) cache.delete(old).catch(() => {});
    }
    // A second copy of the stream goes into the cache while the first one is read; a full disk only skips the cache.
    cache.put(key, response.clone()).catch((error) => console.warn('Model not cached', error));
  }
  const total = Number(response.headers.get('content-length')) || 0;
  const reader = response.body.getReader();
  const chunks = [];
  let loaded = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    loaded += value.byteLength;
    onProgress?.({ loaded, total, lengthComputable: total > 0 });
  }
  const bytes = new Uint8Array(loaded);
  let at = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, at);
    at += chunk.byteLength;
  }
  return bytes.buffer;
}
