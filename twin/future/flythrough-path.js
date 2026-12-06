// Version 1 camera paths use the model's local east/north/up metres, not Three's XYZ.
// This module deliberately has no DOM or rendering dependency so imports are validated
// before they can alter a viewer, and film tools can use exactly the same clock.
import { FRAME_SCENARIOS } from '../src/frame-scenarios.js';
const EASINGS = new Set(['linear', 'smooth', 'smoother']);
const MARKERS = new Set(['', 'shelter', 'stop', 'grid', 'slope', 'dock', 'flair']);
const SIMULATIONS = new Set(['off', 'river', 'coast', 'wave', 'runout', 'physical_river', 'physical_coast', 'quake', 'landslide', 'heat', 'wildfire', 'grid', ...FRAME_SCENARIOS.map((entry) => entry.id)]);
const HAZARDS = new Set(['', 'flood_river', 'flood_coast', 'landslide', 'liquefaction', 'wildfire']);
const LAYERS = { moves: false, zones: false, ring: false, photos: true, court: true };
const rad = Math.PI / 180;
const clamp = (n, min, max) => Math.max(min, Math.min(max, n));

function object(value, label) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error(label + ' must be an object');
  return value;
}
function number(value, fallback, min, max, label) {
  const result = value === undefined ? fallback : value;
  if (typeof result !== 'number' || !Number.isFinite(result) || result < min || result > max)
    throw Error(label + ' must be a finite number from ' + min + ' to ' + max);
  return result;
}
function text(value, fallback, max, label) {
  const result = value === undefined ? fallback : value;
  if (typeof result !== 'string' || result.length > max) throw Error(label + ' must be text of at most ' + max + ' characters');
  return result;
}
function choice(value, fallback, options, label) {
  const result = value === undefined ? fallback : value;
  if (!options.has(result)) throw Error(label + ' is not supported: ' + String(result));
  return result;
}
function boolean(value, fallback, label) {
  if (value === undefined) return fallback;
  if (typeof value !== 'boolean') throw Error(label + ' must be true or false');
  return value;
}
function vector(value, label) {
  if (!Array.isArray(value) || value.length !== 3) throw Error(label + ' must contain three east/north/up metres');
  return value.map((n) => number(n, undefined, -1e7, 1e7, label));
}
function state(value = {}) {
  object(value, 'state');
  const layers = object(value.layers ?? {}, 'state.layers');
  const simulation = object(value.simulation ?? {}, 'state.simulation');
  return {
    phase: choice(value.phase, 'plan', new Set(['plan', 'today']), 'state.phase'),
    layers: Object.fromEntries(Object.entries(LAYERS).map(([key, fallback]) => [key, boolean(layers[key], fallback, 'state.layers.' + key)])),
    markers: choice(value.markers, '', MARKERS, 'state.markers'),
    hazard: choice(value.hazard, '', HAZARDS, 'state.hazard'),
    simulation: {
      id: choice(simulation.id, 'off', SIMULATIONS, 'state.simulation.id'),
      time: number(simulation.time, 0, 0, 1, 'state.simulation.time'),
      playing: boolean(simulation.playing, false, 'state.simulation.playing'),
    },
    weather: choice(value.weather, 'sunny', new Set(['sunny', 'storm']), 'state.weather'),
    allHazards: boolean(value.allHazards, false, 'state.allHazards'),
    moveLights: boolean(value.moveLights, false, 'state.moveLights'),
  };
}

/** Validate external JSON and return an independent, complete serialisable path. */
export function validatePath(raw) {
  object(raw, 'Path');
  if (raw.version !== 1) throw Error('Path version must be 1');
  if (raw.coordinates !== 'local-enu') throw Error('Path coordinates must be local-enu');
  const city = text(raw.city, 'seattle', 64, 'city');
  if (!/^[a-z0-9_-]+$/.test(city)) throw Error('city must be a lowercase city key');
  if (!Array.isArray(raw.keyframes) || raw.keyframes.length < 1 || raw.keyframes.length > 1000)
    throw Error('Path needs 1 to 1000 keyframes');
  const keyframes = raw.keyframes.map((rawFrame, i) => {
    object(rawFrame, 'Keyframe ' + (i + 1));
    const prefix = 'Keyframe ' + (i + 1) + ': ';
    const position = vector(rawFrame.position, prefix + 'position');
    let target;
    if (rawFrame.target !== undefined) {
      if (rawFrame.heading !== undefined || rawFrame.tilt !== undefined)
        throw Error(prefix + 'use target or heading/tilt, not both');
      target = vector(rawFrame.target, prefix + 'target');
    } else {
      const heading = number(rawFrame.heading, undefined, -36000, 36000, prefix + 'heading') * rad;
      const tilt = number(rawFrame.tilt, undefined, -89.9, 89.9, prefix + 'tilt') * rad;
      // A stable 1000 m focus distance is used when authoring by orientation.
      target = [position[0] + Math.sin(heading) * Math.cos(tilt) * 1000,
        position[1] + Math.cos(heading) * Math.cos(tilt) * 1000,
        position[2] - Math.sin(tilt) * 1000];
    }
    if (Math.hypot(...target.map((n, j) => n - position[j])) < 0.01)
      throw Error(prefix + 'target must be at least 0.01 m from position');
    const act = number(rawFrame.act, 0, 0, 3, prefix + 'act');
    if (!Number.isInteger(act)) throw Error(prefix + 'act must be an integer');
    // Last duration is normalised to zero: deleting/reordering never leaves a
    // silent travel tail after the final camera. Its hold still contributes.
    const duration = number(rawFrame.duration, 5, 0, 3600, prefix + 'duration');
    if (i < raw.keyframes.length - 1 && duration === 0) throw Error(prefix + 'travel duration must be greater than zero');
    return {
      name: text(rawFrame.name, 'Keyframe ' + (i + 1), 160, prefix + 'name'),
      position,
      target,
      fov: number(rawFrame.fov, 45, 5, 150, prefix + 'fov'),
      duration: i === raw.keyframes.length - 1 ? 0 : duration,
      hold: number(rawFrame.hold, 0, 0, 3600, prefix + 'hold'),
      easing: choice(rawFrame.easing, 'smooth', EASINGS, prefix + 'easing'),
      state: state(rawFrame.state),
      caption: text(rawFrame.caption, '', 2000, prefix + 'caption'),
      act,
    };
  });
  const result = { version: 1, name: text(raw.name, 'Untitled path', 160, 'name'), city, coordinates: 'local-enu', keyframes };
  if (pathDuration(result) > 86400) throw Error('Path may last at most 86400 seconds');
  return result;
}

/** Arrival times, in seconds. State switches exactly at these boundaries. */
export function frameStarts(path) {
  let time = 0;
  return path.keyframes.map((key, i) => {
    const start = time;
    time += key.hold + (i < path.keyframes.length - 1 ? key.duration : 0);
    return start;
  });
}

export function pathDuration(path) {
  return path.keyframes.reduce((time, key, i) => time + key.hold + (i < path.keyframes.length - 1 ? key.duration : 0), 0);
}

function ease(t, kind) {
  if (kind === 'linear') return t;
  if (kind === 'smoother') return t * t * t * (t * (t * 6 - 15) + 10);
  return t * t * (3 - 2 * t);
}

// Component-wise monotone cubic Hermite interpolation. Harmonic tangents vanish
// at reversals and plateaus; each segment stays inside its endpoint box, including
// height. A Catmull-Rom overshoot could otherwise dive into a hill between keys.
function tangent(a, b) {
  return a * b > 0 ? (2 * a * b) / (a + b) : 0;
}
function spline(frames, i, axis, t) {
  const a = frames[i].position[axis], b = frames[i + 1].position[axis];
  const difference = b - a;
  const before = i > 0 ? a - frames[i - 1].position[axis] : difference;
  const after = i + 2 < frames.length ? frames[i + 2].position[axis] - b : difference;
  const m0 = tangent(before, difference), m1 = tangent(difference, after);
  const t2 = t * t, t3 = t2 * t;
  return clamp((2 * t3 - 3 * t2 + 1) * a + (t3 - 2 * t2 + t) * m0
    + (-2 * t3 + 3 * t2) * b + (t3 - t2) * m1, Math.min(a, b), Math.max(a, b));
}
function orientation(key) {
  const [east, north, up] = key.target.map((n, i) => n - key.position[i]);
  return { heading: Math.atan2(east, north), tilt: Math.atan2(-up, Math.hypot(east, north)), distance: Math.hypot(east, north, up) };
}

/** Sample without mutating the path. Camera coordinates and time are deterministic. */
export function samplePath(path, time) {
  if (typeof time !== 'number' || !Number.isFinite(time)) throw Error('Sample time must be finite');
  const frames = path.keyframes, starts = frameStarts(path);
  const t = clamp(time, 0, pathDuration(path));
  let index = 0;
  while (index + 1 < frames.length && t >= starts[index + 1]) index++;
  const key = frames[index], next = frames[index + 1];
  const progress = next ? clamp((t - starts[index] - key.hold) / key.duration, 0, 1) : 0;
  const amount = ease(progress, key.easing);
  let position = key.position.slice(), target = key.target.slice(), fov = key.fov;
  if (next && progress > 0) {
    position = position.map((_, axis) => spline(frames, index, axis, amount));
    const from = orientation(key), to = orientation(next);
    const turn = Math.atan2(Math.sin(to.heading - from.heading), Math.cos(to.heading - from.heading));
    const heading = from.heading + turn * amount;
    const tilt = from.tilt + (to.tilt - from.tilt) * amount;
    const distance = from.distance + (to.distance - from.distance) * amount;
    target = [position[0] + Math.sin(heading) * Math.cos(tilt) * distance,
      position[1] + Math.cos(heading) * Math.cos(tilt) * distance,
      position[2] - Math.sin(tilt) * distance];
    fov += (next.fov - key.fov) * amount;
  }
  return { position, target, fov, index, state: structuredClone(key.state), caption: key.caption, act: key.act };
}

// A live presentation follows elapsed wall time, including slow rendering and
// awaited scenario changes. The editor retains its bounded incremental clock.
export function playbackDelta(elapsed, speed = 1, presentation = false) {
  return Math.max(0, presentation ? elapsed : Math.min(.1, elapsed)) * speed;
}
