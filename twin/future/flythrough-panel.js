import { FRAME_SCENARIOS } from '../src/frame-scenarios.js';

const element = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text, ...props });
const field = (label, input) => { const el = element('label', label); el.append(input); return el; };
const option = (value, label = value) => element('option', label, { value });

export function flythroughPanel(actions) {
  const panel = element('section', '', { id: 'fly-panel' });
  panel.setAttribute('aria-label', 'Fly-through editor');
  const launcher = element('button', 'Fly-through editor · F', { id: 'fly-launcher' });
  let open = true, path, index = 0;
  const message = element('p', '', { id: 'fly-message' });
  message.setAttribute('role', 'status');
  const caption = element('div', 'CAMERA STUDIO', { className: 'eyebrow' });
  const title = element('div', '', { className: 'fly-row' });
  const close = element('button', '×', { title: 'Hide editor · F' });
  title.append(element('strong', 'Fly-through'), close);
  const choose = element('select', '', { id: 'fly-path' });
  choose.setAttribute('aria-label', 'Named camera path');
  const name = element('input', '', { id: 'fly-name', maxLength: 120 });
  name.setAttribute('aria-label', 'Path name');
  const row = (...children) => { const el = element('div', '', { className: 'fly-row' }); el.append(...children); return el; };
  const button = (text, fn, title) => {
    const el = element('button', text, { title: title || text });
    el.onclick = () => Promise.resolve().then(fn).catch((error) => { if (error.name !== 'AbortError') message.textContent = error.message; });
    return el;
  };
  // A file picker requires the original trusted click; no deferred microtask.
  const saveFile = button('Export / save file', () => {});
  saveFile.onclick = () => actions.save(name.value, true).catch((error) => { if (error.name !== 'AbortError') message.textContent = error.message; });
  const upload = element('input', '', { type: 'file', accept: '.json,application/json', hidden: true });
  upload.onchange = () => {
    if (upload.files[0]) actions.import(upload.files[0]).catch((error) => { message.textContent = error.message; });
    upload.value = '';
  };
  const play = button('Play · Space', () => actions.play());
  const next = button('Next beat · N', () => actions.nextBeat());
  const scrub = element('input', '', { type: 'range', min: 0, max: 180, step: .01, value: 0, id: 'fly-scrub' });
  scrub.setAttribute('aria-label', 'Path timeline');
  scrub.oninput = () => actions.scrub(scrub.value).catch((error) => { message.textContent = error.message; });
  const clock = element('output', '0:00 / 3:00');
  const speed = element('select', '');
  speed.setAttribute('aria-label', 'Playback speed');
  for (const value of [.25, .5, 1, 1.5, 2, 4]) speed.append(option(value, value + '×'));
  speed.value = '1'; speed.onchange = () => actions.speed(speed.value);
  const loop = element('input', '', { type: 'checkbox' }); loop.onchange = () => actions.loop(loop.checked);
  const present = element('input', '', { type: 'checkbox' }); present.onchange = () => actions.presentation(present.checked);
  const keys = element('select', '', { id: 'fly-keys', size: 4 });
  keys.setAttribute('aria-label', 'Camera keyframes'); keys.onchange = () => actions.select(Number(keys.value));
  const editor = element('details', '', { open: false });
  editor.append(element('summary', 'Selected keyframe · timing and scene'));
  const keyName = element('input', '', { maxLength: 120 });
  keyName.setAttribute('aria-label', 'Keyframe name');
  const number = (label, min, max, step = 1) => {
    const input = element('input', '', { type: 'number', min, max, step }); input.setAttribute('aria-label', label); return input;
  };
  const duration = number('Travel to next · seconds', 0, 600, .1), hold = number('Hold · seconds', 0, 600, .1), fov = number('Field of view', 10, 120);
  const easing = element('select', ''); easing.setAttribute('aria-label', 'Easing');
  for (const value of ['linear', 'smooth', 'smoother']) easing.append(option(value));
  const text = element('textarea', '', { rows: 2, maxLength: 1200 }); text.setAttribute('aria-label', 'Keyframe caption');
  const phase = element('select', ''); phase.append(option('plan', 'Proposed'), option('today', 'Today')); phase.setAttribute('aria-label', 'Keyframe scenario');
  const markers = element('select', '');
  for (const [id, label] of [['', 'No markers'], ['shelter', 'Shelters'], ['stop', 'Rail stops'], ['grid', 'Microgrids'], ['slope', 'Watched slopes'], ['dock', 'Quake docks'], ['flair', 'Flair sites']]) markers.append(option(id, label));
  markers.setAttribute('aria-label', 'Keyframe markers');
  const hazard = element('select', '');
  for (const id of ['', 'flood_river', 'flood_coast', 'landslide', 'liquefaction', 'wildfire']) hazard.append(option(id, id || 'No estimated edge'));
  hazard.setAttribute('aria-label', 'Estimated source-zone edge');
  const simulation = element('select', '');
  simulation.append(option('physical_river', 'River · physical 500-year scenario'), option('physical_coast', 'Coast · physical closed-locks model'));
  for (const [id, label] of [['off', 'No simulation'], ['river', 'River · return-period maps'], ['wave', 'Flood arrival · assumed time'], ['runout', 'Landslide runout · own physical model'], ['coast', 'Coast · still-water study'], ['quake', 'Quake · source map'], ['landslide', 'Landslide · source map'], ['heat', 'Heat · source map'], ['wildfire', 'Wildfire · source map'], ['grid', 'Grid loss · study']]) simulation.append(option(id, label));
  for (const entry of FRAME_SCENARIOS) simulation.append(option(entry.id, entry.label));
  simulation.setAttribute('aria-label', 'Keyframe simulation');
  const simTime = number('Simulation time · 0 to 1', 0, 1, .01);
  const simPlaying = element('input', '', { type: 'checkbox' });
  const weather = element('select', ''); weather.append(option('sunny', 'Sunny morning'), option('storm', 'Storm grade · illustrative')); weather.setAttribute('aria-label', 'Weather look');
  const allZones = element('input', '', { type: 'checkbox' });
  const layerChecks = Object.fromEntries(['moves', 'zones', 'ring', 'photos', 'court'].map((key) => [key, element('input', '', { type: 'checkbox' })]));
  editor.append(field('Name', keyName), row(field('Travel seconds', duration), field('Hold seconds', hold)), row(field('FOV', fov), field('Easing', easing)), field('Caption', text), row(field('Scenario', phase), field('Markers', markers)), field('Estimated source-zone edge', hazard), field('Simulation', simulation), row(field('Time · 0–1', simTime), field('Run simulation', simPlaying)), field('Light / weather', weather));
  const layers = element('div', '', { className: 'fly-layers' });
  for (const [key, label] of Object.entries({ moves: 'Population', zones: 'Zone edge', ring: 'Ring City', photos: 'Photos', court: 'Rain court' })) layers.append(field(label, layerChecks[key]));
  layers.append(field('All zone edges', allZones));
  editor.append(layers, button('Apply keyframe changes', () => {
    const state = { ...path.keyframes[index].state, allHazards: allZones.checked, phase: phase.value, markers: markers.value, hazard: hazard.value,
      layers: Object.fromEntries(Object.entries(layerChecks).map(([key, el]) => [key, el.checked])),
      simulation: { id: simulation.value, time: Number(simTime.value), playing: simPlaying.checked }, weather: weather.value };
    actions.update(index, { name: keyName.value, duration: Number(duration.value), hold: Number(hold.value), fov: Number(fov.value), easing: easing.value, caption: text.value, state });
  }));
  panel.append(caption, title, choose, name,
    row(button('New', () => actions.fresh()), button('Save draft', () => actions.save(name.value)), button('Import', () => upload.click())),
    saveFile, upload, row(play, next), scrub, row(clock, speed),
    row(field('Loop · smooth return', loop), field('Speaker paced', present)),
    keys, row(button('Add view · K', () => actions.add()), button('Replace view', () => { const view = actions.capture(); actions.update(index, { position: view.position, target: view.target, fov: view.fov, state: view.state }); })),
    row(button('↑', () => actions.reorder(index, -1), 'Move keyframe earlier'), button('↓', () => actions.reorder(index, 1), 'Move keyframe later'), button('Delete', () => actions.remove(index)), button('View', () => actions.view(index)), button('Play here', () => actions.from(index))), editor,
    element('p', 'F editor · K add · Space play/pause · N next beat · H clean picture · Esc stop', { className: 'fly-help' }), message);
  function toggle(value = !open) {
    open = value; panel.hidden = !open; launcher.hidden = open;
    launcher.setAttribute('aria-expanded', String(open));
  }
  const views = document.getElementById('views');
  launcher.setAttribute('aria-controls', panel.id);
  close.setAttribute('aria-label', 'Close fly-through editor');
  launcher.onclick = () => {
    views.hidePopover();
    toggle(true);
    close.focus({ preventScroll: true });
  };
  close.onclick = () => {
    toggle(false);
    document.getElementById('views-toggle').focus({ preventScroll: true });
  };
  choose.onchange = () => actions.choose(choose.value).catch((error) => { message.textContent = error.message; });
  name.onchange = () => { try { actions.rename(name.value); } catch (error) { message.textContent = error.message; } };
  document.body.append(panel);
  views.append(launcher);
  document.getElementById('views-toggle').hidden = false;
  toggle(new URLSearchParams(location.search).has('path'));
  const format = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
  return {
    toggle,
    message(text) { message.textContent = text; },
    present(value) { present.checked = value; },
    progress({ time, total, playing, index: active, pending }) {
      scrub.max = total; scrub.value = time;
      clock.textContent = format(time) + ' / ' + format(total) + (pending ? ' · loading scene…' : '');
      play.textContent = playing ? 'Pause · Space' : 'Play · Space';
      panel.dataset.playing = String(playing); panel.dataset.index = active;
      for (const item of keys.options) item.textContent = item.textContent.replace(/^▶ /, '');
      if (keys.options[active]) keys.options[active].textContent = '▶ ' + keys.options[active].textContent;
    },
    load(next, catalog, selected) {
      path = next; index = selected;
      const previous = choose.value; choose.replaceChildren();
      for (const [id, item] of catalog) choose.append(option(id, item.name));
      choose.value = catalog.has(previous) ? previous : 'seattle-pitch-2080';
      name.value = path.name;
      keys.replaceChildren(...path.keyframes.map((key, i) => option(i, (i + 1) + ' · ' + key.name)));
      keys.value = index;
      const key = path.keyframes[index];
      keyName.value = key.name; duration.value = key.duration; duration.disabled = index === path.keyframes.length - 1;
      hold.value = key.hold; fov.value = key.fov; easing.value = key.easing; text.value = key.caption || '';
      phase.value = key.state.phase; markers.value = key.state.markers; hazard.value = key.state.hazard || '';
      simulation.value = key.state.simulation.id; simTime.value = key.state.simulation.time; simPlaying.checked = key.state.simulation.playing;
      weather.value = key.state.weather; allZones.checked = key.state.allHazards;
      for (const [name, check] of Object.entries(layerChecks)) check.checked = key.state.layers[name];
      message.textContent = '';
    },
  };
}
