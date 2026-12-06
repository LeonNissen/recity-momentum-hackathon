// Pure helpers for the response agent's replay (#i38). No DOM, no map: tested with `npm test`.
//
// A replay is response_agent/results/<city>/twin/replay.json: the hourly series of one replayed
// storm, every asset of the standing plan (zones, substations, road groups) and the orders the
// rules gave, each with its hour, trigger and outcome. Nothing here decides anything; it only
// answers "what is the state at hour h" from what run.py wrote.

/** Bytes of flood_level.png that are not a level (see response_agent/export_twin.py). */
export const CODES = { dry: 250, water: 251, noData: 255 };

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

/** Last hour index of the replay. */
export const lastHour = (replay) => replay.series.length - 1;

/** Water level at a fractional hour: the hourly gauge values joined by straight lines. */
export function levelAt(replay, hour) {
  const h = clamp(hour, 0, lastHour(replay));
  const low = Math.floor(h);
  const high = Math.min(lastHour(replay), low + 1);
  const a = replay.series[low].level_m;
  return a + (replay.series[high].level_m - a) * (h - low);
}

/** UTC time of a fractional hour as "2019-02-14 10:00". */
export function clockAt(replay, hour) {
  const start = Date.parse(replay.series[0].time_utc.replace(' ', 'T'));
  const when = new Date(start + Math.round(clamp(hour, 0, lastHour(replay)) * 60) * 60000);
  return when.toISOString().slice(0, 16).replace('T', ' ');
}

/** The number in "zone 3". */
const zoneNumber = (name) => Number(name.split(' ')[1]);

/**
 * For each level byte 0..255 the index (into `zones`) of the evacuation zone a cell with that
 * flood level belongs to, -1 for none. Zones are bands of the flood level (plan.py): zone n ends
 * at `floods_up_to_m` and is `zone_band_m` deep; the first one starts at the shore.
 */
export function zoneOfCode(replay) {
  const band = replay.sources.assumptions.zone_band_m;
  const zones = replay.assets.filter((asset) => asset.kind === 'zone');
  const out = new Int8Array(256).fill(-1);
  zones.forEach((zone, index) => {
    const top = zone.facts.floods_up_to_m;
    const bottom = zoneNumber(zone.name) === 1 ? -0.01 : top - band;
    for (let code = 0; code < CODES.dry; code += 1) {
      const level = code / 10;
      if (level > bottom + 1e-6 && level <= top + 1e-6) out[code] = index;
    }
  });
  return { zones, index: out };
}

/**
 * The state of the replay at a fractional hour: the level, which assets are ordered, what the
 * running totals are. An order counts from its own hour on. `outcome` of an order is hindsight
 * and is given only once it can be known: when the water arrived, or at the end of the replay.
 */
export function stateAt(replay, hour) {
  const h = clamp(hour, 0, lastHour(replay));
  const level = levelAt(replay, h);
  const row = replay.series[Math.floor(h)];
  const given = replay.actions.filter((action) => action.hour <= h);
  const clear = given.find((action) => action.kind === 'all_clear') || null;
  const orders = given.filter((action) => action.kind !== 'all_clear');
  const ordered = new Map(orders.map((action) => [action.target, action]));
  const ended = h >= lastHour(replay);
  const known = (action) => (action.water_arrived_hour !== null && action.water_arrived_hour !== undefined
    ? h >= action.water_arrived_hour : ended);
  const count = (kind) => orders.filter((action) => action.kind === kind).length;
  const zones = orders.filter((action) => action.kind === 'zone');
  const shelters = new Map();
  for (const zone of zones) for (const shelter of zone.facts.shelters) shelters.set(shelter.name, shelter);
  const substations = orders.filter((action) => action.kind === 'substation');
  return {
    hour: h,
    level,
    row,
    cleared: Boolean(clear),
    clear,
    orders,
    ordered,
    known,
    counts: {
      zones: count('zone'),
      substations: count('substation'),
      roadGroups: count('roads'),
      residentsOrdered: zones.reduce((sum, action) => sum + action.facts.residents, 0),
      sheltersOpen: shelters.size,
      sheltersOver: [...shelters.values()].filter((shelter) => shelter.over_capacity).length,
      residentsOnSubstationsOff: substations.reduce((sum, action) => sum + action.facts.residents_on_it, 0),
      roadKmClosed: orders.filter((action) => action.kind === 'roads').reduce((sum, action) => sum + action.facts.km, 0),
      residentsUnderWater: row.residents_under_water,
    },
    shelters: [...shelters.values()],
  };
}

/** How an asset is drawn at this state. */
export function assetState(asset, state) {
  if (state.level >= asset.floods_at_m) return 'water';
  if (state.ordered.has(asset.name)) return state.cleared ? 'cleared' : 'ordered';
  return 'standby';
}

const WATER = [38, 132, 255];
const TINT = { standby: [255, 255, 255, 30], ordered: [255, 168, 38, 150], cleared: [70, 200, 150, 90] };

/**
 * RGBA pixels of the replay at one state: water where a cell's flood level is at or under the
 * water level (deeper is denser), else the tint of the cell's evacuation zone. Permanent water,
 * dry ground above every zone and empty cells stay transparent.
 */
export function paint(codes, zoneIndex, zoneStates, level) {
  const pixels = new Uint8ClampedArray(codes.length * 4);
  // One colour per byte value, then one lookup per pixel.
  const table = new Uint8ClampedArray(256 * 4);
  for (let code = 0; code < CODES.dry; code += 1) {
    const cellLevel = code / 10;
    let rgba = null;
    if (cellLevel <= level) {
      const depth = clamp((level - cellLevel) / 1.5, 0, 1);
      rgba = [...WATER, Math.round(120 + depth * 110)];
    } else if (zoneIndex[code] >= 0) {
      rgba = TINT[zoneStates[zoneIndex[code]]] || TINT.standby;
    }
    if (rgba) table.set(rgba, code * 4);
  }
  for (let i = 0; i < codes.length; i += 1) {
    const from = codes[i] * 4;
    if (table[from + 3] === 0) continue;
    pixels[i * 4] = table[from];
    pixels[i * 4 + 1] = table[from + 1];
    pixels[i * 4 + 2] = table[from + 2];
    pixels[i * 4 + 3] = table[from + 3];
  }
  return pixels;
}

const metres = (value) => `${value.toFixed(2)} m`;

/** The rule that fired for an order, with its numbers: what an auditor needs to re-check it. */
export function triggerText(action, slackH) {
  if (action.kind === 'all_clear') return 'level and the whole upper forecast are below the lowest asset acted on';
  const at = metres(action.floods_at_m);
  if (action.trigger === 'observed') return `observed level ${metres(action.upper_forecast_m)} is already at ${at}`;
  return `upper forecast reaches ${metres(action.upper_forecast_m)} in ${action.forecast_water_in_h} h; the asset floods at ${at}; the action needs ${action.needs_lead_h} h plus ${slackH} h slack`;
}

/** What then happened to an order, in words. Only to be shown once `state.known(action)` is true. */
export function outcomeText(action) {
  if (action.kind === 'all_clear') return '';
  if (action.water_arrived_hour === null || action.water_arrived_hour === undefined) return `${action.outcome}: the water did not reach it`;
  return `${action.outcome}: water arrived ${action.lead_achieved_h} h after the order, ${action.needs_lead_h} h were needed`;
}

/** Points of a polyline for the level chart: hours on x, metres on y, in a width by height box. */
export function chartScale(replay, width, height) {
  let low = 0;
  let high = replay.scenario.worst_case_level_m;
  for (const row of replay.series) {
    low = Math.min(low, row.level_m);
    high = Math.max(high, row.level_m, ...row.upper_m.filter(Number.isFinite));
  }
  const pad = (high - low) * 0.06;
  low -= pad;
  high += pad;
  return {
    x: (hour) => (hour / lastHour(replay)) * width,
    y: (level) => height - ((level - low) / (high - low)) * height,
  };
}
