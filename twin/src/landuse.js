import './satellite.css';
import './landuse.css';
const $ = (q) => document.querySelector(q);
const names = {building:'Building · selected types',construction_site:'Construction site',park:'Park',residential:'Residential area',other:'Other'};
let data, assetRoot = '/landuse', loadVersion = 0;
function render() {
  if (!data) return;
  const rows = data.examples.filter((e) => ($('#class').value === 'all' || e.truth === $('#class').value) && ($('#prediction-class').value === 'all' || e.prediction === $('#prediction-class').value) && ($('#outcome').value === 'all' || (e.truth === e.prediction) === ($('#outcome').value === 'correct')) && ($('#reporting').value === 'all' || (e.accepted_prediction != null) === ($('#reporting').value === 'accepted')));
  $('#count').textContent = `${rows.length} of ${data.examples.length} held-out images`;
  $('#examples').replaceChildren();
  for (const example of rows) {
    const card = document.createElement('article'); card.className = 'example';
    const img = document.createElement('img'); img.src = `${assetRoot}/${example.image}`; img.alt = `fMoW ${example.source_category} test crop`; img.loading = 'lazy';
    const frame = document.createElement('div'); frame.className = 'crop-frame'; frame.append(img);
    if (example.target_box_in_crop) { const [x,y,w,h] = example.target_box_in_crop; const box = document.createElement('div'); box.className = 'annotation'; box.style.cssText = `left:${x*100}%;top:${y*100}%;width:${w*100}%;height:${h*100}%`; box.title = 'Source annotation, not model localization'; frame.append(box); }
    const content = document.createElement('div'); content.className = 'example-info';
    const heading = document.createElement('h2'); heading.textContent = names[example.prediction];
    const reference = document.createElement('p'); reference.textContent = `Reference: ${names[example.truth]}`;
    const outcome = document.createElement('span'); outcome.className = example.truth === example.prediction ? 'match' : 'mismatch'; outcome.textContent = example.truth === example.prediction ? 'Matches annotation' : 'Does not match';
    const detail = document.createElement('p'); detail.textContent = `${example.source_category.replaceAll('_',' ')} · model score ${(example.confidence * 100).toFixed(1)}%`;
    const source = document.createElement('a'); source.href = example.source_key.startsWith('https://') ? example.source_key : `https://spacenet-dataset.s3.amazonaws.com/${example.source_key}`; source.textContent = `Original image · location ${example.location_id}`; source.target = '_blank'; source.rel = 'noopener';
    content.append(heading, reference, outcome, detail, source);
    if ('accepted_prediction' in example) { const p = document.createElement('p'); p.textContent = example.accepted_prediction == null ? 'Score rule: abstains' : 'Score rule: passes cutoff'; content.append(p); }
    card.append(frame, content); $('#examples').append(card);
  }
}
for (const id of ['class','prediction-class','outcome','reporting']) $(`#${id}`).addEventListener('change',render);
async function loadExperiment(id) {
  const version = ++loadVersion;
  const root = id === 'v2' ? '/landuse-v2' : '/landuse';
  data = undefined;
  $('#examples').replaceChildren(); $('#class-metrics').replaceChildren();
  for (const key of ['score','baseline-score','reporting-score']) $(`#${key}`).textContent = '';
  $('#count').textContent = 'Loading results…';
  for (const key of ['class','prediction-class','outcome','reporting']) $(`#${key}`).disabled = true;
  $('#error').hidden = true;
  try {
  const response = await fetch(`${root}/data.json`); if (!response.ok) throw new Error('These test results are unavailable. Run make twin-data or select the initial experiment.');
  const loaded = await response.json(); if (version !== loadVersion) return; data = loaded; assetRoot = root;
  const queues = [...new Set(data.examples.map((e) => e.source_category))].map((c) => data.examples.filter((e) => e.source_category === c));
  data.examples = Array.from({length: Math.max(...queues.map((q) => q.length))}, (_, i) => queues.map((q) => q[i]).filter(Boolean)).flat();
  for (const key of ['class','prediction-class']) {
    const all = document.createElement('option'); all.value = 'all'; all.textContent = 'All categories'; $(`#${key}`).replaceChildren(all);
    for (const cls of data.classes) { const o = document.createElement('option'); o.value = cls; o.textContent = names[cls] || cls; $(`#${key}`).append(o); }
  }
  $('#outcome').value = 'all'; $('#reporting').value = 'all'; $('#reporting-filter').hidden = !data.thresholded_metrics;
  const m = data.test_metrics; $('#score').textContent = `${data.setup.model} · seed ${data.setup.seed} · ${m.samples} ${id === 'v2' ? 'fresh final' : 'earlier held-out'} crops · ${(m.accuracy * 100).toFixed(1)}% reference agreement · macro F1 ${m.macro_f1.toFixed(3)}`;
  const baseline = data.baseline?.test_metrics;
  $('#baseline-score').textContent = baseline ? `Initial checkpoint on the SAME fresh sites: ${(baseline.accuracy * 100).toFixed(1)}% agreement · macro F1 ${baseline.macro_f1.toFixed(3)}` : '';
  const reporting = data.thresholded_metrics;
  $('#reporting-score').textContent = reporting ? `Validation-derived score rule: ${reporting.accepted} / ${reporting.samples} predictions accepted · ${reporting.accepted_accuracy == null ? 'no accepted cases' : `${(reporting.accepted_accuracy * 100).toFixed(1)}% agreement among accepted cases`}. All other predictions are still visible.` : '';
  $('#class-metrics').replaceChildren();
  for (const cls of data.classes) { const row = m.per_class[cls]; const p = document.createElement('p'); p.textContent = `${names[cls]} · precision ${(row.precision*100).toFixed(1)}% · recall ${(row.recall*100).toFixed(1)}% · ${row.support} test crops`; $('#class-metrics').append(p); }
  for (const key of ['class','prediction-class','outcome','reporting']) $(`#${key}`).disabled = false;
  render();
  } catch(e) { if (version === loadVersion) { $('#count').textContent = 'Results unavailable'; $('#error').hidden = false; $('#error').textContent = e.message; } }
}
$('#experiment').addEventListener('change', () => loadExperiment($('#experiment').value));
await loadExperiment($('#experiment').value);
