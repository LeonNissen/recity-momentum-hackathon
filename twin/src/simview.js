// The hazard simulations of tools/hazards/ on the map and in the panels (#i94): flood depth
// steps, the coast rising, the cloudburst, the grid loss today against microgrids, and the
// evacuation as moving cars. What is listed comes from `sims` in cities.json; nothing is computed here.

import { TripsLayer } from '@deck.gl/geo-layers';
import { BitmapLayer, ScatterplotLayer } from '@deck.gl/layers';
import { FRAME_SCENARIOS, isFrameScenario, frameName, frameValue, frameSummary } from './frame-scenarios.js';

const esc = (text) => String(text ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const int = (value) => Math.round(value).toLocaleString('en-US');
const modelCount = (value) => value === null || value === undefined ? 'unavailable'
  : value > 0 && value < 0.01 ? 'under 0.01' : Number(value).toLocaleString('en-US', { maximumFractionDigits: 2 });

export const SIMS = [
  { id: 'physical_river', label: 'River flood, physical 500-year scenario' },
  { id: 'physical_coast', label: 'Storm tide, physical model with closed locks' },
  ...FRAME_SCENARIOS,
  { id: 'river', label: 'River flood, three return periods' },
  { id: 'wave', label: 'River flood arriving, frame by frame' },
  { id: 'runout', label: 'Landslide runout on real terrain' },
  { id: 'coast', label: 'Sea rising, step by step' },
  { id: 'cloudburst', label: 'Cloudburst, where water collects' },
  { id: 'grid', label: 'Grid loss, today against microgrids' },
  { id: 'evacuation', label: 'Evacuation by car' },
  { id: 'guardian', label: 'Landslide guardian, a rain event day by day' },
  { id: 'quake', label: 'Quake: the seconds before the shaking, the days after' },
  { id: 'siting', label: 'Shelters and rail stops for the plan' },
];

export const GRID_COLORS = { dark: [88, 36, 130], critical: [255, 150, 40], lit: [255, 236, 150] };
export const TIER_COLORS = { none: [120, 200, 140], advisory: [250, 210, 90], watch: [255, 150, 40], evacuate: [230, 60, 60] };
/** The day of the guardian's replay at a slider position (a fraction moves to the day it is in). */
export const dayAt = (sim, time) => sim.days[Math.max(0, Math.min(sim.days.length - 1, Math.floor(time)))];
export const SITE_COLORS = { shelter: [80, 220, 140], zone_shelter: [255, 150, 40], stop: [90, 160, 255], dock: [60, 200, 230] };
/** A shelter placed in the second pass, for residents who stay in a zone, is drawn in its own colour. */
export const siteKind = (point) => (point.kind === 'shelter' && /zone/.test(point.placed_for || '') ? 'zone_shelter' : point.kind);
export const TRIP_STEP_S = 30; // seconds of the run per tick when it plays
export const isHydraulic = (id) => id === 'physical_river' || id === 'physical_coast';
const isWaterFrames = (id) => id === 'wave' || isHydraulic(id);
const isFrameOverlay = (id) => id === 'runout' || isWaterFrames(id);
/** How far the time moves per tick (a tenth of a second) when a simulation plays. */
export const simStep = (pick) => (pick.id === 'guardian' ? 0.2 : isFrameOverlay(pick.id) || isFrameScenario(pick.id) ? 0.34 : TRIP_STEP_S);
/** The frame a stepped simulation stands on (the guardian's day, the wave's frame); null for a continuous one. */
export const simFrame = (pick) => (pick?.id === 'guardian' || isFrameOverlay(pick?.id) || isFrameScenario(pick?.id) ? Math.floor(pick.time) : null);
/** The frame of the flood wave at a slider position. */
export const frameAt = (sim, time) => sim.frames[Math.max(0, Math.min(sim.frames.length - 1, Math.floor(time)))];
/** Minutes as hours and minutes. */
export const hours = (minutes) => `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, '0')} min`;

/** A fresh selection for one simulation: the last step is the worst case, the first run and case. */
export function simDefaults(sims, id) {
  const sim = sims?.[id];
  if (!sim) return null;
  return { id, step: sim.steps ? sim.steps.length - 1 : 0, caseIndex: 0, side: 'today', run: 0, time: 0 };
}

/** Which cells of the grid picture are dark, on critical supply only, or lit, for a case and a side. */
export function gridState(sim, pick) {
  const side = sim.cases[pick.caseIndex]?.[pick.side] || { dark_index: [], critical_only_index: [] };
  const dark = new Set(side.dark_index);
  const critical = new Set(side.critical_only_index);
  return { side, of: (index) => (dark.has(index) ? 'dark' : critical.has(index) ? 'critical' : 'lit') };
}

/** The last second of a run's paths. */
export const lastSecond = (trips) => trips.reduce((end, trip) => Math.max(end, trip.t.at(-1) ?? 0), 0);
/** How many cars have reached the end of their path at a time (paths have a point every 20 s, so this
 * runs a little ahead of the run's own arrival curve). */
export const arrivedAt = (trips, time) => trips.reduce((count, trip) => count + ((trip.t.at(-1) ?? 0) <= time ? 1 : 0), 0);

const cache = new Map();
const json = (url) => {
  if (!cache.has(url)) cache.set(url, fetch(url).then((response) => response.json()));
  return cache.get(url);
};

const loadedCache = new Map();
/**
 * What a simulation needs before it can be drawn: the grid cells, the paths of the chosen run or
 * the slopes. The same choice gives the same object, so a caller can tell when it changed.
 */
export async function loadSim(base, sims, pick) {
  const sim = sims?.[pick?.id];
  if (!sim) return null;
  const file = pick.id === 'grid' ? sim.cells_file : pick.id === 'evacuation' ? sim.runs[pick.run].file : pick.id === 'guardian' ? sim.slopes_file : pick.id === 'siting' ? sim.points_file : null;
  const key = `${base}${file ?? sim.source ?? pick.id}`;
  if (!loadedCache.has(key)) {
    // Cache the pending load as well: camera redraws while decoding must not
    // fetch and allocate another complete pair of hydraulic image stacks.
    const loading = (async () => {
      const data = file ? await json(base + file) : null;
      let loaded = {};
      if (pick.id === 'grid') loaded = { cells: data.cells };
      if (pick.id === 'evacuation') loaded = { trips: data.trips, end: lastSecond(data.trips) };
      if (pick.id === 'guardian') loaded = { slopes: data.features, end: sim.days.length - 1 };
      if (pick.id === 'siting') loaded = { points: data.points };
      if (isFrameOverlay(pick.id)) {
        const picture = async (frame) => createImageBitmap(await (await fetch(base + frame.file)).blob());
        loaded = { images: await Promise.all(sim.frames.map(picture)), end: sim.frames.length - 1 };
        if (isHydraulic(pick.id)) loaded.images_plan = await Promise.all(sim.frames.map((frame) => picture({ file: frame.file_plan || frame.file })));
      }
    if (isFrameScenario(pick.id)) {
      const picture = async (file) => {
        const response = await fetch(base + file);
        if (!response.ok) throw Error(`Missing scenario frame: ${file}`);
        return createImageBitmap(await response.blob());
      };
      const images = [], imagesPlan = [];
      // Limit decodes in flight, including the plan comparison.
      for (let start = 0; start < sim.frames.length; start += 4) {
        const batch = sim.frames.slice(start, start + 4);
        const pairs = await Promise.all(batch.map(async (frame) => {
          const today = await picture(frame.file);
          return [today, frame.file_plan ? await picture(frame.file_plan) : today];
        }));
        for (const [today, plan] of pairs) { images.push(today); imagesPlan.push(plan); }
      }
      loaded = { images, imagesPlan, end: sim.frames.length - 1 };
    }
      return loaded;
    })();
    loadedCache.set(key, loading);
    loading.catch(() => loadedCache.delete(key));
  }
  return loadedCache.get(key);
}

export function simLayers(base, cityId, sims, pick, loaded, { opacity, beforeId }) {
  const sim = sims[pick.id];
  const picture = (file, bounds) => new BitmapLayer({
    id: `sim-${cityId}-${pick.id}-${file}`,
    image: base + file,
    bounds,
    opacity,
    beforeId,
  });
  const sites = (id, data, radius) => new ScatterplotLayer({
    id: `sim-${cityId}-${id}`,
    data,
    getPosition: (point) => [point.lon, point.lat],
    getRadius: radius,
    radiusUnits: 'pixels',
    getFillColor: (point) => [...SITE_COLORS[siteKind(point)], 235],
    getLineColor: [10, 10, 10, 255],
    stroked: true,
    lineWidthMinPixels: 1.5,
    parameters: { depthCompare: 'always' }, // on top of the buildings
  });
  if (pick.id === 'quake') return [sites('docks', sim.docks.map((dock) => ({ ...dock, kind: 'dock' })), 10)];
  if (pick.id === 'siting') return [sites('siting', loaded.points, (point) => (point.kind === 'stop' ? 5 : 4 + Math.sqrt(point.residents_nearest_plan || 0) * 0.05))];
  if (pick.id === 'river' || pick.id === 'coast') return [picture(sim.steps[pick.step].file, sim.bounds)];
  if (pick.id === 'cloudburst') return [picture(sim.file, sim.bounds)];
  if (isFrameOverlay(pick.id)) {
    const index = Math.max(0, Math.min(sim.frames.length - 1, Math.floor(pick.time)));
    const images = pick.side === 'plan' && loaded.images_plan ? loaded.images_plan : loaded.images;
    return [new BitmapLayer({ id: `sim-${cityId}-${pick.id}`, image: images[index], bounds: sim.bounds, opacity, beforeId })];
  }
  if (isFrameScenario(pick.id)) {
    const index = Math.max(0, Math.min(sim.frames.length - 1, Math.floor(pick.time)));
    const images = pick.side === 'plan' ? loaded.imagesPlan : loaded.images;
    return images ? [new BitmapLayer({ id: `sim-${cityId}-${pick.id}`, image: images[index], bounds: sim.bounds, opacity, beforeId })] : [];
  }
  if (pick.id === 'grid') {
    const { of } = gridState(sim, pick);
    const key = `${pick.caseIndex}-${pick.side}`;
    return [new ScatterplotLayer({
      id: `sim-${cityId}-grid`,
      data: loaded.cells,
      getPosition: (cell) => [cell[0], cell[1]],
      getRadius: 56,
      radiusUnits: 'meters',
      getFillColor: (cell) => {
        const kind = of(cell[3]);
        return [...GRID_COLORS[kind], kind === 'lit' ? 150 : 235];
      },
      updateTriggers: { getFillColor: key },
      beforeId,
    })];
  }
  if (pick.id === 'guardian') {
    const day = dayAt(sim, pick.time);
    return [new ScatterplotLayer({
      id: `sim-${cityId}-guardian`,
      data: loaded.slopes,
      getPosition: (slope) => slope.geometry.coordinates,
      // Area follows the residents on the slope.
      getRadius: (slope) => 5 + Math.sqrt(slope.properties.residents_today || 0) * 0.45,
      radiusUnits: 'pixels',
      getFillColor: [...TIER_COLORS[day.tier] || TIER_COLORS.none, 220],
      getLineColor: [10, 10, 10, 255],
      stroked: true,
      lineWidthMinPixels: 1.5,
      updateTriggers: { getFillColor: day.tier },
      parameters: { depthCompare: 'always' }, // on top of the buildings
    })];
  }
  const run = sim.runs[pick.run];
  return [
    new TripsLayer({
      id: `sim-${cityId}-trips-${run.shelters}`,
      data: loaded.trips,
      getPath: (trip) => trip.path,
      getTimestamps: (trip) => trip.t,
      getColor: [255, 210, 80],
      currentTime: pick.time,
      trailLength: 240,
      fadeTrail: true,
      widthMinPixels: 3,
      capRounded: true,
      jointRounded: true,
    }),
    new ScatterplotLayer({
      id: `sim-${cityId}-shelters-${run.shelters}`,
      data: run.shelter_sites,
      getPosition: (site) => site,
      getRadius: 9,
      radiusUnits: 'pixels',
      getFillColor: [80, 220, 140, 255],
      getLineColor: [10, 10, 10, 255],
      stroked: true,
      lineWidthMinPixels: 2,
    }),
  ];
}

/** The line under the time slider: where the evacuation or the guardian stands. */
export function simClock(sims, pick, loaded) {
  const sim = sims?.[pick?.id];
  if (isFrameScenario(pick?.id)) return frameSummary(frameAt(sim, pick.time), pick.side === 'plan' ? 'plan' : 'today');
  if (pick?.id === 'guardian') {
    const day = dayAt(sim, pick.time);
    return `${day.date} · ${day.rain_mm} mm rain · ${day.tier === 'none' ? 'no order' : day.tier}`;
  }
  if (isWaterFrames(pick?.id)) {
    const frame = frameAt(sim, pick.time);
    const planWater = isHydraulic(pick.id) && pick.side === 'plan';
    const wet = planWater ? frame.wet_km2_plan : frame.wet_km2;
    const side = isHydraulic(pick.id) ? ` (${planWater ? 'retention plan' : 'today'})` : '';
    return `${hours(frame.minute)} · ${wet} km² wet${side} · residents in water: ${int(frame.residents_in_water_today)} today, ${int(frame.residents_in_water_plan ?? 0)} in the new city`;
  }
  if (pick?.id === 'runout') {
    const frame = frameAt(sim, pick.time);
    return `${frame.second} s · modelled residents reached: ${modelCount(frame.residents_reached_today)} today, ${modelCount(frame.residents_reached_plan)} in the plan`;
  }
  if (pick?.id !== 'evacuation') return '';
  return `${clock(pick.time)} after the warning${loaded?.trips ? ` · ${int(arrivedAt(loaded.trips, pick.time))} of ${int(loaded.trips.length)} cars at the end of their path` : ''}`;
}

const buttons = (items, on, attr) => `<div class="modes">${items.map((label, index) => `<button class="mode${index === on ? ' on' : ''}" ${attr}="${index}">${esc(label)}</button>`).join('')}</div>`;
const swatch = (color, text) => `<span><i style="background:rgb(${color})"></i>${text}</span>`;
const clock = (seconds) => `${Math.floor(seconds / 60)} min ${String(Math.round(seconds % 60)).padStart(2, '0')} s`;

/** The list of simulations and the controls of the chosen one, for the left panel. */
export function simControl(sims, pick, loaded, playing) {
  if (!sims) return '<p class="hint">No simulation outputs for this city (<code>data/hazards/</code>).</p>';
  const list = `<select id="sim-set"><option value="">none</option>${SIMS.filter((entry) => sims[entry.id])
    .map((entry) => `<option value="${entry.id}" ${pick?.id === entry.id ? 'selected' : ''}>${esc(entry.label)}</option>`).join('')}</select>`;
  if (!pick) return list;
  const sim = sims[pick.id];
  let controls = '';
  if (sim.steps) controls = buttons(sim.steps.map((step) => step.label), pick.step, 'data-sim-step');
  if (pick.id === 'quake') controls += `<div class="classes style-key">${swatch(SITE_COLORS.dock, 'barge dock on firm shore')}</div>`;
  if (pick.id === 'siting') {
    controls = `<div class="classes style-key">${swatch(SITE_COLORS.shelter, 'shelter')}${swatch(SITE_COLORS.zone_shelter, 'shelter added for zone residents')}${swatch(SITE_COLORS.stop, 'rail stop')}</div>`;
  }
  if (pick.id === 'grid') {
    controls = `<select id="sim-case">${sim.cases.map((entry, index) => `<option value="${index}" ${index === pick.caseIndex ? 'selected' : ''}>${esc(entry.case)}</option>`).join('')}</select>
      <div class="modes"><button class="mode${pick.side === 'today' ? ' on' : ''}" data-sim-side="today">today</button><button class="mode${pick.side === 'design' ? ' on' : ''}" data-sim-side="design">with microgrids</button></div>
      <div class="classes style-key">${swatch(GRID_COLORS.dark, 'dark')}${swatch(GRID_COLORS.critical, 'critical supply only')}${swatch(GRID_COLORS.lit, 'power on')}</div>`;
  }
  if (pick.id === 'evacuation') {
    const end = loaded?.end ?? 0;
    controls = `${buttons(sim.runs.map((run) => `${run.shelters} shelters`), pick.run, 'data-sim-run')}
      <div class="sim-time"><button class="mode${playing ? ' on' : ''}" data-sim-play>${playing ? 'pause' : 'play'}</button>
        <input type="range" id="sim-time" min="0" max="${end}" step="10" value="${Math.min(pick.time, end)}" /></div>
      <p class="hint" id="sim-clock">${esc(simClock(sims, pick, loaded))}</p>
      <div class="classes style-key">${swatch([255, 210, 80], 'cars')}${swatch([80, 220, 140], 'shelter')}</div>`;
  }
  if (pick.id === 'guardian') {
    const day = dayAt(sim, pick.time);
    controls = `<div class="sim-time"><button class="mode${playing ? ' on' : ''}" data-sim-play>${playing ? 'pause' : 'play'}</button>
        <input type="range" id="sim-time" min="0" max="${sim.days.length - 1}" step="1" value="${Math.floor(pick.time)}" /></div>
      <p class="hint" id="sim-clock">${esc(simClock(sims, pick, loaded))}</p>
      <div class="classes style-key">${Object.entries(TIER_COLORS).map(([tier, color]) => swatch(color, tier === 'none' ? 'no order' : tier)).join('')}</div>`;
  }
  if (isFrameOverlay(pick.id)) {
    const sides = isHydraulic(pick.id) ? `<div class="modes"><button class="mode${pick.side === 'today' ? ' on' : ''}" data-sim-side="today">water today</button><button class="mode${pick.side === 'plan' ? ' on' : ''}" data-sim-side="plan">water with retention plan</button></div>` : '';
    controls = `${sides}<div class="sim-time"><button class="mode${playing ? ' on' : ''}" data-sim-play>${playing ? 'pause' : 'play'}</button>
        <input type="range" id="sim-time" min="0" max="${sim.frames.length - 1}" step="1" value="${Math.floor(pick.time)}" /></div>
      <p class="hint" id="sim-clock">${esc(simClock(sims, pick, loaded))}</p>
      <p class="hint">${isHydraulic(pick.id) ? 'Separate hydraulic runs: the plan adds assumed storage and roughness. Timing is modelled under an assumed forcing, not a forecast.' : `The same ${pick.id === 'runout' ? 'modelled landslide' : 'water'} on both cities: switch <b>today</b> and <b>plan</b> above to see what it meets.`}</p>`;
  }
  if (isFrameScenario(pick.id)) {
    controls = `<div class="modes"><button class="mode${pick.side === 'today' ? ' on' : ''}" data-sim-side="today">today</button><button class="mode${pick.side === 'plan' ? ' on' : ''}" data-sim-side="plan">plan comparison</button></div>
      <div class="sim-time"><button class="mode${playing ? ' on' : ''}" data-sim-play>${playing ? 'pause' : 'play'}</button>
      <input type="range" id="sim-time" aria-label="Scenario frame" min="0" max="${sim.frames.length - 1}" step="1" value="${Math.floor(pick.time)}" /></div>
      <p class="hint" id="sim-clock">${esc(simClock(sims, pick, loaded))}</p>
      <p class="hint">${esc(sim.clock_note || sim.frame_axis || sim.label)} · Map colours show our model, not scored toolkit exposure</p>`;
  }
  const own = /own.*model/i.test(sim.kind || '');
  return `${list}${controls}<p class="hint"><span class="own">${own ? 'our own model, not PangeAI data' : 'toolkit maps in sequence'}</span> ${esc(sim.kind || '')}</p>`;
}

const rows = (pairs) => `<dl>${pairs.filter(Boolean).map(([label, value]) => `<dt>${esc(label)}</dt><dd>${value}</dd>`).join('')}</dl>`;

function lossDetails(sim, frame) {
  if (!sim.distributions) return '';
  const distributions = frame.distributions || sim.distributions;
  const interval = (entry) => entry ? `${frameValue(entry.mean)} (${frameValue(entry.p05)}–${frameValue(entry.p95)})` : 'not estimated';
  const states = Object.keys(distributions.today?.residents ?? {});
  let html = `<h4>Damage-state distributions · ${esc(frameName(frame))}</h4><p class="hint">Conditional Monte Carlo mean (5th–95th percentile), not uncertainty in the true building inventory or event intensity</p>`;
  for (const state of states) html += rows([
    [`${state} · residents today / plan`, `${interval(distributions.today.residents[state])} / ${interval(distributions.plan?.residents[state])}`],
    [`${state} · buildings today / retained plan stock`, `${interval(distributions.today.buildings[state])} / ${interval(distributions.plan?.buildings[state])}`],
  ]);
  if (sim.infrastructure?.length) {
    html += '<details><summary>Shelters, substations and stops · central 1× PGA conditional usability</summary><p class="hint">This list uses the central 1× PGA proxy, including when viewing a sensitivity frame. Services, routes and power are not guaranteed. Same candidate sites on both sides unless the source says otherwise</p>';
    html += '<table><thead><tr><th>Site</th><th>Kind</th><th>Usable probability</th></tr></thead><tbody>';
    for (const site of sim.infrastructure) html += `<tr><td title="${esc(site.usability_rule)}">${esc(site.name || site.id)}</td><td>${esc(site.kind)}</td><td>${Number.isFinite(site.p_usable) ? (site.p_usable * 100).toFixed(1) + '%' : 'not estimated'}</td></tr>`;
    html += '</tbody></table></details>';
  }
  return html;
}

/** The numbers of the chosen simulation, for the right panel. */
export function simBlock(sims, pick, loaded) {
  const sim = sims?.[pick?.id];
  if (!sim) return '';
  const title = SIMS.find((entry) => entry.id === pick.id).label;
  let body = '';
  if (isFrameScenario(pick.id)) {
    const frame = frameAt(sim, pick.time);
    body = rows([
      ['Scenario', esc(frameName(frame))],
      ['Residents affected, today', frameValue(frame.residents_affected_today)],
      ['Residents affected, plan', frameValue(frame.residents_affected_plan)],
      ['Buildings affected, today', frameValue(frame.buildings_affected_today)],
      ['Buildings affected, plan', frameValue(frame.buildings_affected_plan)],
      Number.isFinite(frame.burned_km2) ? ['Burned ground, today', `${frame.burned_km2} km²`] : null,
      Number.isFinite(frame.burned_km2_plan) ? ['Burned ground, with assumed planting', `${frame.burned_km2_plan} km²`] : null,
      frame.plan_without_firebreak ? ['Plan residents reached without planting', frameValue(frame.plan_without_firebreak.residents_affected)] : null,
      frame.plan_without_fire_margin ? ['Counterfactual plan residents, wildfire margin removed', frameValue(frame.plan_without_fire_margin.residents_affected)] : null,
    ]) + `<p class="hint">${esc(sim.affected_definition || '')}</p><p class="hint">${esc(sim.overlay_definition || 'Orange: actively burning vegetation · Dark red: consumed vegetation')}</p><p class="hint">${esc(sim.label)}</p>`
      + lossDetails(sim, frame)
      + `<details><summary>Inputs, assumptions and checks</summary><pre>${esc(JSON.stringify({ model: sim.model, inputs: sim.inputs || sim.data,
        assumptions: sim.assumptions, check: sim.check }, null, 2))}</pre></details>`;
  } else if (pick.id === 'river') {
    const step = sim.steps[pick.step];
    body = rows([['Return period', `<b>${esc(step.label)}</b>`], ['Residents in water', `<b>${int(step.residents_in_water)}</b>`],
      ['Buildings in water', step.buildings_in_water === null || step.buildings_in_water === undefined ? null : int(step.buildings_in_water)],
      ['Wet ground', `${step.wet_km2} km²`], ['Deepest cell', `${step.max_depth_m} m`]].filter((pair) => pair[1] !== null))
      + '<p class="hint">Three maps of the toolkit one after the other, not a time series: the toolkit gives no hydrograph.</p>';
  } else if (isHydraulic(pick.id)) {
    const frame = frameAt(sim, pick.time);
    const warning = (side) => {
      const value = sim.warning?.[side];
      return value ? (value.first_to_peak_minutes === null ? 'No residents wet in this model run' : `${value.first_to_peak_minutes} min from first water to peak resident exposure (model clock)`) : null;
    };
    body = rows([['Model clock', `<b>${hours(frame.minute)}</b>`],
      ['Wet ground today', `${Number(frame.wet_km2).toFixed(2)} km², deepest ${Number(frame.max_depth_m).toFixed(2)} m`],
      frame.wet_km2_plan === undefined ? null : ['Wet ground with retention', `${Number(frame.wet_km2_plan).toFixed(2)} km², deepest ${Number(frame.max_depth_m_plan).toFixed(2)} m`],
      ['Residents in water, today', `<b>${int(frame.residents_in_water_today)}</b>`],
      ['Residents in water, new city', `<b>${int(frame.residents_in_water_plan)}</b>`],
      ['Buildings in water, today', int(frame.buildings_in_water_today)],
      ['Of them still standing in the new city', int(frame.buildings_in_water_plan)],
      warning('today') ? ['Today, first water to peak', warning('today')] : null,
      warning('plan') ? ['Plan, first water to peak', warning('plan')] : null,
      sim.calibration?.selected ? ['Fit against toolkit RP500', `IoU ${sim.calibration.selected.extent_iou}; depth RMSE ${Number(sim.calibration.selected.depth_rmse_m_on_union).toFixed(2)} m (${sim.calibration.within_declared_tolerance ? 'within declared coarse tolerance' : 'UNCALIBRATED: tolerance failed'})`] : null,
      sim.calibration?.selected ? ['Assumed peak inflow', `${int(sim.calibration.selected.peak_discharge_m3_s)} m³/s; numerical fit, not an observed return-period discharge`] : null,
      sim.warning ? ['Forecast context', 'The extreme-water model has a 6-hour forecast horizon; this assumed event clock is not its prediction or a warning guarantee'] : null,
      sim.grid ? ['Computational cells', `${Math.round(sim.grid.dx_m)} × ${Math.round(sim.grid.dy_m)} m; ${sim.grid.rows} × ${sim.grid.cols} cells`] : null])
      + `<p class="hint"><b>${esc(sim.label)}.</b> Own hydraulic scenario on toolkit terrain. The toolkit's scored hazard map remains the judging reference; this water and clock are model output. ${pick.id === 'physical_coast' ? 'Ballard Locks are a closed hydraulic boundary.' : 'The comparison target is the toolkit 500-year map.'}</p>`;
  } else if (pick.id === 'wave') {
    const frame = frameAt(sim, pick.time);
    const share = frame.share_of_wet_ground_on_plan_park_or_wetland;
    body = rows([['Time since the first water', `<b>${hours(frame.minute)}</b> (assumed timing)`], ['Wet ground', `${frame.wet_km2} km², deepest ${frame.max_depth_m} m`],
      ['Residents in water, today', `<b>${int(frame.residents_in_water_today)}</b>`],
      ['Residents in water, new city', `<b>${int(frame.residents_in_water_plan ?? 0)}</b>`],
      ['Buildings in water, today', int(frame.buildings_in_water_today)],
      frame.buildings_in_water_plan === null || frame.buildings_in_water_plan === undefined ? null : ['Of them still standing in the new city', int(frame.buildings_in_water_plan)],
      share === null || share === undefined ? null : ['Wet ground that is park or wetland in the new city', `${frame.wet_km2_on_plan_park_or_wetland} km² (${Math.round(share * 100)}%)`]])
      + `<p class="hint"><b>${esc(sim.label)}.</b> The last frame is the toolkit's 1-in-${sim.return_period_years}-year depth map; every frame before it is ours. Buildings without residents (port, industry) stay in the new city.</p>`;
  } else if (pick.id === 'runout') {
    const frame = frameAt(sim, pick.time);
    body = rows([['Model time', `<b>${esc(frame.second)} s</b>`],
      ['Maximum thickness', `${modelCount(frame.max_depth_m)} m`], ['Maximum speed', `${modelCount(frame.max_velocity_m_s)} m/s`],
      ['Impact proxy at today’s building centres', `${modelCount(frame.max_pressure_at_today_buildings_kpa)} kPa (assumed density/coefficient)`],
      ['Residents reached, today', `<b>${modelCount(frame.residents_reached_today)}</b>`],
      ['Residents reached, plan', `<b>${modelCount(frame.residents_reached_plan)}</b>`],
      ['Buildings reached, today', modelCount(frame.buildings_reached_today)],
      ['Retained-building equivalent reached, plan', modelCount(frame.buildings_reached_plan)]])
      + `<p class="hint"><b>${esc(sim.label)}</b> Assumed release and friction on toolkit terrain. These are model footprints, not the scored susceptibility-zone counts, a forecast or a claim of safety.</p>`;
  } else if (pick.id === 'coast') {
    const step = sim.steps[pick.step];
    body = rows([['Still water level', `<b>${esc(step.label)}</b> ${step.is === 'in between' ? '' : `· ${esc(step.is)}`}`],
      ['Wet ground', `${step.wet_km2} km²`], ['Residents in water, our bathtub model', int(step.residents_in_water_model)]]);
  } else if (pick.id === 'cloudburst') {
    body = rows([['Rain', `<b>${sim.rain_mm} mm</b> in ${sim.rain_hours} h`], ['Simulated', `${sim.simulated_hours} h, one box of the city`]])
      + (sim.note ? `<p class="hint">${esc(sim.note)}</p>` : '');
  } else if (pick.id === 'grid') {
    const entry = sim.cases[pick.caseIndex];
    const line = (side) => `<b>${int(side.residents_dark)}</b> dark · ${int(side.residents_on_critical_supply_only)} on critical supply only`;
    body = rows([['Case', `<b>${esc(entry.case)}</b>`], ['Switched off', esc(entry.off.join(', ') || 'nothing')],
      ['Today', line(entry.today)], ['With microgrids', line(entry.design)],
      ['The design', `${sim.microgrids.length} microgrids (${esc(sim.rule)}), ${sim.cut_hours} h, ${esc(sim.load_carried)}`]]);
  } else if (pick.id === 'quake') {
    const step = sim.steps[pick.step];
    const names = (list) => esc(list.map((name) => name.replaceAll('_', ' ')).join(', ') || 'nothing');
    const queue = (side) => `${int(side.buildings)} buildings on ${int(side.cells)} cells · <b>${int(side.days_to_inspect_all)} ${side.days_to_inspect_all === 1 ? 'day' : 'days'}</b> at ${int(side.buildings_per_day)} a day`;
    body = rows([['Quake', `<b>${esc(step.title)}</b>, ${esc(step.case)} case`], ['Warning before strong shaking', `${step.warning_s} s`],
      ['Usable after telemetry and delivery', `<b>${step.usable_s} s</b>`], ['Finished in time', names(step.finished)],
      ['Not finished', names(step.not_finished)], ['Train speed when the shaking starts', `<b>${Math.round(step.train_speed_at_shaking_kmh)} km/h</b> from 80`],
      ['Residents in the liquefaction zone', `${int(sim.residents_in_zone.today)} today · <b>${int(sim.residents_in_zone.plan)}</b> in the plan`],
      ['Inspection queue today', queue(sim.triage.today)], ['Inspection queue in the plan', queue(sim.triage.plan)],
      ...sim.docks.map((dock) => [`Dock ${dock.id}`, `${int(dock.residents_within_reach)} zone residents within reach, ${int(dock.residents_added)} added`])])
      + `<p class="hint">Warning seconds: ${esc(sim.report)}. How long each action takes and 500 inspections a day are our assumptions. Method: <code>docs/research/quake-response.md</code>.</p>`;
  } else if (pick.id === 'siting') {
    const share = (value) => `${Math.round((100 * value) / sim.residents)}%`;
    const s = sim.shelters;
    body = rows([['Plan', esc(sim.style || '')], ['Shelters', `<b>${int(s.sites)}</b> sites, within ${int(sim.reach_m.shelter)} m of <b>${int(s.residents_covered_plan)}</b> residents (${share(s.residents_covered_plan)})`],
      s.residents_covered_today ? ['The same sites, today\'s city', `${int(s.residents_covered_today)} residents (${share(s.residents_covered_today)})`] : null,
      s.zone_residents ? ['Residents who stay in the landslide or liquefaction zone', `${int(s.zone_residents_covered)} of ${int(s.zone_residents)} within reach, ${int(s.sites_for_zone_residents)} sites added for them`] : null,
      s.largest_load_plan ? ['Largest load on one shelter', `${int(s.largest_load_plan)} residents`] : null,
      ['Rail stops', `<b>${int(sim.stops.sites)}</b> on existing passenger rail, within ${int(sim.reach_m.stop)} m of ${int(sim.stops.residents_within_reach_plan)} residents (${share(sim.stops.residents_within_reach_plan)})`]])
      + `<p class="hint">${loaded?.points ? `${int(loaded.points.length)} points; a shelter's size follows the residents nearest to it. ` : ''}Straight-line reach, a site is a 100 m cell and no capacity is on record. Method: <code>docs/research/siting.md</code>.</p>`;
  } else if (pick.id === 'guardian') {
    const day = dayAt(sim, pick.time);
    const one = (value) => `${Number(value).toFixed(1)} mm`;
    body = rows([['Day', `<b>${esc(day.date)}</b> of the event of ${esc(sim.event)}`], ['Rain that day', one(day.rain_mm)],
      ['Rain, last 3 days', one(day.p3_mm)], ['Rain, the 15 days before', one(day.p15_mm)],
      ['Over the threshold by', `<b>${one(day.margin_mm)}</b>`], ['Order', `<b>${esc(day.tier === 'none' ? 'none' : day.tier)}</b>`],
      ...day.orders.map((order) => ['Proposed', `${esc(order.what)} · ${int(order.slopes)} slopes, ${int(order.residents)} residents`]),
      ['Landslides recorded that day', `<b>${int(day.landslides_recorded)}</b>`]])
      + `<p class="hint">${loaded?.slopes ? `${int(loaded.slopes.length)} inhabited slopes; a circle's area follows the residents on it. ` : ''}The rule reads city-wide rain, so every slope changes on the same day. Method: <code>docs/research/landslide-guardian.md</code>.</p>`;
  } else {
    const run = sim.runs[pick.run];
    body = rows([['Residents to move', `${int(sim.residents_in_zone_in_box)} in the flood zone of the box, ${sim.residents_per_car} per car`],
      ['Cars', `<b>${int(run.cars)}</b> to ${run.shelters} shelters`], ['Half arrived after', `${run.minutes_50} min`],
      ['95% arrived after', `<b>${run.minutes_95} min</b>`], ['Last car', `${run.last_arrival_minutes} min`]]);
  }
  return `<h3>Simulation: ${esc(title)}</h3>
    <p class="hint"><span class="own">${/own.*model/i.test(sim.kind || '') ? 'our own model on toolkit data, not PangeAI numbers' : 'toolkit maps, our steps'}</span> ${esc(sim.use || '')}</p>
    ${body}
    <p class="hint">Source: <code>${esc(sim.source)}</code>${sim.receipt_record ? `, receipt record <code>${esc(sim.receipt_record)}</code>` : ''}. ${pick.id === 'quake' || pick.id === 'siting' ? '' : ' Method and limits: <code>docs/research/seattle-simulations.md</code>.'}</p>`;
}
