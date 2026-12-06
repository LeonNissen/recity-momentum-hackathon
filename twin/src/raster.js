// Pure helpers for the raster bands. No DOM, no map: tested with `npm test`.

/** Web Mercator y of a latitude in degrees (unitless, only used for ratios). */
export function mercatorY(lat) {
  return Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
}

/** Pixel index of a lon/lat in a band whose grid is linear in Web Mercator, or -1 outside. */
export function pixelIndex(band, lon, lat) {
  const [west, south, east, north] = band.bounds;
  if (lon < west || lon >= east || lat <= south || lat > north) return -1;
  const x = Math.floor(((lon - west) / (east - west)) * band.width);
  const top = mercatorY(north);
  const y = Math.floor(((top - mercatorY(lat)) / (top - mercatorY(south))) * band.height);
  if (x < 0 || x >= band.width || y < 0 || y >= band.height) return -1;
  return y * band.width + x;
}

/** Value of a band at a lon/lat; null outside the grid or where the cell is empty. */
export function sampleBand(band, data, lon, lat) {
  const index = pixelIndex(band, lon, lat);
  if (index < 0) return null;
  const value = data[index];
  return Number.isFinite(value) ? value : null;
}

/** Colour on a ramp of [r, g, b] stops for t in 0..1. */
export function rampColor(stops, t) {
  const clamped = Math.min(1, Math.max(0, t));
  const position = clamped * (stops.length - 1);
  const low = Math.floor(position);
  const high = Math.min(stops.length - 1, low + 1);
  const mix = position - low;
  return [0, 1, 2].map((i) => Math.round(stops[low][i] + (stops[high][i] - stops[low][i]) * mix));
}

/** Value range a band is drawn on: shares on 0..1, everything else on its 2nd to 98th percentile. */
export function drawRange(band) {
  if (band.unit === 'share') return [0, 1];
  const stats = band.stats || {};
  if (stats.valid_cells === 0 || stats.min === undefined) return [0, 1];
  let low = stats.p02;
  let high = stats.p98;
  if (high <= low) {
    low = stats.min;
    high = stats.max;
  }
  if (high <= low) high = low + 1;
  return [low, high];
}

/**
 * RGBA pixels for one band. Empty cells are transparent; with hideZero, cells
 * holding exactly 0 are transparent too (a hazard that is not there).
 */
export function colorize(data, stops, [low, high], { hideZero = false, alpha = 255 } = {}) {
  const pixels = new Uint8ClampedArray(data.length * 4);
  for (let i = 0; i < data.length; i += 1) {
    const value = data[i];
    if (!Number.isFinite(value) || (hideZero && value === 0)) continue;
    const [r, g, b] = rampColor(stops, (value - low) / (high - low));
    pixels[i * 4] = r;
    pixels[i * 4 + 1] = g;
    pixels[i * 4 + 2] = b;
    pixels[i * 4 + 3] = alpha;
  }
  return pixels;
}

/** Per cell the index of the class with the largest share, -1 where no class has any. */
export function dominantClass(classBands) {
  const length = classBands[0].length;
  const out = new Int8Array(length).fill(-1);
  for (let i = 0; i < length; i += 1) {
    let best = 0;
    for (let c = 0; c < classBands.length; c += 1) {
      const value = classBands[c][i];
      if (Number.isFinite(value) && value > best) {
        best = value;
        out[i] = c;
      }
    }
  }
  return out;
}

/** RGBA pixels for a dominant-class grid and one colour per class. */
export function colorizeClasses(classes, colors, alpha = 255) {
  const pixels = new Uint8ClampedArray(classes.length * 4);
  for (let i = 0; i < classes.length; i += 1) {
    if (classes[i] < 0) continue;
    const [r, g, b] = colors[classes[i]];
    pixels[i * 4] = r;
    pixels[i * 4 + 1] = g;
    pixels[i * 4 + 2] = b;
    pixels[i * 4 + 3] = alpha;
  }
  return pixels;
}

/**
 * Height a building is drawn with and where it comes from. Floors times 3 m is
 * our assumption, not a toolkit number; 4 m is a placeholder so that a building
 * without any height still shows as a slab.
 */
export const METRES_PER_FLOOR = 3;
export const PLACEHOLDER_HEIGHT = 4;

export function buildingHeight(properties) {
  if (typeof properties.height_m === 'number') return { height: properties.height_m, source: 'height' };
  if (typeof properties.num_floors === 'number') {
    return { height: properties.num_floors * METRES_PER_FLOOR, source: 'floors' };
  }
  return { height: PLACEHOLDER_HEIGHT, source: 'none' };
}
