import assert from 'node:assert/strict';
import { test } from 'node:test';

// simview.js imports deck.gl, which needs a browser: the layer classes are stubbed out so that
// the pure parts of the module can be tested in node.
import { register } from 'node:module';

const stub = `class Layer { constructor(props) { this.props = props; } } export class TripsLayer extends Layer {} export class BitmapLayer extends Layer {} export class ScatterplotLayer extends Layer {}`;
register(`data:text/javascript,${encodeURIComponent(`
  export async function resolve(specifier, context, next) {
    if (specifier.startsWith('@deck.gl/')) return { url: 'data:text/javascript,${encodeURIComponent(stub)}', shortCircuit: true };
    return next(specifier, context);
  }`)}`);
const { arrivedAt, gridState, lastSecond, simDefaults } = await import('./simview.js');

test('simDefaults: opens on the worst step, the first case and today', () => {
  assert.deepEqual(simDefaults({ river: { steps: [1, 2, 3] } }, 'river'), { id: 'river', step: 2, caseIndex: 0, side: 'today', run: 0, time: 0 });
  assert.equal(simDefaults({ river: {} }, 'grid'), null);
});

test('gridState: a cell is dark, on critical supply only, or lit by its substation', () => {
  const sim = { cases: [{ today: { dark_index: [1, 2], critical_only_index: [] }, design: { dark_index: [1], critical_only_index: [2] } }] };
  const today = gridState(sim, { caseIndex: 0, side: 'today' });
  const design = gridState(sim, { caseIndex: 0, side: 'design' });
  assert.deepEqual([1, 2, 3].map(today.of), ['dark', 'dark', 'lit']);
  assert.deepEqual([1, 2, 3].map(design.of), ['dark', 'critical', 'lit']);
});

test('lastSecond and arrivedAt: the run ends with its last car', () => {
  const trips = [{ t: [20, 40] }, { t: [20, 100] }, { t: [] }];
  assert.equal(lastSecond(trips), 100);
  assert.deepEqual([0, 40, 99, 100].map((time) => arrivedAt(trips, time)), [1, 2, 2, 3]);
});

test('guardian: a slider position gives its day, and the line under the slider names it', async () => {
  const { dayAt, simClock } = await import('./simview.js');
  const sims = { guardian: { days: [{ date: '1996-12-22', rain_mm: 1.3, tier: 'none' }, { date: '1996-12-29', rain_mm: 48.8, tier: 'evacuate' }] } };
  assert.equal(dayAt(sims.guardian, 0.99).date, '1996-12-22');
  assert.equal(dayAt(sims.guardian, 7).date, '1996-12-29');
  assert.equal(simClock(sims, { id: 'guardian', time: 1.4 }, null), '1996-12-29 · 48.8 mm rain · evacuate');
  assert.equal(simClock(sims, { id: 'guardian', time: 0 }, null), '1996-12-22 · 1.3 mm rain · no order');
});

test('quake and siting: steps carry the seconds, the panel names what is not finished, sites get their colour', async () => {
  const { siteKind, simBlock, simControl, simDefaults } = await import('./simview.js');
  const step = { label: 'Deep quake, typical case', title: 'Deep quake', case: 'typical', warning_s: 10, usable_s: 7, finished: ['announce'], not_finished: ['stop_trains'], train_speed_at_shaking_kmh: 47.2 };
  const side = { cells: 3, buildings: 4, buildings_per_day: 500, days_to_inspect_all: 2 };
  const sims = {
    quake: { kind: 'own model', steps: [step, { ...step, label: 'best' }], docks: [{ id: 'D01', lon: 1, lat: 2, residents_within_reach: 5, residents_added: 5 }], residents_in_zone: { today: 81, plan: 6 }, triage: { today: side, plan: side }, report: 'USGS', source: 'quake.json' },
    siting: { kind: 'own model', residents: 100, reach_m: { shelter: 800, stop: 500 }, shelters: { sites: 2, residents_covered_plan: 94 }, stops: { sites: 1, residents_within_reach_plan: 18 }, source: 'siting.json' },
  };
  assert.equal(simDefaults(sims, 'quake').step, 1);
  const panel = simBlock(sims, { id: 'quake', step: 0 }, {});
  assert.match(panel, /<b>7 s<\/b>/);
  assert.match(panel, /stop trains/);
  assert.match(panel, /<b>47 km\/h<\/b>/);
  assert.match(simControl(sims, { id: 'quake', step: 0 }, {}, false), /data-sim-step="1"/);
  assert.match(simBlock(sims, { id: 'siting' }, { points: [] }), /<b>94<\/b> residents \(94%\)/);
  assert.equal(siteKind({ kind: 'shelter', placed_for: 'residents who stay in the landslide or liquefaction zone' }), 'zone_shelter');
  assert.equal(siteKind({ kind: 'shelter', placed_for: 'coverage of all residents' }), 'shelter');
  assert.equal(siteKind({ kind: 'stop' }), 'stop');
});

test('flood wave: the frame under the slider, its clock line and the step when it plays', async () => {
  const { frameAt, hours, simClock, simFrame, simStep } = await import('./simview.js');
  const sims = { wave: { frames: [{ minute: 0, wet_km2: 0, residents_in_water_today: 0, residents_in_water_plan: 0 },
    { minute: 130, wet_km2: 2.5, residents_in_water_today: 1200, residents_in_water_plan: 3 }] } };
  assert.equal(frameAt(sims.wave, 1.9).minute, 130);
  assert.equal(frameAt(sims.wave, 99).minute, 130);
  assert.equal(hours(130), '2 h 10 min');
  assert.equal(simClock(sims, { id: 'wave', time: 1.2 }), '2 h 10 min · 2.5 km² wet · residents in water: 1,200 today, 3 in the new city');
  assert.deepEqual([simFrame({ id: 'wave', time: 1.7 }), simFrame({ id: 'guardian', time: 3.2 }), simFrame({ id: 'evacuation', time: 90 })], [1, 3, null]);
  assert.ok(simStep({ id: 'wave' }) < 1 && simStep({ id: 'evacuation' }) === 30);
});

test('physical water plays frames, switches hydraulic fields and keeps own-model labels', async () => {
  const { SIMS, simBlock, simClock, simControl, simFrame, simLayers, simStep } = await import('./simview.js');
  for (const id of ['physical_river', 'physical_coast']) {
    assert(SIMS.some((entry) => entry.id === id));
    const sims = { [id]: { label: 'Own hydraulic scenario, assumed forcing', kind: 'own model', bounds: [1, 2, 3, 4],
      warning: { today: { first_to_peak_minutes: 120 }, plan: { first_to_peak_minutes: null } },
      frames: [{ minute: 0, wet_km2: 2, wet_km2_plan: 1, max_depth_m: 0, residents_in_water_today: 0, residents_in_water_plan: 0,
        buildings_in_water_today: 0, buildings_in_water_plan: 0 }] } };
    const pick = { ...simDefaults(sims, id), time: 0.3 };
    assert.equal(simFrame(pick), 0);
    assert(simStep(pick) < 1);
    const loaded = { images: ['today-image'], images_plan: ['retention-image'] };
    assert.equal(simLayers('', 'test', sims, pick, loaded, {}).at(0).props.image, 'today-image');
    assert.equal(simLayers('', 'test', sims, { ...pick, side: 'plan' }, loaded, {}).at(0).props.image, 'retention-image');
    assert.match(simClock(sims, { ...pick, side: 'plan' }), /1 km² wet \(retention plan\)/);
    assert.match(simClock(sims, pick), /2 km² wet \(today\)/);
    const controls = simControl(sims, pick, loaded, false);
    assert.match(controls, /data-sim-side="plan"/);
    assert.match(controls, /assumed forcing, not a forecast/);
    const panel = simBlock(sims, pick, loaded);
    assert.match(panel, /judging reference/);
    assert.match(panel, /120 min from first water to peak resident exposure/);
    assert.match(panel, /No residents wet in this model run/);
    assert.match(panel, /6-hour forecast horizon/);
    assert.doesNotMatch(panel, /assumed timing|100-year/);
  }
});

test('concurrent camera redraws share one hydraulic image decode per city', async () => {
  const { loadSim } = await import('./simview.js');
  const previousFetch = globalThis.fetch, previousBitmap = globalThis.createImageBitmap;
  const requested = [];
  globalThis.fetch = async (url) => { requested.push(url); return { blob: async () => url }; };
  globalThis.createImageBitmap = async (value) => ({ decoded: value });
  try {
    const pick = { id: 'physical_river' };
    const manifest = (city) => ({ physical_river: { source: `${city}/physical_river.json`, frames: [
      { file: `${city}/today.png`, file_plan: `${city}/plan.png` }] } });
    const [first, redraw] = await Promise.all([loadSim('/decode-test/', manifest('a'), pick), loadSim('/decode-test/', manifest('a'), pick)]);
    assert.equal(first, redraw);
    assert.deepEqual(requested, ['/decode-test/a/today.png', '/decode-test/a/plan.png']);
    const secondCity = await loadSim('/decode-test/', manifest('b'), pick);
    assert.notEqual(secondCity, first);
    assert.equal(secondCity.images_plan[0].decoded, '/decode-test/b/plan.png');
  } finally {
    globalThis.fetch = previousFetch;
    globalThis.createImageBitmap = previousBitmap;
  }
});

test('model frames expose both city comparisons and never invent a physical quake clock', async () => {
  const { SIMS, simBlock, simClock, simControl, simFrame, simStep } = await import('./simview.js');
  const { FRAME_SCENARIOS } = await import('./frame-scenarios.js');
  for (const { id } of FRAME_SCENARIOS) {
    assert(SIMS.some((entry) => entry.id === id));
    const sim = { kind: 'own model', label: 'Loss estimate, no wave propagation', clock_note: 'PGA sensitivity, not earthquake time',
      frames: [{ label: '1x toolkit PGA', residents_affected_today: 1234, residents_affected_plan: 700,
        buildings_affected_today: 20, buildings_affected_plan: null }], affected_definition: 'Expected moderate or worse',
      assumptions: ['unknown construction'], check: { normalized: true } };
    const pick = { id, time: 0, side: 'plan' };
    assert.equal(simFrame({ ...pick, time: 1.9 }), 1);
    assert(simStep(pick) < 1);
    assert.match(simClock({ [id]: sim }, pick), /1x toolkit PGA · residents affected 700 · buildings not estimated/);
    assert.match(simControl({ [id]: sim }, pick, null, false), /PGA sensitivity, not earthquake time/);
    const panel = simBlock({ [id]: sim }, pick, {});
    assert.match(panel, /1,234/);
    assert.match(panel, /not estimated/);
    assert.match(panel, /Expected moderate or worse/);
    assert.match(panel, /unknown construction/);
  }
});

test('model frame decoding and layer side selection use the plan image, not today twice', async () => {
  const { loadSim, simLayers } = await import('./simview.js');
  const originalFetch = globalThis.fetch, originalBitmap = globalThis.createImageBitmap;
  const requests = [];
  globalThis.fetch = async (url) => { requests.push(url); return { ok: true, blob: async () => url }; };
  globalThis.createImageBitmap = async (blob) => ({ image: blob });
  try {
    const sims = { wildfire_spread: { bounds: [1, 2, 3, 4], frames: [{ file: 'today.png', file_plan: 'plan.png' }] } };
    const pick = { id: 'wildfire_spread', time: 0, side: 'plan' };
    const loaded = await loadSim('/frame-test/', sims, pick);
    assert.deepEqual(requests, ['/frame-test/today.png', '/frame-test/plan.png']);
    const [layer] = simLayers('/frame-test/', 'seattle', sims, pick, loaded, { opacity: .8 });
    assert.equal(layer.props.image.image, '/frame-test/plan.png');
    assert.deepEqual(layer.props.bounds, [1, 2, 3, 4]);
  } finally { globalThis.fetch = originalFetch; globalThis.createImageBitmap = originalBitmap; }
});

test('runout: physical model frames play independently of the susceptibility map and name model limits', async () => {
  const { SIMS, frameAt, simClock, simFrame, simStep, simBlock, simControl } = await import('./simview.js');
  const frames = [{ second: 0, max_depth_m: 3, max_velocity_m_s: 0, residents_reached_today: 0, residents_reached_plan: 0,
    buildings_reached_today: 0, buildings_reached_plan: 0 },
  { second: 4, max_depth_m: 1.7, max_velocity_m_s: 5.2, residents_reached_today: 41, residents_reached_plan: 1,
    buildings_reached_today: 8, buildings_reached_plan: 2, max_pressure_at_today_buildings_kpa: 12.3456 }];
  const sims = { runout: { kind: 'own depth-averaged Voellmy finite-volume model', label: 'Assumed release on real terrain', frames, source: 'landslide_runout.json' } };
  assert(SIMS.some((entry) => entry.id === 'runout'));
  assert.equal(frameAt(sims.runout, 99).second, 4);
  assert.equal(simFrame({ id: 'runout', time: 1.7 }), 1);
  assert(simStep({ id: 'runout' }) < 1);
  assert.equal(simClock(sims, { id: 'runout', time: 1.2 }), '4 s · modelled residents reached: 41 today, 1 in the plan');
  const controls = simControl(sims, { id: 'runout', time: 1 }, {}, false);
  assert.match(controls, /id="sim-time"/);
  assert.match(controls, /same modelled landslide/);
  assert.doesNotMatch(controls, /same water/);
  assert.match(controls, /our own model, not PangeAI data/);
  const block = simBlock(sims, { id: 'runout', time: 1 });
  assert.match(block, /5.2 m\/s/);
  assert.match(block, /12.35 kPa \(assumed density\/coefficient\)/);
  assert.match(block, /Retained-building equivalent/);
  assert.match(block, /not the scored susceptibility-zone counts/);
  assert.match(block, /Assumed release and friction/);
  assert.match(block, /our own model on toolkit data, not PangeAI numbers/);
  frames[1].residents_reached_plan = 0.002;
  frames[1].buildings_reached_plan = 0.25;
  assert.match(simClock(sims, { id: 'runout', time: 1 }), /under 0.01 in the plan/);
  assert.match(simBlock(sims, { id: 'runout', time: 1 }), /<dd>0.25<\/dd>/);
  frames[1].residents_reached_plan = null;
  assert.match(simClock(sims, { id: 'runout', time: 1 }), /unavailable in the plan/);
});
