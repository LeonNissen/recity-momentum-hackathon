// Pure helpers for rendering film frames: the camera and the value of every track at a given frame.
// A shot is a JSON file (twin/shots/, or written by twin/storyboard.mjs); twin/render.mjs plays it frame by frame.

const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

const EASE = {
  linear: (t) => t,
  // Starts and ends at rest. For a shot that stands alone, not one cut out of a longer move.
  inout: (t) => t * t * (3 - 2 * t),
  // Starts moving, ends at rest: for a shot that is cut in from another moving shot.
  out: (t) => 1 - (1 - t) * (1 - t),
};

/** Frames in a shot: seconds times frames per second, at least one. */
export function frameCount(shot) {
  return Math.max(1, Math.round(shot.seconds * shot.fps));
}

/** Seconds into the shot at frame `index`. */
export function timeAt(shot, index) {
  return index / shot.fps;
}

/** Bearing b moved by whole turns to the one nearest to a, so a move never spins the long way round. */
function nearestBearing(a, b) {
  return a + ((((b - a) % 360) + 540) % 360) - 180;
}

/** Catmull-Rom through p1 and p2 with neighbours p0 and p3, at u in 0..1. Passes through every key. */
function catmullRom(p0, p1, p2, p3, u) {
  const u2 = u * u;
  const u3 = u2 * u;
  return 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (3 * p1 - p0 - 3 * p2 + p3) * u3);
}

/**
 * The camera keys of a shot, each with its time in seconds and its bearing unwrapped against the key before.
 * A key without `t` is spread evenly over the shot. `from` and `to` are a path of two keys.
 */
export function cameraKeys(shot) {
  const raw = shot.keys || [shot.from, shot.to || shot.from];
  if (!raw.length) throw new Error('a shot needs camera keys');
  const span = (frameCount(shot) - 1) / shot.fps;
  let bearing = raw[0].bearing;
  return raw.map((key, i) => {
    bearing = i === 0 ? key.bearing : nearestBearing(bearing, key.bearing);
    const t = key.t ?? (raw.length === 1 ? 0 : (span * i) / (raw.length - 1));
    return { t, center: key.center, zoom: key.zoom, pitch: key.pitch, bearing, name: key.name };
  });
}

/**
 * The camera at frame `index`: on a smooth curve through every key (two keys give a straight line).
 * `ease` bends time over the whole shot, so the path keeps its shape and only the speed changes.
 * Depends on the frame number only, never on the clock, so a re-render gives the same frames.
 */
export function cameraAt(shot, index) {
  const ease = EASE[shot.ease || 'linear'];
  if (!ease) throw new Error(`unknown ease: ${shot.ease}`);
  const keys = cameraKeys(shot);
  const frames = frameCount(shot) - 1;
  const progress = frames === 0 ? 0 : ease(clamp(index / frames, 0, 1));
  return cameraAtTime(shot, lerp(keys[0].t, keys.at(-1).t, progress), keys);
}

/** The camera at `time` seconds on the curve through the keys, without easing: the live fly-through's clock. */
export function cameraAtTime(shot, time, keys = cameraKeys(shot)) {
  let i = 0;
  while (i < keys.length - 2 && time > keys[i + 1].t) i += 1;
  const a = keys[i];
  const b = keys[Math.min(keys.length - 1, i + 1)];
  const before = keys[Math.max(0, i - 1)];
  const after = keys[Math.min(keys.length - 1, i + 2)];
  const u = b.t === a.t ? 0 : clamp((time - a.t) / (b.t - a.t), 0, 1);
  const along = (pick) => (keys.length <= 2 ? lerp(pick(a), pick(b), u) : catmullRom(pick(before), pick(a), pick(b), pick(after), u));
  return {
    center: [along((k) => k.center[0]), along((k) => k.center[1])],
    zoom: along((k) => k.zoom),
    // A curve through the keys can swing past them; the map takes a pitch of 0 to 75 only.
    pitch: clamp(along((k) => k.pitch), 0, 75),
    bearing: along((k) => k.bearing),
  };
}

/**
 * What a camera path has switched on at `time` seconds (#i97). A cue is `{ t, ...what }`: `plan`
 * ('today' or 'plan'), `sim` (a simulation of simview.js, or null) with its `step`, `side`,
 * `caseIndex`, `run` and `rate` (seconds of the simulation per second of the path). Later cues add to
 * earlier ones; a cue that names a simulation starts it fresh. The answer depends on the time only,
 * so a film frame and the live fly-through show the same thing.
 */
export function cueState(shot, time) {
  let out = { plan: 'today', sim: null, since: 0, rate: 0 };
  for (const { t, ...set } of shot.cues || []) {
    if (t > time) break;
    out = 'sim' in set ? { plan: out.plan, since: t, rate: 0, ...set } : { ...out, ...set };
  }
  return { ...out, simTime: out.sim && out.rate ? (time - out.since) * out.rate : 0 };
}

/** The name of the last named key the path has passed. */
export function stopAt(shot, time) {
  let name = '';
  for (const key of cameraKeys(shot)) if (key.t <= time && key.name) name = key.name;
  return name;
}

/** The same path in another length: every key and cue keeps its place, simulations run faster or slower. */
export function scalePath(shot, seconds) {
  const k = seconds / shot.seconds;
  return {
    ...shot,
    seconds,
    keys: shot.keys.map((key) => ({ ...key, t: key.t * k })),
    cues: (shot.cues || []).map((cue) => ({ ...cue, t: cue.t * k, ...(cue.rate ? { rate: cue.rate / k } : {}) })),
  };
}

/**
 * The value of a track at `time` seconds. A track is a list of [seconds, value] pairs; between two
 * pairs the value moves smoothly (at rest at both), before the first and after the last it holds.
 * A plain number is a track that never changes; no track gives `fallback`.
 */
export function trackAt(track, time, fallback = 0) {
  if (track === undefined || track === null) return fallback;
  if (typeof track === 'number') return track;
  if (!track.length) return fallback;
  if (time <= track[0][0]) return track[0][1];
  for (let i = 1; i < track.length; i += 1) {
    const [t1, v1] = track[i];
    if (time <= t1) {
      const [t0, v0] = track[i - 1];
      const u = t1 === t0 ? 1 : (time - t0) / (t1 - t0);
      return lerp(v0, v1, EASE.inout(u));
    }
  }
  return track.at(-1)[1];
}

/**
 * Everything the page needs to draw frame `index`: the camera, the time, and each track's value.
 * `hazard` is how far the hazard has come (0 nothing, 1 the toolkit's worst case), `scene` the
 * satellite picture's opacity, `hud` the opacity of the text block.
 */
export function frameState(shot, index) {
  const time = timeAt(shot, index);
  const tracks = shot.tracks || {};
  return {
    index,
    time,
    camera: cameraAt(shot, index),
    hazard: clamp(trackAt(tracks.hazard, time, shot.hazard ? 1 : 0), 0, 1),
    scene: clamp(trackAt(tracks.scene, time, 1), 0, 1),
    hud: clamp(trackAt(tracks.hud, time, 1), 0, 1),
    // A shot with `replay: { from, to }` plays the response agent's replay between two hours (#i44).
    replay: shot.replay ? lerp(shot.replay.from, shot.replay.to, frameCount(shot) > 1 ? index / (frameCount(shot) - 1) : 0) : null,
  };
}
