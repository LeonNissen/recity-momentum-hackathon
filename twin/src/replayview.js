// The response agent's replay on the map and in the panels (#i38): loading, deck.gl layers, the
// time bar under the map, the facts in the right panel. The logic is in replay.js.

import { BitmapLayer, GeoJsonLayer, ScatterplotLayer } from '@deck.gl/layers';
import { assetState, chartScale, clockAt, lastHour, outcomeText, paint, stateAt, triggerText, zoneOfCode } from './replay.js';

const cache = new Map();
const esc = (text) => String(text ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const int = (value) => Math.round(value).toLocaleString('en-US');
const m2 = (value) => `${value.toFixed(2)} m`;

/** The bytes of flood_level.png: one per cell, read back from the red channel. */
async function loadCodes(url, grid) {
  const reply = await fetch(url);
  if (!reply.ok) throw new Error(`${url}: ${reply.status}`);
  const bitmap = await createImageBitmap(await reply.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  if (bitmap.width !== grid.width || bitmap.height !== grid.height) throw new Error(`${url}: ${bitmap.width}x${bitmap.height}, expected ${grid.width}x${grid.height}`);
  const canvas = document.createElement('canvas');
  canvas.width = grid.width;
  canvas.height = grid.height;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  context.drawImage(bitmap, 0, 0);
  const rgba = context.getImageData(0, 0, grid.width, grid.height).data;
  const codes = new Uint8Array(grid.width * grid.height);
  for (let i = 0; i < codes.length; i += 1) codes[i] = rgba[i * 4];
  return codes;
}

/** Everything of one city's replay, fetched once. `info` is `city.replay` of cities.json. */
export function loadReplay(dataUrl, info) {
  if (!cache.has(info.file)) {
    cache.set(info.file, (async () => {
      const replay = await (await fetch(dataUrl + info.file)).json();
      const [codes, roads] = await Promise.all([
        loadCodes(dataUrl + info.grid_file, replay.grid),
        fetch(dataUrl + info.roads_file).then((reply) => reply.json()),
      ]);
      const zoning = zoneOfCode(replay);
      const assets = new Map(replay.assets.map((asset) => [asset.name, asset]));
      const roadGroups = new Map(replay.assets.filter((asset) => asset.kind === 'roads').map((asset) => [asset.floods_at_m.toFixed(1), asset]));
      return { replay, codes, roads, zoning, assets, roadGroups, substations: replay.assets.filter((asset) => asset.kind === 'substation') };
    })());
  }
  return cache.get(info.file);
}

const ROAD = { ordered: [255, 72, 72, 235], cleared: [70, 200, 150, 200], water: [38, 132, 255, 235] };
const SUBSTATION = { standby: [250, 214, 70, 255], ordered: [28, 30, 38, 255], cleared: [70, 200, 150, 255], water: [38, 132, 255, 255] };

/** The deck.gl layers of the replay at one hour: [under the buildings, over the buildings]. */
export function replayLayers(loaded, cityId, hour, beforeId) {
  const { replay, codes, roads, zoning, roadGroups, substations } = loaded;
  const state = stateAt(replay, hour);
  const zoneStates = zoning.zones.map((zone) => assetState(zone, state));
  const canvas = document.createElement('canvas');
  canvas.width = replay.grid.width;
  canvas.height = replay.grid.height;
  canvas.getContext('2d').putImageData(new ImageData(paint(codes, zoning.index, zoneStates, state.level), canvas.width, canvas.height), 0, 0);
  const roadState = new Map([...roadGroups].map(([key, asset]) => [key, assetState(asset, state)]));
  const roadKey = [...roadState.values()].join();
  const under = [
    new BitmapLayer({
      id: `replay-water-${cityId}`,
      image: canvas,
      bounds: replay.grid.bounds,
      textureParameters: { minFilter: 'nearest', magFilter: 'nearest' },
      beforeId,
    }),
    new GeoJsonLayer({
      id: `replay-roads-${cityId}`,
      data: roads,
      stroked: true,
      filled: false,
      lineWidthUnits: 'pixels',
      getLineWidth: 2.5,
      // A road is drawn once its group is ordered closed; before that the base map shows it.
      getLineColor: (f) => ROAD[roadState.get(f.properties.g.toFixed(1))] || [0, 0, 0, 0],
      updateTriggers: { getLineColor: roadKey },
    }),
  ];
  const over = [
    new ScatterplotLayer({
      id: `replay-substations-${cityId}`,
      data: substations,
      pickable: true,
      radiusUnits: 'pixels',
      lineWidthUnits: 'pixels',
      stroked: true,
      getPosition: (asset) => [asset.facts.lon, asset.facts.lat],
      getRadius: 7,
      getFillColor: (asset) => SUBSTATION[assetState(asset, state)],
      getLineColor: (asset) => (assetState(asset, state) === 'ordered' ? [255, 150, 40, 255] : [10, 15, 20, 255]),
      getLineWidth: (asset) => (assetState(asset, state) === 'ordered' ? 3 : 1),
      updateTriggers: { getFillColor: hour, getLineColor: hour, getLineWidth: hour },
      parameters: { depthCompare: 'always' },
    }),
    new ScatterplotLayer({
      id: `replay-shelters-${cityId}`,
      data: state.shelters,
      pickable: true,
      radiusUnits: 'pixels',
      lineWidthUnits: 'pixels',
      stroked: true,
      getPosition: (shelter) => [shelter.lon, shelter.lat],
      // Circle area follows the capacity.
      getRadius: (shelter) => 3 + Math.sqrt(shelter.capacity) / 28,
      getFillColor: state.cleared ? [70, 200, 150, 120] : [70, 220, 150, 235],
      getLineColor: (shelter) => (shelter.over_capacity ? [255, 72, 72, 255] : [10, 15, 20, 255]),
      getLineWidth: (shelter) => (shelter.over_capacity ? 3 : 1),
      updateTriggers: { getFillColor: state.cleared },
      parameters: { depthCompare: 'always' },
    }),
  ];
  return { under, over, state };
}

// ---------------------------------------------------------------- the time bar

const CHART_HEIGHT = 112;
const DOT = { zone: '#ff5a4d', substation: '#ffa826', roads: '#aab2bf', all_clear: '#46c896' };
const chip = {
  t: '<span class="rp-kind t" title="Toolkit data with a receipt (call_id)">toolkit</span>',
  f: '<span class="rp-kind f" title="Our forecast model on a public gauge; its error is measured in a backtest on years it never saw">forecast</span>',
  a: '<span class="rp-kind a" title="Our assumption, listed in the right panel">assumption</span>',
  g: '<span class="rp-kind g" title="Measured by a public tide gauge; our own data, source and checksum in the repo">gauge</span>',
};

/** Drawn at the box's own pixel width, so the text is not stretched. */
function chartSvg(replay, state, width) {
  const height = CHART_HEIGHT;
  const scale = chartScale(replay, width, height);
  const line = (points) => points.map(([x, y]) => `${scale.x(x).toFixed(1)},${scale.y(y).toFixed(1)}`).join(' ');
  const now = Math.floor(state.hour);
  const past = replay.series.filter((row) => row.hour <= state.hour).map((row) => [row.hour, row.level_m]);
  past.push([state.hour, state.level]);
  const later = [[state.hour, state.level], ...replay.series.filter((row) => row.hour > state.hour).map((row) => [row.hour, row.level_m])];
  const row = replay.series[now];
  const ahead = (values) => values.map((value, i) => [now + 1 + i, value]).filter(([hour, value]) => Number.isFinite(value) && hour <= lastHour(replay));
  const worst = replay.scenario.worst_case_level_m;
  const days = [];
  for (let hour = 0; hour <= lastHour(replay); hour += 24) days.push(`<line class="rp-grid" x1="${scale.x(hour)}" x2="${scale.x(hour)}" y1="0" y2="${height}"/><text class="rp-tick" x="${scale.x(hour) + 3}" y="${height - 3}">${clockAt(replay, hour).slice(5, 10)}</text>`);
  const dots = state.orders.concat(state.clear ? [state.clear] : []).map((action) => `<circle cx="${scale.x(action.hour).toFixed(1)}" cy="${scale.y(action.floods_at_m ?? replay.series[action.hour].level_m).toFixed(1)}" r="${action.kind === 'roads' ? 2.2 : 3.6}" fill="${DOT[action.kind]}"><title>${esc(action.target)}, ordered ${clockAt(replay, action.hour)} UTC</title></circle>`);
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Water level, forecast and orders over the replay">
    ${days.join('')}
    <line class="rp-worst" x1="0" x2="${width}" y1="${scale.y(worst)}" y2="${scale.y(worst)}"/>
    <text class="rp-tick" x="${width - 4}" y="${scale.y(worst) - 4}" text-anchor="end">worst-case level ${m2(worst)}</text>
    <polyline class="rp-later" points="${line(later)}"/>
    <polyline class="rp-upper" points="${line(ahead(row.upper_m))}"/>
    <polyline class="rp-forecast" points="${line(ahead(row.forecast_m))}"/>
    <polyline class="rp-level" points="${line(past)}"/>
    ${dots.join('')}
    <line class="rp-cursor" x1="${scale.x(state.hour)}" x2="${scale.x(state.hour)}" y1="0" y2="${height}"/>
  </svg>`;
}

function orderRow(replay, state, action) {
  const done = state.known(action);
  const mark = done ? `<b class="rp-out ${action.outcome.replace(' ', '-')}">${esc(outcomeText(action))}</b>` : '<span class="muted">outcome not known yet</span>';
  if (action.kind === 'all_clear') return `<li><i style="background:${DOT.all_clear}"></i><b>${clockAt(replay, action.hour).slice(5)}</b> All clear<small>${esc(triggerText(action))}</small></li>`;
  const who = action.kind === 'zone' ? ` · ${int(action.facts.residents)} residents` : action.kind === 'substation' ? ` · ${int(action.facts.residents_on_it)} residents on it` : ` · ${action.facts.km} km`;
  return `<li><i style="background:${DOT[action.kind]}"></i><b>${clockAt(replay, action.hour).slice(5)}</b> ${esc(action.action)}: ${esc(action.target)}${who}
    <small>Rule: ${esc(triggerText(action, replay.sources.assumptions.slack_h))}</small><small>${mark}</small></li>`;
}

/** The fixed parts of the bar; the moving parts are filled by `updateBar`. */
export function mountBar(box, replay, cityName, handlers) {
  const gauge = replay.sources['gauge, own data'];
  box.innerHTML = `
    <div class="rp-top">
      <button class="rp-play" data-rp="play" title="Play or pause"></button>
      <input class="rp-slider" type="range" min="0" max="${lastHour(replay)}" step="0.25" value="0" aria-label="Hour of the replay" />
      <div class="rp-clock"><b id="rp-clock"></b><span id="rp-hour"></span></div>
    </div>
    <div class="rp-mid">
      <div class="rp-chart">
        <div id="rp-chart"></div>
        <p class="rp-key"><span><i class="l level"></i>level at the gauge ${chip.g}</span><span><i class="l forecast"></i>forecast, next 24 h ${chip.f}</span><span><i class="l upper"></i>upper forecast, the one the rule acts on ${chip.f}</span><span><i class="l later"></i>what the water then did</span></p>
      </div>
      <div class="rp-now" id="rp-now"></div>
      <ol class="rp-log" id="rp-log"></ol>
    </div>
    <p class="rp-note"><b>Replay, not a live forecast.</b> ${esc(cityName)}: the storm of ${esc(replay.scenario.storm_peak_utc.slice(0, 10))} at the ${esc(gauge.station)} gauge (${esc(gauge.distance_note)}), its surge multiplied by ${replay.scenario.surge_factor} to reach the worst-case level ${chip.a}. Orders are what the rule proposes from the forecast of that hour; a person would sign each one.</p>`;
  box.querySelector('.rp-slider').addEventListener('input', (event) => handlers.hour(Number(event.target.value)));
  box.querySelector('.rp-play').addEventListener('click', () => handlers.play());
}

export function updateBar(box, replay, state, playing) {
  const { counts } = state;
  const upper6 = state.row.upper_m[5];
  box.querySelector('.rp-play').textContent = playing ? '❚❚' : '▶';
  const slider = box.querySelector('.rp-slider');
  if (document.activeElement !== slider || playing) slider.value = state.hour;
  box.querySelector('#rp-clock').textContent = `${clockAt(replay, state.hour)} UTC`;
  box.querySelector('#rp-hour').textContent = `hour ${Math.floor(state.hour)} of ${lastHour(replay)}${state.hour <= replay.scenario.spin_up_hours ? ' · first 12 h: run-in, nothing scored' : ''}`;
  const chart = box.querySelector('#rp-chart');
  chart.innerHTML = chartSvg(replay, state, Math.max(240, chart.clientWidth || 480));
  const cell = (value, chips, label, cls = '') => `<div class="${cls}"><p><b>${value}</b>${chips}</p><span>${label}</span></div>`;
  box.querySelector('#rp-now').innerHTML = [
    cell(m2(state.level), chip.g + chip.a, 'water level', 'big'),
    cell(Number.isFinite(upper6) ? m2(upper6) : 'none', chip.f, 'upper forecast in 6 h'),
    cell(int(counts.residentsUnderWater), chip.t + chip.a, 'residents in flooded cells'),
    cell(counts.zones, chip.t + chip.a, `zones ordered out · ${int(counts.residentsOrdered)} residents`),
    cell(counts.sheltersOpen, chip.a, `shelters open${counts.sheltersOver ? ` · ${counts.sheltersOver} over capacity` : ''}`),
    cell(counts.substations, chip.t + chip.a, `substations off · ${int(counts.residentsOnSubstationsOff)} residents on them`),
    cell(`${counts.roadKmClosed.toFixed(1)} km`, chip.t, `roads closed, ${counts.roadGroups} groups`),
  ].join('');
  const shown = [...state.orders, ...(state.clear ? [state.clear] : [])].sort((a, b) => b.hour - a.hour);
  box.querySelector('#rp-log').innerHTML = shown.length
    ? shown.map((action) => orderRow(replay, state, action)).join('')
    : '<li class="muted">No order yet. The rule acts when the upper forecast reaches an asset within the time its action needs plus the slack.</li>';
}

// ---------------------------------------------------------------- the right panel

/** `number(key)` gives the logged number {value, receipt} of this city from cities.json. */
export function factsHtml(replay, number) {
  const { scenario, sources, plan, facts_for_the_agent: facts } = replay;
  const toolkit = sources['toolkit, with receipts'];
  const gauge = sources['gauge, own data'];
  const model = sources['forecast, own model'];
  const logged = (key) => {
    const entry = number(`replay.${key}`);
    return entry ? `<b title="logged as ${esc(entry.receipt)}">${int(entry.value)}</b>` : '<b class="bad">not logged</b>';
  };
  const outcomeRow = (label, key, extra = '') => `<tr><th>${label}</th><td>${logged(`${key}.in_time`)}</td><td>${logged(`${key}.late`)}</td><td>${logged(`${key}.false_alarm`)}</td><td>${logged(`${key}.missed`)}</td>${extra}</tr>`;
  const receipts = Object.entries(toolkit.call_ids).map(([what, ids]) => `<dt>${esc(what)}</dt><dd>${[].concat(ids).map((id) => `<code class="cid" title="Receipt (call_id) of the toolkit call. Click to copy" data-copy="${esc(id)}">${esc(id)}</code>`).join(' ')}</dd>`).join('');
  const assumptions = Object.entries(sources.assumptions).map(([key, value]) => `<dt>${esc(key.replaceAll('_', ' '))}</dt><dd>${esc(value)}</dd>`).join('');
  const leads = model.lead_hours.map((lead, i) => `<tr><th>${lead} h</th><td>${(model.mae_m_test[i] * 100).toFixed(1)} cm</td><td>${(model.q90_margin_m_validation[i] * 100).toFixed(1)} cm</td><td>${Math.round(model.q90_coverage_test[i] * 100)}%</td></tr>`).join('');
  const busts = replay.open_cases_for_the_agent.find((item) => item.case.startsWith('observed level above'));
  return `
    <h3>Response agent: one storm replayed, hour by hour</h3>
    <p class="hint"><b>A replay for decision support, not a live forecast.</b> A real storm of the years the forecast never saw, with its surge raised to the worst case. At every hour the rule sees the gauge up to that hour only. <code>response_agent/README.md</code> has the method.</p>
    <dl>
      <dt>Storm</dt><dd>peak ${esc(scenario.storm_peak_utc.slice(0, 16))} UTC, ${scenario.hours} hours replayed</dd>
      <dt>Gauge</dt><dd>${esc(gauge.station)}: ${esc(gauge.distance_note)} <span class="own">our own data, UHSLC</span></dd>
      <dt>Surge measured</dt><dd>${m2(scenario.observed_surge_peak_m)}, multiplied by ${scenario.surge_factor} <span class="own">assumption</span></dd>
      <dt>Worst-case level</dt><dd>${m2(scenario.worst_case_level_m)}: ${esc(sources.assumptions.worst_case_level)} <span class="own">our reading</span></dd>
    </dl>
    <h3>What the orders came to <small>known only after the storm</small></h3>
    <table class="infra rp-table"><tr><th></th><th>in time</th><th>late</th><th>false alarm</th><th>missed</th></tr>
      ${outcomeRow('Zones', 'zone')}
      ${outcomeRow('Residents of those zones', 'residents')}
      ${outcomeRow('Substations', 'substation')}
      ${outcomeRow('Road groups', 'roads')}
    </table>
    <p class="hint"><span class="own">our replay, each number logged with source and step</span> In time: ordered at least as early as the action needs. ${plan.already_wet_at_start} assets were under water in the first 12 hours and are left out. Residents in flooded cells at the peak: ${logged('residents_under_water_peak')}.</p>
    <h3>Three kinds of numbers</h3>
    <table class="infra rp-table">
      <tr><th>${chip.t}</th><td>Elevation, residents, the <code>flood_coast</code> zone, permanent water, roads, buildings, substations (${toolkit.cell_m} m grid). Receipts below</td></tr>
      <tr><th>${chip.f}</th><td>The water level 1 to 24 hours ahead and its error margin: ${esc(model.model)}. Backtest below</td></tr>
      <tr><th>${chip.a}</th><td>The plan and the scenario: zones, shelters, walking speed, lead times, the flood model, the surge factor. List below</td></tr>
    </table>
    <dl>${receipts}</dl>
    <h3>Forecast backtest <small>${esc(model.trained_on.test)}, years the model never saw</small></h3>
    <table class="infra rp-table"><tr><th>Lead</th><th>Mean error</th><th>90% margin</th><th>Errors inside it</th></tr>${leads}</table>
    <p class="hint">The rule acts on forecast plus margin. In the replayed storm both are multiplied by the surge factor: the margin at 6 h is ${(facts.q90_margin_m_scaled[5] * 100).toFixed(0)} cm here.${busts ? ` The level was above the upper forecast of the hour before in ${busts.hours.length} of ${facts.hours_checked} hours: the margin is too narrow in a storm (#i39).` : ''}</p>
    <h3>Assumptions <small>ours, none from the toolkit</small></h3>
    <dl class="rp-assume">${assumptions}</dl>
    <p class="hint">Limits: the flood model is a bathtub on the toolkit's elevation (no flow, no defences, no drainage), so the water goes in and out with the tide; shelters are large existing buildings on dry ground, not designated sites; each resident hangs on the nearest substation.</p>`;
}

/** The fields of a clicked shelter or substation. */
export function pickHtml(replay, layerId, object, state) {
  if (layerId.includes('shelters')) {
    return `<h3>Selected: shelter of the replay</h3><dl>
      <dt>Name</dt><dd>${esc(object.name)} <span class="own">a large building on dry ground, not a designated shelter</span></dd>
      <dt>Footprint</dt><dd>${int(object.footprint_m2)} m², ${object.floors_assumed} floor${object.floors_assumed > 1 ? 's' : ''} assumed</dd>
      <dt>Capacity</dt><dd>${int(object.capacity)} persons <span class="own">assumption: half the floor area, 3.5 m² each</span></dd>
      <dt>Assigned</dt><dd>${int(object.residents_assigned_all_zones)} residents over all zones${object.over_capacity ? ' <b class="bad">over capacity</b>' : ''}</dd>
      <dt>First opened for</dt><dd>${esc(object.first_opened_for)}</dd></dl>`;
  }
  const action = state.ordered.get(object.name);
  return `<h3>Selected: substation of the replay</h3><dl>
    <dt>Name</dt><dd>${esc(object.name)}</dd>
    <dt>Water reaches it at</dt><dd>${m2(object.floods_at_m)} <span class="own">our flood model on toolkit elevation</span></dd>
    <dt>Residents on it</dt><dd>${int(object.facts.residents_on_it)} <span class="own">assumption: nearest substation</span></dd>
    <dt>Switching off needs</dt><dd>${object.needs_lead_h} h</dd>
    <dt>Now</dt><dd>${esc(assetState(object, state))}${object.wet_at_start ? ' · under water in the first hours, left out of the scoring' : ''}</dd>
    ${action ? `<dt>Ordered</dt><dd>${clockAt(replay, action.hour)} UTC. Rule: ${esc(triggerText(action, replay.sources.assumptions.slack_h))}</dd>` : ''}</dl>`;
}
