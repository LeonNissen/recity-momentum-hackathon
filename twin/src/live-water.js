const make = (tag, text, cls) => {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (cls) element.className = cls;
  return element;
};
const pt = value => new Intl.DateTimeFormat('en-US', {timeZone: 'America/Los_Angeles', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short'}).format(new Date(value));

export function liveStatus(data, now = Date.now()) {
  if (!data || data.schema_version !== 1 || !Array.isArray(data.observed) || !data.observed.length ||
      !Array.isArray(data.forecasts) || data.forecasts.length !== 3 ||
      data.forecasts.some((row, i) => row.horizon_hours !== [1, 6, 24][i] ||
        ![row.level_m, row.lower_m, row.upper_m, Date.parse(row.target_utc)].every(Number.isFinite) ||
        row.lower_m > row.level_m || row.upper_m < row.level_m) ||
      data.observed.some(row => !Number.isFinite(row.level_m) || !Number.isFinite(Date.parse(row.time_utc))) ||
      !Number.isFinite(data.threshold_m)) return 'unavailable';
  const issue = Date.parse(data.issued_utc), observation = Date.parse(data.last_observation_utc), input = Date.parse(data.last_input_utc);
  if (![issue, observation, input].every(Number.isFinite) || issue > now + 60000 || observation > issue || input > issue) return 'unavailable';
  return Math.max(now - issue, now - observation, now - input) > 3 * 3600000 ? 'stale' : 'live';
}

function plot(data) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 900 300');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', 'Seattle observed water levels and three discrete forecast targets with empirical ranges, metres MSL');
  const observations = data.observed.map(row => [Date.parse(row.time_utc), row.level_m]);
  const predictions = data.forecasts.map(row => [Date.parse(row.target_utc), row.level_m, row.lower_m, row.upper_m]);
  const minimumTime = observations[0][0], maximumTime = predictions.at(-1)[0];
  const values = [...observations.map(row => row[1]), ...predictions.flatMap(row => row.slice(1)), data.threshold_m];
  const minimum = Math.floor((Math.min(...values) - .2) * 2) / 2, maximum = Math.ceil((Math.max(...values) + .2) * 2) / 2;
  const x = value => 60 + (value - minimumTime) / (maximumTime - minimumTime) * 815;
  const y = value => 250 - (value - minimum) / (maximum - minimum) * 215;
  function item(tag, attrs, text) {
    const element = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    if (text != null) element.textContent = text;
    svg.append(element);
    return element;
  }
  for (let value = minimum; value <= maximum; value += .5) {
    item('line', {x1: 60, x2: 875, y1: y(value), y2: y(value), stroke: '#ffffff1c'});
    item('text', {x: 50, y: y(value) + 4, 'text-anchor': 'end', fill: '#b5c7ca', 'font-size': 12}, value.toFixed(1));
  }
  item('text', {x: 7, y: 18, fill: '#b5c7ca', 'font-size': 12}, 'm MSL');
  item('line', {x1: 60, x2: 875, y1: y(data.threshold_m), y2: y(data.threshold_m), stroke: '#ffb777', 'stroke-dasharray': '6 5'});
  item('text', {x: 70, y: y(data.threshold_m) - 7, fill: '#ffb777', 'font-size': 12}, `NOS minor ${data.threshold_m.toFixed(3)} m`);
  // Separate segments preserve missing hourly observations instead of bridging a data gap.
  for (let i = 1; i < observations.length; i++) {
    const before = observations[i - 1], after = observations[i];
    if (after[0] - before[0] <= 3600000) item('line', {x1: x(before[0]), y1: y(before[1]), x2: x(after[0]), y2: y(after[1]), stroke: '#62d7c3', 'stroke-width': 2.5});
  }
  const originX = x(Date.parse(data.origin_utc));
  item('line', {x1: originX, x2: originX, y1: 35, y2: 250, stroke: '#a6bdc8', 'stroke-dasharray': '3 5'});
  item('text', {x: originX - 5, y: 281, fill: '#b5c7ca', 'font-size': 12, 'text-anchor': 'end'}, 'Forecast origin');
  for (const [index, row] of predictions.entries()) {
    const [target, level, low, high] = row;
    item('line', {x1: x(target), x2: x(target), y1: y(low), y2: y(high), stroke: '#cfb6ff', 'stroke-width': 8, opacity: .6});
    item('circle', {cx: x(target), cy: y(level), r: 4, fill: '#e5d7ff'});
    item('text', {x: x(target), y: 267, fill: '#e5d7ff', 'font-size': 12, 'text-anchor': 'middle'}, `+${data.forecasts[index].horizon_hours}h`);
  }
  item('text', {x: 65, y: 282, fill: '#62d7c3', 'font-size': 12}, '← Previous 48 hours');
  return svg;
}

export function renderLiveWater(card, data, now = Date.now()) {
  card.replaceChildren();
  const status = liveStatus(data, now);
  card.dataset.status = status;
  if (status === 'unavailable') {
    card.append(make('h2', 'Live forecast unavailable'), make('p', 'No valid current snapshot is available. Historical replay below remains separate.'));
    return;
  }
  card.append(make('h2', `${status === 'live' ? 'Live forecast' : 'Stale forecast'}, issued ${pt(data.issued_utc)}`));
  const warning = data.forecasts.some(row => row.upper_m >= data.threshold_m);
  card.append(make('p', status === 'stale' ? 'STALE · Snapshot or observations are older than 3 hours — refresh needed' :
    `${warning ? 'Gauge threshold warning at a sampled target' : 'No gauge threshold warning at +1 / +6 / +24 h'} · Seattle 9447130`, 'live-water-status'));
  card.append(plot(data));
  const targets = make('div', null, 'live-water-targets');
  for (const row of data.forecasts) {
    const target = make('div');
    target.append(make('strong', `+${row.horizon_hours} h · ${row.level_m.toFixed(3)} m MSL`),
      make('span', `${row.lower_m.toFixed(3)} to ${row.upper_m.toFixed(3)} m`), make('small', pt(row.target_utc)));
    targets.append(target);
  }
  card.append(targets);
  card.append(make('p', 'Green: observed hourly levels · Purple: three forecast points with empirical 10–90% development-error ranges. No continuous forecast between the target hours; an intervening high tide can be missed.', 'source'));
  card.append(make('p', 'Preliminary real-time NOAA observations differ from the verified data used in training and may be revised. This forecasts water level at one gauge, not flooding in the city, and is not connected to the response agent.', 'notice'));
  card.append(make('p', `LightGBM + past Port Townsend wind/pressure · 512-hour history. Last hourly observation: ${pt(data.last_observation_utc)}; model inputs stop ${pt(data.last_input_utc)}. Fine-tuned Chronos-2 is not included: its weights are unavailable locally.`, 'source'));
  card.append(make('p', 'Range: 2,912 development pairs per horizon in 2025, also used for model selection, with no minor-threshold hours. These empirical ranges have no real-time or extreme-tail coverage guarantee. Warning tests the upper range against 2.078 m MSL at the three target hours only.', 'source'));
  const sources = make('details'), links = make('p');
  sources.append(make('summary', 'Public NOAA sources and exact timestamps'));
  for (const source of data.data_sources || []) {
    const link = make('a', `${source.station} ${source.product} `); link.href = source.url; link.target = '_blank'; link.rel = 'noopener'; links.append(link, make('br'));
  }
  links.append(make('span', `Issued ${data.issued_utc} · Origin ${data.origin_utc} · Last observation ${data.last_observation_utc}`));
  sources.append(links); card.append(sources);
}

export async function mountLiveWater(before) {
  const card = make('section', null, 'live-water-card'); card.id = 'live-water';
  before.before(card);
  let data;
  const refresh = async () => {
    try { const response = await fetch(`/hazard-ml/live.json?t=${Date.now()}`, {cache: 'no-store'}); if (response.ok) data = await response.json(); } catch { /* Keep last received snapshot with its actual age */ }
    renderLiveWater(card, data);
  };
  await refresh();
  // Recompute age while the page stays open, including during a refresh outage.
  setInterval(refresh, 60000);
}
