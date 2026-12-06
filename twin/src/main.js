import { MapLibreOverlay } from '@deck.gl/maplibre';
import { BitmapLayer, GeoJsonLayer } from '@deck.gl/layers';
import { Map as MapLibreMap, NavigationControl, addProtocol, setWorkerUrl } from 'maplibre-gl';
import { Protocol } from 'pmtiles';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import './style.css';
import { FEATURES, GROUPS, HAZARD_ORDER, HEIGHT_RAMP, HEIGHT_SOURCE, LAYERS, ROAD_RANKS, VOLTAGE } from './catalogue.js';
import { createFilm } from './filmscene.js';
import { cameraAtTime, cueState, stopAt } from './film.js';
import { pickTileBuilding, syncTileBuildings } from './tilebuildings.js';
import { isHydraulic, loadSim, simBlock, simClock, simControl, simDefaults, simFrame, simLayers, simStep } from './simview.js';
import {
  METRES_PER_FLOOR,
  PLACEHOLDER_HEIGHT,
  buildingHeight,
  colorize,
  colorizeClasses,
  dominantClass,
  drawRange,
  rampColor,
  sampleBand,
} from './raster.js';
import { lastHour, stateAt } from './replay.js';
import { factsHtml, loadReplay, mountBar, pickHtml, replayLayers, updateBar } from './replayview.js';
import { hidePlanExplanation, loadPlanEvidence, showPlanExplanation } from './plan-explanation-panel.js';
import { cellCentre } from './plan-explanation.js';

setWorkerUrl(maplibreWorkerUrl);
// Whole-city buildings as PMTiles (#i14): MapLibre reads the archive by HTTP range requests.
addProtocol('pmtiles', new Protocol().tile);

const DATA = `${import.meta.env.BASE_URL}data/`;
const BASEMAP = 'https://tiles.openfreemap.org/styles/dark';
// Film mode (`?film` in the address): the map alone, full window, driven frame by frame by twin/render.mjs.
const FILM = new URLSearchParams(window.location.search).has('film');
document.documentElement.classList.toggle('film', FILM);

// The team's city (docs/decisions.md, 5 December). The explorer opens on it; the others stay for comparison.
const HOME = 'seattle';

const state = {
  cities: [],
  view: 'compare', // 'compare' or a city id; start() opens HOME when its data is there
  layerId: 'flood_river',
  mode: 'value', // 'value' | 'zone' | 'classes'
  opacity: 0.75,
  showRaster: true,
  showBuildings: true,
  buildingColor: 'source', // 'source' | 'height' | 'layer'
  // 'sample' (2 km around the centre) | 'city' (the whole boundary as GeoJSON) | 'tiles' (the whole boundary as PMTiles)
  buildingSet: 'sample',
  features: Object.fromEntries(FEATURES.map((spec) => [spec.id, spec.on])),
  showScene: false,
  showModel: false,
  modelYear: null, // the newest year of the city's tile when null
  backtest: null,
  building: null,
  feature: null,
  inspect: null,
  find: null, // the clicked find of our own model
  style: null, // id of the city style drawn on the map, null for today's city
  styleCell: null, // the clicked cell of that style
  plan: 'plan', // with a style chosen: 'plan' draws it and hides the buildings it replaces, 'today' the city as it is
  sim: null, // the simulation on the map: { id, step, caseIndex, side, run, time }
  simLoaded: null, // its cells or car paths
  simPlaying: false,
  showEnergy: false, // rooftop solar and the substations of our energy sizing
  energyPick: null, // the clicked substation of that layer
  // The response agent's replay (#i38): on or off, the hour on the slider, whether it plays.
  replay: { on: false, hour: 0, playing: false, pick: null },
};

let map;
let overlay;
let renderToken = 0;
const rasterCache = new Map();
const jsonCache = new Map();
let pending = 0;
const $ = (selector) => document.querySelector(selector);

// ---------------------------------------------------------------- formatting

const esc = (text) => String(text ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

function fmt(value, digits) {
  if (value === null || value === undefined || Number.isNaN(value)) return 'no data';
  const abs = Math.abs(value);
  const places = digits ?? (abs >= 100 ? 0 : abs >= 10 ? 1 : abs >= 1 ? 2 : 3);
  return value.toLocaleString('en-US', { maximumFractionDigits: places });
}

const pct = (share) => (share >= 0.1 || share === 0 ? `${Math.round(share * 100)}%` : `${(share * 100).toFixed(share < 0.001 ? 2 : 1)}%`);
const receipt = (callId) => (callId ? `<code class="cid" title="Receipt (call_id) of the toolkit call. Click to copy" data-copy="${esc(callId)}">${esc(callId)}</code>` : '');
const num = (city, key) => city.numbers[key];

// ---------------------------------------------------------------- data

const city = () => state.cities.find((c) => c.id === state.view);
const bandOf = (c, name) => c.bands.find((band) => band.name === name);
const classBandsOf = (c, layerId) => c.bands.filter((band) => band.layer === layerId && band.part && band.part !== 'in_zone');

function modesOf(c, layerId) {
  const modes = [];
  if (bandOf(c, layerId)) modes.push('value');
  if (classBandsOf(c, layerId).length) modes.push('classes');
  if (bandOf(c, `${layerId}:in_zone`)) modes.push('zone');
  return modes;
}

function loadBand(band) {
  if (!rasterCache.has(band.file)) {
    rasterCache.set(
      band.file,
      fetch(DATA + band.file)
        .then((reply) => {
          if (!reply.ok) throw new Error(`${band.file}: ${reply.status}`);
          return reply.arrayBuffer();
        })
        .then((buffer) => new Float32Array(buffer)),
    );
  }
  return rasterCache.get(band.file);
}

/** A GeoJSON file of the data folder, fetched once. A chip on the map says what is loading. */
function loadJson(info, what) {
  if (!info || !info.count) return Promise.resolve(null);
  if (!jsonCache.has(info.file)) {
    pending += 1;
    $('#busy').hidden = false;
    $('#busy').textContent = `Loading ${fmt(info.count, 0)} ${what} (${fmt(info.bytes / 1e6, 0)} MB)…`;
    jsonCache.set(
      info.file,
      fetch(DATA + info.file).then((reply) => reply.json()).finally(() => {
        pending -= 1;
        $('#busy').hidden = pending === 0;
      }),
    );
  }
  return jsonCache.get(info.file);
}

/** The prediction of our own model that is on the map: the chosen year, else the city's default year, else the newest. */
const modelYearOf = (c) => c.model?.years.find((y) => y.year === (state.modelYear || c.model.default_year)) || c.model?.years.at(-1);

/** The building set on the map: the 2 km sample, or the whole city where it was exported. */
const buildingsOf = (c) => (state.buildingSet === 'city' && c.buildings_city) || c.buildings;
/** What a city opens with: the whole city (tiles where baked, else the GeoJSON), else the 2 km sample. */
const defaultSet = (c) => (c?.buildings_tiles ? 'tiles' : c?.buildings_city ? 'city' : 'sample');
/** The PMTiles bake of the whole city, when it is the chosen set and was built (make twin-tiles). */
const tilesOf = (c) => (state.buildingSet === 'tiles' && state.showBuildings && c.buildings_tiles) || null;
const loadBuildings = (c) => loadJson(buildingsOf(c), 'buildings');
const loadFeatures = (c, kind) => loadJson(c.features?.[kind], kind.replace('_', ' '));

/** The active raster of a city: the bands to load and how to draw them. */
async function activeRaster(c) {
  const layer = LAYERS[state.layerId];
  const modes = modesOf(c, layer.id);
  if (!modes.length) return null;
  const mode = modes.includes(state.mode) ? state.mode : modes[0];
  if (mode === 'classes') {
    const bands = classBandsOf(c, layer.id);
    const data = await Promise.all(bands.map(loadBand));
    const classes = dominantClass(data);
    return {
      mode, layer, band: bands[0], bands, classes,
      valueAt: (lon, lat) => {
        const value = sampleBand(bands[0], classes, lon, lat);
        return value === null || value < 0 ? null : value;
      },
      colorAt: (value) => layer.classColors[value],
      describe: (value) => bands[value].part,
    };
  }
  const band = mode === 'zone' ? bandOf(c, `${layer.id}:in_zone`) : bandOf(c, layer.id);
  const data = await loadBand(band);
  const range = drawRange(band);
  const hideZero = mode === 'zone' || Boolean(layer.hideZero);
  return {
    mode, layer, band, bands: [band], data, range, hideZero,
    valueAt: (lon, lat) => sampleBand(band, data, lon, lat),
    colorAt: (value) => rampColor(layer.ramp, (value - range[0]) / (range[1] - range[0])),
    describe: (value) => `${fmt(value)} ${unitOf(band)}`,
  };
}

function unitOf(band) {
  if (band.part === 'in_zone') return 'of the cell in the zone';
  if (band.unit === 'share') return 'of the cell';
  return band.unit || '';
}

function rasterCanvas(raster) {
  const { band } = raster;
  const canvas = document.createElement('canvas');
  canvas.width = band.width;
  canvas.height = band.height;
  const pixels = raster.mode === 'classes'
    ? colorizeClasses(raster.classes, raster.layer.classColors)
    : colorize(raster.data, raster.layer.ramp, raster.range, { hideZero: raster.hideZero });
  canvas.getContext('2d').putImageData(new ImageData(pixels, band.width, band.height), 0, 0);
  return canvas;
}

// ---------------------------------------------------------------- map

function firstLabelLayer() {
  return map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id;
}

async function renderMap() {
  const c = city();
  if (!c || !map) return;
  const token = ++renderToken;
  const shown = FEATURES.filter((spec) => state.features[spec.id] && c.features?.[spec.id]?.count);
  const [replay, raster, buildings, ...sets] = await Promise.all([
    state.replay.on && c.replay ? loadReplay(DATA, c.replay) : null,
    activeRaster(c),
    state.showBuildings && !tilesOf(c) ? loadBuildings(c) : null,
    ...shown.map((spec) => loadFeatures(c, spec.id)),
  ]);
  const planned = planOf(c);
  if (token !== renderToken) return; // a newer render started while this one loaded
  state.raster = raster;
  const tiles = tilesOf(c);
  syncTileBuildings(map, { cityId: c.id, tiles, url: tiles && new URL(DATA + tiles.file, window.location.href).href, colorMode: state.buildingColor, hide: planned && `s_${planned.id}` });
  const layers = [];
  if (state.showScene && c.scene) {
    layers.push(new BitmapLayer({ id: `scene-${c.id}`, image: DATA + c.scene.file, bounds: c.scene.bounds, beforeId: firstLabelLayer() }));
  }
  // The replay paints its own water and zones; a hazard raster under it would hide them.
  const played = replay ? replayLayers(replay, c.id, state.replay.hour, firstLabelLayer()) : null;
  if (raster && state.showRaster && !replay) {
    layers.push(
      new BitmapLayer({
        id: `raster-${c.id}-${raster.layer.id}-${raster.mode}`,
        image: rasterCanvas(raster),
        bounds: raster.band.bounds,
        opacity: state.opacity,
        textureParameters: { minFilter: 'nearest', magFilter: 'nearest' },
        beforeId: firstLabelLayer(),
      }),
    );
  }
  const seen = state.showModel && modelYearOf(c);
  if (seen) {
    layers.push(
      new BitmapLayer({
        id: `model-${c.id}-${seen.year}`,
        image: DATA + seen.file,
        bounds: seen.bounds,
        opacity: state.opacity,
        textureParameters: { minFilter: 'nearest', magFilter: 'nearest' },
        beforeId: firstLabelLayer(),
      }),
    );
  }
  if (seen && c.model.finds) {
    // The squares the model is sure of inside a hazard zone; a click opens the chip and the receipts.
    layers.push(
      new GeoJsonLayer({
        id: `finds-${c.id}`,
        data: DATA + c.model.finds.file,
        pickable: true,
        filled: true,
        stroked: true,
        getFillColor: (f) => [...findColor(c, f), state.find?.id === f.properties.id ? 120 : 30],
        getLineColor: (f) => (state.find?.id === f.properties.id ? [255, 255, 255, 255] : [20, 20, 20, 255]),
        getLineWidth: (f) => (state.find?.id === f.properties.id ? 4 : 2),
        lineWidthUnits: 'pixels',
        updateTriggers: { getFillColor: state.find?.id, getLineColor: state.find?.id, getLineWidth: state.find?.id },
      }),
    );
  }
  renderModelKey(c, seen);
  const style = styleOf(c);
  const cells = style && (await loadStyle(style));
  if (token !== renderToken) return;
  if (cells && planned) layers.push(...styleLayers(c, style, cells));
  if (state.showEnergy && c.energy) layers.push(...energyLayers(c));
  if (state.sim && c.sims?.[state.sim.id]) {
    const pick = state.sim;
    const loaded = await loadSim(DATA, c.sims, pick);
    if (token !== renderToken) return;
    if (state.simLoaded !== loaded) {
      state.simLoaded = loaded;
      renderSimControl();
    }
    layers.push(...simLayers(DATA, c.id, c.sims, pick, loaded, { opacity: state.opacity, beforeId: firstLabelLayer() }));
  }
  if (played) layers.push(...played.under);
  // Areas and lines lie under the buildings, points are drawn over them.
  shown.forEach((spec, index) => {
    if (spec.shape !== 'point') layers.push(featureLayer(spec, sets[index], c));
  });
  if (buildings) {
    const colorKey = `${state.buildingColor}-${raster?.layer.id}-${raster?.mode}`;
    layers.push(
      new GeoJsonLayer({
        id: `buildings-${c.id}-${buildingsOf(c).file}`,
        data: planned ? keptBuildings(buildings, planned.id) : buildings,
        extruded: true,
        filled: true,
        stroked: false,
        pickable: true,
        autoHighlight: true,
        highlightColor: [255, 255, 255, 120],
        getElevation: (f) => buildingHeight(f.properties).height,
        getFillColor: (f) => buildingColor(f, raster),
        updateTriggers: { getFillColor: colorKey },
        material: { ambient: 0.55, diffuse: 0.6, shininess: 12 },
      }),
    );
  }
  shown.forEach((spec, index) => {
    if (spec.shape === 'point') layers.push(featureLayer(spec, sets[index], c));
  });
  if (played) layers.push(...played.over);
  overlay.setProps({ layers });
  state.deckLayers = layers;
  renderReplay(c, replay, played?.state);
  renderBuildingKey(Boolean(buildings) || Boolean(tiles), raster);
  renderLegend();
  renderLayerFacts(buildings);
}

// ---------------------------------------------------------------- replay of the response agent

let replayTimer = null;
let replayMounted = null;

/** The time bar under the map and the facts in the right panel, for the replay that is on the map. */
function renderReplay(c, loaded, played) {
  const bar = $('#replay');
  const facts = $('#replay-facts');
  bar.hidden = !loaded;
  document.documentElement.classList.toggle('replaying', Boolean(loaded));
  if (!loaded) {
    facts.innerHTML = '';
    replayMounted = null;
    return;
  }
  if (replayMounted !== c.id) {
    mountBar(bar, loaded.replay, c.name, { hour: setReplayHour, play: toggleReplay });
    facts.innerHTML = factsHtml(loaded.replay, (key) => num(c, key));
    replayMounted = c.id;
  }
  updateBar(bar, loaded.replay, played, state.replay.playing);
  state.replay.loaded = loaded;
  state.replay.state = played;
}

function setReplayHour(hour) {
  state.replay.hour = hour;
  return renderMap();
}

function stopReplay() {
  clearInterval(replayTimer);
  replayTimer = null;
  state.replay.playing = false;
}

/** Plays 2.5 replay hours a second; at the end it stops, and the next press starts again. */
function toggleReplay() {
  if (state.replay.playing) {
    stopReplay();
    renderMap();
    return;
  }
  const end = lastHour(state.replay.loaded.replay);
  if (state.replay.hour >= end) state.replay.hour = 0;
  state.replay.playing = true;
  replayTimer = setInterval(() => {
    state.replay.hour = Math.min(end, state.replay.hour + 0.25);
    if (state.replay.hour >= end) stopReplay();
    renderMap();
  }, 100);
}

/** For twin/render.mjs and the browser console: put a city's replay on the map at a fractional hour. */
const replayApi = {
  async show(cityId, hour) {
    const c = state.cities.find((entry) => entry.id === cityId);
    if (!c?.replay) throw new Error(`no replay exported for city: ${cityId}`);
    Object.assign(state.replay, { on: true, hour });
    state.view = cityId;
    await renderMap();
    return stateAt(state.replay.loaded.replay, hour).counts;
  },
  hide() {
    stopReplay();
    state.replay.on = false;
    return renderMap();
  },
  hours: (cityId) => state.cities.find((entry) => entry.id === cityId)?.replay?.hours ?? 0,
};

// ---------------------------------------------------------------- camera path (#i97)

// One recorded path per city, twin/shots/<city>-path.json: the same file `make film` renders.
const PATHS = Object.fromEntries(Object.values(import.meta.glob('../shots/*-path.json', { eager: true, import: 'default' })).map((shot) => [shot.city, shot]));
/** The style a city shows unless another is chosen: the one its recorded path names (docs/decisions.md, 5 December). */
const shownStyle = (cityId) => PATHS[cityId]?.show?.style ?? null;
let pathRun = null;
let pathKey = null;

/** Sets what the path has switched on at `time`. True when the map must be drawn again. */
function applyCues(shot, time, moveSim = true) {
  const c = city();
  const cue = cueState(shot, time);
  const key = JSON.stringify([cue.plan, cue.sim, cue.step, cue.side, cue.caseIndex, cue.run]);
  let changed = false;
  if (key !== pathKey) {
    pathKey = key;
    stopSim();
    state.plan = cue.plan;
    const fresh = cue.sim ? simDefaults(c.sims, cue.sim) : null;
    for (const field of ['step', 'side', 'caseIndex', 'run']) if (fresh && cue[field] !== undefined) fresh[field] = cue[field];
    state.sim = fresh;
    state.simLoaded = null;
    changed = true;
  }
  if (state.sim && cue.rate && moveSim) {
    state.sim.time = cue.sim === 'guardian' ? Math.round(cue.simTime * 100) / 100 : Math.round(cue.simTime);
    changed = true;
  }
  return changed;
}

function stopPath() {
  if (!pathRun) return;
  cancelAnimationFrame(pathRun.raf);
  pathRun = null;
  pathKey = null;
  $('#path-chip').hidden = true;
  $('#fly-path').textContent = 'Fly-through';
}

/** Plays the city's recorded path in real time; a second press, a drag or the wheel stops it. */
function flyPath(speed = 1) {
  const shot = PATHS[city()?.id];
  if (pathRun || !shot) return stopPath();
  if (!state.style) state.style = shownStyle(shot.city); // the plan stops need a design to show
  pathRun = { raf: 0, simAt: 0, began: performance.now() };
  $('#fly-path').textContent = 'Stop';
  const chip = $('#path-chip');
  chip.hidden = false;
  const tick = (now) => {
    if (!pathRun) return;
    const time = ((now - pathRun.began) / 1000) * speed;
    if (time >= shot.seconds) return stopPath();
    map.jumpTo(cameraAtTime(shot, time));
    const moveSim = now - pathRun.simAt > 100;
    const before = pathKey;
    if (applyCues(shot, time, moveSim)) {
      if (moveSim) pathRun.simAt = now;
      if (before !== pathKey) {
        renderOverlays();
        renderCity();
      } else simMoved();
      renderMap();
    }
    chip.textContent = `${stopAt(shot, time)} · ${Math.floor(time / 60)}:${String(Math.floor(time % 60)).padStart(2, '0')} of ${Math.floor(shot.seconds / 60)}:${String(shot.seconds % 60).padStart(2, '0')}`;
    pathRun.raf = requestAnimationFrame(tick);
  };
  pathRun.raf = requestAnimationFrame(tick);
}

// ---------------------------------------------------------------- simulations (#i94)

let simTimer = null;
function stopSim() {
  clearInterval(simTimer);
  simTimer = null;
  state.simPlaying = false;
}

/** Plays the evacuation (five minutes of the run a second) or the guardian (two days a second); at the end it stops. */
function toggleSim() {
  if (state.simPlaying) {
    stopSim();
    renderSimControl();
    return;
  }
  const end = state.simLoaded?.end ?? 0;
  if (state.sim.time >= end) state.sim.time = 0;
  state.simPlaying = true;
  simTimer = setInterval(() => {
    state.sim.time = Math.min(end, state.sim.time + simStep(state.sim));
    if (state.sim.time >= end) {
      stopSim();
      renderSimControl();
    }
    simMoved();
    renderMap();
  }, 100);
  renderSimControl();
}

let simDay = null;
/** The time of the running simulation moved: the slider, its line, and for the guardian the day's numbers. */
function simMoved() {
  const c = city();
  const slider = $('#sim-time');
  if (slider && document.activeElement !== slider) slider.value = state.sim.time;
  const note = $('#sim-clock');
  if (note) note.textContent = simClock(c.sims, state.sim, state.simLoaded);
  const day = simFrame(state.sim);
  if (day !== simDay) {
    simDay = day;
    if (day !== null) renderCity();
  }
}

function renderSimControl() {
  const box = $('#sim-control');
  const c = city();
  if (box && c) box.innerHTML = simControl(c.sims, c.sims?.[state.sim?.id] ? state.sim : null, state.simLoaded, state.simPlaying);
}

function chooseSim(id) {
  const c = city();
  stopSim();
  state.sim = simDefaults(c.sims, id);
  if (state.sim && isHydraulic(id) && styleOf(c)) state.sim.side = state.plan;
  state.simLoaded = null;
  const box = state.sim && (c.sims[id].bounds);
  if (box && (id === 'cloudburst' || id === 'evacuation' || id === 'wave' || id === 'runout' || isHydraulic(id))) map.fitBounds([[box[0], box[1]], [box[2], box[3]]], { padding: 60, pitch: 30, duration: 900 });
  renderSimControl();
  renderCity();
  renderMap();
}

document.addEventListener('input', (event) => {
  if (event.target.id !== 'sim-time' || !state.sim) return;
  stopSim();
  state.sim.time = Number(event.target.value);
  simMoved();
  renderMap();
});

// ---------------------------------------------------------------- energy (#i46)

function energyLayers(c) {
  const energy = c.energy;
  const layers = [
    new BitmapLayer({
      id: `energy-roof-${c.id}`,
      image: DATA + energy.rooftop.file,
      bounds: energy.rooftop.bounds,
      opacity: state.opacity,
      textureParameters: { minFilter: 'nearest', magFilter: 'nearest' },
      beforeId: firstLabelLayer(),
    }),
  ];
  if (energy.substations) {
    layers.push(new GeoJsonLayer({
      id: `energy-substations-${c.id}`,
      data: DATA + energy.substations.file,
      pickable: true,
      pointType: 'circle',
      filled: true,
      stroked: true,
      getPointRadius: (f) => (f.properties.on_a_flood_zone_cell ? 9 : 5),
      pointRadiusUnits: 'pixels',
      getFillColor: (f) => (f.properties.on_a_flood_zone_cell ? [240, 70, 70, 255] : [250, 220, 90, 255]),
      getLineColor: [15, 15, 15, 255],
      getLineWidth: 2,
      lineWidthUnits: 'pixels',
    }));
  }
  if (energy.fields) {
    layers.push(new GeoJsonLayer({
      id: `energy-fields-${c.id}`,
      data: DATA + energy.fields.file,
      pickable: true,
      filled: true,
      stroked: true,
      getFillColor: [255, 170, 40, 150],
      getLineColor: [255, 170, 40, 255],
      getLineWidth: 2,
      lineWidthUnits: 'pixels',
    }));
  }
  return layers;
}

function energyControl(c) {
  const energy = c.energy;
  return `
    <label class="overlay${energy ? '' : ' missing'}">
      <input type="checkbox" data-energy ${state.showEnergy && energy ? 'checked' : ''} ${energy ? '' : 'disabled'} />
      Rooftop solar and substations <small>${energy ? 'own model' : 'not sized'}</small>
    </label>
    ${energy && state.showEnergy ? `<div class="classes style-key">
        <span><i style="background:rgb(${energy.rooftop.color})"></i>rooftop solar, full colour at ${fmt(energy.rooftop.kwp_at_full_colour, 0)} kWp a cell</span>
        ${energy.substations ? `<span><i style="background:rgb(240,70,70)"></i>substation on a flood-zone cell · ${fmt(energy.substations.on_a_flood_zone_cell, 0)}</span>
        <span><i style="background:rgb(250,220,90)"></i>other substation · ${fmt(energy.substations.count - energy.substations.on_a_flood_zone_cell, 0)}</span>` : ''}
        ${energy.fields ? `<span><i style="background:rgb(255,170,40)"></i>solar field · ${fmt(energy.fields.count, 0)}</span>` : ''}
      </div>` : ''}`;
}

function energyBlock(c) {
  const energy = c.energy;
  if (!energy) return '';
  const row = (label, key, digits = 0, note = '') => {
    const n = num(c, `energy.${key}`);
    return n ? `<dt>${label}</dt><dd><b>${fmt(n.value, digits)}</b> ${esc(n.unit || '')} ${note} ${receipt(n.call_id || n.receipt)}</dd>` : '';
  };
  const fields = num(c, 'energy.fields');
  return `
    <h3>Power: what the city could make and store</h3>
    <p class="hint"><span class="own">our model on toolkit grids, not PangeAI numbers</span> Sizing by <code>tools/energy.py</code>; each number has its own receipt in the call log. Assumptions and sources: <code>docs/research/energy-sizing.md</code>.</p>
    <dl>
      ${row('Rooftop solar', 'rooftop_mwp', 0)}
      ${row('of it outside both flood zones', 'rooftop_mwp_outside_flood_zones', 0)}
      ${row('Rooftop yield', 'rooftop_gwh', 0)}
      ${row('Share of today\'s electricity', 'clean_share_of_electricity', 2)}
      ${row('Cooling demand 2041 to 2060', 'cooling_gwh', 0)}
      ${row('Peak cooling load', 'peak_cooling_mw', 0)}
      ${row(`Battery for a ${fmt(energy.cut_hours, 0)} h grid cut`, 'battery_mwh', 0)}
      ${row('Battery power', 'battery_mw', 0)}
      ${row('Substations', 'substations', 0)}
      ${row('of them on a flood-zone cell', 'substations_on_a_flood_zone_cell', 0)}
      ${fields ? `<dt>Solar fields on open, safe ground</dt><dd><b>${fmt(fields.value, 0)}</b>${fields.value ? '' : ' <span class="muted">no ground passes the rules here</span>'} ${receipt(fields.call_id || fields.receipt)}</dd>` : ''}
    </dl>
    <p class="hint">The battery has no site yet: the sizing gives its size, not its place.</p>`;
}

function energyPickHtml(props) {
  const rest = Object.entries(props).filter(([key]) => !['on_a_flood_zone_cell', 'flood_zone_share', 'r'].includes(key))
    .map(([key, value]) => `<dt>${esc(key)}</dt><dd>${esc(value)}</dd>`).join('');
  return `<h3>Selected: substation <span class="own">flood flag is ours</span></h3>
    <dl>
      <dt>Flood zone</dt><dd>${props.on_a_flood_zone_cell ? `<b class="bad">on a flood-zone cell</b>: ${pct(props.flood_zone_share)} of its 100 m cell lies in the river or coastal flood zone. A project: raise it or move it.` : 'its cell is outside both flood zones'}</dd>
      ${rest}
    </dl>`;
}

// ---------------------------------------------------------------- city styles (#i56)

const STYLE_KINDS = {
  wetland: { label: 'wetland', color: [70, 150, 235] },
  park: { label: 'park', color: [150, 215, 120] },
  forest: { label: 'forest', color: [40, 120, 70] },
};
/** New blocks from orange (low) to red (8 storeys and more). */
const blockColor = (floors) => {
  const share = Math.max(0, Math.min(1, ((floors || 1) - 1) / 7));
  return [245, Math.round(170 - 110 * share), Math.round(70 - 20 * share)];
};
/** The style whose plan is on the map: the chosen one, unless the switch is on 'today'. */
const planOf = (c) => (state.plan === 'plan' ? styleOf(c) : null);
const kept = new WeakMap();
/** Today's buildings without the ones a style replaces (property s_<style>, written by make twin-data). */
function keptBuildings(buildings, styleId) {
  if (!kept.has(buildings)) kept.set(buildings, new Map());
  const byStyle = kept.get(buildings);
  if (!byStyle.has(styleId)) byStyle.set(styleId, { ...buildings, features: buildings.features.filter((f) => !f.properties[`s_${styleId}`]) });
  return byStyle.get(styleId);
}
const styleOf = (c) => c.styles?.find((style) => style.id === state.style) || null;
const styleCells = new Map();
/** The cells of a style, split once into the new blocks and the emptied land. */
function loadStyle(style) {
  if (!styleCells.has(style.file)) {
    styleCells.set(style.file, fetch(DATA + style.file).then((response) => response.json()).then((data) => ({
      homes: data.features.filter((f) => f.properties.kind === 'new homes'),
      emptied: data.features.filter((f) => f.properties.kind !== 'new homes'),
    })));
  }
  return styleCells.get(style.file);
}

function styleLayers(c, style, cells) {
  const picked = state.styleCell;
  return [
    new GeoJsonLayer({
      id: `style-${c.id}-${style.id}-emptied`,
      data: cells.emptied,
      pickable: true,
      filled: true,
      stroked: false,
      getFillColor: (f) => [...(STYLE_KINDS[f.properties.kind]?.color || [200, 200, 200]), f.properties === picked ? 255 : 170],
      updateTriggers: { getFillColor: picked },
      beforeId: firstLabelLayer(),
    }),
    new GeoJsonLayer({
      id: `style-${c.id}-${style.id}-homes`,
      data: cells.homes,
      pickable: true,
      extruded: true,
      filled: true,
      stroked: false,
      getElevation: (f) => f.properties.height_m || 0,
      getFillColor: (f) => (f.properties === picked ? [255, 255, 255, 255] : [...blockColor(f.properties.floors), 235]),
      updateTriggers: { getFillColor: picked },
      material: { ambient: 0.5, diffuse: 0.6, shininess: 10 },
    }),
  ];
}

function styleControl(c) {
  if (!c.styles?.length) return '<p class="hint">No design styles for this city (<code>data/styles/</code>).</p>';
  const style = styleOf(c);
  const kinds = style ? Object.keys(style.cells).filter((kind) => STYLE_KINDS[kind]) : [];
  return `
    <select id="style-set">
      <option value="">today's city, no design</option>
      ${c.styles.map((entry) => `<option value="${esc(entry.id)}" ${entry === style ? 'selected' : ''}>${esc(entry.title)}</option>`).join('')}
    </select>
    ${style ? `<div class="classes style-key">
        <span><i style="background:rgb(${blockColor(1)})"></i>new blocks, low</span>
        <span><i style="background:rgb(${blockColor(style.max_floors)})"></i>${fmt(style.max_floors, 0)} storeys</span>
        ${kinds.map((kind) => `<span><i style="background:rgb(${STYLE_KINDS[kind].color})"></i>emptied: ${STYLE_KINDS[kind].label}</span>`).join('')}
      </div>
      <div class="modes"><button class="mode${state.plan === 'today' ? ' on' : ''}" data-plan="today">today</button><button class="mode${state.plan === 'plan' ? ' on' : ''}" data-plan="plan">plan</button></div>
      <p class="hint"><span class="own">our own design model, not PangeAI data</span> One cell is 100 m. ${replacedText(c, style)} Key <b>B</b> switches before and after.</p>
      ${c.id === 'seattle' && style.id === 'compact_sponge' ? '<p class="hint"><b>Click any place to see why:</b> residents, mapped hazards, planning rules and district moves, with sources</p>' : ''}` : ''}`;
}

/** How many of today's buildings the plan view takes away, counted by make twin-data from each building's centre. */
function replacedText(c, style) {
  const set = tilesOf(c) ? c.buildings_city : buildingsOf(c);
  const n = set?.replaced_by_style?.[style.id];
  if (!n) return 'The plan view hides the buildings on cells the style changes.';
  return `The plan view hides ${fmt(n.on_emptied_cells, 0)} of today's buildings on emptied cells and ${fmt(n.on_new_homes_cells, 0)} on new-homes cells (of ${fmt(set.count, 0)} in this set, by building centre; our count).`;
}

function setPlan(plan) {
  if (!styleOf(city())) return;
  state.plan = plan;
  if (isHydraulic(state.sim?.id)) {
    state.sim.side = plan;
    renderSimControl();
  }
  renderOverlays();
  renderMap();
}

function styleBlock(c) {
  const style = styleOf(c);
  if (!style) return '';
  const rows = Object.entries(style.hazards || {}).map(([name, row]) => `<tr>
      <th>${esc(LAYERS[name]?.label || name)}</th><td>${fmt(row.residents_today, 0)}</td><td><b>${fmt(row.residents, 0)}</b></td>
      <td>${row.residents_today ? pct(row.residents / row.residents_today - 1) : ''}</td></tr>`).join('');
  return `
    <h3>Design on the map: ${esc(style.title)}</h3>
    <p class="hint"><span class="own">our own model on toolkit data, not PangeAI numbers</span> ${esc(style.idea || '')}</p>
    <dl>
      <dt>New-homes cells</dt><dd>${fmt(style.cells['new homes'] || 0, 0)} of 100 m, up to ${fmt(style.max_floors, 0)} storeys, ${fmt(style.residents_in_new_homes, 0)} residents in them</dd>
      <dt>Emptied cells</dt><dd>${Object.entries(style.cells).filter(([kind]) => kind !== 'new homes').map(([kind, count]) => `${fmt(count, 0)} ${esc(kind)}`).join(' · ') || 'none'}</dd>
      ${style.moved === null || style.moved === undefined ? '' : `<dt>Residents moved</dt><dd>${fmt(style.moved, 0)}${style.mean_move_km ? `, ${fmt(style.mean_move_km, 1)} km on average` : ''}</dd>`}
    </dl>
    ${rows ? `<table class="infra"><tr><th>Residents in the zone</th><th>Today</th><th>This style</th><th>Change</th></tr>${rows}</table>` : ''}
    <p class="hint">Source: <code>${esc(style.source)}</code>, written by <code>tools/designer.py</code>.</p>`;
}

/** One clicked cell of the style. */
function styleCellHtml(props) {
  const home = props.kind === 'new homes';
  return `<h3>Selected: ${home ? 'new-homes cell' : `emptied cell, becomes ${esc(props.kind)}`} <span class="own">our design</span></h3>
    <dl>
      ${home ? `<dt>Residents</dt><dd><b>${fmt(props.residents, 0)}</b> in the design, ${fmt(props.residents_today, 0)} today</dd>
      <dt>Block</dt><dd>${fmt(props.floors, 0)} storeys, ${fmt(props.height_m, 0)} m</dd>`
    : `<dt>Built surface given back</dt><dd>${fmt(props.built_m2_freed, 0)} m²</dd>
      <dt>Share of the cell in a flood zone</dt><dd>${pct(props.flood_share)}</dd>`}
      <dt>Style</dt><dd>${esc(props.style)}</dd>
    </dl>`;
}

const findColor = (c, f) => c.model.classes.find((cls) => cls.name === f.properties.class)?.color || [255, 255, 255];

function renderModelKey(c, seen) {
  const box = $('#model-key');
  box.hidden = !seen;
  if (!seen) return;
  box.innerHTML = `<strong>What our model sees · ${esc(seen.scene_date || seen.year)}</strong>
    <div class="classes">${c.model.classes.map((cls) => `<span><i style="background:rgb(${cls.color})"></i>${esc(cls.name)} ${pct(seen.shares[cls.name])}</span>`).join('')}</div>
    <p class="hint"><span class="own">our own model, not PangeAI data</span> One class per 10 m cell, read from the Sentinel-2 scene alone.${c.model.finds ? ` Black squares: the ${fmt(c.model.finds.count, 0)} finds, click one.` : ''}${c.model.default_year && seen.year !== c.model.default_year && seen.accuracy < 0.75 ? ` <b class="warn-text">This scene agrees with the label on only ${pct(seen.accuracy)} of cells; ${esc(c.model.default_year)} is the picture to trust.</b>` : ''}</p>`;
}

function modelBlock(c) {
  if (!c.model) return '<h3>Our own model</h3><p class="hint">No prediction tile for this city.</p>';
  const all = state.backtest;
  const rows = c.model.years.map((y) => `<tr>
      <th>${esc(y.scene_date || y.year)}</th>
      <td>${c.model.classes.map((cls) => `${esc(cls.name)} ${pct(y.shares[cls.name])}`).join(' · ')}</td>
      <td>${y.accuracy === null || y.accuracy === undefined ? '' : fmt(y.accuracy, 3)}</td>
      <td>${receipt(y.scene_call_id)}</td>
    </tr>`).join('');
  return `
    <h3>Our own model: land class from the satellite picture</h3>
    <table class="infra"><tr><th>Scene</th><th>Share of the ${c.model.tiles ? 'tiles' : 'tile'}</th><th>Accuracy</th><th>Scene receipt</th></tr>${rows}</table>
    <p class="hint"><span class="own">our model's output and our backtest, not PangeAI numbers</span> A U-Net of ours (<code>bonus_model/</code>, #i19) that gives each 10 m cell one of four classes. ${c.model.tiles ? `It ran over ${c.model.tiles} tiles that cover the city box` : 'It covers one tile of about 8 by 10 km, not the whole city'}. Accuracy is agreement with the toolkit's <code>land_cover</code> layer (ESA WorldCover 2021) on ${c.model.tiles ? 'all tiles together' : 'this tile'}, by a model that never saw this city in training${all ? `; over all ${all.tiles} held-out tiles and years together it is <b>${fmt(all.accuracy, 3)}</b>` : ''}. The receipt is the <code>find_scenes</code> call of the picture the model read.</p>${findsBlock(c)}`;
}

/** The finds of a whole-city run: how many, of which class, and how far the classes can be trusted. */
function findsBlock(c) {
  const finds = c.model.finds;
  if (!finds) return '';
  const year = modelYearOf(c);
  const sure = year?.precision ? Object.entries(year.precision).map(([name, value]) => `${esc(name)} ${fmt(value, 2)}`).join(' · ') : '';
  return `
    <h3>Finds in the hazard zones</h3>
    <p class="hint"><span class="own">our model's finds, not PangeAI numbers</span> <b>${fmt(finds.count, 0)}</b> squares of 160 m where the model is most sure of one class inside a hazard zone: ${Object.entries(finds.by_class).map(([name, count]) => `${fmt(count, 0)} ${esc(name)}`).join(', ')}. Switch on "What our model sees" and click a black square for its picture, class, zones and receipts.${sure ? ` Precision per class on the ${esc(year.scene_date || year.year)} scene, all tiles: ${sure}.` : ''} Source: <code>${esc(finds.source)}</code>.</p>`;
}

/** One clicked find: the chip of the scene, what the model says and where the numbers come from. */
function findHtml(find) {
  const zones = Object.entries(find.hazards || {}).map(([name, share]) => `${esc(LAYERS[name]?.label || name)} ${pct(share)}`).join(' · ');
  return `<h3>Selected: find ${esc(find.id)} <span class="own">our model</span></h3>
    <img class="find-chip" src="${DATA + esc(find.chip)}" alt="Satellite chip of find ${esc(find.id)}" />
    <dl>
      <dt>Class</dt><dd><b>${esc(find.class)}</b> on ${pct(find.share)} of the square</dd>
      <dt>Confidence</dt><dd>${fmt(find.confidence, 3)}</dd>
      <dt>Hazard zones</dt><dd>${zones || '<span class="muted">none</span>'}</dd>
      <dt>Same class in 2018 and 2021</dt><dd>${pct(find.same_class_2018_2021_share)}</dd>
      <dt>WorldCover agrees</dt><dd>${pct(find.worldcover_same_class_share)}</dd>
      <dt>Area</dt><dd>${fmt(find.area_m2, 0)} m²</dd>
      <dt>Centre</dt><dd>${Number(find.lat).toFixed(5)}, ${Number(find.lon).toFixed(5)}</dd>
      <dt>Scene</dt><dd>${esc(find.scene_date)} ${receipt(find.scene_call_id)}</dd>
      <dt>Hazard grid</dt><dd>${receipt(find.hazard_call_id)}</dd>
      <dt>Label grid</dt><dd>${receipt(find.label_call_id)}</dd>
    </dl>`;
}

function featureLayer(spec, data, c) {
  const base = {
    id: `${spec.id}-${c.id}`,
    data,
    pickable: true,
    autoHighlight: true,
    highlightColor: [255, 255, 255, 170],
    lineWidthUnits: 'pixels',
  };
  if (spec.shape === 'area') {
    return new GeoJsonLayer({ ...base, filled: true, stroked: true, getFillColor: [...spec.color, 60], getLineColor: [...spec.color, 230], getLineWidth: 1.5 });
  }
  if (spec.shape === 'point') {
    const plant = spec.id === 'power_plants';
    return new GeoJsonLayer({
      ...base,
      pointType: 'circle',
      filled: true,
      stroked: true,
      pointRadiusUnits: 'pixels',
      // A plant's circle grows with the square root of its capacity, so its area follows the MW.
      getPointRadius: plant ? (f) => 6 + Math.sqrt(f.properties.capacity_mw || 0) * 0.6 : 4,
      getFillColor: [...spec.color, 235],
      getLineColor: [10, 15, 20, 255],
      getLineWidth: 1,
      parameters: { depthCompare: 'always' },
    });
  }
  const styles = {
    roads: { color: (p) => [...spec.color, ROAD_RANKS[p.r].alpha], width: (p) => ROAD_RANKS[p.r].width },
    power_lines: { color: (p) => [...(VOLTAGE[p.voltage_class] || VOLTAGE.unknown).color, 255], width: (p) => (VOLTAGE[p.voltage_class] || VOLTAGE.unknown).width },
    railways: { color: (p) => [...spec.color, p.is_tunnel ? 130 : 255], width: () => 1.6 },
    waterways: { color: () => [...spec.color, 255], width: (p) => (p.class === 'river' ? 2.2 : 1.2) },
  }[spec.id];
  return new GeoJsonLayer({
    ...base,
    stroked: true,
    filled: false,
    getLineColor: (f) => styles.color(f.properties),
    getLineWidth: (f) => styles.width(f.properties),
  });
}

function buildingColor(feature, raster) {
  const { height, source } = buildingHeight(feature.properties);
  if (state.buildingColor === 'height') {
    return source === 'none' ? [...HEIGHT_SOURCE.none.color, 255] : [...rampColor(HEIGHT_RAMP, height / 60), 255];
  }
  if (state.buildingColor === 'layer' && raster) {
    const value = raster.valueAt(...feature.properties.c);
    if (value === null || (raster.hideZero && value === 0)) return [70, 75, 88, 255];
    return [...raster.colorAt(value), 255];
  }
  return [...HEIGHT_SOURCE[source].color, 255];
}

function renderBuildingKey(shown, raster) {
  const box = $('#building-key');
  box.hidden = !shown;
  if (!shown) return;
  if (state.buildingColor === 'source') {
    box.innerHTML = Object.values(HEIGHT_SOURCE).map((s) => `<span><i style="background:rgb(${s.color})"></i>${esc(s.label)}</span>`).join('');
  } else if (state.buildingColor === 'height') {
    box.innerHTML = `<span>Buildings by drawn height</span><span><i class="wide" style="background:linear-gradient(90deg,${HEIGHT_RAMP.map((s) => `rgb(${s})`).join(',')})"></i>0 to 60 m and above</span><span><i style="background:rgb(${HEIGHT_SOURCE.none.color})"></i>no height</span>`;
  } else if (tilesOf(city())) {
    box.innerHTML = `<span>Tiles cannot take a layer's colour: shown by where the height comes from. Choose the GeoJSON set for this view.</span>`;
  } else {
    box.innerHTML = `<span>Buildings take the colour of their cell in: ${esc(raster ? raster.layer.label : 'no layer')}</span><span><i style="background:rgb(70,75,88)"></i>no data or 0</span>`;
  }
}

function flyTo(c, whole) {
  const band = c.bands[0];
  if (whole && band) {
    const [west, south, east, north] = band.bounds;
    map.fitBounds([[west, south], [east, north]], { padding: 40, pitch: 0, bearing: 0, duration: 900 });
  } else {
    map.flyTo({ center: c.buildings?.centre || c.centre, zoom: 14.2, pitch: 55, bearing: -20, duration: 900 });
  }
}

function onHover(event) {
  const chip = $('#hover');
  const raster = state.raster;
  if (!raster || state.view === 'compare') {
    chip.hidden = true;
    return;
  }
  const value = raster.valueAt(event.lngLat.lng, event.lngLat.lat);
  if (value === null) {
    chip.hidden = true;
    return;
  }
  chip.hidden = false;
  chip.style.left = `${event.point.x + 14}px`;
  chip.style.top = `${event.point.y + 14}px`;
  chip.textContent = `${raster.layer.label}: ${raster.describe(value)}`;
}

async function onClick(event) {
  const c = city();
  if (!c) return;
  const { lng, lat } = event.lngLat;
  if (c.id === 'seattle' && state.style === 'compact_sponge') {
    showPlanExplanation($('#plan-why'), { lon: lng, lat, close: true });
  } else hidePlanExplanation($('#plan-why'));
  // What lies under the pointer: a building, an infrastructure feature, or neither.
  const hit = overlay.pickObject({ x: event.point.x, y: event.point.y, radius: 4 });
  const spec = hit && FEATURES.find((feature) => hit.layer.id.startsWith(`${feature.id}-`));
  state.feature = spec ? { spec, props: hit.object.properties } : null;
  state.building = hit && hit.layer.id.startsWith('buildings-') ? hit.object.properties : null;
  state.find = hit && hit.layer.id.startsWith('finds-') ? hit.object.properties : null;
  state.styleCell = hit && hit.layer.id.startsWith('style-') ? hit.object.properties : null;
  // The energy substations lie under the infrastructure points, so they are asked for by name.
  const powered = state.showEnergy && c.energy?.substations && overlay.pickObject({ x: event.point.x, y: event.point.y, radius: 6, layerIds: [`energy-substations-${c.id}`] });
  state.energyPick = powered ? powered.object.properties : null;
  if (powered) state.feature = null;
  // Tile buildings are MapLibre's own layer, so deck.gl does not pick them.
  if (!hit) state.building = pickTileBuilding(map, event.point);
  state.replay.pick = hit && hit.layer.id.startsWith('replay-') ? { layerId: hit.layer.id, object: hit.object } : null;
  state.inspect = { lng, lat, rows: null };
  renderDetail();
  // One value per layer plus its zone band. Class shares are left out to keep the list short.
  const bands = c.bands.filter((band) => !band.part || band.part === 'in_zone');
  const data = await Promise.all(bands.map(loadBand));
  if (state.inspect?.lng !== lng) return;
  state.inspect.rows = bands.map((band, index) => ({ band, value: sampleBand(band, data[index], lng, lat) }));
  renderDetail();
}

// ---------------------------------------------------------------- panels

function renderTabs() {
  const tabs = [{ id: 'compare', name: 'Compare cities' }, ...state.cities];
  $('#tabs').innerHTML = tabs
    .map((tab) => `<button class="tab${tab.id === state.view ? ' on' : ''}" data-view="${tab.id}">${esc(tab.name)}</button>`)
    .join('');
}

function renderOverlays() {
  const c = city();
  if (!c) return;
  const scene = c.scene;
  $('#fly-path').hidden = !PATHS[c.id];
  $('#overlays').innerHTML = `
    <h3>Design <small>a city style</small></h3>
    ${styleControl(c)}
    <h3>Simulations <small>our hazard runs</small></h3>
    <div id="sim-control">${simControl(c.sims, c.sims?.[state.sim?.id] ? state.sim : null, state.simLoaded, state.simPlaying)}</div>
    <h3>Power <small>energy sizing</small></h3>
    ${energyControl(c)}
    <h3>Response agent</h3>
    <label class="overlay${c.replay ? '' : ' missing'}">
      <input type="checkbox" data-replay ${state.replay.on && c.replay ? 'checked' : ''} ${c.replay ? '' : 'disabled'} />
      Replay a storm, hour by hour <small>${c.replay ? esc(c.replay.storm_peak_utc.slice(0, 10)) : 'not exported'}</small>
    </label>
    <h3>Satellite</h3>
    <label class="overlay${scene ? '' : ' missing'}">
      <input type="checkbox" data-scene ${state.showScene && scene ? 'checked' : ''} ${scene ? '' : 'disabled'} />
      Sentinel-2 true colour <small>${scene ? esc(scene.date) : 'not fetched'}</small>
    </label>
    <label class="overlay${c.model ? '' : ' missing'}">
      <input type="checkbox" data-model ${state.showModel && c.model ? 'checked' : ''} ${c.model ? '' : 'disabled'} />
      What our model sees <small>${c.model ? 'own model' : 'no tile'}</small>
    </label>
    ${c.model && state.showModel ? `<div class="modes">${c.model.years.map((y) => `<button class="mode${y === modelYearOf(c) ? ' on' : ''}" data-model-year="${y.year}">${y.year}</button>`).join('')}</div>` : ''}
    <h3>Infrastructure <small>inside the boundary</small></h3>
    ${FEATURES.map((spec) => {
      const info = c.features?.[spec.id];
      const count = info ? (info.count ? fmt(info.count, 0) : 'none here') : 'not exported';
      return `
        <label class="overlay${info?.count ? '' : ' missing'}">
          <input type="checkbox" data-feature="${spec.id}" ${state.features[spec.id] && info?.count ? 'checked' : ''} ${info?.count ? '' : 'disabled'} />
          <span class="dot ${spec.shape}" style="background:rgb(${spec.color})"></span>${esc(spec.label)} <small>${count}</small>
        </label>`;
    }).join('')}`;
  const set = $('#building-set');
  set.innerHTML = `
    <option value="sample">${c.buildings ? `2 km sample · ${fmt(c.buildings.count, 0)}` : 'sample: not exported'}</option>
    <option value="city" ${c.buildings_city ? '' : 'disabled'}>${c.buildings_city ? `whole city · ${fmt(c.buildings_city.count, 0)} · GeoJSON` : 'whole city: not exported'}</option>
    <option value="tiles" ${c.buildings_tiles ? '' : 'disabled'}>${c.buildings_tiles ? `whole city · ${fmt(c.buildings_tiles.count_at_maxzoom, 0)} · tiles` : 'whole city as tiles: needs tippecanoe'}</option>`;
  if (state.buildingSet === 'tiles' && !c.buildings_tiles) state.buildingSet = 'sample';
  if (state.buildingSet === 'city' && !c.buildings_city) state.buildingSet = 'sample';
  set.value = state.buildingSet;
}

function infraBlock(c) {
  const rows = FEATURES.map((spec) => {
    const info = c.features?.[spec.id];
    if (!info) return `<tr><th>${esc(spec.label)}</th><td colspan="2" class="muted">not exported</td></tr>`;
    const extra = [
      info.km !== undefined ? `${fmt(info.km, 0)} km` : '',
      spec.id === 'power_lines' ? `${fmt(info.with_voltage, 0)} with a voltage` : '',
      spec.id === 'power_plants' ? `${fmt(info.capacity_mw)} MW` : '',
    ].filter(Boolean).join(' · ');
    const groups = info.groups.slice(0, 4).map((group) => {
      const dot = spec.id === 'power_lines' ? `<i style="display:inline-block;width:8px;height:8px;border-radius:50%;background:rgb(${(VOLTAGE[group.name] || VOLTAGE.unknown).color});margin-right:3px"></i>` : '';
      const name = spec.id === 'power_lines' ? (VOLTAGE[group.name] || VOLTAGE.unknown).label : group.name.replaceAll('_', ' ');
      return `${dot}${esc(name)} ${fmt(group.count, 0)}`;
    }).join(' · ');
    return `<tr>
      <th>${esc(spec.label)}</th>
      <td><b>${fmt(info.count, 0)}</b>${extra ? ` · ${extra}` : ''}<div class="groups">${groups}</div></td>
      <td>${info.parts.map((part) => receipt(part.call_id)).join(' ')}</td>
    </tr>`;
  }).join('');
  const scene = c.scene;
  return `
    <h3>Infrastructure inside the boundary</h3>
    <table class="infra"><tr><th>Kind</th><th>In the exported file</th><th>Receipt</th></tr>${rows}</table>
    <p class="hint"><span class="own">counted and measured by us in the exported files</span> One export per kind over the find_place boundary; a kind over 150,000 features comes in parts, one receipt each. Line length is ours (great-circle). Click a feature on the map for its fields.</p>
    <h3>Satellite scene</h3>
    ${scene ? `<dl>
      <dt>Taken</dt><dd>${esc(scene.date)} · Sentinel-2, true colour</dd>
      <dt>On the map</dt><dd>${fmt(scene.pixel_m, 0)} m pixels, ${fmt(scene.width, 0)} × ${fmt(scene.height, 0)}, a box around the built-up city <span class="own">our clip</span></dd>
      <dt>Receipt</dt><dd>${receipt(scene.call_id)} find_scenes: the least cloudy scene since 2025-01-01</dd>
    </dl>` : '<p class="hint">No scene fetched.</p>'}
    ${simBlock(c.sims, c.sims?.[state.sim?.id] ? state.sim : null, state.simLoaded)}
    ${styleBlock(c)}
    ${energyBlock(c)}
    ${modelBlock(c)}`;
}

function renderLayers() {
  const c = city();
  $('#layers').innerHTML = GROUPS.map((group) => `
    <h3>${esc(group.title)}</h3>
    ${group.layers.map((layer) => {
      const modes = c ? modesOf(c, layer.id) : [];
      const active = layer.id === state.layerId;
      const current = modes.includes(state.mode) ? state.mode : modes[0];
      const modeLabels = { value: 'Value', classes: 'Classes', zone: 'In the zone' };
      return `
        <div class="layer${active ? ' on' : ''}${modes.length ? '' : ' missing'}">
          <button class="layer-name" data-layer="${layer.id}" ${modes.length ? '' : 'disabled'}>
            <span class="swatch" style="background:linear-gradient(90deg,${layer.ramp.map((s) => `rgb(${s})`).join(',')})"></span>
            ${esc(layer.label)}${modes.length ? '' : ' <em>not exported</em>'}
          </button>
          ${active && modes.length > 1 ? `<div class="modes">${modes.map((mode) => `<button class="mode${mode === current ? ' on' : ''}" data-mode="${mode}">${modeLabels[mode]}</button>`).join('')}</div>` : ''}
        </div>`;
    }).join('')}
  `).join('');
}

function renderLegend() {
  const raster = state.raster;
  const box = $('#legend');
  if (!raster || !state.showRaster) {
    box.innerHTML = '';
    return;
  }
  const { layer, band } = raster;
  let scale;
  if (raster.mode === 'classes') {
    scale = `<div class="classes">${raster.bands.map((b, i) => `<span><i style="background:rgb(${layer.classColors[i]})"></i>${esc(b.part)}</span>`).join('')}</div><p class="hint">Each cell shows the class with the largest share.</p>`;
  } else {
    const [low, high] = raster.range;
    const share = band.unit === 'share';
    scale = `<div class="ramp" style="background:linear-gradient(90deg,${layer.ramp.map((s) => `rgb(${s})`).join(',')})"></div>
      <div class="ramp-ends"><span>${share ? '0%' : fmt(low)}</span><span>${esc(unitOf(band))}</span><span>${share ? '100%' : `${fmt(high)}+`}</span></div>
      ${raster.hideZero ? '<p class="hint">Cells with 0 are not drawn.</p>' : ''}`;
  }
  box.innerHTML = `<strong>${esc(layer.label)}</strong>${layer.worst ? `<p class="hint">Worst case: ${esc(layer.worst)}</p>` : ''}${scale}`;
}

function histogram(stats) {
  if (!stats.histogram) return '';
  const top = Math.max(...stats.histogram, 1);
  // Square-root height, so a few thousand cells stay visible next to a peak of zeros.
  const bars = stats.histogram.map((count, i) => `<rect x="${i * 10}" width="9" y="${40 - Math.sqrt(count / top) * 40}" height="${Math.sqrt(count / top) * 40}"/>`).join('');
  return `<svg class="hist" viewBox="0 0 240 40" preserveAspectRatio="none">${bars}</svg>
    <div class="ramp-ends"><span>${fmt(stats.min)}</span><span>cells per value, square-root height</span><span>${fmt(stats.max)}</span></div>`;
}

function renderLayerFacts(buildings) {
  const raster = state.raster;
  const c = city();
  const box = $('#layer-facts');
  if (!raster || !c) {
    box.innerHTML = c ? '<p class="hint">This layer was not exported for this city.</p>' : '';
    return;
  }
  const { band, layer } = raster;
  const stats = band.stats;
  const empty = !stats.valid_cells;
  let inZone = '';
  const classes = raster.mode === 'classes';
  if (buildings && state.buildingColor === 'layer' && !classes) {
    const hit = buildings.features.filter((f) => {
      const value = raster.valueAt(...f.properties.c);
      return value !== null && value > 0;
    }).length;
    inZone = `<p><b>${fmt(hit)}</b> of ${fmt(buildings.features.length)} buildings in the sample stand in a cell above 0. <span class="own">counted here, at the building centre</span></p>`;
  }
  box.innerHTML = `
    <h3>${esc(layer.label)}: the exported grid</h3>
    ${layer.rule ? `<p class="hint">${esc(layer.rule)}</p>` : ''}
    <dl>
      <dt>Band</dt><dd><code>${esc(band.name)}</code>${raster.mode === 'classes' ? ` and ${raster.bands.length - 1} more` : ''}</dd>
      <dt>Grid</dt><dd>${band.cell_m} m cells over ${band.area === 'boundary' ? 'the city boundary' : `a ${esc(band.area)} around the city`}</dd>
      <dt>Cells with data</dt><dd>${empty ? '<b class="bad">none: not modelled here</b>' : `${pct(stats.valid_share)} of the exported box${classes ? '' : `, ${pct(stats.nonzero_share)} of those above 0`}`}</dd>
      ${empty || classes ? '' : `<dt>Min, mean, max</dt><dd>${fmt(stats.min)} · ${fmt(stats.mean)} · ${fmt(stats.max)} ${esc(band.unit || '')}</dd>`}
      <dt>Receipt</dt><dd>${receipt(band.call_id)}</dd>
    </dl>
    ${empty || classes ? '' : histogram(stats)}
    ${inZone}`;
}

function hazardRows(c) {
  const residents = num(c, 'residents_2025')?.value;
  return HAZARD_ORDER.map((id) => {
    const people = num(c, `${id}.residents`);
    const built = num(c, `${id}.built_m2`);
    const note = c.hazard_notes[id] || {};
    const share = people && residents ? people.value / residents : 0;
    const zone = bandOf(c, `${id}:in_zone`);
    const recount = zone && zone.area === 'boundary' && zone.residents_in_zone_recount !== undefined
      ? `<span class="own" title="Residents band times the zone band of our own grid export, summed. Should equal check_city.">grid recount ${fmt(zone.residents_in_zone_recount, 0)}</span>` : '';
    return `
      <button class="hazard${id === state.layerId ? ' on' : ''}" data-layer="${id}">
        <span class="hz-name">${esc(LAYERS[id].label)}
          ${note.meets_threshold ? '<b class="pill ok">passes the lock</b>' : '<b class="pill">under the threshold</b>'}
          ${note.comparison && note.comparison !== 'yes' ? `<b class="pill warn">compared: ${esc(note.comparison)}</b>` : ''}
        </span>
        <span class="bar"><i style="width:${Math.min(100, share * 100)}%"></i></span>
        <span class="hz-num"><b>${people ? fmt(people.value, 0) : 'no data'}</b> residents in the zone · ${pct(share)} <span class="own">our division</span></span>
        <span class="hz-sub">${built ? `${fmt(built.value / 1e6, 2)} km² built surface in the zone` : ''} ${recount}</span>
        ${note.reason ? `<span class="hz-note">${esc(note.reason)}</span>` : ''}
      </button>`;
  }).join('');
}

function renderCity() {
  const c = city();
  if (!c) return;
  const b = buildingsOf(c);
  const neither = b ? b.count - b.with_height_or_floors : 0;
  const part = (n) => (b ? (n / b.count) * 100 : 0);
  $('#city').innerHTML = `
    <h2>${esc(c.name)} <small>${esc(c.country)}</small></h2>
    <div class="kpis">
      <div><b>${fmt(num(c, 'residents_2025')?.value, 0)}</b><span>residents 2025</span></div>
      <div><b>${fmt(num(c, 'boundary.area_km2')?.value, 0)} km²</b><span>boundary from find_place</span></div>
      <div><b>${fmt(num(c, 'hazards_passing')?.value, 0)}</b><span>hazards pass the lock (2 needed)</span></div>
      <div><b>${fmt(num(c, 'green_ha')?.value, 0)} ha</b><span>green land today</span></div>
    </div>
    <p class="hint">check_city ${receipt(c.check_city.call_id)} · find_place ${receipt(num(c, 'boundary.area_km2')?.call_id)}</p>
    <h3>Residents in each worst-case zone today</h3>
    <div class="hazards">${hazardRows(c)}</div>
    <h3>Buildings: what the height fields cover</h3>
    ${b ? `
      <div class="stack">
        <i style="width:${part(b.with_height_m)}%;background:rgb(${HEIGHT_SOURCE.height.color})"></i>
        <i style="width:${part(b.with_height_or_floors - b.with_height_m)}%;background:rgb(${HEIGHT_SOURCE.floors.color})"></i>
        <i style="width:${part(neither)}%;background:rgb(${HEIGHT_SOURCE.none.color})"></i>
      </div>
      <dl>
        <dt>${b.area === 'boundary' ? 'Whole city' : 'Sample'}</dt><dd>${fmt(b.count, 0)} buildings in ${b.area === 'boundary' ? `the boundary, ${b.parts.length} export${b.parts.length > 1 ? 's' : ''}` : `a ${esc(b.area)} around the centre`} ${b.parts.map((part) => receipt(part.call_id)).join(' ')}</dd>
        <dt>With a height</dt><dd>${fmt(b.with_height_m, 0)} · ${pct(b.with_height_m / b.count)}</dd>
        <dt>Floor count only</dt><dd>${fmt(b.with_height_or_floors - b.with_height_m, 0)} · ${pct((b.with_height_or_floors - b.with_height_m) / b.count)}</dd>
        <dt>Neither</dt><dd>${fmt(neither, 0)} · ${pct(neither / b.count)}</dd>
      </dl>
      <p class="hint"><span class="own">counted by us in the exported file</span> Drawn height: the height where it exists, else floors times ${METRES_PER_FLOOR} m (our assumption), else a ${PLACEHOLDER_HEIGHT} m slab.</p>` : '<p class="hint">No buildings exported.</p>'}
    ${infraBlock(c)}
  `;
}

function renderDetail() {
  const box = $('#detail');
  const parts = [];
  if (state.building) {
    const { height, source } = buildingHeight(state.building);
    const rows = Object.entries(state.building).filter(([key]) => key !== 'c' && !key.startsWith('s_'))
      .map(([key, value]) => `<dt>${esc(key)}</dt><dd>${esc(typeof value === 'number' ? fmt(value) : value)}</dd>`).join('');
    parts.push(`<h3>Selected building</h3><dl>${rows}<dt>Drawn at</dt><dd>${fmt(height)} m · ${esc(HEIGHT_SOURCE[source].label.toLowerCase())}</dd></dl>`);
  }
  if (state.replay.on && state.replay.pick && state.replay.loaded) {
    parts.push(pickHtml(state.replay.loaded.replay, state.replay.pick.layerId, state.replay.pick.object, state.replay.state));
  }
  if (state.energyPick) parts.push(energyPickHtml(state.energyPick));
  if (state.styleCell) parts.push(styleCellHtml(state.styleCell));
  if (state.find) parts.push(findHtml(state.find));
  if (state.feature) {
    const rows = Object.entries(state.feature.props).filter(([key]) => key !== 'r')
      .map(([key, value]) => `<dt>${esc(key)}</dt><dd>${esc(typeof value === 'number' && !key.includes('year') ? fmt(value) : value)}</dd>`).join('');
    parts.push(`<h3>Selected: ${esc(state.feature.spec.label.toLowerCase())}</h3><dl>${rows || '<dt>Fields</dt><dd class="muted">none filled in</dd>'}</dl>`);
  }
  if (state.inspect) {
    const { lng, lat, rows } = state.inspect;
    parts.push(`<h3>Clicked cell <small>${lat.toFixed(5)}, ${lng.toFixed(5)}</small></h3>${rows
      ? `<dl class="cells">${rows.map(({ band, value }) => `<dt>${esc(band.name)}</dt><dd>${value === null ? '<span class="muted">no data</span>' : `${fmt(value)} <span class="muted">${esc(band.unit || '')}</span>`}</dd>`).join('')}</dl>`
      : '<p class="hint">Loading the bands…</p>'}`);
  }
  box.innerHTML = parts.join('') || '<p class="hint">Click a building or an infrastructure feature for its fields, or anywhere on the map for the value of every layer in that cell.</p>';
}

function renderCompare() {
  const cities = state.cities;
  const head = `<tr><th></th>${cities.map((c) => `<th><button class="link" data-view="${c.id}">${esc(c.name)}</button><small>${esc(c.country)}</small></th>`).join('')}</tr>`;
  const row = (label, cell, cls = '') => `<tr class="${cls}"><th>${label}</th>${cities.map((c) => `<td>${cell(c)}</td>`).join('')}</tr>`;
  const section = (title) => `<tr class="section"><th colspan="${cities.length + 1}">${esc(title)}</th></tr>`;
  const hazard = (id) => row(esc(LAYERS[id].label) + `<small>${esc(LAYERS[id].worst)}</small>`, (c) => {
    const people = num(c, `${id}.residents`);
    const share = people ? people.value / num(c, 'residents_2025').value : 0;
    const note = c.hazard_notes[id] || {};
    return `<span class="bar${note.meets_threshold ? ' ok' : ''}"><i style="width:${Math.min(100, share * 100)}%"></i></span>
      <b>${people ? fmt(people.value, 0) : 'no data'}</b> · ${pct(share)}
      ${note.meets_threshold ? '<b class="pill ok">passes</b>' : ''}
      ${note.comparison && note.comparison !== 'yes' ? `<b class="pill warn">${esc(note.comparison)}</b>` : ''}
      ${note.reason ? `<small class="warn-text">${esc(note.reason)}</small>` : ''}`;
  });
  const b = (c) => c.buildings;
  $('#compare').innerHTML = `
    <div class="compare-inner">
      <h2>What the toolkit has for each candidate city</h2>
      <p class="hint">Every number in the first two blocks is a <code>check_city</code> or <code>find_place</code> answer; its receipt is in the first row. Percentages are our division of two such numbers. The team's city is Seattle; the columns are in alphabetical order.</p>
      <table>
        ${head}
        ${section('The city')}
        ${row('Receipt of check_city', (c) => receipt(c.check_city.call_id))}
        ${row('Residents 2025', (c) => `<b>${fmt(num(c, 'residents_2025')?.value, 0)}</b>`)}
        ${row('Boundary<small>as find_place returns it</small>', (c) => `${fmt(num(c, 'boundary.area_km2')?.value, 0)} km²`)}
        ${row('Hazards that pass the lock<small>as check_city counts them; at least 2 needed</small>', (c) => `<b>${fmt(num(c, 'hazards_passing')?.value, 0)}</b>`)}
        ${row('Green land today', (c) => `${fmt(num(c, 'green_ha')?.value, 0)} ha`)}
        ${row('Carbon in plants today', (c) => `${fmt(num(c, 'biomass_carbon_t')?.value, 0)} t`)}
        ${section('Residents in each worst-case zone today (bar: share of the city)')}
        ${HAZARD_ORDER.map(hazard).join('')}
        ${section('Buildings for the 3D view (our count in a 2 km sample around the centre)')}
        ${row('Buildings in the sample', (c) => (b(c) ? `${fmt(b(c).count, 0)} ${receipt(b(c).call_id)}` : 'not exported'))}
        ${row('With a height', (c) => (b(c) ? `<span class="bar ok"><i style="width:${(b(c).with_height_m / b(c).count) * 100}%"></i></span><b>${pct(b(c).with_height_m / b(c).count)}</b>` : ''))}
        ${row('With a height or a floor count', (c) => (b(c) ? `<span class="bar"><i style="width:${(b(c).with_height_or_floors / b(c).count) * 100}%"></i></span><b>${pct(b(c).with_height_or_floors / b(c).count)}</b>` : ''))}
        ${row('Whole-city buildings<small>one export over the boundary, in parts above 150,000</small>', (c) => (c.buildings_city ? `<b>${fmt(c.buildings_city.count, 0)}</b> · ${pct(c.buildings_city.with_height_m / c.buildings_city.count)} with a height ${receipt(c.buildings_city.call_id)}` : '<span class="muted">not exported</span>'))}
        ${section('Infrastructure inside the boundary (our count in the exported files)')}
        ${FEATURES.map((spec) => row(esc(spec.label), (c) => {
          const info = c.features?.[spec.id];
          if (!info) return '<span class="muted">not exported</span>';
          const extra = spec.id === 'power_plants' ? ` · ${fmt(info.capacity_mw)} MW` : spec.id === 'power_lines' ? ` · ${fmt(info.km, 0)} km · ${pct(info.count ? info.with_voltage / info.count : 0)} with a voltage` : info.km !== undefined ? ` · ${fmt(info.km, 0)} km` : '';
          return `<b>${fmt(info.count, 0)}</b>${extra} ${receipt(info.call_id)}`;
        })).join('')}
        ${section('Satellite')}
        ${row('Sentinel-2 scene<small>least cloudy since 2025-01-01, from find_scenes</small>', (c) => (c.scene ? `${esc(c.scene.date)} ${receipt(c.scene.call_id)}` : '<span class="muted">not fetched</span>'))}
        ${row('Our own model on its tile<small>land class per 10 m cell; not PangeAI data</small>', (c) => (c.model ? `${c.model.years.length} scenes, ${esc(c.model.years[0].year)} to ${esc(c.model.years.at(-1).year)} · accuracy ${c.model.years.map((y) => fmt(y.accuracy, 2)).join(', ')} <span class="own">our backtest</span>` : '<span class="muted">no tile</span>'))}
        ${section('Raster layers exported at 100 m')}
        ${row('Bands on disk', (c) => `${c.bands.length}, over ${c.bands[0]?.area === 'boundary' ? 'the boundary' : `a ${esc(c.bands[0]?.area || '')} around the city`}`)}
        ${row('Bands without any data', (c) => {
          const empty = [...new Set(c.bands.filter((band) => !band.stats.valid_cells).map((band) => band.layer))];
          return empty.length ? `<span class="warn-text">${empty.map(esc).join(', ')}</span>` : 'none';
        })}
        ${row('Highest solar yield in the grid', (c) => `${fmt(bandOf(c, 'solar_pvout')?.stats.max)} kWh per kWp a day`)}
        ${row('Mean wind speed at 100 m', (c) => `${fmt(bandOf(c, 'wind_speed_100m')?.stats.mean)} m/s`)}
      </table>
      <p class="hint">Grid figures in the last block are statistics of our export, computed by <code>tools/build_twin_data.py</code>. Open a city to see the layers on the map.</p>
    </div>`;
}

function render() {
  const comparing = state.view === 'compare';
  renderTabs();
  $('#compare').hidden = !comparing;
  $('#workspace').classList.toggle('behind', comparing);
  if (comparing) {
    renderCompare();
    return;
  }
  renderOverlays();
  renderLayers();
  renderCity();
  renderDetail();
  renderMap();
}

// ---------------------------------------------------------------- events

function selectLayer(layerId) {
  const c = city();
  if (c && !modesOf(c, layerId).length) return;
  state.layerId = layerId;
  state.mode = c ? modesOf(c, layerId)[0] : 'value';
  render();
}

document.addEventListener('keydown', (event) => {
  if (event.key.toLowerCase() !== 'b' || event.metaKey || event.ctrlKey || /INPUT|SELECT|TEXTAREA/.test(event.target.tagName)) return;
  setPlan(state.plan === 'plan' ? 'today' : 'plan');
});

document.addEventListener('click', (event) => {
  const planButton = event.target.closest('[data-plan]');
  if (planButton) return setPlan(planButton.dataset.plan);
  const simButton = event.target.closest('[data-sim-step],[data-sim-side],[data-sim-run],[data-sim-play]');
  if (simButton && state.sim) {
    const data = simButton.dataset;
    if ('simPlay' in data) return toggleSim();
    stopSim();
    if (data.simStep) state.sim.step = Number(data.simStep);
    if (data.simSide) state.sim.side = data.simSide;
    if (data.simRun) {
      state.sim.run = Number(data.simRun);
      state.sim.time = 0;
      state.simLoaded = null;
    }
    renderSimControl();
    renderCity();
    renderMap();
    return;
  }
  const target = event.target.closest('[data-view],[data-layer],[data-mode],[data-copy],[data-fly],[data-model-year]');
  if (!target) return;
  if (target.dataset.copy) {
    navigator.clipboard?.writeText(target.dataset.copy);
    target.classList.add('copied');
    setTimeout(() => target.classList.remove('copied'), 800);
    event.stopPropagation();
    return;
  }
  if (target.dataset.modelYear) {
    state.modelYear = target.dataset.modelYear;
    renderOverlays();
    renderMap();
    return;
  }
  if (target.dataset.view) {
    hidePlanExplanation($('#plan-why'));
    state.view = target.dataset.view;
    state.style = shownStyle(state.view);
    state.building = null;
    state.find = null;
    state.styleCell = null;
    state.energyPick = null;
    stopPath();
    stopSim();
    state.sim = null;
    state.simLoaded = null;
    state.feature = null;
    state.inspect = null;
    state.buildingSet = defaultSet(city());
    stopReplay();
    Object.assign(state.replay, { on: false, hour: 0, pick: null });
    render();
    const c = city();
    if (c) {
      map.resize();
      flyTo(c, false);
    }
  } else if (target.dataset.layer) {
    selectLayer(target.dataset.layer);
  } else if (target.dataset.mode) {
    state.mode = target.dataset.mode;
    render();
  } else if (target.dataset.fly === 'path') {
    flyPath();
  } else if (target.dataset.fly) {
    stopPath();
    flyTo(city(), target.dataset.fly === 'city');
  }
});

$('#opacity').addEventListener('input', (event) => {
  state.opacity = Number(event.target.value);
  renderMap();
});
$('#show-raster').addEventListener('change', (event) => {
  state.showRaster = event.target.checked;
  renderMap();
});
$('#show-buildings').addEventListener('change', (event) => {
  state.showBuildings = event.target.checked;
  renderMap();
});
$('#building-set').addEventListener('change', (event) => {
  state.buildingSet = event.target.value;
  state.building = null;
  renderCity();
  renderMap();
});
$('#overlays').addEventListener('change', (event) => {
  const { feature } = event.target.dataset;
  if (event.target.id === 'sim-set') return chooseSim(event.target.value);
  if (event.target.id === 'sim-case') {
    state.sim.caseIndex = Number(event.target.value);
    renderCity();
    renderMap();
    return;
  }
  if (event.target.id === 'sim-time') return;
  if (event.target.id === 'style-set') {
    hidePlanExplanation($('#plan-why'));
    state.style = event.target.value || null;
    state.styleCell = null;
    renderOverlays();
    renderDetail();
    renderCity();
    renderMap();
    return;
  }
  if (feature) state.features[feature] = event.target.checked;
  else if ('energy' in event.target.dataset) {
    state.showEnergy = event.target.checked;
    state.energyPick = null;
    renderOverlays();
  } else if ('replay' in event.target.dataset) {
    stopReplay();
    state.replay.on = event.target.checked;
    state.replay.pick = null;
    const box = city()?.replay?.bounds;
    if (state.replay.on && box) map.fitBounds([[box[0], box[1]], [box[2], box[3]]], { padding: { top: 30, left: 30, right: 30, bottom: 290 }, pitch: 35, bearing: 0, duration: 900 });
    renderDetail();
  } else if ('model' in event.target.dataset) {
    state.showModel = event.target.checked;
    const tile = city()?.model?.bbox;
    if (state.showModel && tile) map.fitBounds([[tile[0], tile[1]], [tile[2], tile[3]]], { padding: 60, pitch: 0, bearing: 0, duration: 900 });
    renderOverlays();
  } else state.showScene = event.target.checked;
  renderMap();
});
$('#building-color').addEventListener('change', (event) => {
  state.buildingColor = event.target.value;
  renderMap();
});

// ---------------------------------------------------------------- start

/**
 * Time to draw one frame with what is on the map now: the camera turns 2 degrees,
 * the map draws at once and one pixel is read back so the GPU has to finish.
 * Works in a background tab, where the browser pauses its own frame clock.
 */
function measure(frames = 60) {
  const { gl } = map.painter.context;
  const bearing = map.getBearing();
  const pixel = new Uint8Array(4);
  const times = [];
  for (let i = 0; i < frames + 5; i += 1) {
    map.setBearing(bearing + i * 2);
    const start = performance.now();
    map.redraw();
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    if (i >= 5) times.push(performance.now() - start); // the first frames build buffers
  }
  map.setBearing(bearing);
  times.sort((a, b) => a - b);
  const median = times[Math.floor(times.length / 2)];
  return {
    frames,
    median_ms: Number(median.toFixed(2)),
    worst_ms: Number(times[times.length - 1].toFixed(2)),
    frames_per_second: Math.round(1000 / median),
    canvas: [map.getCanvas().width, map.getCanvas().height],
  };
}

// ---------------------------------------------------------------- film

// Film mode lives in filmscene.js. It borrows the map, the state and the loaders; a shot without
// "look": "film" is drawn by renderMap, exactly as the explorer shows it.
const film = createFilm({
  map: () => map,
  overlay: () => overlay,
  state,
  DATA,
  city,
  bandOf,
  classBandsOf,
  loadBand,
  buildingsOf,
  loadBuildings,
  loadFeatures,
  async renderExplorer(shot) {
    const { features, ...rest } = shot.show || {};
    Object.assign(state, rest, { view: shot.city });
    Object.assign(state.features, features);
    // Base-map names fade and move between frames; a shot shows them only when it asks to.
    for (const layer of map.getStyle().layers) {
      if (layer.type === 'symbol') map.setLayoutProperty(layer.id, 'visibility', shot.labels ? 'visible' : 'none');
    }
    await renderMap();
    return state.deckLayers || [];
  },
  /** A shot with cues (a camera path) or a replay: what is switched on follows the frame. */
  async explorerFrame(shot, frame) {
    let changed = Boolean(shot.cues) && applyCues(shot, frame.time);
    if (shot.replay) {
      Object.assign(state.replay, { on: true, hour: frame.replay });
      changed = true;
    }
    if (!changed) return null;
    await renderMap();
    return state.deckLayers || [];
  },
});

async function start() {
  const reply = await fetch(`${DATA}cities.json`);
  if (!reply.ok) {
    $('#compare').innerHTML = '<div class="compare-inner"><h2>No data yet</h2><p>Run <code>make twin-data</code> in the repo root, then reload.</p></div>';
    return;
  }
  const data = await reply.json();
  state.cities = data.cities;
  state.backtest = data.model_backtest;
  map = new MapLibreMap({
    container: 'map',
    style: BASEMAP,
    center: [0, 30],
    zoom: 1.5,
    maxPitch: 75,
    attributionControl: { compact: true },
    // A film frame must not depend on the clock (no fades) and gets smooth building edges.
    ...(FILM ? { fadeDuration: 0, canvasContextAttributes: { antialias: true } } : {}),
  });
  if (!FILM) map.addControl(new NavigationControl({ visualizePitch: true }), 'bottom-right');
  await map.once('load');
  // The explorer draws the toolkit's buildings; hide the base map's own.
  for (const layer of map.getStyle().layers) {
    if (layer['source-layer'] === 'building') map.setLayoutProperty(layer.id, 'visibility', 'none');
  }
  overlay = new MapLibreOverlay({ interleaved: true, layers: [] });
  map.addControl(overlay);
  map.on('mousemove', onHover);
  map.on('mouseout', () => { $('#hover').hidden = true; });
  map.on('click', onClick);
  for (const type of ['mousedown', 'wheel', 'touchstart']) map.on(type, stopPath);
  window.explorer = { state, map, overlay, measure, render, film, flyPath, stopPath }; // for checks from the browser console, and for twin/render.mjs
  window.explorer.replay = replayApi;
  if (FILM) return;
  if (state.cities.some((c) => c.id === HOME)) state.view = HOME;
  if (!FILM) state.style = shownStyle(state.view);
  // A deep link, e.g. from the autocity page: ?city=<id>&style=<style>&view=plan|today
  const query = new URLSearchParams(window.location.search);
  const linked = state.cities.find((c) => c.id === query.get('city'));
  if (linked) {
    state.view = linked.id;
    state.style = shownStyle(state.view);
    if ((linked.styles || []).some((s) => s.id === query.get('style'))) state.style = query.get('style');
    if (['plan', 'today'].includes(query.get('view'))) state.plan = query.get('view');
  }
  state.buildingSet = defaultSet(city());
  render();
  if (city()) {
    map.resize();
    flyTo(city(), false);
  }
  // A repeatable pitch stop. The actual click still works anywhere, including unchanged ground.
  if (city()?.id === 'seattle' && state.style === 'compact_sponge' && query.has('cell')) {
    const { data, index } = await loadPlanEvidence();
    const cell = index.get(query.get('cell'));
    if (cell) {
      map.stop();
      map.jumpTo({ center: cellCentre(data, cell), zoom: 15.8, pitch: 0, bearing: 0 });
    }
  }
}

start();
