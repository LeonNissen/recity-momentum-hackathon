import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { createPathSimulation, utm10, simulationProgress, simulationFrame, simulationFrameFile, simulationDataFrame } from '../future/flythrough-simulation.js';

test('a paused selection redraws when its asynchronous data finishes, preserving today phase', async () => {
  const saved = { document: globalThis.document, fetch: globalThis.fetch, location: globalThis.location };
  globalThis.document = { createElement: () => ({ style: {}, setAttribute() {}, remove() {} }), body: { append() {} } };
  globalThis.location = { href: 'https://frame.test/future.html' };
  const side = { dark_index: [0], critical_only_index: [] };
  globalThis.fetch = async (url) => ({ ok: true, json: async () => url.endsWith('cities.json')
    ? { cities: [{ id: 'seattle', sims: { grid: { cells_file: 'cells.json', cases: [{ today: side, design: side }] } } }] }
    : { cells: [[-122.34, 47.6, 10, 0]] } });
  let controller;
  try {
    const scene = new T.Scene();
    controller = await createPathSimulation({ scene, plan: { key: 'seattle', origin: [-122.34, 47.6] }, cells: [] });
    controller.set({ id: 'grid', time: 1, playing: false }, 0, 'today');
    assert.match(controller.status, /Loading/);
    assert.deepEqual(await controller.prepare({ keyframes: [{ state: { simulation: { id: 'grid' } } }] }), []);
    assert.match(controller.status, /Grid loss · Today/);
    assert.equal(scene.children[0].children[0].visible, true);
  } finally {
    controller?.dispose();
    Object.assign(globalThis, saved);
  }
});

test('flood maps project to the same local UTM10N coordinates as rasterio', () => {
  const origin = utm10(-122.3420077018797, 47.607565954840226);
  // Independent rasterio.warp.transform EPSG:4326 -> EPSG:32610 references.
  const points = [
    [-122.46031582479824, 47.480274679080495, -8793.616563275107, -14215.351869905367],
    [-122.22369957896116, 47.734857230599964, 8750.198722678353, 14229.164726914838],
    [-122.37497587280689, 47.49500704974005, -2377.159634513082, -12529.897226979025],
    [-122.27005264762172, 47.599930274925214, 5416.052535427967, -800.2299482515082],
  ];
  for (const [lon, lat, east, north] of points) {
    const xy = utm10(lon, lat);
    assert(Math.abs(xy[0] - origin[0] - east) < 0.001);
    assert(Math.abs(xy[1] - origin[1] - north) < 0.001);
  }
});

test('simulation time is deterministic under scrubbing and clamps at endpoint', () => {
  const selection = { time: 0.2, playing: true };
  assert.equal(simulationProgress(selection, 4), 0.4);
  assert.equal(simulationProgress(selection, 40), 1);
  assert.equal(simulationProgress(selection, -10), 0.2);
  assert.equal(simulationProgress({ time: 0.6, playing: false }, 100), 0.6);
  assert.equal(simulationFrame({ time: 1 }, 61), 60);
  assert.equal(simulationFrame({ time: 0 }, 3), 0);
  assert.equal(simulationFrame({ time: 0.5 }, 3), 1);
  assert.equal(simulationFrame(selection, 61, 4), 24);
  assert.equal(simulationFrame(selection, 61, 0), 12);
});

test('physical water chooses the plan hydraulic image, while source maps keep their single image', () => {
  const frame = { file: 'today.png', file_plan: 'retention.png' };
  assert.equal(simulationFrameFile(frame, 'today'), 'today.png');
  assert.equal(simulationFrameFile(frame, 'plan'), 'retention.png');
  assert.equal(simulationFrameFile({ file: 'toolkit.png' }, 'plan'), 'toolkit.png');
});

test('physical flood endpoints hold the selected city peak exposure and other frames keep the model clock', () => {
  const sim = { frames: [0, 1, 2, 3, 4], summary: { peak_frame_today: 3, peak_frame_plan: 2 } };
  assert.equal(simulationDataFrame({ id: 'physical_river', time: 1 }, sim, 'today'), 3);
  assert.equal(simulationDataFrame({ id: 'physical_coast', time: 1 }, sim, 'plan'), 2);
  assert.equal(simulationDataFrame({ id: 'physical_river', time: 0.25 }, sim, 'plan'), 1);
  assert.equal(simulationDataFrame({ id: 'river', time: 1 }, sim, 'today'), 4);
  sim.summary.worst_case_frame_plan = 4;
  assert.equal(simulationDataFrame({ id: 'physical_river', time: 1 }, sim, 'plan'), 4);
  assert.equal(simulationDataFrame({ id: 'river', time: 1 }, { steps: ['rp10', 'rp100', 'rp500'] }), 2);
  assert.equal(simulationDataFrame({ id: 'coast', time: 0.5 }, { steps: [0, 1, 2] }), 1);
});

test('runout controller selects physical frames, preserves fractional counts and labels display limits', async () => {
  const previous = { document: globalThis.document, location: globalThis.location, fetch: globalThis.fetch,
    load: T.TextureLoader.prototype.loadAsync };
  const images = [];
  const scene = new T.Group();
  let controller;
  try {
    globalThis.document = { createElement: () => ({ setAttribute() {}, style: {}, remove() {} }), body: { append() {} } };
    globalThis.location = { href: 'https://example.test/future.html' };
    const frames = [{ file: 'seattle/sim/slide_000.png', second: 0, residents_reached_today: 0, residents_reached_plan: 0 },
      { file: 'seattle/sim/slide_001.png', file_plan: 'unused-plan-field.png', second: 1, residents_reached_today: 12.3, residents_reached_plan: 0.25 }];
    globalThis.fetch = async () => ({ ok: true, json: async () => ({ cities: [{ id: 'seattle', sims: { runout: {
      bounds: [-122.4, 47.6, -122.39, 47.61], frames, display_variant: 'high',
    } } }] }) });
    T.TextureLoader.prototype.loadAsync = async (file) => {
      const image = { file, dispose() {} }; images.push(image); return image;
    };
    controller = await createPathSimulation({ scene, plan: { key: 'seattle', origin: [-122.34, 47.61] }, cells: [] });
    controller.set({ id: 'runout', time: 1, playing: false });
    assert.match(controller.status, /Loading runout/);
    assert.deepEqual(await controller.prepare({ keyframes: [{ state: { simulation: { id: 'runout' } } }] }), []);
    // Loaded maps must appear without another manual set/scrub or animation tick.
    assert.equal(scene.children[0].children[0].material.map, images[1]);
    assert.match(controller.status, /1 s/);
    assert.match(controller.status, /high sensitivity/);
    assert.match(controller.status, /12.3 today \/ 0.25 plan/);
    assert.match(controller.status, /Own physical model, assumed release\/friction/);
    assert.match(controller.status, /not moving 3D soil or scored zone counts/);
    controller.set({ id: 'runout', time: 1, playing: false }, 0, 'today');
    assert.equal(scene.children[0].children[0].material.map, images[1]);
    controller.set({ id: 'runout', time: 1, playing: false }, 0, 'plan');
    assert.equal(scene.children[0].children[0].material.map, images[1]);
    assert.equal(images.length, 2, 'runout reuses its physical flow; plan changes exposure, not hydraulic fields');
    controller.set({ id: 'off', time: 0 });
    assert.equal(scene.children[0].children[0].visible, false);
    assert.equal(controller.status, '');
  } finally {
    controller?.dispose();
    globalThis.document = previous.document; globalThis.location = previous.location; globalThis.fetch = previous.fetch;
    T.TextureLoader.prototype.loadAsync = previous.load;
  }
});

test('generic hazard controllers keep phase images and labels after asynchronous loading', async () => {
  const previous = { document: globalThis.document, location: globalThis.location, fetch: globalThis.fetch,
    load: T.TextureLoader.prototype.loadAsync };
  try {
    globalThis.document = { createElement: () => ({ setAttribute() {}, style: {}, remove() {} }), body: { append() {} } };
    globalThis.location = { href: 'https://example.test/future.html' };
    for (const id of ['wildfire_spread', 'earthquake_loss', 'physical_river', 'physical_coast']) {
      const images = [], scene = new T.Group();
      const frames = [{ file: 'today.png', file_plan: 'plan.png', label: 'PGA scenario', minute: 30,
        residents_affected_today: 12, residents_affected_plan: 3, buildings_affected_today: 4, buildings_affected_plan: 1 }];
      globalThis.fetch = async () => ({ ok: true, json: async () => ({ cities: [{ id: 'seattle', sims: { [id]: {
        bounds: [-122.4, 47.6, -122.39, 47.61], frames, label: 'Own scenario',
      } } }] }) });
      T.TextureLoader.prototype.loadAsync = async (file) => {
        const image = { file, dispose() {} }; images.push(image); return image;
      };
      const controller = await createPathSimulation({ scene, plan: { key: 'seattle', origin: [-122.34, 47.61] }, cells: [] });
      try {
        controller.set({ id, time: 1, playing: false }, 0, 'today');
        assert.match(controller.status, /Loading/);
        assert.deepEqual(await controller.prepare({ keyframes: [{ state: { simulation: { id } } }] }), []);
        assert.equal(scene.children[0].children[0].material.map, images[0], 'paused today phase survives the load');
        controller.set({ id, time: 1, playing: false }, 0, 'plan');
        assert.equal(scene.children[0].children[0].material.map, images[1]);
        if (id === 'wildfire_spread' || id === 'earthquake_loss') {
          assert.match(controller.status, /PGA scenario · residents affected 3 · buildings 1/);
          assert.match(controller.status, /no wave propagation or safety claim/);
        } else {
          assert.match(controller.status, /retention-plan water/);
          assert.match(controller.status, /own hydraulic model, assumed forcing/);
        }
      } finally { controller.dispose(); }
    }
  } finally {
    globalThis.document = previous.document; globalThis.location = previous.location; globalThis.fetch = previous.fetch;
    T.TextureLoader.prototype.loadAsync = previous.load;
  }
});
