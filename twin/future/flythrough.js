import { Vector3 } from 'three';
import { validatePath, samplePath, pathDuration, frameStarts, playbackDelta } from './flythrough-path.js';
import { createPitchOverlay, resolvePitchScenarios } from './flythrough-pitch.js';
import { createPathSimulation } from './flythrough-simulation.js';
import { flythroughPanel } from './flythrough-panel.js';
import pitch from '../shots/seattle-pitch-2080.json';
import film from '../shots/seattle-film-2080.json';
import style from './flythrough.css?inline';

const bundledPaths = import.meta.glob('../shots/*.json', { eager: true, import: 'default' });

const xyz = ([east, north, up]) => new Vector3(east, up, -north);
const enu = (v) => [v.x, -v.z, v.y].map((n) => Math.round(n * 1000) / 1000);
const $ = (id) => document.getElementById(id);
const editing = (e) => e.target.closest('input,select,textarea,[contenteditable]');

// The viewer owns its camera, streaming and render loop. This controller writes
// the existing eye/target and calls render; it never replaces those loops.
export async function initFlythrough({ zoneEdges, camera, controls, canvas, floor, scenario, phase, scene, plan, cells, render, finish, cityKey = 'seattle' }) {
  const css = document.createElement('style');
  css.textContent = style;
  document.head.append(css);
  const catalog = new Map(cityKey === 'seattle' ? [[ 'seattle-pitch-2080', pitch ], [ 'seattle-film-2080', film ]] : []);
  for (const [file, raw] of Object.entries(bundledPaths)) {
    if (raw.version !== 1) continue; // Explorer paths have their own coordinate contract.
    try { if (raw.city === cityKey) catalog.set(file.split('/').at(-1).replace(/\.json$/, ''), validatePath(raw)); } catch { /* Invalid drafts are importable for a useful error. */ }
  }
  const committedPaths = new Map(catalog);
  const saved = Object.create(null);
  try {
    const stored = JSON.parse(localStorage.getItem('twin-camera-paths-v1') || '{}');
    if (stored && typeof stored === 'object' && !Array.isArray(stored)) Object.assign(saved, stored);
  } catch { /* Storage can be disabled. */ }
  for (const [name, path] of Object.entries(saved)) {
    try { if (path?.city === cityKey) catalog.set(name, validatePath(path)); } catch { /* One corrupt draft must not block the viewer. */ }
  }
  const simulations = await createPathSimulation({ scene, plan: { ...plan, key: cityKey }, cells, render });
  const checkedPath = (raw) => validatePath(resolvePitchScenarios(raw, plan));
  let path = checkedPath(cityKey === 'seattle' ? pitch : { version: 1, name: 'Untitled path', city: cityKey, coordinates: 'local-enu',
    keyframes: [{ position: enu(camera.position), target: enu(controls.target), fov: camera.fov, duration: 0, hold: 2 }] });
  const pitchOverlay = await createPitchOverlay({ zoneEdges, scene, plan, cells, cityKey });
  let time = 0, playing = false, speed = 1, loop = false, presentation = false, speakerPaced = false;
  let last = 0, frame = 0, applied = '', pending = null, queued = null, stopAt = Infinity, selected = 0;
  let manualRevision = 0, pendingRevision;
  let generation = 0, returnPath = null, returnTime = 0;
  let playClockStart = null, playClockEnd = null;
  let currentSimulation = { id: 'off', time: 0, playing: false }, simStart = 0, simStamp = '';
  let ui;
  const caption = document.createElement('div');
  caption.id = 'fly-caption';
  caption.hidden = true;
  document.body.append(caption);
  const weather = { intensity: scene.environmentIntensity };
  function setWeather(kind) {
    // A visible grading cue, not a forecast or a physical rain model.
    canvas.style.filter = kind === 'storm' ? 'brightness(.72) saturate(.7)' : '';
    scene.environmentIntensity = kind === 'storm' ? weather.intensity * .65 : weather.intensity;
  }
  const pressed = (id) => $(id)?.getAttribute('aria-pressed') === 'true';
  function captureState() {
    const pitchState = pitchOverlay.snapshot();
    return {
      phase: phase(),
      layers: { moves: pressed('moves'), zones: Boolean(zoneEdges.selected), ring: pressed('ring'),
        photos: $('photoToggle')?.querySelector('input')?.checked ?? true,
        court: $('courtToggle')?.querySelector('input')?.checked ?? true },
      hazard: zoneEdges.selected, markers: $('systems')?.value || '',
      simulation: simulations.capture(), weather: canvas.style.filter ? 'storm' : 'sunny',
      allHazards: zoneEdges.all,
      moveLights: Boolean(pitchState?.act && pitchState.lights.visible),
    };
  }
  function capture() {
    return { name: 'View ' + (path.keyframes.length + 1), position: enu(camera.position), target: enu(controls.target),
      fov: camera.fov, duration: 8, hold: 2, easing: 'smooth', state: captureState(), caption: '' };
  }
  async function toggle(id, on) {
    const button = $(id);
    if (button && pressed(id) !== on && !button.hidden) await button.onclick?.();
  }
  function check(id, value) {
    const input = $(id)?.querySelector('input');
    if (input && input.checked !== value) { input.checked = value; input.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  async function applyState(state, revision) {
    if (phase() !== state.phase) await scenario(state.phase);
    if (revision !== manualRevision) return;
    await toggle('moves', state.layers.moves);
    await toggle('ring', state.phase === 'plan' && state.layers.ring);
    if (revision !== manualRevision) return;
    check('photoToggle', state.layers.photos);
    check('courtToggle', state.layers.court);
    zoneEdges.set(state.allHazards, state.layers.zones ? state.hazard : '');
    if ($('systems') && $('systems').value !== state.markers) {
      $('systems').value = state.markers;
      $('systems').dispatchEvent(new Event('change', { bubbles: true }));
    }
    setWeather(state.weather);
  }
  function drawCamera(sample) {
    camera.position.copy(xyz(sample.position));
    // Re-evaluate as streaming geometry arrives. Keep the aim at the sampled
    // orientation when lifting an unsafe eye, rather than pitching abruptly.
    const safe = Math.max(3, floor(camera.position));
    const lift = Math.max(0, safe - camera.position.y);
    camera.position.y += lift;
    controls.target.copy(xyz(sample.target));
    controls.target.y += lift;
    camera.fov = sample.fov;
    camera.updateProjectionMatrix();
    controls.update();
  }
  function draw(sample) {
    drawCamera(sample);
    pitchOverlay.set(sample, time, path);
    caption.textContent = sample.caption;
    caption.hidden = !sample.caption;
    const signature = JSON.stringify(sample.state.simulation) + ':' + sample.index;
    if (signature !== simStamp) {
      simStamp = signature;
      simStart = frameStarts(path)[sample.index];
      currentSimulation = structuredClone(sample.state.simulation);
    }
    simulations.set(currentSimulation, Math.max(0, time - simStart), phase());
    render();
    ui?.progress({ time, total: pathDuration(path), playing, index: sample.index, pending: false });
  }
  // Serialize async Today/delta and state loads. A scrub can replace a queued
  // request, but cannot race an earlier phase change into the next beat.
  async function seek(next, force = false) {
    next = Math.max(0, Math.min(pathDuration(path), Number(next) || 0));
    if (pending) { queued = { next, force }; return pending; }
    time = next;
    const sample = samplePath(path, time);
    const signature = JSON.stringify(sample.state);
    if (force || signature !== applied) {
      ui?.progress({ time, total: pathDuration(path), playing, index: sample.index, pending: true });
      const revision = manualRevision;
      pendingRevision = revision;
      pending = applyState(sample.state, revision);
      try { await pending; applied = revision === manualRevision ? signature : ''; }
      catch (error) { pause(); ui?.message(error.message); queued = null; return; }
      finally { pending = null; if (!presentation) last = performance.now(); }
      if (revision !== manualRevision && !queued) {
        ui?.progress({ time, total: pathDuration(path), playing, index: sample.index, pending: false });
        return;
      }
    }
    if (queued) { const next = queued; queued = null; return seek(next.next, next.force); }
    draw(sample);
    return sample;
  }
  function pause() {
    const wasPlaying = playing;
    playing = false;
    generation++;
    cancelAnimationFrame(frame);
    frame = 0;
    finish();
    ui?.progress({ time, total: pathDuration(path), playing, index: samplePath(path, time).index, pending: Boolean(pending) });
    if (wasPlaying) playClockEnd = performance.now();
  }
  function schedule() {
    const token = generation;
    frame = requestAnimationFrame((now) => tick(now, token).catch((error) => { pause(); ui.message(error.message); }));
  }
  async function tick(now, token) {
    if (!playing || token !== generation) return;
    const dt = playbackDelta((now - last) / 1000, speed, presentation);
    last = now;
    if (returnPath) {
      // Return time advances incrementally, so pause and speed changes preserve
      // the same continuous camera pose rather than rescaling elapsed time.
      returnTime = Math.min(3, returnTime + dt);
      drawCamera(samplePath(returnPath, returnTime)); render();
      if (returnTime >= 3) { returnPath = null; await seek(0); }
    } else {
      const end = Math.min(pathDuration(path), stopAt);
      await seek(Math.min(time + dt, end));
      if (!playing || token !== generation) return;
      if (time >= end) {
        if (loop && !presentation && end === pathDuration(path)) {
          const from = capture(), to = structuredClone(path.keyframes[0]);
          returnPath = validatePath({ ...path, keyframes: [{ ...from, duration: 3, hold: 0 }, { ...to, duration: 0, hold: 0 }] });
          returnTime = 0;
        } else { pause(); return; }
      }
    }
    if (playing && token === generation) schedule();
  }
  async function play() {
    if (playing) return pause();
    if (speakerPaced) return nextBeat();
    if (time >= pathDuration(path) && !returnPath) {
      const revision = manualRevision;
      await seek(0);
      if (revision !== manualRevision) return;
    }
    stopAt = Infinity; playing = true; generation++; last = performance.now();
    playClockStart = last; playClockEnd = null;
    schedule();
  }
  async function nextBeat() {
    pause(); returnPath = null; presentation = true; speakerPaced = true; ui?.present(true);
    const next = frameStarts(path).find((start) => start > time + .001);
    if (next == null) return;
    stopAt = next; playing = true; generation++; last = performance.now(); schedule();
  }
  function persist() {
    try { localStorage.setItem('twin-camera-paths-v1', JSON.stringify(saved)); }
    catch { ui.message('Browser storage unavailable — export your path to keep it'); }
  }
  function refresh() {
    ui.load(path, catalog, selected);
    time = Math.min(time, pathDuration(path));
    ui.progress({ time, total: pathDuration(path), playing, index: samplePath(path, time).index, pending: Boolean(pending) });
  }
  async function load(raw, start = 0) {
    const valid = checkedPath(raw); // Invalid imports leave the current edit intact.
    if (valid.city !== cityKey) throw Error('This path belongs to ' + valid.city + '; open that city to play it');
    pause();
    const revision = manualRevision;
    if (pending) await pending;
    if (revision !== manualRevision) return;
    queued = null; returnPath = null; path = valid; selected = 0; applied = ''; simStamp = '';
    refresh();
    await seek(start, true);
    // Textures load independently; an asset failure leaves camera control usable.
    simulations.prepare?.(path).then((warnings) => {
      if (warnings?.length) ui.message('Map overlay unavailable: ' + warnings.join('; '));
    }).catch((error) => ui.message('Map overlay unavailable: ' + error.message));
  }
  const actions = {
    capture,
    add() {
      pause(); returnPath = null; const key = capture();
      const keys = structuredClone(path.keyframes);
      keys.at(-1).duration ||= 8;
      key.duration = 0; keys.push(key);
      path = validatePath({ ...path, keyframes: keys }); selected = keys.length - 1; refresh();
    },
    update(index, changes) {
      pause(); returnPath = null; const keys = structuredClone(path.keyframes);
      keys[index] = { ...keys[index], ...changes };
      try { path = validatePath({ ...path, keyframes: keys }); selected = index; applied = ''; refresh(); }
      catch (error) { ui.message(error.message); }
    },
    reorder(index, offset) {
      const keys = structuredClone(path.keyframes), to = index + offset;
      if (to < 0 || to >= keys.length) return;
      pause(); returnPath = null; [keys[index], keys[to]] = [keys[to], keys[index]];
      keys.forEach((key, i) => { key.duration = i === keys.length - 1 ? 0 : key.duration || 8; });
      path = validatePath({ ...path, keyframes: keys }); selected = to; applied = ''; refresh();
    },
    remove(index) {
      if (path.keyframes.length === 1) return ui.message('Keep one view, or start a new path');
      pause(); returnPath = null; const keys = structuredClone(path.keyframes); keys.splice(index, 1); keys.at(-1).duration = 0;
      path = validatePath({ ...path, keyframes: keys }); selected = Math.min(index, keys.length - 1); applied = ''; refresh();
    },
    select(index) { selected = index; refresh(); },
    async from(index) {
      pause(); returnPath = null; selected = index;
      const revision = manualRevision;
      await seek(frameStarts(path)[index], true);
      if (revision === manualRevision) await play();
    },
    async view(index) { pause(); returnPath = null; selected = index; await seek(frameStarts(path)[index], true); },
    async scrub(value) { pause(); returnPath = null; await seek(value); },
    play, pause, nextBeat,
    speed(value) { speed = Number(value); },
    loop(value) { loop = value; },
    presentation(value) { pause(); presentation = value; speakerPaced = value; if (!value) stopAt = Infinity; },
    async choose(name) { if (catalog.has(name)) await load(catalog.get(name)); },
    async fresh() {
      const key = capture(); key.duration = 0;
      await load({ version: 1, name: 'Untitled path', city: cityKey, coordinates: 'local-enu', keyframes: [key] });
    },
    async import(file) {
      if (file.size > 2000000) throw Error('Path file exceeds 2 MB');
      await load(JSON.parse(await file.text()));
    },
    rename(name) { path = validatePath({ ...path, name }); },
    async save(name, file = false) {
      path = validatePath({ ...path, name });
      const slug = name.toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-|-$/g, '') || 'camera-path';
      const text = JSON.stringify(path, null, 2) + '\n';
      if (file && window.showSaveFilePicker) {
        // Called directly from a button so the browser can ask for a concrete
        // file destination. Choose twin/shots to save into the repository.
        const handle = await window.showSaveFilePicker({ suggestedName: slug + '.json', types: [{ description: 'Camera path', accept: { 'application/json': ['.json'] } }] });
        const writable = await handle.createWritable(); await writable.write(text); await writable.close();
      } else if (file) {
        const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
        const anchor = document.createElement('a'); anchor.href = url; anchor.download = slug + '.json'; anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
      saved[slug] = structuredClone(path); catalog.set(slug, structuredClone(path)); persist(); refresh();
      ui.message(file ? 'Saved — choose twin/shots when keeping a repo path' : 'Draft saved in this browser; export to share');
    },
    getPath: () => structuredClone(path),
  };
  ui = flythroughPanel(actions);
  refresh();
  // Camera motion belongs to either the path or the normal navigation.
  function takeControl() {
    // An idle pause used to rebuild the shadow map on every wheel event and
    // pointer press. A pending path load must also relinquish the camera.
    if (!playing && !queued && (!pending || pendingRevision !== manualRevision)) return;
    manualRevision++;
    queued = null;
    pause();
  }
  $('hazard').addEventListener('change', () => {
    takeControl();
    applied = ''; // Resume or seek restores the authored edges, even within the same beat.
  });
  canvas.addEventListener('pointerdown', takeControl, { capture: true });
  canvas.addEventListener('wheel', takeControl, { capture: true, passive: true });
  document.querySelector('nav').addEventListener('click', (event) => {
    if (event.target.closest('#north, [data-view]')) takeControl();
  }, { capture: true });
  window.addEventListener('keydown', (event) => {
    if (editing(event)) {
      // The viewer's older H shortcut has no text-input guard.
      if (event.key.toLowerCase() === 'h') event.stopImmediatePropagation();
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey || document.querySelector('dialog[open]')) return;
    if (event.key === ' ' && event.target.closest('button,summary')) return;
    if (event.key === 'Escape') { pause(); return; }
    if (/^[wasdqe]$/i.test(event.key) || event.key.startsWith('Arrow')) takeControl();
    if (event.repeat) return;
    const key = event.key.toLowerCase();
    if (key === 'f') { event.preventDefault(); ui.toggle(); }
    if (key === 'k') { event.preventDefault(); actions.add(); }
    if (key === ' ') { event.preventDefault(); play().catch((error) => ui.message(error.message)); }
    if (key === 'n') { event.preventDefault(); nextBeat().catch((error) => ui.message(error.message)); }
  }, { capture: true });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  const params = new URLSearchParams(location.search);
  const named = params.get('path');
  if (named) {
    if (!catalog.has(named)) ui.message('Unknown path: import the JSON file, or choose a built-in path');
    else {
      const revision = manualRevision;
      // A live URL names the committed shot file. A same-named local draft
      // must not silently replace the rehearsed presentation.
      await load(committedPaths.get(named) ?? catalog.get(named), Number(params.get('t')) || 0);
      if (params.get('presentation') === '1') { presentation = true; speakerPaced = false; ui.present(false); }
      if (params.get('clean') === '1' || presentation) { document.body.classList.add('clean'); ui.toggle(false); }
      if (revision === manualRevision && params.get('autoplay') !== '0') await play();
    }
  }
  // Read-only snapshots plus the same UI actions allow deterministic browser
  // checks and recording without a second camera implementation.
  window.twinFlythrough = { ...actions, snapshot: () => ({ time, playing, pending: Boolean(pending), position: enu(camera.position), target: enu(controls.target), fov: camera.fov, state: captureState(), duration: pathDuration(path), presentation, speakerPaced, playbackWallSeconds: playClockStart == null ? 0 : ((playClockEnd ?? performance.now()) - playClockStart) / 1000, pitch: pitchOverlay.snapshot(), returning: Boolean(returnPath), returnTime }) };
  return actions;
}
