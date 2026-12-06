import evidenceUrl from '../../data/plan-explanations/seattle.json?url';
import { cellIdAt, evidenceIndex, explanation, format, LABELS, modelPopulationDiffers, OD_SOURCE, PLAN_SOURCE, STYLE_SOURCE } from './plan-explanation.js';
import './plan-explanation.css';

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
let pending;
export function loadPlanEvidence() {
  if (!pending) pending = fetch(evidenceUrl).then(r => {
    if (!r.ok) throw new Error('Evidence file unavailable');
    return r.json();
  }).then(data => ({data, index: evidenceIndex(data)})).catch(error => { pending = null; throw error; });
  return pending;
}

export function explanationHtml(data, cell, {close = false, illustrated = false, shownPopulation} = {}) {
  const e = explanation(data, cell), used = new Map();
  function source(path, field) {
    const key = path + '|' + field;
    if (!used.has(key)) used.set(key, {path, field, n: used.size + 1});
    const {n} = used.get(key);
    return `<a class="why-ref" href="https://github.com/Felix-95/momentum-resilient-city/blob/main/${esc(path)}" target="_blank" rel="noopener" title="${esc(path + ' · ' + field)}">[${n}]</a>`;
  }
  const at = `row ${cell.row}, col ${cell.col}`;
  const counts = `<div class="why-counts"><div><b data-why-today>${format(cell.today)}</b><span>residents today ${source(PLAN_SOURCE, 'population_today · ' + at)}</span></div><span aria-hidden="true">→</span><div><b data-why-after>${format(cell.after)}</b><span>with the plan ${source(PLAN_SOURCE, 'population_plan · ' + at)}</span></div></div>`;
  const hazards = data.hazards.map((h, i) => {
    const share = cell.zoneShares[i];
    let value = h === 'flood_coast' ? 'layer is zone share' : cell.layerValues[i] === null ? '' : `${format(cell.layerValues[i], 3)} m depth`;
    const classes = data.classBands[h];
    if (classes.length) {
      const shares = cell.layerClasses[i];
      const valid = shares.map((v, j) => ({v, j})).filter(({v}) => v !== null && v > 0).sort((a, b) => b.v - a.v);
      value = valid.length ? valid.map(({v, j}) => `${classes[j].split(':').slice(1).join(':')}: ${format(v * 100)}%`).join(', ') : 'no mapped class';
    }
    const band = h === 'flood_coast' ? h : `${h}:in_zone`;
    const path = data.bandSources[band].path;
    return `<tr><th>${LABELS[h]}</th><td>${share === null ? 'Not modelled' : share > 0 ? `In zone · ${format(share * 100, 2)}%` : 'Outside mapped zone'}<small>${esc(value)} ${source(path, band + ' and layer/class bands · ' + at + ' · call ' + data.bandSources[band].callId)}</small></td></tr>`;
  }).join('');
  const ruleHtml = r => `<li>${esc(r.text)} ${source(r.source, r.field)}</li>`;
  const rules = e.rules.slice(0, 2).map(ruleHtml).join('');
  const hardRules = e.rules.slice(2).map(ruleHtml).join('');
  const flows = e.flows.slice(0, 3).map(f => {
    const other = e.receiving ? f.origin_district : f.destination_district;
    return `<li>${e.receiving ? 'From' : 'To'} district ${other}: <b>${format(f.residents)} residents</b> · ${format(f.solver_distance_km, 3)} km${other === cell.district ? ' (within district)' : ''} ${source(OD_SOURCE, `origin_district=${f.origin_district}, destination_district=${f.destination_district}; residents, solver_distance_km`)}</li>`;
  }).join('');
  const flowNote = e.flows.length ? `<p>Top ${Math.min(3, e.flows.length)} ${e.receiving ? 'origins into' : 'destinations from'} this solver district ${source(OD_SOURCE, 'district rows ranked by residents')}</p><ul>${flows}</ul><p class="why-limit">District totals, not this cell’s residents. Individual destinations and routes were not saved. Distances join district centroids; within-district moves count as zero, not a zero-length household move.</p>` : '<p class="why-limit">No move larger than the display rounding for this cell. No household destination can be inferred.</p>';
  const capacity = e.capacity ? `<p>Floor area needed: ${format(e.capacity.floor_area_needed_m2)} m²; capacity at ${data.rules.maxFloors} floors: ${format(e.capacity.eight_storey_capacity_m2)} m² ${source('data/relocation-proof/receiving.csv', `row=${cell.row}, col=${cell.col}; floor_area_needed_m2, eight_storey_capacity_m2`)} ${source('tools/styles.json', 'compact_sponge.max_floors')}</p>` : '';
  const restoration = e.restoration ? `<p class="why-limit">Restoration audit: ${esc(e.restoration.classification)}. ${esc(e.restoration.blockers)} ${source('data/relocation-proof/freed-cells.csv', `row=${cell.row}, col=${cell.col}; classification, blockers`)}</p>` : '';
  const land = source(STYLE_SOURCE, at + '; kind, measure; absent cells have no mapped intervention');
  const district = source('tools/rehousing.py', 'city_inputs.blocks: row/col BLOCK_CELLS grouping');
  const sources = [...used.values()].map(({n, path, field}) => `<li><b>[${n}]</b> <code>${esc(path)}</code><small>${esc(field)}</small></li>`).join('');
  return `<section class="plan-why" data-why-cell="${cell.id}" aria-label="Why the plan changes this cell">
    ${close ? '<button type="button" class="why-close" aria-label="Close plan explanation">×</button>' : ''}
    <div class="why-eyebrow">Why here? · ${cell.id} · district ${cell.district} ${district}</div>
    ${modelPopulationDiffers(cell, shownPopulation) ? '<p class="why-mismatch" role="note">The displayed 3D population differs from the saved scored plan at this cell. Use the scored counts below. Model alignment is tracked as #i208; geometry is unchanged.</p>' : ''}
    <h2>${e.decision}</h2>${counts}<p class="why-land">${esc(e.land)} ${land}</p>
    ${illustrated ? '<p class="why-limit">Counts below describe the scored relocation plan. The 3D forms and waterfront display can be illustrative or differ; this card does not recalculate them.</p>' : ''}
    <h3>Mapped hazards today</h3><table>${hazards}</table>
    <p class="why-limit">Zone shares cover a source-grid cell, not a surveyed parcel. Landslide and liquefaction inherit coarse source maps. Outside a mapped zone does not establish site safety.</p>
    <h3>Why this decision</h3><ul>${rules}</ul>
    <h3>Where people go or come from</h3>${flowNote}
    <details><summary>Capacity, heritage and other hard rules</summary><ul>${hardRules}</ul>${capacity}${restoration}</details>
    <details><summary>Sources for every number</summary><ol class="why-sources">${sources}</ol><p class="why-limit">Population display rounded to one decimal; saved raster is float32. District flow and capacity audit preserve their source precision. Evidence plan SHA-256: <code>${data.planSha256}</code></p></details>
  </section>`;
}

const requests = new WeakMap();
function messageHtml(message, close, alert = false) {
  return `<section class="plan-why">${close ? '<button type="button" class="why-close" aria-label="Close plan explanation">×</button>' : ''}<p class="why-loading"${alert ? ' role="alert"' : ''}>${esc(message)}</p></section>`;
}
function bindClose(container) {
  container.querySelector('.why-close')?.addEventListener('click', () => { requests.delete(container); container.hidden = true; });
}
export async function showPlanExplanation(container, {id, lon, lat, close = false, illustrated = false, shownPopulation} = {}) {
  const request = {};
  requests.set(container, request);
  container.hidden = false;
  container.innerHTML = '<p class="why-loading" role="status">Reading saved plan evidence…</p>';
  try {
    const {data, index} = await loadPlanEvidence();
    if (requests.get(container) !== request) return;
    const cell = index.get(id || cellIdAt(data, lon, lat));
    container.innerHTML = cell ? explanationHtml(data, cell, {close, illustrated, shownPopulation}) : messageHtml('No saved Seattle plan cell here. The data cannot explain this location.', close);
    bindClose(container);
    return cell;
  } catch {
    if (requests.get(container) === request) {
      container.innerHTML = messageHtml('Plan evidence could not be loaded. No reason or number has been inferred.', close, true);
      bindClose(container);
    }
  }
}

export function hidePlanExplanation(container) {
  requests.delete(container);
  container.hidden = true;
}
