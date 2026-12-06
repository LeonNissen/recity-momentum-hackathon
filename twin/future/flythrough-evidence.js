// Pure evidence/animation calculations, shared by browser playback and tests.
export const HAZARD_COLORS = { flood_river: '#63c8ff', flood_coast: '#66efe4', landslide: '#ff88bc', liquefaction: '#e4b0ff', wildfire: '#ffb362' };
export const ACTS = ['', 'Earth attacks', 'The city moves, but barely', 'Worst case on'];

// Keep requested physical cases in the shot file, but never borrow a previous
// plan's retention fields. Its scored source zones remain usable while the
// physical model owner refreshes the committed scenario manifests.
export function currentScenarioPath(raw, styleHash, scenarios) {
  const path = structuredClone(raw);
  if (path.city !== 'seattle') return path;
  path.keyframes.forEach((key, index) => {
    const id = key.state?.simulation?.id;
    if (!['physical_river', 'physical_coast'].includes(id)) return;
    if (styleHash && scenarios[id]?.inputs?.style_sha256 === styleHash) return;
    key.state.simulation = { id: id === 'physical_river' ? 'river' : 'off', time: 1, playing: false };
    const closing = index === path.keyframes.length - 1 ? 'The Earth gets room. Seattle stays home. · ' : '';
    key.caption = closing + (id === 'physical_river'
      ? '500-year toolkit river map · Physical scenario awaits a current-plan rerun; toolkit zones remain the scoring reference'
      : 'Toolkit coastal worst-case zone edges · Closed-lock physical scenario awaits a current-plan rerun · Exposed buildings still count');
  });
  return path;
}
const metric = (value) => {
  if (!value?.receipt || !Number.isFinite(value.value)) throw Error('Pitch evidence needs a finite value and receipt');
  return { ...value };
};
export function pitchEvidence(numbers) {
  if (numbers.city !== 'seattle' || numbers.style !== 'compact_sponge') throw Error('Pitch evidence must describe Seattle compact_sponge');
  return {
    population: metric(numbers.residents), moved: metric(numbers.moved), mean: metric(numbers.mean_move_km), within: metric(numbers.within_3km),
    rows: Object.keys(HAZARD_COLORS).map((id) => {
      const row = numbers.hazards.find((h) => h.hazard === id && h.scored);
      if (!row) throw Error('Missing pitch hazard: ' + id);
      return { id, label: row.label, today: metric(row.residents_today), plan: metric(row.residents_after),
        buildingsToday: metric(row.buildings_today), buildingsPlan: metric(row.buildings_after) };
    }),
  };
}

// Reconstruct an explicitly illustrative allocation from the committed cell
// marginals. This is NOT the solver's district transport, a street route or a
// household observation. Never use these pairings to report the solver distance.
export function pairMoveCells(cells) {
  const donors = cells.filter((c) => c.before - c.after > .001).map((c) => ({ ...c, amount: c.before - c.after }));
  const receivers = cells.filter((c) => c.after - c.before > .001).map((c) => ({ ...c, room: c.after - c.before }));
  const total = donors.reduce((n, c) => n + c.amount, 0), capacity = receivers.reduce((n, c) => n + c.room, 0);
  if (Math.abs(total - capacity) > 2) throw Error('Move-cell population is not conserved');
  const flows = [];
  for (const from of donors) {
    let remaining = from.amount;
    while (remaining > .001) {
      let to, distance = Infinity;
      for (const candidate of receivers) {
        if (candidate.room <= .001) continue;
        const d = (candidate.x - from.x) ** 2 + (candidate.y - from.y) ** 2;
        if (d < distance) { distance = d; to = candidate; }
      }
      if (!to) break; // Sub-person rounding discrepancy, already bounded above.
      const residents = Math.min(remaining, to.room);
      flows.push({ from, to, residents });
      to.room -= residents; remaining -= residents;
    }
  }
  return { total, paired: flows.reduce((n, f) => n + f.residents, 0), flows };
}

// Equal resident-weight samples; a light is a group, never one observed person.
export function sampleMoveLights(allocation, count = 1400) {
  if (!allocation.flows.length || allocation.paired <= 0) return [];
  const lights = [], weight = allocation.paired / count;
  let index = 0, end = allocation.flows[0].residents;
  for (let i = 0; i < count; i++) {
    const at = (i + .5) * weight;
    while (index + 1 < allocation.flows.length && at > end) end += allocation.flows[++index].residents;
    lights.push({ ...allocation.flows[index], weight });
  }
  return lights;
}

export function lightPosition(flow, progress) {
  const t = Math.max(0, Math.min(1, progress)), a = t * t * (3 - 2 * t);
  return [flow.from.x + (flow.to.x - flow.from.x) * a,
    (flow.from.z || 0) + ((flow.to.z || 0) - (flow.from.z || 0)) * a + 35 + Math.sin(Math.PI * a) * 30,
    -(flow.from.y + (flow.to.y - flow.from.y) * a)];
}
