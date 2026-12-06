// Pure helpers that turn a city's toolkit grids into film shots: where the camera goes and which
// hazard plays. Nothing here knows a city by name; twin/storyboard.mjs feeds it the grids of the
// city it was asked for. Tested with `npm test`.

import { REVEALS } from './hazardfilm.js';
import { mercatorY } from './raster.js';

const finite = Number.isFinite;

/** Longitude and latitude of the centre of pixel (x, y) in a band whose grid is linear in Web Mercator. */
export function pixelCentre(band, x, y) {
  const [west, south, east, north] = band.bounds;
  const top = mercatorY(north);
  const merc = top - ((y + 0.5) / band.height) * (top - mercatorY(south));
  const lat = (Math.atan(Math.exp(merc)) * 360) / Math.PI - 90;
  return [west + ((x + 0.5) / band.width) * (east - west), lat];
}

/**
 * The place where a weight is densest: the centre of the `window` by `window` block of cells with
 * the largest sum. With residents times the zone share as weight, that is where most people of a
 * hazard zone live close together. Null when the weight is 0 everywhere.
 */
export function densest(band, weight, window = 9) {
  const { width, height } = band;
  // Summed-area table, so every block costs four lookups.
  const sums = new Float64Array((width + 1) * (height + 1));
  for (let y = 0; y < height; y += 1) {
    let row = 0;
    for (let x = 0; x < width; x += 1) {
      const value = weight[y * width + x];
      row += finite(value) ? value : 0;
      sums[(y + 1) * (width + 1) + x + 1] = sums[y * (width + 1) + x + 1] + row;
    }
  }
  const w = Math.min(window, width, height);
  let best = 0;
  let at = null;
  for (let y = 0; y + w <= height; y += 1) {
    for (let x = 0; x + w <= width; x += 1) {
      const sum = sums[(y + w) * (width + 1) + x + w] - sums[y * (width + 1) + x + w] - sums[(y + w) * (width + 1) + x] + sums[y * (width + 1) + x];
      if (sum > best) {
        best = sum;
        at = [x + (w - 1) / 2, y + (w - 1) / 2];
      }
    }
  }
  return at ? { centre: pixelCentre(band, at[0], at[1]), sum: best } : null;
}

/**
 * The box that holds the middle of a weight: between the `low` and `high` quantile of it along
 * each axis. For residents, the built-up city without its empty hills and water.
 */
export function coreBox(band, weight, low = 0.04, high = 0.96) {
  const { width, height } = band;
  const columns = new Float64Array(width);
  const rows = new Float64Array(height);
  let total = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const value = weight[y * width + x];
      if (!finite(value) || value <= 0) continue;
      columns[x] += value;
      rows[y] += value;
      total += value;
    }
  }
  const quantile = (sums, q) => {
    let run = 0;
    for (let i = 0; i < sums.length; i += 1) {
      run += sums[i];
      if (run > 0 && run >= q * total) return i;
    }
    return sums.length - 1;
  };
  const [west, north] = pixelCentre(band, quantile(columns, low), quantile(rows, low));
  const [east, south] = pixelCentre(band, quantile(columns, high), quantile(rows, high));
  return [west, south, east, north];
}

/** Zoom at which `metres` on the ground span `pixels` on screen at latitude `lat` (512-pixel tiles). */
export function zoomFor(metres, lat, pixels) {
  return Math.log2((78271.517 * Math.cos((lat * Math.PI) / 180) * pixels) / metres);
}

/** Width and height of a lon/lat box in metres. */
export function boxMetres([west, south, east, north]) {
  const lat = (south + north) / 2;
  return [(east - west) * 111320 * Math.cos((lat * Math.PI) / 180), (north - south) * 110540];
}

// Hazards of one family show the same kind of picture, so a film plays one of each: first the water
// (the only family whose worst case has real steps in the data), then the ground, then fire.
const FAMILIES = [['flood_river', 'flood_coast'], ['liquefaction', 'landslide'], ['wildfire']];

/**
 * The hazards a film of this city can play: per family the one with the most residents in its
 * zone, water first. Only hazards that pass the brief's lock, have a band on disk and a way to be
 * revealed. `only` (a list of hazard ids) overrides the choice and its order. Quake shaking is
 * left to liquefaction (the brief counts the two once) and heat is one value for the whole city.
 */
export function filmHazards(city, only) {
  const has = (name) => city.bands.some((band) => band.name === name && band.stats.valid_cells > 0);
  const playable = (id) => REVEALS[id] && (has(REVEALS[id].zone || `${id}:in_zone`) || has(id));
  const entry = (id) => ({ id, residents: city.numbers[`${id}.residents`]?.value ?? 0 });
  if (only?.length) return only.filter(playable).map(entry);
  return FAMILIES
    .map((family) => family.filter((id) => city.hazard_notes[id]?.meets_threshold && playable(id)).map(entry).sort((a, b) => b.residents - a.residents)[0])
    .filter(Boolean);
}

const round = (value, places) => Number(value.toFixed(places));
const key = (t, centre, zoom, pitch, bearing) => ({ t, center: [round(centre[0], 5), round(centre[1], 5)], zoom: round(zoom, 2), pitch, bearing });

/**
 * The shots of a city's film, as far as they need no design: the arrival over today's city, one
 * shot per hazard in which the worst case comes in, and the pull-back over the first hazard.
 * `places` holds what the grids gave: `core` (box of the built-up city), `centre` (where most
 * people live) and per hazard its `spot` (where most people of the zone live).
 */
export function buildShots(city, places, { seconds = 6, fps = 30, width = 1920, height = 1080, hazards = 2, bearing = -24 } = {}) {
  const base = { city: city.id, look: 'film', seconds, fps, width, height, labels: false };
  const [coreWidth, coreHeight] = boxMetres(places.core);
  const middle = [(places.core[0] + places.core[2]) / 2, (places.core[1] + places.core[3]) / 2];
  // Wide: the built-up city fills about three quarters of the frame.
  const wide = Math.min(zoomFor(coreWidth / 0.75, middle[1], width), zoomFor(coreHeight / 0.75, middle[1], height));
  const close = 14.4;
  const mid = (wide + close) / 2;
  const between = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const shots = [];

  shots.push({
    ...base,
    name: '01-arrival',
    note: 'Today’s city from above, on the Sentinel-2 scene, down to where most people live.',
    ease: 'inout',
    show: { showScene: true },
    keys: [
      key(0, middle, wide, 38, bearing),
      key(seconds * 0.55, between(middle, places.centre, 0.6), mid, 52, bearing + 22),
      key(seconds, places.centre, close - 0.5, 60, bearing + 42),
    ],
    tracks: { scene: [[0, 1], [seconds * 0.5, 1], [seconds, 0.45]], hud: [[0.3, 0], [1, 1]] },
  });

  const played = places.hazards.slice(0, hazards);
  played.forEach((hazard, i) => {
    const turn = bearing + 42 + i * 55;
    shots.push({
      ...base,
      name: `${String(i + 2).padStart(2, '0')}-${hazard.id.replace('_', '-')}`,
      note: `The Earth’s turn: ${hazard.id} comes in to the toolkit’s worst case where most people of its zone live.`,
      ease: 'inout',
      show: { showScene: true },
      hazard: { layer: hazard.id },
      keys: [
        key(0, between(places.centre, hazard.spot, 0.5), mid + 0.6, 50, turn),
        key(seconds * 0.5, hazard.spot, close, 58, turn + 24),
        key(seconds, hazard.spot, close + 0.35, 62, turn + 44),
      ],
      tracks: { hazard: [[seconds * 0.12, 0], [seconds * 0.82, 1]], scene: 0.3, hud: [[0.2, 0], [0.9, 1]] },
    });
  });

  if (played.length) {
    const first = played[0];
    shots.push({
      ...base,
      name: `${String(played.length + 2).padStart(2, '0')}-scale`,
      note: `Pull-back: the whole ${first.id} worst case over the whole city, before any design.`,
      ease: 'inout',
      show: { showScene: true },
      hazard: { layer: first.id },
      keys: [
        key(0, first.spot, close + 0.2, 60, bearing + 60),
        key(seconds * 0.5, between(first.spot, middle, 0.6), mid, 50, bearing + 30),
        key(seconds, middle, wide + 0.25, 40, bearing + 8),
      ],
      tracks: { hazard: 1, scene: 0.3, hud: 1 },
    });
  }
  return shots;
}
