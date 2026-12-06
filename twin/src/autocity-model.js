// Pure helpers of the autocity page, kept apart from the map so `npm test` can run them in Node.

export const HAZARDS = ['flood_river', 'flood_coast', 'liquefaction', 'landslide', 'wildfire'];

const fmt = new Intl.NumberFormat('en-US');
export const n = (v) => (v === null || v === undefined ? '–' : fmt.format(Math.round(v)));
export const pct = (v) => (v === null || v === undefined ? '–' : `${Math.round(v * 100)}%`);

/** The boundary preview of a find_place candidate as a GeoJSON feature, or null without an outline. */
export function outlineFeature(candidate) {
  const g = candidate && candidate.outline;
  if (!g || !g.coordinates) return null;
  const type = g.type || (Array.isArray(g.coordinates[0][0][0]) ? 'MultiPolygon' : 'Polygon');
  return { type: 'Feature', properties: { ref: candidate.ref }, geometry: { type, coordinates: g.coordinates } };
}

/** Rows of the result table: today, then each style, best first marked. */
export function resultRows(result) {
  if (!result || !result.summary) return [];
  const { today, styles } = result.summary;
  const rows = [{ name: 'Today', total: today.total, moved: 0, reduction: 0, valid: true, best: false }];
  for (const [name, s] of Object.entries(styles)) {
    rows.push({ name, total: s.total, moved: s.moved, reduction: s.reduction, valid: s.valid,
      best: name === result.style, km: s.mean_move_km });
  }
  return rows;
}

/** The new events of a job since the last poll. */
export function newEvents(job, seen) {
  return (job.events || []).slice(seen);
}

/** A twin link that keeps working whether the page is served by Vite dev or a static build. */
export function twinHref(result) {
  return result && result.twin_url ? result.twin_url.replace(/^\//, './') : null;
}

/** The finished city a job's result view shows (#i173): a watched run and a run reopened by its link alike. */
export function resultCity(job) {
  if (!job || job.kind !== 'run' || job.state !== 'done' || !job.result) return null;
  return job.result.city || null;
}

export const HAZARD_NAMES = { flood_river: 'River flood', flood_coast: 'Coastal flood', liquefaction: 'Liquefaction',
  landslide: 'Landslide', wildfire: 'Wildfire' };
export const styleName = (key) => (key ? key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ') : '–');

/** The stages of a city run in order, before and while they run (#i172). Titles of started stages come from the job. */
export const RUN_STAGES = [
  ['fetch', 'Fetch the hazard data'],
  ['register', 'Check the receipts'],
  ['baseline', 'Solve four city styles'],
  ['improve', 'Agent tunes the plan'],
  ['finalize', 'Build the plan and the 3D city'],
];

/** One row per stage of a run: pending ones from RUN_STAGES, started ones with their state, time and agent calls. */
export function stepper(job) {
  const started = new Map((job && job.stages || []).map((s) => [s.name, s]));
  return RUN_STAGES.map(([name, label]) => {
    const s = started.get(name);
    return { name, label, detail: s ? s.title : '', state: s ? s.state : 'pending',
      seconds: s && s.seconds, started: s && s.started, calls: (s && s.calls) || 0 };
  });
}

/** Seconds since `since` (server epoch), corrected for the clock difference the job's `now` reveals. */
export function elapsed(since, job, nowMs = Date.now()) {
  if (!since || !job || !job.now) return 0;
  const offset = nowMs / 1000 - job.now - (job.receivedAt ? (nowMs - job.receivedAt) / 1000 : 0);
  return Math.max(0, nowMs / 1000 - offset - since);
}

export const clock = (s) => (s >= 60 ? `${Math.floor(s / 60)} min ${String(Math.floor(s % 60)).padStart(2, '0')} s` : `${Math.floor(s)} s`);

/** Rows of the improvements panel: per hazard, residents in the zone today and after the chosen style. */
export function hazardRows(result) {
  const best = result && result.style && result.summary.styles[result.style];
  if (!best) return [];
  const today = result.summary.today.residents_in_zones || {};
  return HAZARDS.filter((h) => h in best.residents_in_zones).map((h) => ({
    hazard: h, name: HAZARD_NAMES[h] || h, today: today[h] || 0, after: best.residents_in_zones[h] || 0,
  }));
}

/** The accepted rules as plain lines, without the reason. */
export function ruleLines(rules) {
  if (!rules) return [];
  const lines = [];
  for (const [k, v] of Object.entries(rules.shared || {})) lines.push(`${k.replace(/_/g, ' ')}: ${Array.isArray(v) ? v.join(', ') : v}`);
  for (const [k, v] of Object.entries(rules.caps || {})) lines.push(`${styleName(k)} cap: ${Math.round(v)} residents/ha`);
  return lines;
}

/** "Tacoma, US" → { name: 'Tacoma', country: 'US' }: the text after the last comma is the country, if any (#i180). */
export function parsePlace(text) {
  const parts = String(text || '').split(',').map((p) => p.trim()).filter(Boolean);
  if (parts.length < 2) return { name: parts[0] || '', country: null };
  return { name: parts.slice(0, -1).join(', '), country: parts.at(-1) };
}

/** Rows of the 3D viewer's own summary that the improvements column does not show yet (#i180): the column already
 * has the residents moved and the residents left in the zones, so those rows are dropped. */
const SHOWN = /^(moves in scored plan|residents relocating|residents in the five mapped zones)$/i;
export function viewerFacts(rows) {
  return (rows || []).filter(([label, value]) => label && value && !SHOWN.test(label.trim()));
}

// Keep older shared result and job links working. Reserve /new for the generator.
export function cityRoute(path, query) {
  const params = new URLSearchParams(query);
  if (params.get('job')) return { job: params.get('job') };
  const slug = path.replace(/^\/|\/$/g, '');
  if (slug === 'new' && !params.get('result')) return { pick: true };
  const city = params.get('result') || slug || 'seattle';
  return { city: /^[a-z0-9_]{1,40}$/.test(city) ? city : 'seattle' };
}

export function cityHref(key) {
  return ['new', 'api'].includes(key) ? '/?result=' + key : '/' + encodeURIComponent(key);
}
