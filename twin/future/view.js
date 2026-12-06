import { downtownReflection } from './cascade/reflections.js';
import { installHarbour } from './harbour/index.js';
import { summer } from './summer.js';
import * as T from 'three';
import { railway, track } from './rail.js';
import { keyboardFlight, terrainFloor } from './flight.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { mapNavigation } from './navigation.js';
import { createZoneEdges } from './zone-edges.js';
import { initFlythrough } from './flythrough.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { browserPlan, streamCity } from './browser-stream.js';
import skyURL from './pacific-sky.jpg?inline';
import { corners, findCell, net } from './cells.js';
import { createWhyInspector } from './why.js';
import { hazardScene } from './hazards.js';
import { cachedModel } from './model-cache.js';
import { caption, nextStop, numberRows, snap, stops } from './severity.js';

const $ = (s) => document.querySelector(s);
const status = $('[role=status]');
const fmt = (n) => Math.round(n).toLocaleString('en-US');
const table = (rows) =>
  '<dl>' + rows.map(([label, value]) => '<dt>' + label + '</dt><dd>' + value + '</dd>').join('') + '</dl>';
const vec = ([east, north, z]) => new T.Vector3(east, z, -north);
const comparison = $('dialog');
$('#compare').onclick = () => comparison.showModal();
$('.comparison input').oninput = (event) => {
  $('.comparison').style.setProperty('--split', event.target.value + '%');
};
if (location.hash === '#compare') comparison.showModal();
async function start() {
  T.Cache.enabled = true;
  const canvas = $('canvas');
  const recordingDetail = new URLSearchParams(location.search).get('recordDetail') === 'all';
  const cinemaEnabled = recordingDetail && new URLSearchParams(location.search).get('look') === 'cinema';
  const renderer = new T.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    logarithmicDepthBuffer: !cinemaEnabled,
  });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(45, 1, 1, 240000);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.06;
  const atmosphere = await new T.TextureLoader().loadAsync(skyURL);
  atmosphere.colorSpace = T.SRGBColorSpace;
  atmosphere.mapping = T.EquirectangularReflectionMapping;
  scene.background = scene.environment = atmosphere;
  scene.environmentIntensity = 0.55;
  const anisotropy = Math.min(cinemaEnabled ? 16 : 8, renderer.capabilities.getMaxAnisotropy());
  const sun = new T.DirectionalLight(0xffe1b8, 2.35);
  const sky = new T.HemisphereLight(0xc9dfef, 0x938777, 0.95);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00014;
  sun.shadow.normalBias = 0.48;
  scene.add(sun, sun.target, sky);
  scene.fog = new T.FogExp2(0xc9d3d0, 0.00012);
  const sunOffset = new T.Vector3(-5200, 4800, 2600);
  let ringOn = false,
    ring,
    ringLines,
    ringMaterials,
    ringHooks;
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const groups = { shared: new T.Group(), plan: new T.Group(), today: new T.Group(), ring: new T.Group() };
  groups.ring.visible = false;
  scene.add(...Object.values(groups));
  // ?city=<key> opens a city of the autocity page (tools/model3d/future_any.py); Seattle by default.
  const key = (new URLSearchParams(location.search).get('city') || 'seattle').replace(/[^a-z0-9_]/g, '');
  const dir = '/data/' + key + '/';
  const url = async (name) => (window.seattleAsset ? window.seattleAsset(name) : dir + name);
  const modelFile = key === 'seattle' ? 'seattle-2080-browser.glb' : key + '-2080.glb';
  $('.download').href = await url(modelFile);
  $('.download').download = modelFile;
  const browserAssets = await browserPlan(url, key);
  const plan = browserAssets.plan;
  if (plan.city) {
    const title = plan.city + ' 2080';
    document.title = title + ' · ' + plan.styleTitle;
    $('aside .eyebrow').innerHTML = title + ' &nbsp; / &nbsp; Scenario';
    $('aside h1').textContent = plan.styleTitle;
    $('canvas').setAttribute('aria-label', plan.city + ' in 3D');
    // The waterfront comparison and the planning sites are Seattle studies.
    $('#compare').hidden = true;
    if (!plan.sites?.length) for (const el of [$('label[for=systems]'), $('#systems')]) el.hidden = true;
  }
  const {
    summary: s,
    fields,
    cells: rows,
    planId,
    modelId,
    origin,
    imagery: aerialCredit,
    landscape,
    views,
    sites,
    study,
    boundaries,
  } = plan;
  const photos = $('#photoToggle input');
  $('#photoToggle').hidden = !aerialCredit && !landscape;
  $('#imagery-source').textContent = [aerialCredit && 'USDA NAIP aerial photography (2023)', landscape?.credit]
    .filter(Boolean)
    .join(' · ');
  const photoMaps = new Map();
  function applyPhotos() {
    for (const [material, map] of photoMaps) {
      const mountain = material.name.startsWith('Copernicus');
      material.map = photos.checked ? map : null;
      material.color.set(photos.checked ? 0xffffff : mountain ? 0x648273 : 0xb6b5a3);
      if (mountain) material.emissive.set(photos.checked ? 0x253344 : 0x546674);
      material.needsUpdate = true;
    }
  }
  photos.onchange = () => {
    applyPhotos();
    render();
  };
  const cells = rows.map((row) => Object.fromEntries(fields.map((k, i) => [k, row[i]])));
  const proportions = s.architecture?.proportions;
  if (s.coast) {
    $('#design-note').textContent = proportions
      ? 'Building heights follow the usable width of each site. Wider inland buildings replace lost floor area. Population counts keep the waterfront allocation, even where capacity moves to a nearby cell. Scores use the earlier Compact Sponge plan.'
      : 'The waterfront proposal moves housing inland. Population changes include these moves. Scores use Compact Sponge before waterfront transfers. Simulation counts can refer to earlier plans.';
    $('#shore-guide').hidden = false;
  }
  $('#summary').innerHTML = table([
    ['City residents', fmt(s.population)],
    [s.coast ? 'Moves in scored plan' : 'Residents relocating', fmt(s.moved)],
    ...(s.emptyHazardZones ? [['Residents in the five mapped zones', '0']] : []),
    ...(s.excludeGrassland ? [['New housing on mapped grassland', '0 ha']] : []),
    ...(s.coast ? [
      ['Net gain in growing cells', fmt(s.coast.netReceivingPopulation)],
      ['Waterfront capacity moved inland', fmt(s.coast.relocated)],
      ...(!proportions ? [['Buildings extended for waterfront housing', fmt(s.coast.inlandBuildings)]] : []),
      ['Walking and cycling paths', s.coast.pathKm + ' km'],
      ['New waterfront trees', fmt(s.coast.trees)],
      ['Seasonal depressions', s.coast.swaleHa + ' ha'],
    ] : []),
    ...(proportions ? [
      ['Buildings lowered', fmt(proportions.lowered + proportions.retainedLowered)],
      ['Wider buildings extended', fmt(proportions.extended)],
      ['Floor area to replace', fmt(proportions.lostFloorM2) + ' m²'],
      ['Replacement floor area', fmt(proportions.addedFloorM2) + ' m²'],
    ] : s.architecture?.parcels ? [
      ['Extra storeys for parcel repairs', fmt(s.architecture.parcels.extraStoreys)],
      ['Floor area added for parcel repairs', fmt(s.architecture.parcels.addedFloorM2) + ' m²'],
    ] : []),
    [s.coast ? 'Scored receiving cells' : 'Receiving cells', fmt(s.receiving)],
    [s.coast ? 'Scored restoration cells' : 'Restoration cells', fmt(s.restored)],
  ]);
  const harbour = key === 'seattle' ? installHarbour(groups, !plan.harbour) : null;
  const summerScene = key === 'seattle' ? summer(scene, camera, canvas, renderer, () => render()) : null;
  if (summerScene) {
    renderer.toneMappingExposure = .98;
    scene.environmentIntensity = .32;
    sun.color.set(0xffebce);
    sun.intensity = 3.15;
    sky.color.set(0xc4dafa);
    sky.intensity = .83;
    sun.shadow.bias = -.000018;
    sun.shadow.normalBias = .12;
    sunOffset.set(-6300,5100,600);
  }
  const cinema = cinemaEnabled ? (await import('./cinema.js')).cinemaLook({ renderer, scene, camera, sun, sky }) : null;
  const cascadeGlass = new Set();
  let reflection;
  const detailTiles = new Set();
  const surfaceMaterials = new Map();
  const textureSources = new WeakMap();
  async function load(name, label) {
    status.hidden = false;
    status.textContent = 'Opening ' + label + '…';
    const href = await url(name);
    const bytes = await cachedModel(href, modelId, (event) => {
      status.textContent =
        event.lengthComputable && event.loaded === event.total
          ? 'Preparing ' + label + ' for 3D…'
          : label +
            ' · ' +
            Math.round(event.loaded / 1e6) +
            ' MB' +
            (event.lengthComputable ? ' of ' + Math.round(event.total / 1e6) + ' MB' : '');
    });
    status.textContent = 'Preparing ' + label + ' for 3D…';
    const gltf = await loader.parseAsync(bytes, href.slice(0, href.lastIndexOf('/') + 1));
    if (!planId || gltf.parser.json.extras.planId !== planId || gltf.parser.json.extras.modelId !== modelId) throw Error('Model and population data differ');
    adopt(gltf);
  }
  function adopt(gltf, destination = groups, streamed = false, coarse = false) {
    const owned = [...gltf.scene.children];
    const materials = new Set();
    for (const layer of [...gltf.scene.children]) {
      // Offline exports bake these same instances for film and standalone GLB readers.
      if (harbour && layer.name.startsWith('Elliott_Bay')) continue;
      const far = layer.name === 'Cascades' || layer.name === 'Cascades_edge';
      layer.traverse((m) => {
        if (!m.isMesh) return;
        // Both GLBs embed their own maps so they remain portable. Reuse the same
        // GPU material across scenarios, particularly the city-scale photographs.
        if (m.material.map && !streamed) {
          const previous = surfaceMaterials.get(m.material.name);
          if (previous && previous !== m.material) {
            m.material = previous;
          } else {
            surfaceMaterials.set(m.material.name, m.material);
          }
        }
        if (layer.name === 'Cascade_glass') {
          cascadeGlass.add(m.material);
          if (reflection) m.material.envMap = reflection;
        }
        if (layer.name === 'Cascade_sprays') m.material.alphaToCoverage = true;
        harbour?.register(layer.name, m);
        summerScene?.register(layer.userData.phase, layer.name, m, streamed, coarse);
        if (far) {
          if (!m.material.map) m.material = m.material.clone();
          m.material.fog = false;
          m.material.emissive.set(0x546674);
          m.material.color.set(0xbac7cb);
        }
        if (m.material.map && /^(USDA NAIP|Copernicus)/.test(m.material.name)) {
          photoMaps.set(m.material, m.material.map);
        }
        for (const map of [m.material.map, m.material.normalMap, m.material.roughnessMap]) {
          if (map) {
            map.anisotropy = anisotropy;
            // UV ranges differ per tile, but the image and GPU storage can still be shared.
            const previous = textureSources.get(map.image);
            if (previous) map.source = previous;
            else textureSources.set(map.image, map.source);
          }
        }
        if (['Solar', 'Facades', 'Tower_glazing'].includes(layer.name)) {
          m.geometry.computeBoundingBox();
          detailTiles.add(m);
        }
        m.material.flatShading = true;
        m.receiveShadow = !far;
        m.castShadow = !far && !(harbour && ['Lakes_and_Sound', 'Sound_beyond_city', 'Proposed_water', 'Proposed_lakes'].includes(layer.name));
        cinema?.register(layer.name, m);
        if (!summerScene?.owns(m.material)) materials.add(m.material);
      });
      destination[layer.userData.phase].add(layer);
    }
    applyPhotos();
    return () => {
      summerScene?.release(owned);
      for (const layer of owned) {
        layer.traverse(m => { if (m.isMesh) { detailTiles.delete(m); m.geometry.dispose(); } });
        layer.removeFromParent();
      }
      const maps = new Set();
      for (const material of materials) {
        cascadeGlass.delete(material);
        photoMaps.delete(material);
        for (const map of [material.map, material.normalMap, material.roughnessMap]) if (map) maps.add(map);
        material.dispose();
      }
      for (const map of maps) map.dispose();
    };
  }
  let imagery,
    imageryVisible = false,
    activePhase = 'plan';
  function localLayers() {
    groups.shared.visible = !imageryVisible;
    groups.today.visible = activePhase === 'today' && !imageryVisible;
    groups.plan.visible = activePhase === 'plan';
  }
  let pins = [];
  let streaming, todayStreaming, hazards;
  const render = () => {
    streaming?.update();
    todayStreaming?.update();
    const distance = camera.position.distanceTo(controls.target);
    scene.fog.density = (summerScene ? 0.26 : 0.34) / Math.max(2300, distance * 1.65);
    // Skip facade strips and solar panels once they are below screen scale.
    // Keep the complete meshes in the download and the film scene.
    const detailRange = 6 * canvas.clientHeight;
    for (const m of detailTiles) m.visible = recordingDetail || m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld).distanceToPoint(camera.position) < detailRange;
    // Screen-width network lines only help from far away; close up the real geometry is the picture.
    if (ringLines) ringLines.visible = ringOn && distance > 3500;
    harbour?.update(camera, imageryVisible);
    summerScene?.update(activePhase, imageryVisible);
    if (!reflection && cascadeGlass.size && groups.plan.visible && !imageryVisible &&
        (!browserAssets.manifest || (window.seattleStream?.nearComplete && window.seattleStream.coarseComplete))) {
      reflection = downtownReflection(renderer, scene, groups.plan, sun, sky);
      for (const material of cascadeGlass) {
        material.envMap = reflection;
        material.needsUpdate = true;
      }
    }
    const drawScene = () => cinema ? cinema.render() : renderer.render(scene, camera);
    if (hazards) hazards.draw(camera, drawScene);
    else drawScene();
    if (window.seattleStream) Object.assign(window.seattleStream, {
      renderTriangles: renderer.info.render.triangles, renderCalls: renderer.info.render.calls,
    });
    for (const { button, point } of pins) {
      const p = point.clone().project(camera);
      button.hidden = Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) > 1;
      button.style.left = (p.x + 1) * 50 + '%';
      button.style.top = (1 - p.y) * 50 + '%';
    }
  };
  if (cinema) window.twinCinemaDiagnostic = (enabled) => {
    sun.castShadow = Boolean(enabled);
    sun.shadow.bias = enabled === 'original-bias' ? -.000018 : -.00008;
    sun.shadow.normalBias = enabled === 'original-bias' ? .12 : .9;
    renderer.shadowMap.needsUpdate = true;
    render();
    return { castShadow: sun.castShadow, bias: sun.shadow.bias, normalBias: sun.shadow.normalBias, mapSize: sun.shadow.mapSize.toArray() };
  };
  function shadows() {
    const d = camera.position.distanceTo(controls.target);
    const span = summerScene ? Math.max(160, Math.min(2600, d * 0.85)) : Math.max(500, Math.min(2600, d));
    sun.castShadow = d < 7000;
    sun.target.position.copy(controls.target);
    sun.position.copy(controls.target).add(sunOffset);
    Object.assign(sun.shadow.camera, {
      left: -span,
      right: span,
      top: span,
      bottom: -span,
      near: 1,
      far: 18000,
    });
    sun.shadow.camera.updateProjectionMatrix();
    renderer.shadowMap.needsUpdate = true;
    render();
  }
  const floor = terrainFloor(() => [...new Set([
    ...(streaming?.floorLayers(activePhase) ?? [groups.shared, groups[activePhase]]),
    ...(todayStreaming?.floorLayers(activePhase) ?? []),
  ])]);
  const controls = mapNavigation({
    floor,
    canvas,
    camera,
    render,
    finish: shadows,
    compass: $('#north'),
    mode: $('#wheel-mode'),
    layers: () => [...Object.values(groups), ...(imageryVisible ? [imagery.group] : [])],
    inspect: (point) => inspect(point && findCell(cells, point.x, -point.z)),
  });
  let delta,
    onPhase,
    desired = 'plan';
  async function scenario(phase) {
    desired = phase;
    if (phase === 'today') {
      delta ??= (async () => {
        if (browserAssets.manifest) {
          const response = await fetch(await url('seattle-today-stream.json'));
          if (!response.ok) throw Error('Missing present-day browser model');
          const manifest = await response.json();
          // The same planning cells can have different shared terrain partitions.
          if (manifest.planId !== planId || manifest.modelId !== modelId) throw Error('Model and population data differ');
          todayStreaming = await streamCity({ manifest, loader, url, camera, controls, groups, adopt,
            render, settled: shadows, today: true });
          todayStreaming.start();
        } else await load(key === 'seattle' ? 'seattle-today-browser.glb' : key + '-today-delta.glb', 'Present-day buildings');
      })();
      await delta;
    }
    if (phase !== desired) return;
    if (phase === 'today' && groups.ring.visible) $('#ring').click();
    activePhase = phase;
    if (phase === 'today' && $('article').dataset.landmark) inspect(null);
    localLayers();
    for (const key of ['today', 'plan']) {
      $('#' + key).setAttribute('aria-pressed', String(key === phase));
    }
    status.hidden = true;
    onPhase?.();
    shadows();
  }
  if (browserAssets.manifest) {
    camera.position.copy(vec(views[0].eye));
    controls.target.copy(vec(views[0].target));
    streaming = await streamCity({ manifest: browserAssets.manifest, loader, url, camera, controls, groups, adopt, render, settled: shadows });
  } else await load(modelFile, plan.city || 'Seattle');
  for (const key of ['today', 'plan']) $('#' + key).onclick = () => scenario(key).catch(fail);
  // Hazards (#i124, #i125): a right-side panel, one switch and slider per hazard, several at once.
  hazards = window.seattleAsset ? null : await hazardScene(scene, url, key);
  if (hazards) {
    const panel = $('#hazard-panel'),
      list = $('#hazard-list'),
      toggle = $('#hazards-toggle');
    const esc = (v) => String(v).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
    toggle.hidden = false;
    const show = (open) => {
      panel.hidden = !open;
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-pressed', String(open));
    };
    show(!new URLSearchParams(location.search).has('autocity'));
    toggle.onclick = () => show(panel.hidden);
    $('#hazard-close').onclick = () => show(false);
    let looping = false;
    const loop = () => {
      render();
      if (hazards.animating()) requestAnimationFrame(loop);
      else looping = false;
    };
    const animate = () => {
      if (!looping && hazards.animating()) {
        looping = true;
        requestAnimationFrame(loop);
      }
    };
    let last = null;
    const rows = new Map();
    for (const layer of hazards.layers) {
      const row = document.createElement('div');
      row.className = 'hz-row';
      row.dataset.id = layer.id;
      row.innerHTML =
        '<button class="hz-switch" role="switch" aria-checked="false"><span class="hz-dot" aria-hidden="true"></span>' + esc(layer.label) + '</button>' +
        '<div class="hz-body" hidden><div class="severity-row"><input type="range" min="0" max="10" step="any" value="0" aria-label="' +
        esc(layer.label) + ' severity from 0 to 10"><output>0</output></div><div class="hz-caption" aria-live="polite"></div></div>';
      list.append(row);
      const button = row.querySelector('.hz-switch'),
        body = row.querySelector('.hz-body'),
        slider = row.querySelector('input'),
        out = row.querySelector('output'),
        text = row.querySelector('.hz-caption');
      const ticks = document.createElement('datalist');
      ticks.id = 'hz-stops-' + layer.id;
      ticks.innerHTML = stops(layer).map((n) => '<option value="' + n + '"></option>').join('');
      row.append(ticks);
      slider.setAttribute('list', ticks.id);
      let drawing = Promise.resolve();
      const on = () => button.getAttribute('aria-checked') === 'true';
      const describe = () => {
        const notch = Number(slider.value);
        const c = caption(layer, notch);
        const numbers = numberRows(c.numbers, activePhase, notch > 0 ? layer.context : []);
        text.innerHTML =
          '<strong>' + esc(c.title) + (c.kind === 'off' ? '' : '<span class="kind ' + c.kind + '">' + c.kind + '</span>') + '</strong>' +
          '<p class="estimate">' + esc(c.note) + '</p>' +
          (s.emptyHazardZones && numbers.length ? '<p class="estimate">These simulation counts use the earlier population plan.</p>' : '') +
          (numbers.length
            ? '<dl>' + numbers.map(([label, value, shown]) => '<dt' + (shown ? ' class="shown"' : '') + '>' + esc(label) + '</dt><dd' + (shown ? ' class="shown"' : '') + '>' + esc(value) + '</dd>').join('') + '</dl>'
            : '') +
          '<p class="estimate">' + esc(layer.model) + '. ' + esc(layer.scale.note) + '. Source ' + esc(layer.source) + ', receipt ' + esc(layer.receipt) + '</p>';
      };
      const draw = () => {
        const notch = on() ? Number(slider.value) : 0;
        out.textContent = Number(slider.value).toFixed(2).replace(/\.?0+$/, '');
        describe();
        drawing = drawing
          .then(async () => {
            if (notch) {
              status.hidden = false;
              status.textContent = 'Loading ' + layer.label.toLowerCase() + '…';
            }
            await hazards.set(layer.id, notch || null);
            status.hidden = true;
            render();
            animate();
          })
          .catch((error) => {
            console.error(error);
            status.textContent = layer.label + ' could not load';
          });
      };
      const activate = () => {
        last = layer.id;
        for (const [id, r] of rows) r.row.classList.toggle('hz-last', id === last);
      };
      button.onclick = () => {
        const next = !on();
        button.setAttribute('aria-checked', String(next));
        row.classList.toggle('hz-on', next);
        body.hidden = !next;
        if (next && Number(slider.value) === 0) slider.value = String(nextStop(layer, 0, 1));
        if (next) activate();
        else if (last === layer.id) last = [...rows].find(([, r]) => r.on())?.[0] ?? null;
        draw();
        button.blur(); // Hand the keys back to the flight.
      };
      slider.oninput = () => {
        slider.value = String(snap(layer, Number(slider.value)));
        activate();
        draw();
      };
      slider.onchange = () => slider.blur();
      rows.set(layer.id, { row, on, slider, draw, describe });
    }
    onPhase = () => rows.forEach((r) => r.on() && r.describe());
    addEventListener('keydown', (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (document.activeElement?.closest('textarea,[contenteditable],input:not([type=range]),select')) return;
      if (e.key === 'z' || e.key === 'Z') return show(panel.hidden);
      if (e.key !== '[' && e.key !== ']') return;
      const r = rows.get(last);
      if (!r?.on()) return;
      e.preventDefault();
      const layer = hazards.layers.find((h) => h.id === last);
      r.slider.value = String(nextStop(layer, Number(r.slider.value), e.key === ']' ? 1 : -1));
      r.draw();
    });
  }

  if (import.meta.env.MODE !== 'offline' && location.protocol !== 'file:') {
    const section = $('#google-settings'),
      button = $('#google-toggle'),
      message = $('#google-message');
    const field = $('#maps-key');
    section.hidden = false;
    function stopImagery(reason = '') {
      renderer.setAnimationLoop(null);
      imagery?.dispose();
      imagery = null;
      imageryVisible = false;
      localLayers();
      button.setAttribute('aria-pressed', 'false');
      button.textContent = 'Show Google imagery';
      field.disabled = false;
      message.textContent = reason;
      shadows();
    }
    $('#google-form').onsubmit = async (event) => {
      event.preventDefault();
      if (imagery) return stopImagery();
      const key = field.value.trim() || import.meta.env.VITE_GOOGLE_MAP_TILES_KEY;
      if (!key) {
        message.textContent = 'Enter a browser key with the Map Tiles API enabled.';
        field.focus();
        return;
      }
      button.disabled = true;
      try {
        const { googleContext } = await import('./google-context.js');
        imagery = googleContext({
          key,
          origin,
          cells,
          camera,
          renderer,
          scene,
          changed(visible) {
            imageryVisible = visible;
            localLayers();
            if (visible) message.textContent = 'Present-day imagery is live.';
          },
          failed() {
            stopImagery('Google imagery could not load. Check project access, key restrictions and connectivity.');
          },
        });
        field.disabled = true;
        button.textContent = 'Hide Google imagery';
        button.setAttribute('aria-pressed', 'true');
        message.textContent = 'Connecting to Google Maps…';
        renderer.setAnimationLoop(() => {
          imagery?.update(activePhase === 'plan');
          render();
        });
      } catch {
        stopImagery('Google imagery could not start.');
      } finally {
        button.disabled = false;
      }
    };
  }

  // A plan overlay stays legible over roofs, including at city scale.
  const positions = [],
    colors = [];
  for (const c of cells) {
    const change = net(c);
    if (Math.abs(change) < 0.001) continue;
    const color = new T.Color(change > 0 ? 0xffae44 : 0x45cdef);
    const ring = corners(c);
    for (const i of [0, 1, 2, 0, 2, 3]) {
      positions.push(...vec([...ring[i], c.z + 2]).toArray());
      colors.push(...color.toArray());
    }
  }
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
  const overlay = new T.Mesh(
    geometry,
    new T.MeshBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.74,
      depthTest: false,
      depthWrite: false,
      fog: false,
      side: T.DoubleSide,
    }),
  );
  overlay.visible = false;
  overlay.renderOrder = 2;
  scene.add(overlay);
  $('#moves').onclick = () => {
    overlay.visible = !overlay.visible;
    $('#moves').setAttribute('aria-pressed', String(overlay.visible));
    $('#moves').textContent = overlay.visible ? 'Hide population change' : 'Show population change';
    $('#legend').hidden = !overlay.visible;
    render();
  };
  const hazardNames = {
    flood_coast: 'Coastal flooding',
    flood_river: 'River flooding',
    landslide: 'Landslide',
    liquefaction: 'Liquefaction',
    wildfire: 'Wildfire',
  };
  const hazard = $('#hazard');
  for (const [key, label] of Object.entries(hazardNames)) {
    if (boundaries[key]?.length) hazard.add(new Option(label, key));
  }
  if (hazard.options.length > 1) hazard.add(new Option('All zones', 'all'), 1);
  const zoneEdges = createZoneEdges(scene, boundaries, hazard, render);
  const outline = new T.LineLoop(
    new T.BufferGeometry(),
    new T.LineBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true, fog: false }),
  );
  outline.renderOrder = 3;
  scene.add(outline);
  const whyInspector = key === 'seattle' ? createWhyInspector({ cells, camera, canvas, inspect, move }) : null;
  function inspect(c) {
    if (!c) whyInspector?.hide();
    delete $('article').dataset.landmark;
    $('article').hidden = !c;
    outline.visible = Boolean(c);
    if (c) {
      const change = net(c);
      const title = c.held ? 'Historic district' : c.architecture || c.measure || c.kind;
      const rows = [
        ['Residents today', fmt(c.before)],
        ['Residents proposed', fmt(c.coastResidents ?? c.after)],
        ...(c.coastResidents != null && c.coastResidents !== c.after
          ? [['Residents in scored plan', fmt(c.after)]] : []),
        ['Net change', (change >= 0.5 ? '+' : '') + fmt(change)],
      ];
      if (c.buildings) rows.push(['Modelled buildings', fmt(c.buildings)]);
      // Website cities model floor area, not the plan's footprint: tools/model3d/future_districts.py.
      const massing = s.massing;
      if (c.floors && massing) rows.push(['Storeys, up to', massing.maxFloors], ['Floor area', fmt(c.after * massing.floorM2PerPerson) + ' m²']);
      else {
        if (c.floors) rows.push(['Plan storeys (scoring)', c.floors]);
        if (c.built) rows.push(['Plan footprint (scoring)', fmt(c.built) + ' m²']);
      }
      if (c.modelFloors != null) {
        rows.push(['Illustrated levels (max)', c.modelFloors], ['Illustrated footprint', fmt(c.modelFootprint) + ' m²']);
        for (const transfer of s.spatial.transfers) {
          if (transfer.source === c.id) rows.push(['Floor area shown in ' + transfer.host, fmt(transfer.floorM2) + ' m²']);
          if (transfer.host === c.id) rows.push(['Floor area from ' + transfer.source, fmt(transfer.floorM2) + ' m²']);
        }
      }
      if (c.stop) rows.push(['To proposed ' + c.stop, fmt(c.rail_distance) + ' m direct']);
      const detail = c.coastResidents != null && c.coastResidents !== c.after
        ? 'The waterfront design moves housing capacity to additional inland storeys. Hazard scenarios and competition scores still use the original plan.'
        : c.held
        ? 'The buildings of this historic district stay and take no new homes. Residents in a hazard zone move.'
        : c.floors && massing
          ? `New blocks between the kept streets hold all planned homes in this cell, including residents who already live here, at ${fmt(massing.floorM2PerPerson)} m² per person. District type and layout are illustrative.`
          : c.floors
          ? 'Residents follow the plan. New forms, heights and footprints are illustrative; plan storeys and footprint are separate scoring quantities.'
          : c.measure
            ? c.after || c.built
              ? 'Partial restoration. Retained inhabited parcels carry illustrative new buildings; exact parcel allocation is unresolved.'
              : 'The plan frees this cell for restoration. The landscape design is illustrative.'
            : c.grassland ? 'This cell contains mapped grassland. Existing buildings stay and no new homes are added.' : '';
      $('#cell').innerHTML =
        '<div class="eyebrow">Grid cell ' +
        c.id +
        '</div><h2>' +
        title +
        '</h2>' +
        table(rows) +
        '<p>' +
        detail +
        '</p>';
      if (whyInspector) {
        $('article').hidden = true;
        whyInspector.show(c);
      }
      outline.geometry.dispose();
      outline.geometry = new T.BufferGeometry().setFromPoints(corners(c).map((p) => vec([...p, c.z + 1])));
    }
    render();
  }
  $('#close').onclick = () => inspect(null);
  // Ring City: a separate layer on top of the proposal, loaded on first use. Its placement checks sit in its json.
  const ringInfo = await readRing();
  async function readRing() {
    if (key !== 'seattle') return null;
    try {
      const response = await fetch(await url('seattle-ring-city.json'));
      return response.ok ? await response.json() : null;
    } catch (error) {
      console.warn('Optional Ring City data unavailable', error);
      return null;
    }
  }
  // Older Ring City exports can share the plan ID but lack the sky rail camera.
  // Keep the base city usable until the optional layer has been regenerated.
  const ringCameras = ['overview', 'commons', 'sky', 'valley'];
  if (
    ringInfo?.planId === planId && ringInfo.modelId === modelId &&
    ringCameras.every((key) => ringInfo.views?.[key]?.eye && ringInfo.views[key].target)
  ) {
    const { stats: r, views: v } = ringInfo;
    for (const [name, view] of [
      ['Ring City', v.overview],
      ['Commons', v.commons],
      ['Sky rail', v.sky],
      ['Valley', v.valley],
    ]) {
      views.push({ name, eye: view.eye, target: view.target, ring: true });
    }
    const pct = (x) => Math.round(x * 100) + '%';
    $('#ring-info').innerHTML =
      '<div class="eyebrow">Ring City layer</div>' +
      table([
        ['Metro, bored / raised', r.tunnelKm + ' / ' + r.skyKm + ' km'],
        ['Raised stations', r.skyStations + ' of ' + r.stations],
        ['Monorail loop', r.monorailKm + ' km'],
        ['Resilience halls', r.halls],
        ['Residents within 500 m', pct(r.near500_before) + ' → ' + pct(r.near500_after)],
        ['Residents within 1 km', pct(r.near1000_before) + ' → ' + pct(r.near1000_after)],
        ['Pump Grove towers', r.pumpTowers],
        ['Heron Line skywalk', r.heronKm + ' km'],
        ['Cable car', r.cableKm + ' km'],
      ]) +
      '<div class="pair"><button id="trains" aria-pressed="true">Trains: on</button><button id="dusk" aria-pressed="false">Dusk look</button></div>' +
      '<p>Sky Rail shuttles reverse at terminal platforms. The overview shows proposed underground lines in pale blue and station transfers in gold. Underground travel is schematic. Stations and halls can shift from their planning sites to fit the surrounding blocks. Reach uses straight-line distance to the displayed stations. Structures and service are illustrative.</p>';
    const services = ringInfo.lines.filter((line) => line.kind === 'sky' && line.stationIds?.length);
    if (services.length) {
      const picker = document.createElement('select');
      picker.id = 'rail-station';
      picker.setAttribute('aria-label', 'Visit a Sky Rail station');
      picker.add(new Option('Visit a Sky Rail station…', ''));
      const cameras = new Map();
      for (const line of services) {
        const ids = line.stationIds;
        const group = document.createElement('optgroup');
        group.label = ids[0] + ' → ' + ids.at(-1);
        const route = track(line.pts, false);
        ids.forEach((id, i) => {
          const terminal = i === 0 || i === ids.length - 1;
          group.append(new Option(id + (terminal ? ' · Terminal' : ''), id));
          const s = line.stops[i];
          const p = route.at(s);
          const along = route.at(s + 10).sub(route.at(s - 10)).normalize();
          const back = terminal ? (i === 0 ? -82 : 82) : -52;
          const side = terminal ? 88 : 65;
          const eye = [p.x + back * along.x + side * along.z, -p.z - back * along.z + side * along.x, p.y + (terminal ? 51 : 92)];
          cameras.set(id, [eye, [p.x, -p.z, p.y]]);
        });
        picker.append(group);
      }
      picker.onchange = () => {
        if (cameras.has(picker.value)) {
          inspect(null);
          move(...cameras.get(picker.value));
        }
      };
      $('#ring-info .eyebrow').after(picker);
    }
    // Screen-width lines keep the network readable from the whole-city view, where real widths shrink to nothing.
    const widths = { transfer: [0xffca70, 2], tunnel: [0x8fd8ff, 3], sky: [0x58b8ff, 4], monorail: [0xffffff, 3], cable: [0xffffff, 2], heron: [0x7fd6a6, 3] };
    ringLines = new T.Group();
    ringLines.visible = false;
    ringMaterials = [];
    for (const [kind, [color, width]] of Object.entries(widths)) {
      const positions = [];
      for (const l of ringInfo.lines.filter((l) => l.kind === kind))
        for (let i = 0; i + 1 < l.pts.length; i++)
          positions.push(...vec([...l.pts[i]]).toArray(), ...vec([...l.pts[i + 1]]).toArray());
      if (!positions.length) continue;
      const geo = new LineSegmentsGeometry().setPositions(positions);
      const mat = new LineMaterial({
        color,
        linewidth: width,
        depthTest: false,
        transparent: true,
        opacity: 0.9,
        fog: false,
      });
      ringMaterials.push(mat);
      const line = new LineSegments2(geo, mat);
      line.renderOrder = 2;
      ringLines.add(line);
    }
    const dots = new T.BufferGeometry();
    dots.setAttribute(
      'position',
      new T.Float32BufferAttribute(
        ringInfo.stations.flatMap((st) => vec([st.x, st.y, st.z + 30]).toArray()),
        3,
      ),
    );
    ringLines.add(
      new T.Points(
        dots,
        new T.PointsMaterial({ color: 0xffffff, size: 9, sizeAttenuation: false, depthTest: false, fog: false }),
      ),
    );
    scene.add(ringLines);
    const { group: trainGroup, step } = railway(ringInfo.lines, vec(v.sky.target));
    trainGroup.visible = false;
    scene.add(trainGroup);
    step(0);
    let playing = true,
      last = 0;
    const tick = (now) => {
      requestAnimationFrame(tick);
      if (recordingDetail) {
        if (!ringOn || now === last) return;
        step((now - last) / 1000);
        last = now;
        render();
        return;
      }
      const near = camera.position.distanceTo(controls.target) < 9000;
      if (!ringOn || !playing || !near || now - last < 16 || document.hidden) return;
      step(Math.min((now - last) / 1000, 0.2));
      last = now;
      render();
    };
    requestAnimationFrame(tick);
    $('#trains').onclick = () => {
      playing = !playing;
      $('#trains').setAttribute('aria-pressed', String(playing));
      $('#trains').textContent = playing ? 'Trains: on' : 'Trains: paused';
    };
    const looks = {
      day: { sun: [0xffebce, 3.15], sky: [0xc4dafa, 0x978a76, .83], fog: 0xc9d3d0, offset: [-6300, 5100, 600] },
      dusk: { sun: [0xff9a5c, 2.1], sky: [0xb4bdf0, 0x4a4c72, 1.5], fog: 0x58608a, offset: [-5600, 1800, 2600] },
    };
    $('#dusk').onclick = () => {
      const on = $('#dusk').getAttribute('aria-pressed') !== 'true';
      const l = looks[on ? 'dusk' : 'day'];
      sun.color.set(l.sun[0]);
      sun.intensity = l.sun[1];
      sky.color.set(l.sky[0]);
      sky.groundColor.set(l.sky[1]);
      sky.intensity = l.sky[2];
      scene.fog.color.set(l.fog);
      sunOffset.set(...l.offset);
      document.body.classList.toggle('dusk', on);
      $('#dusk').setAttribute('aria-pressed', String(on));
      shadows();
    };
    const trainsOn = (on) => (trainGroup.visible = on);
    ringHooks = { trainsOn };
    $('#ring').hidden = false;
    $('#ring').onclick = async () => {
      const on = !groups.ring.visible;
      if (on) {
        await scenario('plan');
        ring ??= load('seattle-ring-city.glb', 'Ring City');
        try {
          await ring;
        } catch (error) {
          fail(error);
          return;
        }
        if (desired !== 'plan') return;
      }
      groups.ring.visible = on;
      ringOn = on;
      ringHooks.trainsOn(on);
      // Lights glow regardless of the sun: an unlit material for that layer only.
      const glow = groups.ring.children.find((n) => n.name.replaceAll('_', ' ') === 'Ring lights');
      if (glow && !glow.userData.lit) {
        glow.userData.lit = true;
        glow.traverse((m) => m.isMesh && ((m.material = new T.MeshBasicMaterial({ vertexColors: true, fog: false })), (m.castShadow = false), (m.receiveShadow = false)));
      }
      $('#ring').setAttribute('aria-pressed', String(on));
      $('#ring').textContent = on ? 'Hide Ring City layer' : 'Show Ring City layer';
      $('#ring-info').hidden = !on;
      status.hidden = true;
      shadows();
    };
  }
  const buttons = views.map((view) => {
    const b = document.createElement('button');
    b.textContent = view.name;
    b.dataset.view = view.name;
    if (view.name === 'Whole city') $('#views-toggle').before(b);
    else $('#views').append(b);
    return b;
  });
  const court = groups.plan.getObjectByName('Rain_court_study');
  $('#courtToggle').hidden = !court;
  $('#courtToggle input').onchange = (e) => {
    court.visible = e.target.checked;
    render();
  };
  function describe(label, title, detail, source) {
    inspect(null);
    $('article').hidden = false;
    $('#cell').replaceChildren();
    for (const [tag, text, cls] of [
      ['div', label, 'eyebrow'],
      ['h2', title, ''],
      ['p', detail, ''],
      ['p', source, 'source'],
    ]) {
      const el = document.createElement(tag);
      el.textContent = text;
      el.className = cls;
      $('#cell').append(el);
    }
  }
  const systems = $('#systems'),
    places = $('#places');
  for (const [kind, label] of Object.entries({
    shelter: 'Proposed shelters',
    stop: 'Proposed rail stops',
    grid: 'Microgrid references',
    slope: 'Watched slopes',
    dock: 'Proposed quake docks',
    flair: 'Screened Flair points',
  })) {
    const count = sites.filter((s) => s.kind === kind && s.mapped).length;
    if (count) systems.add(new Option(label + ' · ' + count, kind));
  }
  function visit(site) {
    places.value = site.id;
    move([site.x - 150, site.y - 260, site.z + 210], [site.x, site.y, site.z + 12]);
    describe('Planning reference / ' + site.id, site.name, site.details, site.source);
  }
  systems.onchange = () => {
    $('#pins').replaceChildren();
    places.replaceChildren(new Option('Choose a site…', ''));
    places.hidden = $('#reference').hidden = !systems.value;
    pins = sites
      .filter((s) => s.mapped && s.kind === systems.value)
      .map((site) => {
        places.add(new Option(site.name, site.id));
        const button = document.createElement('button');
        button.textContent = site.id;
        button.title = site.name;
        button.onclick = () => visit(site);
        $('#pins').append(button);
        return { button, point: vec([site.x, site.y, site.z + 6]) };
      });
    places.onchange = () => {
      if (places.value) visit(sites.find((s) => s.id === places.value));
    };
    if (systems.value) select(views.findIndex((v) => v.name === 'Whole city'));
    else inspect(null);
  };
  // Press H to hide the panels for a clean picture.
  addEventListener('keydown', (e) => e.key === 'h' && !e.metaKey && !e.ctrlKey && document.body.classList.toggle('clean'));
  async function select(i) {
    const view = views[i];
    if ($('#rail-station')) $('#rail-station').value = '';
    if (view.landmark && desired !== 'plan') await scenario('plan');
    if (view.ring && !groups.ring.visible) await $('#ring').onclick();
    move(view.eye, view.target, i);
    inspect(cells.find((c) => c.id === view.cell));
    if (s.cascade && (view.landmark?.startsWith('cascade') || view.landmark === 'waterfront-towers')) {
      describe(
        'Downtown · Proposed architecture',
        view.name,
        'Two planted skybridges link the Cascade towers. Across the city, ' + s.cascade.towers.length +
          ' of ' + s.cascade.eligible + ' rebuilt towers at least 100 m tall share their glass, diagonal frames and gardens.',
        'Illustrative architecture. The population plan and scored housing, hazard and carbon calculations are unchanged.',
      );
      $('article').dataset.landmark = view.landmark;
    }
    if (view.landmark === 'rain-grove') {
      describe(
        'SoDo · Architectural proposal',
        'Rain Grove',
        'Seven timber collectors frame a walk above the ponds. Rain would run from each crown into a basin below.',
        'This site overlaps river flooding and liquefaction zones. Foundations, public access and water storage remain unverified. The grove adds no housing or scored protection.',
      );
      $('article').dataset.landmark = view.landmark;
    }
    if (view.study) {
      describe(
        study.status,
        study.name,
        study.description,
        study.candidate +
          (study.shelterDistanceM == null
            ? ''
            : ' lies ' + study.shelterDistanceM + ' m from ' + study.compare_shelter) +
          '. Visible in Proposed when enabled',
      );
    }
  }
  function move(eye, target, i = -1) {
    controls.target.copy(vec(target));
    camera.position
      .copy(vec(eye))
      .sub(controls.target)
      .multiplyScalar(Math.min(1.7, Math.max(1, 1 / camera.aspect)))
      .add(controls.target);
    buttons.forEach((b, j) => b.setAttribute('aria-pressed', String(i === j)));
    controls.update();

    shadows();
  }
  $('#views-toggle').hidden = !$('#views').childElementCount;
  buttons.forEach((b, i) => {
    b.onclick = () => {
      if ($('#views').matches(':popover-open')) {
        $('#views').hidePopover();
        $('#views-toggle').focus({ preventScroll: true });
      }
      select(i);
    };
  });
  function resize() {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    cinema?.resize(canvas.clientWidth, canvas.clientHeight);
    for (const m of ringMaterials ?? []) m.resolution.set(canvas.clientWidth, canvas.clientHeight);
    camera.aspect = canvas.clientWidth / canvas.clientHeight;
    camera.updateProjectionMatrix();
    render();
  }
  window.addEventListener('resize', resize);
  resize();
  const linkedView = views.findIndex((view) => (view.landmark && location.hash === '#' + view.landmark) || (view.ring && location.hash === '#' + view.name.toLowerCase().replaceAll(' ', '-')));
  // Reopen a review photograph in the live model, in local east/north/up metres.
  const pose = new URLSearchParams(location.hash.slice(1)).get('camera')?.split(',').map(Number);
  if (
    pose?.length === 6 &&
    pose.every((n) => Number.isFinite(n) && Math.abs(n) <= 100000) &&
    Math.hypot(pose[0] - pose[3], pose[1] - pose[4], pose[2] - pose[5]) > 1
  ) {
    move(pose.slice(0, 3), pose.slice(3));
  } else {
    await select(Math.max(0, linkedView));
  }
  await scenario('plan');
  keyboardFlight({
    eye: camera.position,
    target: controls.target,
    floor,
    update: () => {
      controls.update();
      render();
    },
    finish: shadows,
  });
  document.documentElement.classList.add('ready');
  streaming?.start();
  performance.mark('seattle-ready');
  initFlythrough({ zoneEdges, camera, controls, canvas, floor, scenario, phase: () => activePhase, scene, plan, cells, render, finish: shadows, cityKey: key })
    .then(() => whyInspector?.openLinked()).catch(console.error);
}
function fail(error) {
  console.error(error);
  document.documentElement.classList.add('unavailable');
}
start().catch(fail);
