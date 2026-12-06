import { Vector3 } from 'three';
import { loadPlanEvidence } from '../src/plan-explanation-panel.js';
import { format, modelPopulationDiffers, OD_SOURCE, PLAN_SOURCE, STYLE_SOURCE } from '../src/plan-explanation.js';
import { WHY_STOPS, whyContent, whyPose } from './why-content.js';
import './why.css';

const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const link = (path, label = path) => `<a href="https://github.com/Felix-95/momentum-resilient-city/blob/main/${esc(path)}" target="_blank" rel="noopener">${esc(label)}</a>`;

function card(data, cell, shown) {
  const e = whyContent(data, cell);
  const hazards = e.hazards.map(h => `<div class="fw-hazard" data-hazard="${h.id}"><span>${h.label}</span><span class="fw-value">${esc(h.value)}</span><b class="${h.share > 0 ? 'fw-in' : ''}">${h.status}</b></div>`).join('');
  const flows = e.flows.map(f => `<li><span>${esc(f.label)}</span><b>${format(f.solver_distance_km, 2)} km</b><small>${format(f.residents)} residents across the district</small></li>`).join('');
  const sourceRows = e.hazards.map(h => `<li>${h.label}: ${link(data.bandSources[h.band].path)}<small>${esc(h.band)} and depth/class bands · row ${cell.row}, col ${cell.col} · call ${data.bandSources[h.band].callId}</small></li>`).join('');
  return `<div class="fw-eyebrow">WHY THIS PLACE? <span>${cell.id}</span></div>
    <button class="fw-close" aria-label="Close why panel">×</button>
    <h2 id="future-why-title">${esc(e.title)}</h2>
    <div class="fw-counts"><div><strong data-why-today>${format(cell.today)}</strong><span>residents today</span></div><span class="fw-arrow">→</span><div><strong data-why-after>${format(cell.after)}</strong><span>with the plan</span></div></div>
    <p class="fw-land">${esc(e.land)}</p>
    <div class="fw-hazards" aria-label="Five mapped hazards today">${hazards}</div>
    <p class="fw-reason">${esc(e.why)}</p>
    <div class="fw-moves"><h3>${esc(e.flowTitle)}</h3>${flows ? `<ul>${flows}</ul><p>District totals, not individual destinations. Internal travel is not measured; district-centre moves count as zero.</p>` : '<p>No relocation is shown for this cell.</p>'}</div>
    ${modelPopulationDiffers(cell, shown) ? '<p class="fw-warning">The 3D display population differs here. These numbers use the saved scored plan.</p>' : ''}
    <details class="fw-sources"><summary>Sources and planning rules</summary>
      <p>Scored relocation plan on toolkit grids; the architecture and landscape are illustrative. Outside a mapped zone does not establish site safety.</p>
      <ul><li>Population: ${link(PLAN_SOURCE)}<small>population_today / population_plan · row ${cell.row}, col ${cell.col}; display rounded to one decimal</small></li>
      <li>Land use: ${link(STYLE_SOURCE)}<small>kind and measure at this cell; a missing feature means no mapped intervention</small></li>${sourceRows}
      <li>Moves: ${link(OD_SOURCE)}<small>district ${cell.district}; residents and solver_distance_km, top two rows by residents</small></li></ul>
      <h3>Rules and what the data cannot say</h3><ul>${e.rules.map(r => `<li>${esc(r.text)} ${link(r.source, 'Source')}</li>`).join('')}</ul>
      ${e.capacity ? `<p>Floor area needed ${format(e.capacity.floor_area_needed_m2)} m²; capacity at the planning height limit ${format(e.capacity.eight_storey_capacity_m2)} m². ${link('data/relocation-proof/receiving.csv')} · row ${cell.row}, col ${cell.col}</p>` : ''}
      ${e.restoration ? `<p>Restoration audit: ${esc(e.restoration.classification)}; ${esc(e.restoration.blockers)}. ${link('data/relocation-proof/freed-cells.csv')}</p>` : ''}
      <p>Plan SHA-256 <code>${data.planSha256}</code></p>
    </details>
    <div class="fw-demo" aria-label="Three examples">${Object.entries(WHY_STOPS).map(([id, s]) => `<button data-why-stop="${id}">${s.label}</button>`).join('')}</div>`;
}

export function createWhyInspector({ cells, camera, canvas, inspect, move }) {
  const byId = new Map(cells.map(c => [c.id, c]));
  const panel = document.createElement('section');
  panel.id = 'future-why'; panel.hidden = true; panel.setAttribute('aria-labelledby', 'future-why-title');
  document.body.append(panel);
  const hint = document.createElement('button');
  hint.id = 'future-why-hint'; hint.textContent = 'Why here? Click a building or the ground';
  hint.onclick = () => visit('landslide'); document.body.append(hint);
  let selected = null, request = 0;
  function hide() {
    request++; selected = null; panel.hidden = true;
    document.body.classList.remove('why-inspecting');
  }
  async function show(shown) {
    const token = ++request;
    selected = shown;
    window.twinFlythrough?.pause();
    panel.hidden = false; panel.scrollTop = 0;
    document.body.classList.add('why-inspecting');
    panel.innerHTML = '<button class="fw-close" aria-label="Close why panel">×</button><p class="fw-reason" role="status">Reading the saved plan…</p>';
    panel.querySelector('.fw-close').onclick = close;
    try {
      const {data, index} = await loadPlanEvidence();
      if (request !== token) return;
      const cell = index.get(shown.id);
      panel.dataset.cell = shown.id;
      panel.innerHTML = cell ? card(data, cell, {before: shown.before, after: shown.coastResidents ?? shown.after}) : '<button class="fw-close" aria-label="Close why panel">×</button><p class="fw-reason">No saved plan evidence at this location.</p>';
      panel.querySelector('.fw-close').onclick = close;
      panel.querySelectorAll('[data-why-stop]').forEach(button => { button.onclick = () => visit(button.dataset.whyStop); });
    } catch {
      if (request === token) {
        panel.innerHTML = '<button class="fw-close" aria-label="Close why panel">×</button><p class="fw-reason" role="alert">Plan evidence could not load. No explanation has been inferred.</p>';
        panel.querySelector('.fw-close').onclick = close;
      }
    }
  }
  function close() { inspect(null); canvas.focus({preventScroll: true}); }
  function visit(name) {
    const stop = WHY_STOPS[name];
    const cell = byId.get(stop?.cell || name);
    if (!cell) return false;
    window.twinFlythrough?.pause();
    const pose = whyPose(cell, stop || WHY_STOPS.receiving);
    move(pose.eye, pose.target);
    inspect(cell);
    canvas.focus({preventScroll: true});
    return true;
  }
  function syncPlayback() {
    const playing = window.twinFlythrough?.snapshot().playing;
    if (playing && !panel.hidden) inspect(null);
    hint.hidden = Boolean(playing || !panel.hidden);
  }
  window.addEventListener('keydown', event => {
    if (event.target.closest('input,select,textarea,[contenteditable]')) return;
    if (event.key === 'Escape' && !panel.hidden) close();
    if (event.code === 'Space') requestAnimationFrame(syncPlayback);
  });
  canvas.addEventListener('pointerdown', () => requestAnimationFrame(syncPlayback));
  const api = {
    show, hide, visit,
    openLinked() {
      const params = new URLSearchParams(location.search);
      if (params.get('why')) {
        if (params.get('clean') === '1') document.body.classList.add('clean');
        visit(params.get('why'));
      }
      syncPlayback();
    },
    snapshot() {
      const cell = selected;
      const point = cell && new Vector3(cell.x, cell.z + 3, -cell.y).project(camera);
      return {id: cell?.id || null, visible: !panel.hidden, point: point && {x: (point.x + 1) * canvas.clientWidth / 2, y: (1 - point.y) * canvas.clientHeight / 2},
        camera: camera.position.toArray(), stops: WHY_STOPS};
    },
  };
  window.twinWhy = api;
  return api;
}
