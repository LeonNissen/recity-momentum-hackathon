const names = {chronos2_finetuned: 'Chronos-2 point', lightgbm_weather: 'Weather-LightGBM point', blend_mae: 'Average-error blend point', blend_surge: 'Surge-weighted blend point', chronos2_native_q90: 'Chronos-2 native q0.9 · upper forecast'};
const el = (tag, text) => { const node = document.createElement(tag); if (text != null) node.textContent = text; return node; };
const n = (value, digits = 0) => Number.isFinite(value) ? value.toFixed(digits) : 'Not evaluable';
const fraction = (count, total) => total ? `${count}/${total}` : `${count}/${total} · not evaluable`;

export function iterationRows(data, horizon, threshold, policy) {
  return data.reports.filter(row => row.horizon_hours === Number(horizon) && row.threshold_name === threshold && row.policy === policy);
}

export function mountForecastIteration(parent, data) {
  const section = el('section'); section.className = 'forecast-iteration';
  section.append(el('h2', 'Frozen follow-up · blends and native upper forecast'));
  section.append(el('p', 'Retrospective 2022–2024 comparison on already-known events, separate from the live forecast. Selection uses 2020 only; additional error margins use 2021 only. No new training, blind test or operational winner. Foundation-pretraining overlap is unknown.'));
  if (!data) { section.append(el('p', 'Frozen comparison unavailable in this build')); parent.append(section); return; }
  const controls = el('div'); controls.className = 'filter-row';
  function control(title, id, options) {
    const label = el('label', title), select = el('select'); select.id = id;
    for (const [value, text] of options) { const option = el('option', text); option.value = value; select.append(option); }
    label.append(select); controls.append(label); return select;
  }
  const horizon = control('Ahead', 'iteration-horizon', [[1,'1 hour'],[6,'6 hours'],[24,'24 hours']]); horizon.value = '6';
  const threshold = control('NOS threshold', 'iteration-threshold', [['minor','Minor · 2.078 m MSL'],['moderate','Moderate · 2.343 m MSL'],['major','Major · 2.748 m MSL']]);
  const policy = control('Policy', 'iteration-policy', [['development_q90','Added 2021 empirical upper margin'],['unaltered','Unaltered forecast']]);
  const results = el('div'); section.append(controls, results); parent.append(section);
  function render() {
    results.replaceChildren();
    const table = el('table'); table.className = 'results-table';
    const head = el('tr');
    for (const text of ['Predictor','Advance / evaluable episodes','False / all alert episodes','False-positive target pairs','Warning-hours','All pairs','Point MAE · cm','Added margin · cm']) head.append(el('th', text));
    table.append(head);
    for (const row of iterationRows(data, horizon.value, threshold.value, policy.value)) {
      const point = row.evaluation.point, event = row.evaluation.event, tr = el('tr');
      const values = [names[row.model], fraction(event.advance_warned_complete_events, event.covered_complete_events),
        fraction(event.false_alarm_episodes, event.alert_episodes), n(point.fp), n(event.warning_hours), n(point.samples),
        row.model === 'chronos2_native_q90' ? 'Upper forecast, not point MAE' : n(point.mae_cm, 3),
        policy.value === 'unaltered' ? '0' : n(row.calibration.margin_m * 100, 3)];
      for (const text of values) tr.append(el('td', text));
      table.append(tr);
    }
    const wrap = el('div'); wrap.className = 'table-wrap'; wrap.append(table); results.append(wrap);
    results.append(el('p', 'Warning-hours count hourly alert issuances, not flood duration. The native q0.9 is already an upper forecast; its extra margin is a separate calibration. Empty event denominators remain not evaluable. All 90 comparisons and five candidates are retained.'));
    for (const model of ['blend_mae','blend_surge']) {
      const weight = data.selection[model][horizon.value].neural_weight;
      results.append(el('p', `${names[model]}: ${Math.round(weight * 100)}% Chronos-2 + ${Math.round((1-weight)*100)}% LightGBM, selected on 2020`));
    }
    const details = el('details'); details.append(el('summary', 'Frozen source SHA-256 evidence'));
    for (const [name, hash] of Object.entries(data.source_sha256)) details.append(el('p', `${name}: ${hash}`));
    results.append(details);
  }
  horizon.onchange = threshold.onchange = policy.onchange = render;
  render();
}
