import * as T from 'three';
import numbers from '../../results/numbers.json';
import styleSource from '../../data/styles/seattle.json?raw';
import physicalRiver from '../../data/hazards/seattle/physical_river.json';
import physicalCoast from '../../data/hazards/seattle/physical_coast.json';
import { ACTS, HAZARD_COLORS, pitchEvidence, pairMoveCells, sampleMoveLights, lightPosition, currentScenarioPath } from './flythrough-evidence.js';

export const resolvePitchScenarios = (raw, plan) => currentScenarioPath(raw,
  plan.sha256?.['data/styles/seattle-compact_sponge.geojson'], { physical_river: physicalRiver, physical_coast: physicalCoast });

const fmt = (n) => n > 0 && n < .1 ? '<0.1' : n.toLocaleString('en-US', { maximumFractionDigits: 1 });
const el = (tag, text, className = '') => Object.assign(document.createElement(tag), { textContent: text, className });

export async function createPitchOverlay({ zoneEdges, scene, plan, cells, cityKey }) {
  if (cityKey !== 'seattle') return { set() {}, snapshot: () => null };
  const evidence = pitchEvidence(numbers);
  const root = el('section', '', 'fly-scoreboard'); root.id = 'fly-scoreboard'; root.hidden = true;
  root.setAttribute('aria-label', 'Pitch hazard exposure scoreboard');
  const eyebrow = el('div', '', 'fly-act'), title = el('h2', ''), sub = el('p', '', 'fly-pitch-sub');
  const table = el('table', '');
  const head = el('thead', ''), heading = el('tr', '');
  for (const text of ['Worst-case zone', 'Residents today → plan', 'Buildings today → plan']) heading.append(el('th', text));
  head.append(heading); table.append(head);
  const body = el('tbody', '');
  const rows = evidence.rows.map((row) => {
    const tr = el('tr', ''); tr.dataset.hazard = row.id; tr.style.setProperty('--zone-color', HAZARD_COLORS[row.id]);
    tr.append(el('th', row.label));
    for (const [a, b] of [[row.today, row.plan], [row.buildingsToday, row.buildingsPlan]]) {
      const td = el('td', `${fmt(a.value)} → ${fmt(b.value)}`);
      td.title = `${a.receipt} → ${b.receipt}`;
      td.dataset.receipts = `${a.receipt},${b.receipt}`;
      tr.append(td);
    }
    body.append(tr); return tr;
  });
  table.append(body);
  const note = el('p', 'Same zones in every act · Weighted grid estimates; buildings are our model · Rows overlap, do not sum', 'fly-evidence-note');
  const citywide = el('p', 'Heat and shaking remain citywide context; moving within Seattle earns no reduction', 'fly-evidence-note');
  const source = el('a', 'Source: results/numbers.json · receipt IDs on each count', 'fly-evidence-source');
  source.href = 'https://github.com/Felix-95/momentum-resilient-city/blob/main/results/numbers.json'; source.target = '_blank'; source.rel = 'noopener';
  const moveNote = el('p', '', 'fly-move-note');
  root.append(eyebrow, title, sub, table, note, citywide, source, moveNote); document.body.append(root);

  const group = new T.Group(); group.name = 'Flythrough_pitch_evidence'; group.visible = false; scene.add(group);
  let lights, samples = [], moveError = '', allocation;
  try {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(styleSource));
    const sourceHash = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
    if (plan.sha256?.['data/styles/seattle.json'] !== sourceHash) throw Error('Model source hash differs from current committed plan; rebuild twin-data');
    const moved = cells.reduce((n, c) => n + Math.max(0, c.before - c.after), 0);
    if (Math.abs(moved - evidence.moved.value) > 15) throw Error('Model cells differ from current result files; rebuild twin-data');
    allocation = pairMoveCells(cells); samples = sampleMoveLights(allocation);
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position', new T.Float32BufferAttribute(new Float32Array(samples.length * 3), 3));
    lights = new T.Points(geometry, new T.PointsMaterial({ color: '#fff3aa', size: 5, sizeAttenuation: false,
      transparent: true, opacity: .95, depthTest: false, depthWrite: false, toneMapped: false, fog: false }));
    lights.name = 'Illustrative_resident_groups'; lights.frustumCulled = false; lights.renderOrder = 8; group.add(lights);
  } catch (error) { moveError = error.message; }
  let currentAct = 0, lightProgress = 0;
  return {
    set(sample, time, path) {
      const active = Boolean(sample.act); root.hidden = !active; group.visible = active;
      currentAct = sample.act;
      if (!active) return;
      root.dataset.act = sample.act;
      eyebrow.textContent = `ACT ${sample.act} / 3 · ${sample.state.phase === 'today' ? 'TODAY' : 'PROPOSED END STATE'}`;
      title.textContent = ACTS[sample.act];
      sub.textContent = sample.act === 2
        ? `${fmt(evidence.moved.value)} residents move · ${fmt(evidence.mean.value * 1000)} m solver mean · ${fmt(evidence.population.value)} stay in Seattle`
        : sample.act === 3 ? 'All five worst-case zones on · Exposure comparison, no simultaneous failure simulation'
          : 'Today’s city · The Earth already has a claim on these places';
      rows.forEach((row) => row.classList.toggle('active', sample.state.allHazards || row.dataset.hazard === sample.state.hazard));
      if (lights) {
        lights.visible = sample.state.moveLights;
        if (lights.visible) {
          let start, end = 0, elapsed = 0;
          path.keyframes.forEach((key) => {
            if (key.state.moveLights && start == null) start = elapsed;
            elapsed += key.hold + key.duration;
            if (key.state.moveLights) end = elapsed;
          });
          // Arrive, then hold at receivers before the lights disappear.
          lightProgress = Math.max(0, Math.min(1, (time - start) / ((end - start) * .85)));
          samples.forEach((flow, i) => lights.geometry.attributes.position.setXYZ(i, ...lightPosition(flow, lightProgress)));
          lights.geometry.attributes.position.needsUpdate = true;
        }
      }
      moveNote.hidden = sample.act !== 2;
      moveNote.textContent = moveError ? `Move lights unavailable · ${moveError}`
        : `Lights = resident-weighted groups from committed origin/receiving cells · Nearest-capacity pairing and arcs illustrative, not solver or street routes · Mean above is the solver’s separate district-distance model`;
    },
    snapshot: () => ({ act: currentAct, planId: plan.planId, modelId: plan.modelId, stylesSHA256: plan.sha256?.['data/styles/seattle.json'], evidence, zones: zoneEdges.visibleZones(),
      lights: { count: samples.length, visible: lights?.visible ?? false, progress: lightProgress, total: allocation?.total, paired: allocation?.paired, error: moveError } }),
  };
}
