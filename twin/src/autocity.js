// Autocity, the home page (tools/autocity/README.md): find a boundary, start the background run, follow it stage by
// stage (#i172), and see the finished city in 3D with what improved, in the same page (#i173).
import { Map as MapLibreMap, NavigationControl, setWorkerUrl } from 'maplibre-gl';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import 'maplibre-gl/dist/maplibre-gl.css';
import './autocity.css';
import embeddedStyles from './autocity-embed.css?inline';
import { cityHref, cityRoute, clock, elapsed, hazardRows, n, newEvents, outlineFeature, parsePlace, pct, resultCity, resultRows, ruleLines, stepper,
  styleName, twinHref, viewerFacts } from './autocity-model.js';

setWorkerUrl(maplibreWorkerUrl);
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const state = { candidates: [], chosen: null, job: null, seen: 0, timer: null, known: [], shown: null };

// Only the generator needs a second WebGL context and an external basemap.
let map, ready;
function initMap() {
  if (map) return;
  map = new MapLibreMap({ container: 'map', style: 'https://tiles.openfreemap.org/styles/positron', center: [-100, 40], zoom: 2.5 });
  map.addControl(new NavigationControl(), 'bottom-right');
  ready = new Promise((resolve) => map.once('load', resolve));
}

/** pick: search and boundaries · run: the progress card over the map · result: the 3D city and its improvements. */
function view(name) {
  document.body.dataset.view = name;
  for (const id of ['#hero', '#search', '#known']) $(id).hidden = name !== 'pick';
  if (name !== 'pick') $('#candidates').hidden = true;
  $('#new-city').hidden = name === 'pick';
  if (name === 'run') revealMap();
  $('#twin').hidden = name !== 'result';
  $('#generator-nav').hidden = name === 'result';
  $('#city-switch').hidden = $('#plan-toggle').hidden = name !== 'result';
  $('#improvements').hidden = true;
  $('#map').hidden = name === 'result';
  if (name === 'result') {
    $('#job').hidden = true;
    map?.remove();
  } else map?.resize();
}

async function api(path, body) {
  const reply = await fetch(`/api/${path}`, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  if (!reply.headers.get('content-type')?.includes('application/json')) {
    throw new Error('The city service is unavailable. Start Autocity to generate a plan.');
  }
  const data = await reply.json();
  if (!reply.ok) throw new Error(data.error || `HTTP ${reply.status}`);
  return data;
}

// --- 1 · pick a place ------------------------------------------------------------------

/** The map stays hidden until the first search (#i180); then it opens above the input. */
function revealMap() {
  initMap();
  if (document.body.classList.contains('searched')) return;
  document.body.classList.add('searched');
  requestAnimationFrame(() => map.resize());
}

async function showOutlines() {
  await ready;
  const features = state.candidates.map(outlineFeature).filter(Boolean);
  const data = { type: 'FeatureCollection', features };
  if (map.getSource('outlines')) map.getSource('outlines').setData(data);
  else {
    map.addSource('outlines', { type: 'geojson', data });
    map.addLayer({ id: 'fill', type: 'fill', source: 'outlines', paint: { 'fill-color': '#c96442', 'fill-opacity': 0.12 } });
    map.addLayer({ id: 'line', type: 'line', source: 'outlines', paint: { 'line-color': '#c96442', 'line-width': 1.5 } });
  }
  highlight();
}

function highlight() {
  if (!map.getLayer('line')) return;
  const ref = state.chosen ? state.chosen.ref : '';
  map.setPaintProperty('line', 'line-width', ['case', ['==', ['get', 'ref'], ref], 3, 1]);
  map.setPaintProperty('fill', 'fill-opacity', ['case', ['==', ['get', 'ref'], ref], 0.22, 0.06]);
  if (state.chosen && state.chosen.bbox) {
    const [w, s, e, nn] = state.chosen.bbox;
    map.fitBounds([[w, s], [e, nn]], { padding: 60, duration: 800 });
  }
}

function renderCandidates() {
  const box = $('#candidates');
  box.hidden = !state.candidates.length;
  box.querySelector('ul').innerHTML = state.candidates.map((c, i) => `
    <li data-i="${i}" class="${state.chosen === c ? 'on' : ''} ${c.problems.length ? 'blocked' : ''}">
      <strong>${esc(c.name)}</strong><br><small>${n(c.area_km2)} km² · admin level ${esc(c.admin_level)} · ref <code>${esc(c.ref)}</code></small>
      ${c.problems.map((p) => `<div class="problem">${esc(p)}</div>`).join('')}
    </li>`).join('');
  $('#go').disabled = !state.chosen || state.chosen.problems.length > 0 || isRunning();
}

const isRunning = () => state.job && ['queued', 'running'].includes(state.job.state) && state.job.kind === 'run';
const cityName = (key) => (state.known.find((c) => c.key === key) || {}).name || styleName(key);

// --- 2 · follow a job ------------------------------------------------------------------

function renderJob(job) {
  const box = $('#job');
  box.hidden = false;
  box.className = `${job.kind} ${job.state}`;
  const live = ['queued', 'running'].includes(job.state);
  $('#job-title').textContent = job.kind === 'locate'
    ? `Finding ${job.params.name}`
    : `${live ? 'Improving' : job.state === 'failed' ? 'Stopped:' : 'Improved'} ${job.params.name || job.params.key}`;
  $('#stages').hidden = job.kind !== 'run';
  if (job.kind === 'run') {
    $('#stages').innerHTML = stepper(job).map((s) => `<li class="${s.state}" data-stage="${s.name}">
      <span class="dot" aria-hidden="true"></span><b>${esc(s.label)}</b>
      <small class="time">${s.seconds ? clock(s.seconds) : ''}</small>
      ${s.calls ? `<small class="calls">${s.calls} agent call${s.calls === 1 ? '' : 's'}</small>` : ''}
      ${s.detail && s.state !== 'pending' ? `<div class="detail">${esc(s.detail)}</div>` : ''}</li>`).join('');
  }
  $('#activity').hidden = !live;
  $('#activity-text').textContent = (job.activity && job.activity.text) || (job.state === 'queued' ? 'Waiting to start' : 'Working');
  $('#cost').textContent = job.cost_usd ? `Agent usage so far: $${job.cost_usd.toFixed(2)} (API-equivalent)` : '';
  const log = $('#log ol');
  for (const e of newEvents(job, state.seen)) {
    const li = document.createElement('li');
    li.className = e.kind;
    li.innerHTML = `<time>${esc(e.t)}</time>${esc(e.text)}`;
    log.append(li);
  }
  state.seen = (job.events || []).length;
  let html = '';
  if (job.state === 'failed') html = `<p class="error">${esc(job.error)}</p><p><a href="/new">Try another city</a></p>`;
  if (job.kind === 'run' && job.state === 'done' && job.result && !job.result.style) html = resultTable(job.result);
  $('#result').innerHTML = html;
  tick();
}

/** The running stage's clock and the age of the activity line, every second between polls. */
function tick() {
  const job = state.job;
  if (!job || !['queued', 'running'].includes(job.state)) return;
  const running = (job.stages || []).find((s) => s.state === 'running');
  if (running) {
    const li = document.querySelector(`#stages li[data-stage="${running.name}"] .time`);
    if (li) li.textContent = clock(elapsed(running.started, job));
  }
  const since = job.activity && job.activity.since;
  $('#activity-time').textContent = since ? clock(elapsed(since, job)) : '';
}
setInterval(tick, 1000);

async function poll(id) {
  clearTimeout(state.timer);
  try {
    const job = await api(`jobs/${id}`);
    job.receivedAt = Date.now();
    state.job = job;
    renderJob(job);
    if (job.kind === 'locate' && job.state === 'done') {
      state.candidates = job.result.candidates;
      state.chosen = state.candidates.find((c) => !c.problems.length) || state.candidates[0];
      $('#job').hidden = true;
      renderCandidates();
      showOutlines();
    }
    if (job.kind === 'run') {
      if (['queued', 'running'].includes(job.state)) view('run');
      fitCity(job.params.key, job.params.bbox);
    }
    const city = resultCity(job);
    if (city && job.result.style) {
      await loadKnown();
      history.replaceState(null, '', cityHref(city));
      showResult(job.result, job.params.name);
      return;
    }
    if (['queued', 'running'].includes(job.state)) state.timer = setTimeout(() => poll(id), 1500);
    else renderCandidates();
  } catch (error) {
    $('#job').hidden = false;
    $('#result').innerHTML = `<p class="error">${esc(error.message)}. Is the API running? <code>make autocity</code></p>`;
    state.timer = setTimeout(() => poll(id), 4000);
  }
}

async function start(kind, body) {
  state.seen = 0;
  $('#log ol').innerHTML = '';
  $('#result').innerHTML = '';
  try {
    const { job } = await api(kind, body);
    history.replaceState(null, '', `?job=${job}`);
    poll(job);
  } catch (error) {
    $('#job').hidden = false;
    $('#job-title').textContent = 'Could not start';
    $('#result').innerHTML = `<p class="error">${esc(error.message)}</p>`;
  }
}

/** Frame the city being improved: from the chosen boundary, else from its registry entry once it exists. */
async function fitCity(key, bbox) {
  if (state.fitted === key) return;
  const box = bbox || (state.known.find((c) => c.key === key) || {}).bbox;
  if (!box) return;
  state.fitted = key;
  await ready;
  const [w, s, e, nn] = box;
  map.fitBounds([[w, s], [e, nn]], { padding: 60, duration: 0 });
}

// --- 3 · the result --------------------------------------------------------------------

/** The plain table of styles, for a finished run without a valid style (no 3D model to show). */
function resultTable(result) {
  const rows = resultRows(result).map((r) => `<tr><td class="${r.best ? 'best' : ''}">${esc(styleName(r.name === 'Today' ? 'today' : r.name))}${r.valid ? '' : ' (invalid)'}</td>
    <td>${n(r.total)}</td><td>${r.name === 'Today' ? '' : `−${pct(r.reduction)}`}</td><td>${n(r.moved)}</td></tr>`).join('');
  return `<p class="hint">No style passed the checks, so there is no 3D model. Residents in worst-case zones:</p>
    <table><tr><th>Plan</th><th>In zones</th><th>Change</th><th>Moved</th></tr>${rows}</table>
    ${result.map_url ? `<a href="${esc(result.map_url.replace(/^\//, './'))}">Open it in the map explorer</a>` : ''}`;
}

function showResult(result, name) {
  if (state.shown === result.city) return;
  state.shown = result.city;
  const title = name || cityName(result.city);
  document.title = `${title} · Recity`;
  $('#city-name').textContent = title;
  renderCities();
  const frame = $('#twin');
  retryOnce(frame);
  document.body.classList.remove('viewer-styled');
  setupViewer(frame);
  borrowViewerFacts(frame);
  $('#improvements').innerHTML = result.summary ? improvementsHtml(result, title) :
    '<div class="eyebrow">Seattle · Proposed</div><h2>Compact Sponge</h2><section id="viewer-facts">Opening the model…</section>';
  const url = new URL(twinHref(result), location.origin);
  url.searchParams.set('autocity', '1');
  url.hash = location.hash;
  frame.src = url.href;
  view('result');
}

/** The viewer marks a failed start with html.unavailable and shows a still image. A first start can fail for a
 * transient reason (a dependency still bundling, a file being rebuilt), so the page reloads it once by itself. */
function retryOnce(frame) {
  let retried = false;
  frame.addEventListener('load', () => {
    const began = Date.now();
    const watch = setInterval(() => {
      const root = frame.contentDocument && frame.contentDocument.documentElement;
      if (!root) return; // not parsed yet: keep watching
      if (root.classList.contains('ready') || Date.now() - began > 120000) return clearInterval(watch);
      if (root.classList.contains('unavailable')) {
        clearInterval(watch);
        if (!retried) { retried = true; frame.contentWindow.location.reload(); }
      }
    }, 500);
  });
}

function setPlan(open) {
  $('#improvements').hidden = !open;
  $('#plan-toggle').setAttribute('aria-expanded', String(open));
  if (open) {
    const doc = $('#twin').contentDocument;
    doc?.querySelector('#hazards-toggle[aria-expanded="true"]')?.click();
    $('#improvements').focus({ preventScroll: true });
  }
}

function dismiss(event) {
  if (event.key !== 'Escape') return;
  if (!$('#improvements').hidden) {
    setPlan(false);
    $('#plan-toggle').focus();
  }
}

function setupViewer(frame) {
  frame.addEventListener('load', () => {
    const doc = frame.contentDocument;
    if (!doc?.querySelector('.switch')) return;
    const style = doc.createElement('style');
    style.textContent = embeddedStyles;
    doc.head.append(style);
    document.body.classList.add('viewer-styled');
    addPanelToggle(doc);
    const hazards = doc.querySelector('#hazards-toggle');
    hazards.innerHTML = 'Hazards<span class="shortcut"> · Z</span>';
    hazards.title = 'Hazards (Z)';
    const controls = doc.querySelector('[popovertarget="controls"]');
    controls.title = 'Map controls';
    controls.setAttribute('aria-label', 'Map controls');
    controls.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true" style="vertical-align:middle"><path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2.5"/><circle cx="15" cy="17" r="2.5"/></svg>';
    // Let map inspection and the viewer's own right-side panels take precedence.
    doc.addEventListener('pointerdown', (event) => {
      if (!event.target.closest('.switch')) setPlan(false);
      if ($('#cities').matches(':popover-open')) $('#cities').hidePopover();
    }, true);
    doc.addEventListener('keydown', dismiss);
    hazards.addEventListener('click', () => setPlan(false));
    const sync = () => {
      $('#app-header').hidden = doc.body.classList.contains('clean');
      if ($('#app-header').hidden) setPlan(false);
    };
    new MutationObserver(sync).observe(doc.body, { attributes: true, attributeFilter: ['class'] });
    sync();
  });
}

/** A "Layers" button in the viewer's bottom bar, next to "Hazards", that folds the left panel away and back (#i180). */
function addPanelToggle(doc) {
  const aside = doc.querySelector('aside');
  const nav = doc.querySelector('footer nav');
  if (!aside || !nav || doc.querySelector('#layers-toggle')) return;
  const button = doc.createElement('button');
  button.id = 'layers-toggle';
  button.textContent = 'Layers';
  button.title = 'Show or hide the layers panel';
  const show = (open) => {
    aside.style.display = open ? '' : 'none';
    button.setAttribute('aria-pressed', String(open));
    button.setAttribute('aria-expanded', String(open));
  };
  button.addEventListener('click', () => show(aside.style.display === 'none'));
  show(false);
  nav.insertBefore(button, doc.querySelector('#hazards-toggle') || nav.querySelector('[popovertarget="controls"]'));
}

/** Once the viewer is ready, its plan note and additional figures join the city plan (#i180). */
function borrowViewerFacts(frame) {
  frame.addEventListener('load', () => {
    const began = Date.now();
    const watch = setInterval(() => {
      const doc = frame.contentDocument;
      const root = doc && doc.documentElement;
      if (!root) return;
      if (!root.classList.contains('ready')) {
        if (Date.now() - began > 120000 || root.classList.contains('unavailable')) clearInterval(watch);
        return;
      }
      clearInterval(watch);
      const facts = [...doc.querySelectorAll('#summary dt')].map((dt) => [dt.textContent, dt.nextElementSibling?.textContent]);
      const rows = $('#improvements .headline') ? viewerFacts(facts) : facts;
      const note = (doc.querySelector('#design-note')?.textContent || '').trim();
      const box = $('#viewer-facts');
      if (!box || (!rows.length && !note)) return;
      box.innerHTML = `<h3>In the 3D model</h3>${note ? `<p class="note">${esc(note)}</p>` : ''}
        <dl class="facts">${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>`;
      box.hidden = false;
    }, 400);
  });
}

function improvementsHtml(result, title) {
  const today = result.summary.today;
  const best = result.summary.styles[result.style];
  const rows = hazardRows(result);
  const top = Math.max(1, ...rows.map((r) => r.today));
  const bars = rows.map((r) => `<li><span>${esc(r.name)}</span>
      <div class="bar"><i class="today" style="width:${(100 * r.today) / top}%"></i><i class="after" style="width:${(100 * r.after) / top}%"></i></div>
      <small>${n(r.today)} → <b>${n(r.after)}</b></small></li>`).join('');
  const others = resultRows(result).filter((r) => r.name !== 'Today').map((r) => `<tr><td class="${r.best ? 'best' : ''}">${esc(styleName(r.name))}${r.best ? ' ★' : ''}${r.valid ? '' : ' (fails a check)'}</td>
    <td>${n(r.total)}</td><td>−${pct(r.reduction)}</td><td>${n(r.moved)}</td></tr>`).join('');
  const rules = result.rules;
  const lines = ruleLines(rules);
  const base = result.baseline;
  const gain = base && base.total > best.total
    ? `<p>Default rules left <b>${n(base.total)}</b> residents in zones; the agent's settings leave <b>${n(best.total)}</b>.</p>` : '';
  return `
    <div class="eyebrow">${esc(title)} · proposed</div>
    <h2>${esc(styleName(result.style))}</h2>
    <div class="headline">
      <div><b>${n(best.moved)}</b><small>residents relocated in the plan</small></div>
      <div><b>−${pct(best.reduction)}</b><small>people in worst-case zones<br>${n(today.total)} → ${n(best.total)}</small></div>
      ${best.mean_move_km !== undefined ? `<div><b>${(best.mean_move_km ?? 0).toFixed(1)} km</b><small>average move</small></div>` : ''}
    </div>
    <h3>Residents in each zone <small>today → proposed</small></h3>
    <ul class="bars">${bars}</ul>
    <section id="viewer-facts" hidden></section>
    ${result.city === 'seattle' ? '' : `<h3>What the agent tuned${result.trials ? ` <small>${result.trials} solver runs</small>` : ''}</h3>
    ${gain}
    ${lines.length ? `<ul class="rules">${lines.map((l) => `<li>${esc(l)}</li>`).join('')}</ul>` : '<p class="hint">The team\'s default rules were kept.</p>'}
    ${rules && rules.why ? `<blockquote>${esc(rules.why)}</blockquote>` : ''}`}
    <details><summary>All four styles</summary>
      <table><tr><th>Style</th><th>In zones</th><th>Change</th><th>Moved</th></tr>${others}</table></details>
    <p class="hint">Our model on PangeAI toolkit grids, every number with a receipt. The 3D buildings are illustrative forms.</p>
    <p class="links"><a href="${esc(result.twin_url)}" target="_blank" rel="noopener">Open standalone viewer ↗</a></p>`;
}

async function openResult(key) {
  // The curated Seattle model is available even when the city-generation API is offline.
  if (key === 'seattle') {
    showResult({ city: key, twin_url: '/future.html' }, 'Seattle');
    try {
      const result = await api('cities/seattle/result');
      if (result.style !== 'compact_sponge') return;
      const facts = $('#viewer-facts');
      $('#improvements').innerHTML = improvementsHtml(result, 'Seattle');
      if (facts.querySelector('dl')) $('#viewer-facts').replaceWith(facts);
    } catch { /* The viewer supplies its own plan figures. */ }
    return;
  }
  try {
    const result = await api('cities/' + encodeURIComponent(key) + '/result');
    if (!result.style || state.known.find(c => c.key === key)?.has_model === false) {
      revealMap();
      $('#job').hidden = false;
      $('#job-title').textContent = cityName(key) + ' has no saved 3D model here';
      $('#result').innerHTML = '<a href="' + esc(result.map_url) + '">Open the plan in the map explorer</a>';
      return;
    }
    showResult(result);
  } catch (error) {
    revealMap();
    $('#job').hidden = false;
    $('#job-title').textContent = 'No result for ' + key;
    $('#result').innerHTML = '<p class="error">' + esc(error.message) + '</p><p><a href="/new">Pick a city</a></p>';
  }
}

function renderCities() {
  const cities = [{ key: 'seattle', name: 'Seattle', country: 'US' }, ...state.known.filter(c => c.key !== 'seattle' && c.has_model !== false)];
  const links = cities.map(c =>
    `<a href="${cityHref(c.key)}" ${state.shown === c.key ? 'aria-current="page"' : ''}>${esc(c.name)} <small>${c.key === 'seattle_us' ? 'Generated' : esc(c.country)}</small></a>`);
  $('#city-list').innerHTML = links.join('');
  $('#known ul').innerHTML = links.map(link => '<li>' + link + '</li>').join('');
}

async function loadKnown() {
  try { state.known = (await api('cities')).cities; }
  catch { /* Keep Seattle available. */ }
  renderCities();
}

// The send button wakes up once there is something to send, as in a chat box.
const sendButton = $('#search button');
$('#search input').addEventListener('input', (event) => { sendButton.disabled = !event.target.value.trim(); });

$('#search').addEventListener('submit', (event) => {
  event.preventDefault();
  const place = parsePlace(new FormData(event.target).get('q'));
  if (!place.name) return;
  state.candidates = [];
  state.chosen = null;
  renderCandidates();
  revealMap();
  start('locate', place);
});

$('#candidates ul').addEventListener('click', (event) => {
  const li = event.target.closest('li');
  if (!li) return;
  state.chosen = state.candidates[Number(li.dataset.i)];
  renderCandidates();
  highlight();
});

$('#go').addEventListener('click', () => {
  const c = state.chosen;
  if (!c) return;
  state.candidates = [];
  renderCandidates();
  start('run', { ref: c.ref, key: c.key, name: c.name, country: c.country, country_iso2: c.country_iso2, bbox: c.bbox });
});

$('#city-switch').addEventListener('click', () => setPlan(false));
$('#plan-toggle').addEventListener('click', () => setPlan($('#improvements').hidden));
document.addEventListener('keydown', dismiss);

const route = cityRoute(location.pathname, location.search);
const known = loadKnown();
if (route.job) {
  revealMap();
  poll(route.job);
} else if (route.city === 'seattle') openResult(route.city);
else if (route.city) known.then(() => openResult(route.city));
