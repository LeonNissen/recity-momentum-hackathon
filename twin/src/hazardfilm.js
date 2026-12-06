// Pure helpers for a hazard that changes over a film shot. No DOM, no map: tested with `npm test`.
//
// The toolkit gives one picture per worst case, not a film. What moves on screen is therefore a way
// of revealing that picture, and each way is named here so the film can label it:
//
//   stages   real data at both ends of every step: the depth grids of several return periods
//            (10, 100, 500 years). The blend between two grids and the timing are our assumption.
//   order    the worst-case zone fills in the order of another toolkit band (lowest ground first).
//            The zone is the toolkit's; the order of filling is our assumption.
//   classes  the zone appears class by class, the most severe first. No time is implied.
//   fade     the zone fades in as one picture.
//
// `amount` runs from 0 (nothing shown) to 1 (the toolkit's worst case, exactly as exported).

const finite = Number.isFinite;

/**
 * How each hazard is revealed over a shot and what the film says about it (the four ways above).
 * `note` is printed on screen whenever the hazard moves: it names what is ours.
 */
export const REVEALS = {
  flood_river: {
    color: [34, 122, 240],
    tint: [120, 200, 255],
    reveal: 'stages',
    stages: ['flood_river_rp10', 'flood_river_rp100', 'flood_river'],
    stageLabels: ['10-year', '100-year', '500-year'],
    fullDepth: 3,
    note: 'Depth grids of the 10, 100 and 500-year flood. The blend between them is our animation.',
  },
  flood_coast: {
    color: [20, 170, 170],
    tint: [110, 235, 220],
    reveal: 'order',
    zone: 'flood_coast',
    order: 'elevation',
    note: 'The zone is the toolkit’s. Filling it from the lowest ground up is our animation.',
  },
  liquefaction: {
    color: [206, 120, 255],
    reveal: 'classes',
    note: 'Shown class by class, the most severe first. No time is implied.',
  },
  landslide: {
    color: [255, 158, 60],
    reveal: 'classes',
    note: 'Shown class by class, the most severe first. No time is implied.',
  },
  wildfire: { color: [255, 98, 60], reveal: 'fade', note: 'The zone as exported. No spread is simulated.' },
  quake_pga: { color: [255, 84, 84], reveal: 'fade', note: 'The zone as exported. No time is implied.' },
  hot_days: { color: [255, 120, 60], reveal: 'fade', note: 'One value per 28 km cell: the whole city is in or out.' },
};


/**
 * Depth per cell at `amount`, moving through the stage grids in order: 0 at amount 0, the first
 * grid at 1/n, the last (the worst case) at 1. Cells that are empty in a grid count as dry.
 */
export function stagedDepth(stages, amount, out = new Float32Array(stages[0].length)) {
  const n = stages.length;
  const position = Math.min(1, Math.max(0, amount)) * n;
  const upper = Math.min(n - 1, Math.floor(position));
  const mix = position >= n ? 1 : position - upper;
  const high = stages[upper];
  const low = upper === 0 ? null : stages[upper - 1];
  for (let i = 0; i < out.length; i += 1) {
    const b = finite(high[i]) ? high[i] : 0;
    const a = low && finite(low[i]) ? low[i] : 0;
    out[i] = a + (b - a) * mix;
  }
  return out;
}

/**
 * When each cell of a zone appears, 0..1, by the rank of `order` among the zone's cells: the cell
 * with the smallest order value comes first. NaN outside the zone. Ranks, not raw values, so the
 * zone fills at an even pace whatever the band's distribution.
 */
export function arrivalByOrder(zone, order) {
  const cells = [];
  for (let i = 0; i < zone.length; i += 1) {
    if (finite(zone[i]) && zone[i] > 0) cells.push(i);
  }
  cells.sort((a, b) => (finite(order[a]) ? order[a] : Infinity) - (finite(order[b]) ? order[b] : Infinity));
  const arrival = new Float32Array(zone.length).fill(NaN);
  const last = Math.max(1, cells.length - 1);
  cells.forEach((cell, rank) => {
    arrival[cell] = rank / last;
  });
  return arrival;
}

/**
 * When each cell of a zone appears, by its class: the most severe class of the zone at `first`,
 * the mildest class that still has zone cells at `last`. `classes` holds the dominant class per
 * cell (-1 for none), higher index meaning more severe.
 */
export function arrivalByClass(zone, classes, { first = 0.1, last = 0.85 } = {}) {
  let low = Infinity;
  let high = -Infinity;
  for (let i = 0; i < zone.length; i += 1) {
    if (finite(zone[i]) && zone[i] > 0 && classes[i] >= 0) {
      low = Math.min(low, classes[i]);
      high = Math.max(high, classes[i]);
    }
  }
  const arrival = new Float32Array(zone.length).fill(NaN);
  for (let i = 0; i < zone.length; i += 1) {
    if (!(finite(zone[i]) && zone[i] > 0)) continue;
    const cls = classes[i] >= 0 ? classes[i] : low;
    arrival[i] = high === low ? first : first + ((high - cls) / (high - low)) * (last - first);
  }
  return arrival;
}

/** A zone that fades in as one picture: every cell of it arrives at once. */
export function arrivalAtOnce(zone) {
  const arrival = new Float32Array(zone.length).fill(NaN);
  for (let i = 0; i < zone.length; i += 1) {
    if (finite(zone[i]) && zone[i] > 0) arrival[i] = 0;
  }
  return arrival;
}

/**
 * How strongly a cell shows at `amount`, 0..1: 0 before its arrival, 1 once `soft` has passed.
 * The soft edge keeps a cell from popping in between two frames.
 */
export function strengthAt(arrival, amount, soft = 0.08) {
  if (!finite(arrival)) return 0;
  if (soft <= 0) return amount >= arrival ? 1 : 0;
  // Scaled so that amount 0 shows nothing and amount 1 shows every cell in full.
  const t = (amount * (1 + soft) - arrival) / soft;
  return t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
}

/**
 * RGBA pixels of a hazard at one frame. `strength` is 0..1 per cell (how present the hazard is),
 * drawn in `color` with an alpha between `minAlpha` and `maxAlpha`; cells at 0 stay transparent.
 */
export function strengthPixels(strength, color, { minAlpha = 70, maxAlpha = 215 } = {}, out = new Uint8ClampedArray(strength.length * 4)) {
  for (let i = 0; i < strength.length; i += 1) {
    const s = strength[i];
    const at = i * 4;
    if (!(s > 0)) {
      out[at + 3] = 0;
      continue;
    }
    out[at] = color[0];
    out[at + 1] = color[1];
    out[at + 2] = color[2];
    out[at + 3] = Math.round(minAlpha + (maxAlpha - minAlpha) * Math.min(1, s));
  }
  return out;
}

/** Strength per cell for a staged depth: 0 when dry, rising to 1 at `fullDepth` metres. */
export function depthStrength(depth, fullDepth, out = new Float32Array(depth.length)) {
  for (let i = 0; i < depth.length; i += 1) {
    const d = depth[i];
    // A film of water under 5 cm is not drawn: the stage blend would otherwise wet a cell at once.
    out[i] = d > 0.05 ? Math.min(1, 0.25 + (0.75 * d) / fullDepth) : 0;
  }
  return out;
}

/** Strength per cell for a zone that arrives cell by cell, scaled by the cell's share in the zone. */
export function zoneStrength(zone, arrival, amount, soft, out = new Float32Array(zone.length)) {
  for (let i = 0; i < zone.length; i += 1) {
    const share = finite(zone[i]) ? zone[i] : 0;
    out[i] = share > 0 ? strengthAt(arrival[i], amount, soft) * (0.35 + 0.65 * Math.min(1, share)) : 0;
  }
  return out;
}

/** Mix of two [r, g, b] colours, t in 0..1. */
export function mixColor(a, b, t) {
  return [0, 1, 2].map((i) => Math.round(a[i] + (b[i] - a[i]) * t));
}
