import * as T from 'three';
import { isFrameScenario, frameSummary } from '../src/frame-scenarios.js';

const clamp = (n) => Math.max(0, Math.min(1, Number.isFinite(n) ? n : 0));
const FRAME_MAPS = new Set(['river', 'coast', 'wave', 'runout', 'physical_river', 'physical_coast']);
const hydraulic = (id) => id === 'physical_river' || id === 'physical_coast';
const ZONES = { landslide: 'landslide', wildfire: 'wildfire' };

// WGS84 / UTM zone 10N, the same projection as tools/model3d/prep.Projector.
// Subtract the model origin only after projection (not an angular approximation).
export function utm10(lon, lat) {
  const rad = Math.PI / 180, a = 6378137, e2 = 0.0066943799901413165, k = 0.9996;
  const p = lat * rad, l = (lon + 123) * rad, ep2 = e2 / (1 - e2);
  const s = Math.sin(p), c = Math.cos(p), tan = Math.tan(p);
  const n = a / Math.sqrt(1 - e2 * s * s), t = tan * tan, cc = ep2 * c * c, A = c * l;
  const m = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p
    - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * Math.sin(2 * p)
    + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * Math.sin(4 * p)
    - 35 * e2 ** 3 / 3072 * Math.sin(6 * p));
  return [500000 + k * n * (A + (1 - t + cc) * A ** 3 / 6
    + (5 - 18 * t + t * t + 72 * cc - 58 * ep2) * A ** 5 / 120),
  k * (m + n * tan * (A * A / 2 + (5 - t + 9 * cc + 4 * cc * cc) * A ** 4 / 24
    + (61 - 58 * t + t * t + 600 * cc - 330 * ep2) * A ** 6 / 720))];
}

export function simulationProgress(selection, elapsed = 0) {
  return clamp(selection?.time + (selection?.playing ? Math.max(0, elapsed) / 20 : 0));
}

export function simulationFrame(selection, count, elapsed = 0) {
  return Math.min(Math.max(0, count - 1), Math.floor(simulationProgress(selection, elapsed) * Math.max(1, count - 1) + 1e-9));
}

/** A retention-plan solve has its own water; fall back only for static source-map simulations. */
export function simulationFrameFile(frame, phase = 'today') {
  return phase === 'plan' ? (frame.file_plan || frame.file) : frame.file;
}

/** Hold the declared worst-case state at the path endpoint; keep the model clock while playing. */
export function simulationDataFrame(selection, sim, phase = 'today', elapsed = 0) {
  const frames = sim.frames || sim.steps;
  const side = phase === 'plan' ? 'plan' : 'today';
  const peak = sim.summary?.[`worst_case_frame_${side}`] ?? sim.summary?.[`peak_frame_${side}`];
  if (hydraulic(selection?.id) && simulationProgress(selection, elapsed) === 1 && Number.isInteger(peak)) {
    return Math.max(0, Math.min(frames.length - 1, peak));
  }
  return simulationFrame(selection, frames.length, elapsed);
}

// Bucket nearby analytical-cell heights. This drapes a legible source-map overlay;
// the resulting surface is deliberately NOT presented as a physical water surface.
function cellHeights(cells) {
  const buckets = new Map(), size = 150;
  const bucket = (x, y) => `${Math.floor(x / size)},${Math.floor(y / size)}`;
  for (const c of cells) {
    const key = bucket(c.x, c.y);
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push(c);
  }
  return (x, y) => {
    let nearest, distance = Infinity;
    const bx = Math.floor(x / size), by = Math.floor(y / size);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      for (const c of buckets.get(`${bx + i},${by + j}`) ?? []) {
        const d = (c.x - x) ** 2 + (c.y - y) ** 2;
        if (d < distance) { nearest = c; distance = d; }
      }
    }
    return Math.max(0, nearest?.z ?? 0) + 2;
  };
}

function overlayGeometry(bounds, origin, height) {
  const [west, south, east, north] = bounds, [ox, oy] = utm10(...origin);
  const positions = [], uvs = [], indices = [], steps = 128;
  for (let r = 0; r <= steps; r++) for (let c = 0; c <= steps; c++) {
    const u = c / steps, v = r / steps;
    const [x, y] = utm10(west + (east - west) * u, north + (south - north) * v);
    positions.push(x - ox, height(x - ox, y - oy), -(y - oy));
    uvs.push(u, 1 - v);
  }
  for (let r = 0; r < steps; r++) for (let c = 0; c < steps; c++) {
    const a = r * (steps + 1) + c, b = a + 1, d = a + steps + 1;
    indices.push(a, d, b, b, d, d + 1);
  }
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('uv', new T.Float32BufferAttribute(uvs, 2));
  geometry.setIndex(indices);
  return geometry;
}

export async function createPathSimulation({ scene, plan, cells, render = () => {}, dataBase = '/data/' }) {
  const group = new T.Group();
  group.name = 'Flythrough_source_maps';
  scene.add(group);
  const height = cellHeights(cells), cache = new Map(), textures = new Set();
  const loader = new T.TextureLoader();
  let catalog, last = { id: 'off', time: 0, playing: false }, lastPhase = 'plan', disposed = false, displayed = '';
  const label = document.createElement('div');
  label.id = 'flythrough-simulation-status';
  label.setAttribute('aria-live', 'polite');
  Object.assign(label.style, {
    position: 'fixed', bottom: '92px', left: '50%', transform: 'translateX(-50%)',
    width: 'max-content', maxWidth: 'min(680px,90vw)', padding: '7px 12px',
    background: '#0d222ced', color: '#d9f4f0', border: '1px solid #7ddac777',
    borderRadius: '9px', font: '12px/1.4 system-ui', pointerEvents: 'none', textAlign: 'center', zIndex: '5',
  });
  label.hidden = true;
  document.body.append(label);
  const message = (text) => { label.textContent = text; label.hidden = !text; };
  const fileURL = (file) => new URL(file, new URL(dataBase, location.href)).href;
  async function json(file) {
    const response = await fetch(fileURL(file), { signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw Error(`Missing simulation data: ${file}`);
    return response.json();
  }
  const getCatalog = () => catalog ??= json('cities.json').then((data) => {
    const city = data.cities.find((c) => c.id === (plan.key || 'seattle'));
    return city?.sims ?? {};
  });
  async function texture(file) {
    // Bound preparation even on a stalled connection. Dispose a late image if
    // its timeout has already been reported or the controller was removed.
    let expired = false, timer;
    const loading = loader.loadAsync(fileURL(file)).then((t) => {
      if (expired || disposed) { t.dispose(); throw Error(`Image arrived too late: ${file}`); }
      t.colorSpace = T.SRGBColorSpace;
      textures.add(t);
      return t;
    });
    try {
      return await Promise.race([loading, new Promise((_, reject) => {
        timer = setTimeout(() => { expired = true; reject(Error(`Simulation image timed out: ${file}`)); }, 20000);
      })]);
    } finally { clearTimeout(timer); }
  }
  function mesh(geometry, material, Constructor = T.Mesh) {
    const item = new Constructor(geometry, material);
    item.visible = false;
    item.renderOrder = 6;
    item.frustumCulled = false;
    group.add(item);
    return item;
  }
  async function load(id) {
    if (FRAME_MAPS.has(id) || isFrameScenario(id)) {
      const sim = (await getCatalog())[id];
      if (!sim) throw Error(`${id} is not exported for this city`);
      const frames = sim.frames || sim.steps;
      if (!frames?.length || !sim.bounds?.length) throw Error(`${id} has no registered map frames`);
      const images = [], imagesPlan = [];
      // Limit in-flight image decoding instead of allocating every large image at once.
      for (let start = 0; start < frames.length; start += 6) {
        const pairs = await Promise.all(frames.slice(start, start + 6).map(async (f) => {
          const today = await texture(f.file);
          return [today, id !== 'runout' && f.file_plan ? await texture(f.file_plan) : today];
        }));
        for (const [today, proposed] of pairs) { images.push(today); imagesPlan.push(proposed); }
      }
      const material = new T.MeshBasicMaterial({ map: images[0], transparent: true,
        opacity: 0.8, depthTest: false, depthWrite: false, side: T.DoubleSide, toneMapped: false, fog: false });
      const object = mesh(overlayGeometry(sim.bounds, plan.origin, height), material);
      return { object, images, imagesPlan, frames, sim };
    }
    if (id === 'grid') {
      const sim = (await getCatalog()).grid;
      if (!sim?.cells_file) throw Error('Grid-loss cells are not exported for this city');
      const data = await json(sim.cells_file), [ox, oy] = utm10(...plan.origin);
      const positions = [];
      for (const [lon, lat] of data.cells) {
        const [x, y] = utm10(lon, lat);
        positions.push(x - ox, height(x - ox, y - oy), -(y - oy));
      }
      const geometry = new T.BufferGeometry();
      geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
      geometry.setAttribute('color', new T.Float32BufferAttribute(new Float32Array(positions.length), 3));
      const object = mesh(geometry, new T.PointsMaterial({ size: 3, sizeAttenuation: false, vertexColors: true,
        depthTest: false, depthWrite: false, toneMapped: false, fog: false }), T.Points);
      return { object, sim, cells: data.cells };
    }
    const key = ZONES[id], xyz = plan.boundaries?.[key];
    if (xyz?.length) {
      const positions = [];
      for (let i = 0; i < xyz.length; i += 3) positions.push(xyz[i], xyz[i + 2] + 2, -xyz[i + 1]);
      const geometry = new T.BufferGeometry();
      geometry.setAttribute('position', new T.Float32BufferAttribute(positions, 3));
      const object = mesh(geometry, new T.LineBasicMaterial({ color: id === 'wildfire' ? 0xff924f : 0xff66b7,
        depthTest: false, depthWrite: false, toneMapped: false, fog: false }), T.LineSegments);
      return { object, zone: key };
    }
    return { unavailable: true };
  }
  function ensure(id) {
    if (!cache.has(id)) {
      const entry = { pending: true };
      cache.set(id, entry);
      entry.promise = load(id).then((data) => {
        Object.assign(entry, data, { pending: false });
        // A paused/scrubbed path has no animation tick to apply the loaded map.
        // Refresh only the current choice; a late load must not revive an old one.
        if (!disposed) {
          if (last.id === id) controller.set(last, 0, lastPhase);
          render();
        }
        return entry;
      }).catch((error) => {
        entry.pending = false; entry.error = error.message;
        if (!disposed) {
          if (last.id === id) controller.set(last, 0, lastPhase);
          render();
        }
        return entry;
      });
    }
    return cache.get(id);
  }
  const controller = {
    async prepare(path) {
      const ids = [...new Set(path.keyframes.map((f) => f.state?.simulation?.id).filter((id) => id && id !== 'off'))];
      const entries = await Promise.all(ids.map((id) => ensure(id).promise));
      return entries.filter((e) => e.error).map((e) => e.error);
    },
    set(selection = { id: 'off', time: 0, playing: false }, elapsed = 0, phase = 'plan') {
      const id = selection.id || 'off', progress = simulationProgress(selection, elapsed);
      last = { ...selection, id, time: progress };
      lastPhase = phase;
      for (const e of cache.values()) if (e.object) e.object.visible = false;
      if (id === 'off') { message(''); displayed = ''; return; }
      const entry = ensure(id);
      if (entry.error) { message(`Simulation unavailable · ${entry.error}`); return; }
      if (entry.pending) { message(`Loading ${id} source map…`); return; }
      if (entry.unavailable) { message(`${id} · No local dynamic simulation; inspect source data in the city explorer`); return; }
      entry.object.visible = true;
      if (FRAME_MAPS.has(id) || isFrameScenario(id)) {
        const index = isFrameScenario(id) ? simulationFrame(selection, entry.frames.length, elapsed)
          : simulationDataFrame(selection, entry.sim, phase, elapsed);
        const frame = entry.frames[index];
        entry.object.material.map = phase === 'today' ? entry.images[index] : entry.imagesPlan[index];
        if (isFrameScenario(id)) {
          message(`${frameSummary(frame, phase === 'today' ? 'today' : 'plan')} · ${entry.sim.label} · Ground overlay, no wave propagation or safety claim`);
          return;
        }
        if (id === 'runout') {
          const count = (value) => value === null || value === undefined ? 'unavailable'
            : value > 0 && value < 0.01 ? 'under 0.01' : Number(value).toLocaleString('en-US', { maximumFractionDigits: 2 });
          message(`Landslide runout · ${entry.sim.display_variant ?? 'unspecified'} sensitivity · ${frame.second} s · Residents reached: ${count(frame.residents_reached_today)} today / ${count(frame.residents_reached_plan)} plan · Own physical model, assumed release/friction · Terrain-draped thickness overlay, not moving 3D soil or scored zone counts`);
          return;
        }
        const detail = hydraulic(id) ? `${frame.minute} min · ${phase === 'plan' ? 'retention-plan water' : 'water today'} · ${id === 'physical_river' ? '500-year comparison target' : 'closed Ballard Locks'} · own hydraulic model, assumed forcing`
          : id === 'wave' ? `${frame.minute} min · 100-year endpoint · assumed arrival timing`
          : id === 'river' ? `${frame.label} · return periods are not a time series`
            : `${frame.label} · own still-water bathtub, not toolkit coastal extent`;
        message(`${id === 'wave' || id === 'physical_river' ? 'River arrival' : id === 'river' ? 'River flood' : 'Coastal water'} · ${detail} · ${hydraulic(id) ? 'Model-depth overlay; toolkit scored map remains the reference' : 'Source-map overlay, not a 3D water surface'}`);
      } else if (id === 'grid') {
        const caseIndex = Math.min(1, entry.sim.cases.length - 1), side = phase === 'today' ? 'today' : 'design';
        const stamp = `${id}:${caseIndex}:${side}`;
        if (displayed !== stamp) {
          const selected = entry.sim.cases[caseIndex]?.[side];
          const dark = new Set(selected?.dark_index ?? []), critical = new Set(selected?.critical_only_index ?? []);
          const colors = entry.object.geometry.attributes.color;
          entry.cells.forEach((cell, i) => {
            const rgb = dark.has(cell[3]) ? [0.5, 0.17, 0.66] : critical.has(cell[3]) ? [1, 0.56, 0.13] : [1, 0.91, 0.53];
            colors.setXYZ(i, ...rgb);
          });
          colors.needsUpdate = true;
          displayed = stamp;
        }
        message(`Grid loss · ${phase === 'today' ? 'Today' : 'Proposed critical-supply model'} · Purple: dark · Orange: critical only · Yellow: supplied · Own connectivity model, not normal full service`);
      } else {
        message(`${id === 'quake' ? 'Liquefaction' : id} · Reconstructed zone edges from cell shares · Source map, no simulated failure or motion`);
      }
    },
    capture() { return { ...last }; },
    get status() { return label.textContent; },
    dispose() {
      disposed = true;
      scene.remove(group);
      group.traverse((object) => { object.geometry?.dispose(); object.material?.dispose(); });
      for (const t of textures) t.dispose();
      label.remove();
    },
  };
  return controller;
}
