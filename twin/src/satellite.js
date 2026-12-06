import './satellite.css';

const $ = (q) => document.querySelector(q);
const asset = (p) => `/satellite/${p}`;
const percent = (n) => `${(n * 100).toFixed(1)}%`;
let data;
const params = new URLSearchParams(location.search);
function option(value, text) { const o = document.createElement('option'); o.value = value; o.textContent = text; return o; }
function image(id, path) { const el = $(`#${id}`); el.src = asset(path); el.onerror = () => { $('#error').hidden = false; $('#error').textContent = 'An image could not be loaded. Rebuild the local satellite data with make twin-data.'; }; }
function render() {
  const city = data.cities.find((c) => c.id === $('#city').value);
  const scene = city.years.find((y) => y.year === $('#year').value);
  $('#error').hidden = true;
  for (const key of ['rgb', 'prediction', 'reference']) image(key, scene[key]);
  image('wipe-rgb', scene.rgb); image('wipe-prediction', scene.prediction);
  $('#scene-info').textContent = `Acquired ${scene.date} · ${scene.width} × ${scene.height} cells`;
  $('#metrics').textContent = `Reference agreement ${percent(scene.accuracy)} · Built-up F1 ${scene.built_f1.toFixed(3)} · ${scene.cells.toLocaleString('en-US')} scored cells`;
  $('#source').textContent = `Scene receipt: ${scene.scene_call_id} · Tile bounds (west, south, east, north): ${city.bbox.join(', ')}`;
  const failure = data.failures?.find((f) => f.city === city.id && String(f.year) === scene.year);
  $('#failure').hidden = !failure;
  if (failure) $('#failure img').src = asset(failure.chip);
  $('#finds').replaceChildren();
  for (const find of (data.finds || []).filter((f) => f.city === city.id)) {
    const card = document.createElement('figure');
    const img = document.createElement('img'); img.src = asset(find.chip); img.alt = `${find.id}: ${find.class} in ${find.hazard}`; img.loading = 'lazy';
    const caption = document.createElement('figcaption');
    caption.textContent = `${find.id} · ${find.class} · ${find.hazard.replaceAll('_', ' ')} · ${find.scene_date} · ${find.lat}, ${find.lon}`;
    card.append(img, caption); $('#finds').append(card);
  }
  $('#zoom').value = '1'; zoom();
  const query = new URLSearchParams({ city: city.id, year: scene.year }); history.replaceState(null, '', `?${query}`);
}
function selectCity(year = '2025') {
  const city = data.cities.find((c) => c.id === $('#city').value);
  $('#year').replaceChildren(...city.years.map((y) => option(y.year, y.year)));
  $('#year').value = city.years.some((y) => y.year === year) ? year : city.years.at(-1).year;
  render();
}
function zoom() {
  document.querySelectorAll('.viewport img').forEach((img) => { img.style.width = `${Number($('#zoom').value) * 100}%`; });
  document.querySelectorAll('.viewport').forEach((view) => { view.scrollTop = 0; view.scrollLeft = 0; });
}
$('#city').addEventListener('change', () => selectCity($('#year').value));
$('#year').addEventListener('change', render);
$('#zoom').addEventListener('change', zoom);
$('#reveal').addEventListener('input', () => {
  const value = $('#reveal').value;
  $('#wipe-prediction').style.clipPath = `inset(0 ${100 - value}% 0 0)`;
  $('#wipe-line').style.left = `${value}%`;
});
let scrolling = false;
document.querySelectorAll('.viewport').forEach((view) => view.addEventListener('scroll', () => {
  if (scrolling) return;
  scrolling = true;
  document.querySelectorAll('.viewport').forEach((other) => { if (other !== view) { other.scrollTop = view.scrollTop; other.scrollLeft = view.scrollLeft; } });
  requestAnimationFrame(() => { scrolling = false; });
}));
document.querySelectorAll('[data-city]').forEach((button) => button.addEventListener('click', () => {
  $('#city').value = button.dataset.city; selectCity(button.dataset.year); $('.panels').scrollIntoView({ behavior: 'smooth', block: 'start' });
}));
try {
  const response = await fetch('/satellite/data.json');
  if (!response.ok) throw new Error('Satellite data is unavailable. Run make twin-data and reload.');
  data = await response.json();
  $('#city').replaceChildren(...data.cities.map((c) => option(c.id, c.name)));
  $('#city').value = data.cities.some((c) => c.id === params.get('city')) ? params.get('city') : 'lisbon';
  for (const cls of data.classes) {
    const span = document.createElement('span'); const swatch = document.createElement('i'); swatch.style.background = `rgb(${cls.color})`; span.append(swatch, cls.name); $('#legend').append(span);
  }
  selectCity(params.get('year') || '2025');
} catch (error) {
  $('#error').hidden = false; $('#error').textContent = error.message;
}
