// The film look of the twin (`?film`, shots with "look": "film"): its own base-map colours, its own
// layers, a hazard that changes from frame to frame, and a text block that names what is on screen.
// twin/render.mjs drives it through window.explorer.film; the explorer's own drawing stays in main.js.
//
// Rule for everything drawn here: a number on screen is a toolkit number with its receipt, and
// whatever the data does not give (the order and timing of a reveal, a drawn height) is labelled.

import { AmbientLight, DirectionalLight, LightingEffect } from '@deck.gl/core';
import { BitmapLayer, GeoJsonLayer } from '@deck.gl/layers';
import { LAYERS } from './catalogue.js';
import './film.css';
import {
  REVEALS,
  arrivalAtOnce,
  arrivalByClass,
  arrivalByOrder,
  depthStrength,
  mixColor,
  stagedDepth,
  strengthPixels,
  zoneStrength,
} from './hazardfilm.js';
import { buildingHeight, dominantClass, pixelIndex } from './raster.js';

// ---------------------------------------------------------------- the look

export const LOOK = {
  ground: '#0a0f17',
  sea: '#0c2238',
  river: '#12314f',
  green: '#0d1c18',
  // Buildings: a pale model colour, slightly warmer the taller the building is drawn.
  buildingLow: [158, 170, 192],
  buildingHigh: [246, 240, 226],
  buildingFullHeight: 90,
  road: [255, 186, 112],
  roadRanks: [{ width: 1.9, alpha: 235 }, { width: 1.1, alpha: 150 }, { width: 0.6, alpha: 70 }, { width: 0, alpha: 0 }],
  rail: [150, 205, 255],
  power: [255, 226, 92],
};

// Pictures and lines on the ground all lie at height 0. Drawn in order without the depth test, they
// cannot flicker against each other; buildings come after them and keep theirs.
const FLAT = { depthCompare: 'always', depthWriteEnabled: false };

const fmt0 = (value) => Math.round(value).toLocaleString('en-US');
const esc = (text) => String(text ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

/** The base map in the film's colours: dark ground, a sea with a colour of its own, no roads or names of its own. */
function styleBaseMap(map, shot) {
  const layers = map.getStyle().layers;
  const paint = (id, key, value) => { if (map.getLayer(id)) map.setPaintProperty(id, key, value); };
  const show = (id, on) => map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
  paint('background', 'background-color', LOOK.ground);
  paint('water', 'fill-color', LOOK.sea);
  paint('waterway', 'line-color', LOOK.river);
  for (const layer of layers) {
    const source = layer['source-layer'];
    if (layer.type === 'symbol') show(layer.id, Boolean(shot.labels));
    else if (source === 'landuse' || source === 'landcover') {
      // Parks and woods keep a faint green; the grey residential fill would lie over the satellite picture.
      if (/park|wood/.test(layer.id)) paint(layer.id, 'fill-color', LOOK.green);
      else show(layer.id, false);
    } else if (source === 'transportation' || source === 'aeroway' || source === 'boundary' || source === 'building') show(layer.id, false);
  }
  // The sea goes above everything drawn on the ground, so a hazard grid or the satellite picture
  // never spills over the coastline: both are drawn just below it.
  const above = layers.find((layer) => layer.type === 'symbol');
  if (map.getLayer('water')) map.moveLayer('water', above?.id);
  if (map.getLayer('waterway')) map.moveLayer('waterway', above?.id);
  map.setSky({
    'sky-color': LOOK.ground,
    'horizon-color': '#1a2c44',
    'fog-color': LOOK.ground,
    'fog-ground-blend': 0.55,
    'horizon-fog-blend': 0.9,
    'sky-horizon-blend': 0.7,
    'atmosphere-blend': 0,
  });
}

const lighting = () => new LightingEffect({
  ambient: new AmbientLight({ color: [200, 215, 255], intensity: 0.85 }),
  // A low, warm light from the south-west and a weak cool one from the other side, so roofs and
  // walls differ and no face goes black.
  key: new DirectionalLight({ color: [255, 236, 208], intensity: 1.7, direction: [-1.6, 2.4, -2.2] }),
  fill: new DirectionalLight({ color: [150, 185, 255], intensity: 0.6, direction: [2, -1.5, -1] }),
});

// ---------------------------------------------------------------- the hazard of a shot

/**
 * Loads what a hazard needs and answers a function `at(amount)` that gives the strength per cell
 * (0..1) of the hazard at that amount, plus the grid it lives on.
 */
async function loadHazard(ctx, c, layerId) {
  const spec = REVEALS[layerId];
  if (!spec) throw new Error(`no film reveal for hazard: ${layerId}`);
  const zoneBand = ctx.bandOf(c, spec.zone || `${layerId}:in_zone`) || ctx.bandOf(c, layerId);
  if (!zoneBand) throw new Error(`${c.id} has no band for ${layerId}`);
  const base = { spec, layer: LAYERS[layerId], band: zoneBand, reveal: spec.reveal };
  if (spec.reveal === 'stages') {
    // Stages that were not exported for this city are left out; the worst case alone still rises from 0.
    const bands = spec.stages.map((name) => ctx.bandOf(c, name)).filter(Boolean);
    const labels = spec.stages.map((name, i) => (ctx.bandOf(c, name) ? spec.stageLabels[i] : null)).filter(Boolean);
    const data = await Promise.all(bands.map(ctx.loadBand));
    const depth = new Float32Array(data[0].length);
    const strength = new Float32Array(data[0].length);
    return {
      ...base, band: bands.at(-1), stageLabels: labels, receipts: bands.map((band) => band.call_id),
      at: (amount) => depthStrength(stagedDepth(data, amount, depth), spec.fullDepth, strength),
    };
  }
  const zone = await ctx.loadBand(zoneBand);
  let arrival;
  let reveal = spec.reveal;
  const orderBand = spec.reveal === 'order' && ctx.bandOf(c, spec.order);
  const classBands = spec.reveal === 'classes' ? ctx.classBandsOf(c, layerId) : [];
  if (orderBand) arrival = arrivalByOrder(zone, await ctx.loadBand(orderBand));
  else if (classBands.length) arrival = arrivalByClass(zone, dominantClass(await Promise.all(classBands.map(ctx.loadBand))));
  else {
    arrival = arrivalAtOnce(zone);
    reveal = 'fade';
  }
  const strength = new Float32Array(zone.length);
  const soft = reveal === 'fade' ? 1 : reveal === 'classes' ? 0.18 : 0.06;
  return {
    ...base, reveal, receipts: [zoneBand.call_id, orderBand?.call_id].filter(Boolean),
    at: (amount) => zoneStrength(zone, arrival, amount, soft, strength),
  };
}

/** The hazard grid as a picture, three times the grid's size and smoothed, so 100 m cells have soft edges. */
function hazardCanvas(hazard, strength, scratch) {
  const { band, spec } = hazard;
  const small = scratch.small;
  small.width = band.width;
  small.height = band.height;
  const pixels = strengthPixels(strength, spec.color, { minAlpha: 55, maxAlpha: 175 });
  small.getContext('2d').putImageData(new ImageData(pixels, band.width, band.height), 0, 0);
  const big = document.createElement('canvas');
  big.width = band.width * 3;
  big.height = band.height * 3;
  const pen = big.getContext('2d');
  pen.imageSmoothingEnabled = true;
  pen.imageSmoothingQuality = 'high';
  pen.drawImage(small, 0, 0, big.width, big.height);
  return big;
}

// ---------------------------------------------------------------- the text block

function hudHtml(c, shot, hazard, set) {
  const hud = shot.hud || {};
  // Where most buildings carry no height in the data, the drawn height is ours: say so in the frame.
  const massing = set && set.with_height_m < set.count * 0.9
    ? '<div class="hud-massing">Building heights: approximate massing, not measured.</div>' : '';
  const place = `<div class="hud-place">${esc(c.name)} <span>${esc(c.country)}</span></div>`;
  if (!hazard) {
    const residents = c.numbers.residents_2025;
    return `${place}
      <div class="hud-title">${esc(hud.title || 'Today’s city')}</div>
      ${residents ? `<div class="hud-number"><b>${fmt0(residents.value)}</b> residents</div>
      <div class="hud-receipt">check_city · receipt ${esc(residents.call_id)}</div>` : ''}
      ${hud.note ? `<div class="hud-note">${esc(hud.note)}</div>` : ''}${massing}`;
  }
  const people = c.numbers[`${hazard.layer.id}.residents`];
  const stages = hazard.stageLabels?.length > 1
    ? `<div class="hud-stages">${hazard.stageLabels.map((label) => `<span>${esc(label)}</span>`).join('')}<i></i></div>` : '';
  return `${place}
    <div class="hud-title" style="color:rgb(${hazard.spec.color})">${esc(hud.title || hazard.layer.label)}</div>
    <div class="hud-sub">Worst case: ${esc(hazard.layer.worst)}</div>
    ${stages}
    ${people ? `<div class="hud-number"><b>${fmt0(people.value)}</b> residents in the zone today</div>
    <div class="hud-receipt">check_city · receipt ${esc(people.call_id)}</div>` : ''}
    <div class="hud-note">${esc(hud.note || hazard.spec.note)}</div>${massing}`;
}

// ---------------------------------------------------------------- the film

/**
 * `ctx` is what main.js lends: the map and overlay (as functions, they exist only after start),
 * the state, the data loaders, and `renderExplorer` for shots that keep the explorer's own look.
 */
export function createFilm(ctx) {
  let scene = null; // what the current shot has loaded
  let explorerShot = null; // the shot when it is drawn by the explorer, not in the film look
  let layers = [];
  let lastHazardKey = null;
  const scratch = { small: document.createElement('canvas') };

  const map = () => ctx.map();
  /** True when the base map has every tile of the view and every deck.gl layer has its data and pictures. */
  const settled = () => map().loaded() && map().areTilesLoaded() && layers.every((layer) => layer.isLoaded);

  /**
   * Draws until nothing is still loading, then once more, so the next screenshot shows a finished frame.
   * Answers how long that took and whether it gave up (a frame that gave up may show missing tiles).
   */
  async function drawSettled(timeoutMs = 20000) {
    const begin = performance.now();
    let complete = true;
    for (;;) {
      const drawn = new Promise((resolve) => { map().once('render', resolve); });
      map().triggerRepaint();
      await drawn;
      if (settled()) break;
      if (performance.now() - begin > timeoutMs) {
        complete = false;
        break;
      }
    }
    map().redraw();
    return { complete, waited_ms: Math.round(performance.now() - begin) };
  }

  function hud() {
    let box = document.querySelector('#film-hud');
    if (!box) {
      box = document.createElement('div');
      box.id = 'film-hud';
      document.querySelector('#stage').append(box);
    }
    return box;
  }

  /** The deck.gl layers of one frame. Only what the frame changes gets a new id or trigger. */
  function buildLayers(frame) {
    const { c, shot, buildings, hazard, sets, pixelOf } = scene;
    const show = shot.show || {};
    const out = [];
    const seaId = map().getLayer('water') ? 'water' : undefined;
    if (show.showScene !== false && c.scene && frame.scene > 0) {
      out.push(new BitmapLayer({ id: `film-scene-${c.id}`, image: ctx.DATA + c.scene.file, bounds: c.scene.bounds, opacity: frame.scene, beforeId: seaId, parameters: FLAT }));
    }
    let strength = null;
    if (hazard) {
      // The hazard is redrawn only when its amount moved; a held amount keeps the picture of the frame before.
      const key = frame.hazard.toFixed(5);
      if (key !== lastHazardKey) {
        scene.strength = hazard.at(frame.hazard);
        scene.hazardImage = frame.hazard > 0 ? hazardCanvas(hazard, scene.strength, scratch) : null;
        lastHazardKey = key;
      }
      strength = scene.strength;
      if (scene.hazardImage) {
        out.push(new BitmapLayer({
          id: `film-hazard-${c.id}-${hazard.layer.id}`,
          image: scene.hazardImage,
          bounds: hazard.band.bounds,
          textureParameters: { minFilter: 'linear', magFilter: 'linear' },
          beforeId: seaId,
          parameters: FLAT,
        }));
      }
    }
    const line = (id, data, color, width) => new GeoJsonLayer({
      id: `film-${id}-${c.id}`, data, stroked: true, filled: false, lineWidthUnits: 'pixels',
      getLineColor: color, getLineWidth: width, parameters: FLAT,
    });
    if (sets.roads) {
      out.push(line('roads', sets.roads,
        (f) => [...LOOK.road, LOOK.roadRanks[f.properties.r].alpha],
        (f) => LOOK.roadRanks[f.properties.r].width));
    }
    if (sets.railways) out.push(line('railways', sets.railways, (f) => [...LOOK.rail, f.properties.is_tunnel ? 70 : 190], 1.3));
    if (sets.power_lines) out.push(line('power_lines', sets.power_lines, [...LOOK.power, 200], 1.4));
    if (buildings) {
      // On a building the hazard's colour is paler than on the ground, so the two do not merge into one patch.
      const tint = hazard && (hazard.spec.tint || mixColor(hazard.spec.color, [255, 255, 255], 0.45));
      out.push(new GeoJsonLayer({
        id: `film-buildings-${c.id}-${ctx.buildingsOf(c).file}`,
        data: buildings,
        extruded: true,
        filled: true,
        stroked: false,
        getElevation: (f) => buildingHeight(f.properties).height,
        getFillColor: (f) => {
          const base = mixColor(LOOK.buildingLow, LOOK.buildingHigh, Math.min(1, buildingHeight(f.properties).height / LOOK.buildingFullHeight));
          if (!strength) return [...base, 255];
          const cell = pixelOf.get(f);
          const s = cell >= 0 ? strength[cell] : 0;
          return s > 0 ? [...mixColor(base, tint, 0.25 + 0.6 * s), 255] : [...base, 255];
        },
        updateTriggers: { getFillColor: hazard ? lastHazardKey : 'plain' },
        material: { ambient: 0.42, diffuse: 0.7, shininess: 24, specularColor: [60, 60, 70] },
      }));
    }
    if (sets.substations) {
      out.push(new GeoJsonLayer({
        id: `film-substations-${c.id}`, data: sets.substations, pointType: 'circle', filled: true, stroked: true,
        pointRadiusUnits: 'pixels', getPointRadius: 3.5, getFillColor: [...LOOK.power, 240], getLineColor: [10, 15, 23, 255],
        lineWidthUnits: 'pixels', getLineWidth: 1, parameters: { depthCompare: 'always' },
      }));
    }
    return out;
  }

  function drawHud(frame) {
    const box = hud();
    const { hazard, shot } = scene;
    box.style.opacity = shot.hud === false ? 0 : frame.hud;
    const marker = box.querySelector('.hud-stages i');
    if (marker) marker.style.width = `${frame.hazard * 100}%`;
    // The count belongs to the worst case: it shows once the hazard has reached it, not while it rises.
    for (const row of box.querySelectorAll('.hud-number, .hud-receipt')) {
      row.style.opacity = hazard ? Math.min(1, Math.max(0, (frame.hazard - 0.92) / 0.08)) : 1;
    }
  }

  async function setupFilmLook(shot) {
    const c = ctx.state.cities.find((item) => item.id === shot.city);
    const show = shot.show || {};
    Object.assign(ctx.state, { view: shot.city, buildingSet: show.buildingSet || 'city' });
    styleBaseMap(map(), shot);
    ctx.overlay().setProps({ effects: [lighting()] });
    const wanted = { roads: true, railways: true, power_lines: false, substations: false, ...show.features };
    const kinds = Object.keys(wanted).filter((kind) => wanted[kind] && c.features?.[kind]?.count);
    const [buildings, hazard, ...loaded] = await Promise.all([
      show.showBuildings === false ? null : ctx.loadBuildings(c),
      shot.hazard ? loadHazard(ctx, c, shot.hazard.layer) : null,
      ...kinds.map((kind) => ctx.loadFeatures(c, kind)),
    ]);
    // Each building's cell in the hazard grid, found once: a frame then only looks numbers up.
    const pixelOf = new WeakMap();
    if (buildings && hazard) {
      for (const feature of buildings.features) pixelOf.set(feature, pixelIndex(hazard.band, ...feature.properties.c));
    }
    scene = { c, shot, buildings, hazard, pixelOf, sets: Object.fromEntries(kinds.map((kind, i) => [kind, loaded[i]])) };
    lastHazardKey = null;
    hud().innerHTML = hudHtml(c, shot, hazard, buildings ? ctx.buildingsOf(c) : null);
    return {
      hazard: hazard ? { layer: hazard.layer.id, reveal: hazard.reveal, receipts: hazard.receipts } : null,
      residents_receipt: c.numbers.residents_2025?.call_id,
    };
  }

  function drawFilmFrame(frame) {
    layers = buildLayers(frame);
    ctx.overlay().setProps({ layers });
    drawHud(frame);
  }

  return {
    /** Puts a shot on the map: the city, what is switched on, the first frame. Resolves when all of it is drawn. */
    async setup(shot, first) {
      if (!ctx.state.cities.some((c) => c.id === shot.city)) throw new Error(`no data for city: ${shot.city}`);
      document.querySelector('#compare').hidden = true;
      document.querySelector('#workspace').classList.remove('behind');
      document.documentElement.classList.toggle('film-look', shot.look === 'film');
      map().resize();
      map().jumpTo(first.camera);
      let info = {};
      if (shot.look === 'film') {
        info = await setupFilmLook(shot);
        drawFilmFrame(first);
      } else {
        scene = null;
        explorerShot = shot;
        layers = await ctx.renderExplorer(shot);
        layers = (await ctx.explorerFrame?.(shot, first)) || layers;
      }
      const { gl } = map().painter.context;
      const debug = gl.getExtension('WEBGL_debug_renderer_info');
      return {
        ...(await drawSettled(120000)),
        ...info,
        renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
        canvas: [map().getCanvas().width, map().getCanvas().height],
        buildings: ctx.buildingsOf(ctx.city())?.count ?? 0,
      };
    },
    /** Moves the camera, sets every track to the frame's value and draws the frame to the end. */
    async frame(frame) {
      map().jumpTo(frame.camera);
      if (scene) drawFilmFrame(frame);
      else layers = (await ctx.explorerFrame?.(explorerShot, frame)) || layers;
      return drawSettled();
    },
  };
}
