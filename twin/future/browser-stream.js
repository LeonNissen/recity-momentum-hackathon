import { Box3, Group, Vector3 } from 'three';

// Offline HTML embeds the original portable assets. ?full=1 is a reproducible comparison path.
export async function browserPlan(url, key = 'seattle') {
  if (key === 'seattle' && !window.seattleAsset && !new URLSearchParams(location.search).has('full')) {
    const response = await fetch(await url('seattle-browser.json'));
    if (response.ok) {
      const manifest = await response.json();
      if (manifest.schema !== 1) throw Error('Unsupported Seattle browser package');
      const data = await fetch(await url(manifest.plan));
      if (!data.ok) throw Error('Missing Seattle browser plan');
      // Vite serves .gz with Content-Encoding; plain static hosts may serve the archive verbatim.
      const plan = data.headers.get('Content-Encoding') === 'gzip' ? await data.json()
        : await new Response(data.body.pipeThrough(new DecompressionStream('gzip'))).json();
      if (manifest.planId !== plan.planId || manifest.modelId !== plan.modelId) throw Error('Browser model and population data differ');
      return { manifest, plan };
    }
    if (response.status !== 404) throw Error('Seattle browser package could not load');
  }
  const response = await fetch(await url(key + '-plan.json'));
  if (!response.ok) throw Error('Missing ' + key + ' plan');
  return { plan: await response.json() };
}

export async function streamCity({ manifest, loader, url, camera, controls, groups, adopt, render, settled, today = false }) {
  // Offline recorder only: keep every original detail tile, independent of distance or motion.
  const recording = new URLSearchParams(location.search).get('recordDetail') === 'all';
  const state = { coarseLoaded: 0, coarseTotal: manifest.tiles.length,
    detailLoaded: 0, nearComplete: false, coarseComplete: false, recordingDetail: recording };
  window[today ? 'seattleTodayStream' : 'seattleStream'] = state;
  const tiles = manifest.tiles.map(tile => ({ ...tile,
    bounds: new Box3(new Vector3(...tile.min), new Vector3(...tile.max)),
  }));
  let working = 0, scheduled = false, paused = true;
  let refresh;
  let lastMoved = performance.now();
  const previousEye = camera.position.clone();
  function destinations() {
    return Object.fromEntries(['shared', 'plan', 'today'].map(key => {
      const group = new Group();
      groups[key].add(group);
      return [key, group];
    }));
  }
  async function fetchAsset(asset, target, coarse = false) {
    const gltf = await loader.loadAsync(await url(asset.path));
    if (gltf.parser.json.extras?.planId !== manifest.planId || gltf.parser.json.extras.modelId !== manifest.modelId) throw Error('Model and population data differ');
    return adopt(gltf, target, true, coarse);
  }
  const needed = tile => recording || tile.bounds.distanceToPoint(camera.position) < 2800;
  function update() {
    if (previousEye.distanceToSquared(camera.position) > .01) {
      previousEye.copy(camera.position);
      lastMoved = performance.now();
    }
    state.nearComplete = tiles.every(t => !needed(t) || t.detailGroups);
    if (state.nearComplete) state.nearCompleteMs ??= performance.now();
    for (const tile of tiles) {
      const detail = Boolean(tile.detailGroups && needed(tile));
      if (tile.coarseGroups) for (const group of Object.values(tile.coarseGroups)) group.visible = !detail;
      if (tile.detailGroups) for (const group of Object.values(tile.detailGroups)) group.visible = detail;
    }
    const resident = tiles.filter(t => t.detailGroups);
    resident.sort((a,b) => b.bounds.distanceToPoint(camera.position) - a.bounds.distanceToPoint(camera.position));
    while (!recording && resident.length > 12 && !needed(resident[0])) {
      const tile = resident.shift();
      tile.detailDispose?.();
      for (const group of Object.values(tile.detailGroups)) group.removeFromParent();
      tile.detailGroups = null;
    }
    state.detailResident = resident.length;
    if (!paused && !scheduled) {
      scheduled = true;
      // Queue changes instead of starting HTTP and parse work in every pointer event.
      setTimeout(() => { scheduled = false; pump(); }, 40);
    }
  }
  function next() {
    // Full coarse coverage is the first priority; within it, stream from the current camera outward.
    const candidates = tiles.filter(t => !t.loading && !t.failed && !t.coarseGroups);
    candidates.sort((a,b) => a.bounds.distanceToPoint(controls.target) - b.bounds.distanceToPoint(controls.target));
    const details = tiles.filter(t => !t.loading && !t.failed && !t.detailGroups && needed(t));
    details.sort((a,b) => a.bounds.distanceToPoint(camera.position) - b.bounds.distanceToPoint(camera.position));
    // Spend one slot refining the neighbourhood in view while one completes the city silhouette.
    const settled = recording || performance.now() - lastMoved > 450;
    if (details.length && candidates.length && working === 0 && details[0].coarseGroups && settled) return [details[0], 'detail'];
    if (candidates.length) return [candidates[0], 'coarse'];
    if (details.length && !settled) setTimeout(pump, 460);
    return details.length && settled ? [details[0], 'detail'] : null;
  }
  function pump() {
    while (working < 2) {
      const job = next();
      if (!job) break;
      const [tile, level] = job;
      tile.loading = true;
      working++;
      const target = destinations();
      fetchAsset(tile[level], target, level === 'coarse').then(dispose => {
        tile[level + 'Groups'] = target;
        tile[level + 'Dispose'] = dispose;
        state[level === 'coarse' ? 'coarseLoaded' : 'detailLoaded']++;
        if (state.coarseLoaded === state.coarseTotal) {
          state.coarseComplete = true;
          state.coarseCompleteMs ??= performance.now();
        }
      }).catch(error => {
        tile.failed = true;
        state.error = error.message;
        // Keep the already visible city usable when an individual tile fails.
        console.warn('Seattle neighbourhood could not load', error);
      }).finally(() => {
        tile.loading = false;
        working--;
        update();
        render();
        clearTimeout(refresh);
        refresh = setTimeout(() => { if (state.nearComplete) settled(); }, 150);
        pump();
      });
    }
  }
  if (manifest.context) await fetchAsset(manifest.context, groups);
  tiles.sort((a,b) => a.bounds.distanceToPoint(controls.target) - b.bounds.distanceToPoint(controls.target));
  // One accurate local tile plus the regional backdrop makes the first city frame.
  const first = tiles[0];
  if (!first) throw Error('Seattle browser package has no neighbourhoods');
  first.coarseGroups = destinations();
  await fetchAsset(first.coarse, first.coarseGroups, true);
  state.coarseLoaded = 1;
  if (state.coarseTotal === 1) {
    state.coarseComplete = true;
    state.coarseCompleteMs = performance.now();
  }
  return {
    update,
    floorLayers(phase) {
      return [groups.shared, groups[phase], ...tiles.flatMap(t => {
        const destination = t.detailGroups && needed(t) ? t.detailGroups : t.coarseGroups;
        return destination ? [destination.shared, destination[phase]] : [];
      })];
    },
    start() { paused = false; update(); pump(); },
  };
}
