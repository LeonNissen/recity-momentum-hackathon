// What a 0-10 severity notch means for one hazard of seattle-hazards.json (#i124): the level drawn,
// where it lies between the computed runs, and which numbers may be shown. Nothing is counted here:
// the numbers are the runs' own, copied by tools/model3d/future_hazards.py.

const EPS = 1e-6;
/** Within this many notches of a computed run the slider snaps onto it. */
export const SNAP = 0.15;

/** The hazard's level (metres or notch) at a slider notch 0-10. */
export const levelAt = (layer, notch) =>
  layer.unit === 'm' ? layer.scale.min + (notch / 10) * (layer.scale.max - layer.scale.min) : notch;

/** The slider notch of a hazard level, the inverse of levelAt. */
export const notchOf = (layer, value) =>
  layer.unit === 'm' ? (10 * (value - layer.scale.min)) / (layer.scale.max - layer.scale.min) : value;

/** A notch moved onto a computed run when it is close to one. */
export function snap(layer, notch) {
  for (const step of layer.steps) {
    const at = notchOf(layer, step.value);
    if (Math.abs(at - notch) <= SNAP) return at;
  }
  return notch;
}

/** The notches of the computed runs, for slider ticks and the [ ] keys. */
export const stops = (layer) => layer.steps.map((step) => notchOf(layer, step.value));

/** The next computed run up (dir 1) or down (dir -1) from a notch, else the slider's end. */
export function nextStop(layer, notch, dir) {
  const all = [0, ...stops(layer), 10].sort((a, b) => a - b);
  const pick = dir > 0 ? all.find((n) => n > notch + 1e-3) : all.findLast((n) => n < notch - 1e-3);
  return pick ?? (dir > 0 ? 10 : 0);
}

/**
 * Where a notch lies among the computed runs.
 * `index` is fractional: the position between step i and i + 1 (-1 below the first run).
 * `exact` is the run the notch stands on, `below` the last run under it, `above` the first above.
 */
export function position(layer, notch) {
  const value = levelAt(layer, notch);
  const steps = layer.steps;
  const exact = steps.find((step) => Math.abs(step.value - value) < 1e-3) ?? null;
  let i = -1;
  while (i + 1 < steps.length && steps[i + 1].value <= value + EPS) i++;
  const below = i >= 0 ? steps[i] : null;
  const above = steps[i + 1] ?? null;
  const from = below ? below.value : layer.unit === 'm' ? layer.scale.min : 0;
  const t = above ? (value - from) / (above.value - from || 1) : 0;
  return { value, exact, below, above, index: above ? i + Math.min(1, Math.max(0, t)) : i, t };
}

/** Weights of the computed runs for a blended picture: one per step, summing to at most 1. */
export function weights(layer, notch) {
  const p = position(layer, notch);
  const w = layer.steps.map(() => 0);
  // Below the first run the water rises towards it from dry ground.
  if (!p.below) {
    if (p.above) w[0] = Math.min(1, Math.max(0, p.t));
    return w;
  }
  const i = layer.steps.indexOf(p.below);
  const t = p.above ? p.t : 0;
  w[i] = 1 - t;
  if (t > EPS) w[i + 1] = t;
  return w;
}

const int = (n) => Math.round(n).toLocaleString('en-US');

/**
 * The caption for a notch: what is drawn, and the residents and buildings in water today and in the
 * new city when a computed run backs them. `phase` ('today' or 'plan') marks which one the view shows.
 */
export function caption(layer, notch) {
  const p = position(layer, notch);
  if (notch <= EPS) return { title: 'Off', note: 'Move the slider or press ] to raise the ' + layer.label.toLowerCase() + '.', numbers: null, kind: 'off' };
  if (p.exact)
    return { title: p.exact.label, note: p.exact.is_ + (p.exact.caveat ? '. ' + p.exact.caveat : ''), numbers: p.exact, kind: 'computed' };
  if (!p.below)
    return {
      title: 'Rising towards ' + p.above.label,
      note: 'Drawn, not computed: no run lies below ' + p.above.label + '. No numbers.',
      numbers: null,
      kind: 'drawn',
    };
  if (!p.above)
    return { title: 'Beyond ' + p.below.label, note: 'Illustrative: above the computed range. No numbers.', numbers: null, kind: 'illustrative' };
  return {
    title: 'Between ' + p.below.label + ' and ' + p.above.label,
    note: 'Drawn between two computed runs. Numbers of ' + p.below.label + ', the last run below.',
    numbers: p.below,
    kind: 'between',
  };
}

/**
 * The numbers as rows [label, value, shown]: the run's own rows (copied by future_hazards.py) and, while
 * the hazard is on, the layer's fixed context rows. `shown` marks the scenario on screen.
 */
export function numberRows(numbers, phase, context = []) {
  const rows = [...(numbers?.rows ?? []), ...context];
  return rows.map(([label, value, scenario]) => [label, value, scenario === phase]);
}

/** A value interpolated in a table of [notch, value] pairs, e.g. the lowest ground class drawn. */
export function interpolate(table, notch) {
  if (!table?.length) return null;
  if (notch <= table[0][0]) return table[0][1];
  for (let i = 1; i < table.length; i++) {
    const [n1, v1] = table[i];
    if (notch <= n1) {
      const [n0, v0] = table[i - 1];
      return v0 + ((v1 - v0) * (notch - n0)) / (n1 - n0 || 1);
    }
  }
  return table.at(-1)[1];
}
