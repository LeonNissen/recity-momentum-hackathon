const node = (tag, text, cls) => {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (cls) element.className = cls;
  return element;
};
const number = (value, digits = 0) => Number.isFinite(value) ? value.toLocaleString('en', {minimumFractionDigits: digits, maximumFractionDigits: digits}) : 'Not evaluable';
const percent = value => Number.isFinite(value) ? `${number(value * 100, 1)}%` : 'Not evaluable';
const fraction = (count, total) => Number.isFinite(count) && Number.isFinite(total) ? `${number(count)}/${number(total)}${total === 0 ? ' · not evaluable' : ''}` : 'Not evaluable';
const time = value => value == null ? 'None' : new Date(typeof value === 'number' ? value * 1000 : value).toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
const modelNames = {
  chronos2_finetuned: 'Fine-tuned Chronos-2', chronos2_zero_shot: 'Pretrained Chronos-2',
  chronos3_zero_shot: 'Pretrained Chronos-3 · 473M', chronos3_large_zero_shot: 'Pretrained Chronos-3 · 1.5B',
  lightgbm_refit: 'Refit LightGBM', lightgbm: 'LightGBM', gauge_weather: 'LightGBM + past weather',
  gauge_only: 'LightGBM · gauge only', persistence: 'Last observed level', level_persistence: 'Last observed level',
  surge_persistence: 'Residual persistence + tide', tide_only: 'Tide only',
};
const modelName = name => modelNames[name] || name.replaceAll('_', ' ');
const policyNames = {median: 'Median threshold crossing', development_q90: 'Development-calibrated upper margin'};

function control(title, id, values) {
  const label = node('label', title), select = node('select');
  select.id = id;
  for (const [value, text] of values) {
    const option = node('option', text); option.value = value; select.append(option);
  }
  label.append(select);
  return {label, select};
}

function table(parent, title, headers, rows) {
  parent.append(node('h3', title));
  const wrap = node('div', null, 'table-wrap'), element = node('table', null, 'results-table'), head = node('thead'), heading = node('tr');
  for (const text of headers) { const cell = node('th', text); cell.scope = 'col'; heading.append(cell); }
  head.append(heading); element.append(head);
  const body = node('tbody');
  for (const values of rows) { const row = node('tr'); for (const text of values) row.append(node('td', text)); body.append(row); }
  element.append(body); wrap.append(element); parent.append(wrap);
}

function leadRange(values) {
  const sorted = values.filter(Number.isFinite).toSorted((a, b) => a - b);
  if (!sorted.length) return 'No correct advance warning';
  const mid = Math.floor(sorted.length / 2), median = sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
  return `${number(sorted[0], 1)} / ${number(median, 1)} / ${number(sorted.at(-1), 1)} h`;
}

export function mountExtremeWater(parent, data) {
  parent.append(node('h2', data?.title || 'Seattle extreme-water warning experiments'));
  if (!data?.datasets?.length) {
    parent.append(node('p', 'The extreme-water experiment has no completed review data available yet. The other experiment tabs remain available.', 'notice'));
    return;
  }
  parent.append(node('p', 'Historical gauge-threshold experiments, not an operational warning service. The 2026 results are a post-hoc analysis of previously scored forecasts. Historical local holdouts and unknown foundation-model pretraining overlap are labelled separately.', 'notice'));
  const controls = node('div', null, 'filter-row extreme-controls');
  const dataset = control('Experiment', 'extreme-dataset', data.datasets.map(item => [item.id, item.label]));
  dataset.select.value = (data.datasets.find(item => item.id.startsWith('historical')) || data.datasets[0]).id;
  const threshold = control('Water-level threshold', 'extreme-threshold', Object.entries(data.thresholds).map(([key, value]) => [key, `${value.label} · ${number(value.value_msl_m, 3)} m MSL`]));
  const horizon = control('Forecast ahead', 'extreme-horizon', []);
  const policy = control('Warning policy', 'extreme-policy', []);
  controls.append(dataset.label, threshold.label, horizon.label, policy.label); parent.append(controls);
  const note = node('p', null, 'source extreme-period'), samplingNotice = node('p', null, 'notice negative extreme-sampling');
  parent.append(note, samplingNotice);
  const plotSection = node('section', null, 'extreme-event-section');
  plotSection.append(node('h3', 'Real event · observed water, saved forecasts and warning times'));
  const event = control('Event', 'extreme-event', []), eventControls = node('div', null, 'filter-row');
  const focus = control('Figure window', 'extreme-focus', [['peak','Observed peak'],['episode','Whole episode']]);
  eventControls.append(event.label, focus.label); plotSection.append(eventControls);
  const figure = node('figure', null, 'extreme-event-plot'), image = node('img'), caption = node('figcaption');
  const imageLink = node('a'); imageLink.target = '_blank'; imageLink.rel = 'noopener';
  imageLink.title = 'Open the full-size event figure'; imageLink.append(image);
  image.alt = 'Observed Seattle water level, model forecasts, threshold and warning times';
  figure.append(imageLink, caption); plotSection.append(figure);
  const plotMessage = node('p', null, 'source'), eventDetails = node('div'); plotSection.append(plotMessage, eventDetails); parent.append(plotSection);
  const summary = node('div', null, 'extreme-summary'), results = node('section'); parent.append(summary, results);
  parent.append(node('p', 'Current NOS flood thresholds are applied retrospectively; this does not reconstruct historical NWS warnings. NWS severity thresholds differ. Hourly sampling misses six-minute peaks: the 2022 record is 2.585 m MSL at six-minute resolution, versus 2.570 m in hourly data. Gauge exceedances alone do not establish flooded streets, evacuation needs or people protected.', 'source'));
  const sources = node('p', null, 'source'), sourceLink = node('a', 'NOAA station and inundation reference');
  sourceLink.href = 'https://tidesandcurrents.noaa.gov/inundationdb/inundation.html?id=9447130'; sources.append(sourceLink); parent.append(sources);
  let selectedDataset, selectedReports = [], plots = [];

  function updateControls() {
    selectedDataset = data.datasets.find(item => item.id === dataset.select.value);
    const oldHorizon = horizon.select.value || '6', oldPolicy = policy.select.value || 'median';
    horizon.select.replaceChildren(); policy.select.replaceChildren();
    for (const value of [...new Set(selectedDataset.reports.map(report => report.horizon_hours))].sort((a, b) => a - b)) {
      const option = node('option', `${value} ${value === 1 ? 'hour' : 'hours'}`); option.value = value; horizon.select.append(option);
    }
    for (const value of [...new Set(selectedDataset.reports.map(report => report.policy))]) {
      const option = node('option', policyNames[value] || value); option.value = value; policy.select.append(option);
    }
    if ([...horizon.select.options].some(option => option.value === oldHorizon)) horizon.select.value = oldHorizon;
    if ([...policy.select.options].some(option => option.value === oldPolicy)) policy.select.value = oldPolicy;
  }

  function showEvent() {
    const plot = plots.find(item => item.id === event.select.value);
    figure.hidden = !plot; eventDetails.replaceChildren();
    if (!plot) {
      image.removeAttribute('src');
      plotMessage.textContent = 'No event image is available for this threshold and horizon. A period without an observed exceedance does not establish warning skill.';
      return;
    }
    const useZoom = focus.select.value === 'peak' && plot.peak_image;
    image.src = `/hazard-ml/extreme-water/${useZoom ? plot.peak_image : plot.image}`;
    imageLink.href = image.src;
    image.alt = `Seattle event peaking ${time(plot.event_peak_utc)}, ${number(plot.event_peak_msl_m, 3)} m MSL, ${plot.horizon_hours}-hour forecasts`;
    caption.textContent = useZoom ? plot.peak_caption : plot.caption;
    const level = data.thresholds[threshold.select.value];
    plotMessage.textContent = `Hourly reference peak ${number(plot.event_peak_msl_m, 3)} m MSL at ${time(plot.event_peak_utc)}. Selected threshold: ${level.label}, ${number(level.value_msl_m, 3)} m MSL.${plot.event_peak_msl_m < level.value_msl_m ? ' This peak is below the selected threshold.' : ''} The saved figure can show both policies; the tables use the policy selected above.`;
    const rows = selectedReports.map(report => {
      const match = report.evaluation.events.find(item => item.id === plot.id);
      if (!match) return [modelName(report.model), 'No matching event at selected threshold', ...Array(8).fill('—')];
      const status = !match.complete ? 'Incomplete reference context' : !match.evaluable ? 'Not evaluable · no sampled exceedance' : match.detected ? 'Detected' : 'Missed';
      return [modelName(report.model), status, number(match.covered_positive_targets), match.evaluable ? time(match.first_correct_advance_issue) : 'Not evaluable',
        !match.evaluable ? 'Not evaluable' : match.lead_hours == null ? 'No correct advance warning' : `${number(match.lead_hours, 1)} h`,
        number(match.sampled_reference_peak_m, 3), number(match.predicted_peak_error_cm, 2),
        match.predicted_peak_timing_error_hours == null ? 'Not evaluable' : `${number(match.predicted_peak_timing_error_hours, 1)} h`,
        number(match.true_peak_target_prediction_m, 3), number(match.true_peak_target_error_cm, 2)];
    });
    table(eventDetails, 'Selected event · each model', ['Predictor', 'Reference coverage / outcome', 'Sampled high targets', 'First correct advance issue', 'Lead to first crossing', 'Sampled reference peak · m MSL', 'Rolling maximum error · cm', 'Rolling peak timing error', 'Prediction at observed peak · m MSL', 'Observed-peak target error · cm'], rows);
    eventDetails.append(node('p', 'The rolling-maximum columns compare maxima over the event window; the predicted maximum can occur at another time. The observed-peak target columns instead use the forecast issued the selected horizon before that exact measured peak hour. Timing error uses the nearest equally high observed hourly peak. Sparse forecast targets can miss the peak. Warning before the first crossing of a multi-tide episode does not prove accurate prediction of its later record peak. Click the figure to open it full size.', 'source'));
  }

  function render() {
    selectedReports = selectedDataset.reports.filter(report => report.horizon_hours === Number(horizon.select.value) && report.threshold_name === threshold.select.value && report.policy === policy.select.value);
    note.textContent = `${selectedDataset.note} Forecast issue cadence: ${number(selectedDataset.sampling_hours)} h · reference period ${time(selectedDataset.period_start_utc)} to ${time(selectedDataset.period_end_utc)}. Event counts group threshold exceedances within 48 hours; they are not independent forecast rows.`;
    results.replaceChildren(); summary.replaceChildren();
    if (!selectedReports.length) {
      results.append(node('p', 'No completed model reports match this selection.', 'notice'));
      samplingNotice.hidden = true;
    } else {
      const {point, event: count} = selectedReports[0].evaluation;
      const cards = [['Hourly reference events', number(count.reference_events)], ['Complete reference events', number(count.complete_reference_events)],
        ['Events with evaluable forecast targets', fraction(count.covered_complete_events, count.complete_reference_events)],
        ['Forecast / target pairs per model', number(point.samples)]];
      for (const [label, value] of cards) { const card = node('div', null, 'extreme-summary-card'); card.append(node('span', label), node('strong', value)); summary.append(card); }
      samplingNotice.hidden = count.unevaluable_events === 0;
      samplingNotice.textContent = `Sampling and reference coverage matter: ${number(count.unevaluable_events)} of ${number(count.reference_events)} hourly reference events are not evaluable with this forecast grid and complete reference context.${point.reference_pairs === 0 && count.reference_events > 0 ? ' The hourly gauge crosses the threshold, but this horizon contains zero sampled above-threshold targets. This is missing evaluation coverage, not successful warning.' : ''}`;
      table(results, 'Warning events · fixed comparisons', ['Predictor', 'Evaluable / complete events', 'Advance warned / evaluable', 'Detected / evaluable, including late', 'Unevaluable events', 'False / all alert episodes', 'Advance lead min / median / max', 'Sampled warning-hours', 'Decision coverage / reference hours'], selectedReports.map(report => {
        const e = report.evaluation.event;
        return [modelName(report.model), fraction(e.covered_complete_events, e.complete_reference_events), fraction(e.advance_warned_complete_events, e.covered_complete_events),
          fraction(e.detected_complete_events, e.covered_complete_events), number(e.unevaluable_events), fraction(e.false_alarm_episodes, e.alert_episodes),
          e.covered_complete_events ? leadRange(e.lead_hours) : 'Not evaluable', number(e.warning_hours), `${number(e.decision_coverage_hours)}/${number(e.reference_period_hours)}`];
      }));
      results.append(node('p', 'Lead time is measured to the first observed threshold crossing, not to the peak. Only correct advance alerts enter the lead-time summary. False episodes contain no correct above-threshold target; episodes are grouped within 48 hours. A long mixed episode can contain many wrong alerts: assess point false positives and warning-hours together with episode counts. Warning-hours count sampled alert issuances × issue cadence, not a physical flood duration.', 'source'));
      table(results, 'Would an assumed preparation finish in time?', ['Predictor', 'Needs 1 h', 'Needs 3 h', 'Needs 6 h', 'Needs 12 h', 'Needs 24 h'], selectedReports.map(report => {
        const e = report.evaluation.event;
        return [modelName(report.model), ...[1, 3, 6, 12, 24].map(hours => fraction(e.ready_events[String(hours)], e.covered_complete_events))];
      }));
      results.append(node('p', 'Preparation durations are assumptions, measured to the first hourly observed crossing. The physical crossing may have happened up to one sampling interval earlier, so nominal six-hour readiness does not guarantee six full hours of real preparation. These counts do not measure evacuations, protected people or completed real actions.', 'source'));
      table(results, 'Forecast target pairs · errors and threshold decisions', ['Predictor', 'Pairs', 'Above-threshold pairs', 'TP / FP / FN', 'Precision', 'Pair recall', 'All-target MAE · cm', 'High-target MAE · cm', 'Worst high-target underprediction · cm', 'Observation ≤ decision bound'], selectedReports.map(report => {
        const p = report.evaluation.point;
        return [modelName(report.model), number(p.samples), number(p.reference_pairs), `${number(p.tp)} / ${number(p.fp)} / ${number(p.fn)}`, percent(p.precision), percent(p.recall),
          number(p.mae_cm, 2), number(p.mae_above_threshold_cm, 2), number(p.max_underprediction_above_threshold_cm, 2), percent(p.upper_coverage)];
      }));
      if (policy.select.value === 'development_q90') {
        table(results, 'Frozen development calibration', ['Predictor', 'Development pairs', 'Added margin · cm', 'Development coverage'], selectedReports.map(report => [modelName(report.model), number(report.calibration?.samples), number(report.calibration?.margin_m * 100, 2), percent(report.calibration?.development_coverage)]));
        results.append(node('p', 'The upper policy adds a nonnegative 90th-percentile development residual to the median. The margin is fixed before this evaluation and is not a guarantee of 90% coverage in storms. Forecast model choice and margins are not retuned when you change this view.', 'source'));
      }
    }
    const previousEvent = event.select.value;
    plots = selectedDataset.event_plots.filter(plot => plot.horizon_hours === Number(horizon.select.value) && (!plot.threshold_name || plot.threshold_name === threshold.select.value));
    event.select.replaceChildren();
    for (const plot of plots) { const option = node('option', `${time(plot.event_peak_utc)} · ${number(plot.event_peak_msl_m, 3)} m MSL`); option.value = plot.id; event.select.append(option); }
    if (plots.some(plot => plot.id === previousEvent)) event.select.value = previousEvent;
    event.select.disabled = plots.length === 0;
    showEvent();
  }
  dataset.select.onchange = () => { updateControls(); render(); };
  for (const select of [threshold.select, horizon.select, policy.select]) select.onchange = render;
  event.select.onchange = showEvent;
  focus.select.onchange = showEvent;
  updateControls(); render();
}
