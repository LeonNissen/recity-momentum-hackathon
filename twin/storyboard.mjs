// Writes the film shots of one city from its toolkit grids, and renders them when asked.
//
//   node storyboard.mjs --city seattle --path [--seconds 60] [--style compact_sponge] [--render]
//   node storyboard.mjs --city kochi [--hazards 2] [--only flood_coast,landslide] [--seconds 6] [--fps 30] [--render] [--out <folder>]
//
// The city is a parameter: any city in twin/public/data/cities.json works, none is preferred.
// Camera targets come from the data (where most residents of a hazard zone live), not from a
// hand-picked place, so a new city gets a first film without anyone knowing it.
// Output: runs/film/<time>-<city>/ with shots/*.json, and with --render one clip per shot,
// film.mp4 (the clips in order) and sheet.jpg (one row of frames per shot, to check at a glance).

import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { scalePath } from './src/film.js';
import { REVEALS } from './src/hazardfilm.js';
import { buildShots, coreBox, densest, filmHazards } from './src/storyboard.js';

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const flag = (name, fallback) => {
  const at = args.indexOf(`--${name}`);
  return at === -1 ? fallback : args[at + 1];
};
const data = join(here, 'public', 'data');
const { cities } = JSON.parse(readFileSync(join(data, 'cities.json'), 'utf8'));
const cityId = flag('city');
const city = cities.find((c) => c.id === cityId);
if (!city) {
  console.error(`usage: node storyboard.mjs --city <id> [--hazards 2] [--seconds 6] [--fps 30] [--render]\ncities on disk: ${cities.map((c) => c.id).join(', ')}`);
  process.exit(2);
}

const bandOf = (name) => city.bands.find((band) => band.name === name);
const load = (band) => {
  const bytes = readFileSync(join(data, band.file));
  return new Float32Array(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
};

const popBand = bandOf('population');
const pop = load(popBand);
const places = {
  core: coreBox(popBand, pop),
  centre: densest(popBand, pop, 15).centre,
  hazards: [],
};
const only = flag('only') ? flag('only').split(',') : null;
for (const hazard of filmHazards(city, only)) {
  const zoneBand = bandOf(REVEALS[hazard.id].zone || `${hazard.id}:in_zone`) || bandOf(hazard.id);
  const zone = load(zoneBand);
  // Residents of each cell that live in the zone; the same product the receipt check sums up.
  const weight = pop.map((people, i) => (Number.isFinite(people) && zone[i] > 0 ? people * Math.min(1, zone[i]) : 0));
  const spot = densest(zoneBand, weight, 11);
  if (spot) places.hazards.push({ ...hazard, spot: spot.centre, residents_in_block: Math.round(spot.sum) });
}

const options = {
  seconds: Number(flag('seconds', 6)),
  fps: Number(flag('fps', 30)),
  hazards: Number(flag('hazards', 2)),
};
// --path: the city's recorded camera path (shots/<city>-path.json, the explorer's Fly-through) instead of
// the shots written from the grids. --seconds gives it another length, --style <id> the design its plan stops show.
let shots = buildShots(city, places, options);
if (args.includes('--path')) {
  const file = join(here, 'shots', `${city.id}-path.json`);
  if (!existsSync(file)) {
    console.error(`no recorded path for ${city.id}: ${file}`);
    process.exit(2);
  }
  let path = JSON.parse(readFileSync(file, 'utf8'));
  if (flag('seconds')) path = scalePath(path, options.seconds);
  path = { ...path, name: 'path', fps: options.fps, show: { ...path.show, ...(flag('style') ? { style: flag('style') } : {}) } };
  shots = [path];
}
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace('T', '-').slice(0, 15);
const out = resolve(flag('out', join(here, '..', 'runs', 'film', `${stamp}-${city.id}`)));
mkdirSync(join(out, 'shots'), { recursive: true });
for (const shot of shots) writeFileSync(join(out, 'shots', `${shot.name}.json`), `${JSON.stringify(shot, null, 2)}\n`);
console.log(`${city.name}: ${shots.length} shots, ${shots.reduce((sum, shot) => sum + shot.seconds, 0)} s, in ${out}`);
for (const hazard of places.hazards) console.log(`  ${hazard.id}: ${Math.round(hazard.residents).toLocaleString('en-US')} residents in the zone (check_city), camera at ${hazard.spot.map((v) => v.toFixed(4)).join(', ')}`);

if (!args.includes('--render')) process.exit(0);

const clips = [];
const report = [];
for (const shot of shots) {
  const folder = join(out, shot.name);
  const run = spawnSync('node', [join(here, 'render.mjs'), join(out, 'shots', `${shot.name}.json`), '--out', folder], { stdio: ['ignore', 'ignore', 'inherit'] });
  if (run.status !== 0) {
    console.error(`render of ${shot.name} ended with status ${run.status}`);
    process.exit(1);
  }
  const result = JSON.parse(readFileSync(join(folder, 'render.json'), 'utf8'));
  report.push({ shot: shot.name, frames: result.frames, incomplete: result.incomplete_frames.length, frames_s: result.frames_s, encode_s: result.encode_s, s_per_film_second: result.s_per_film_second, clip_bytes: result.clip_bytes });
  clips.push(result.clip);
  console.log(`  ${shot.name}: ${result.frames} frames, ${result.incomplete_frames.length} incomplete, ${result.s_per_film_second} s per second of film`);
}
const ffmpeg = (list) => spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...list], { stdio: 'inherit' }).status === 0;
writeFileSync(join(out, 'clips.txt'), clips.map((clip) => `file '${clip}'\n`).join(''));
const film = join(out, 'film.mp4');
if (!ffmpeg(['-f', 'concat', '-safe', '0', '-i', join(out, 'clips.txt'), '-c', 'copy', '-movflags', '+faststart', film])) process.exit(1);
// The sheet: six frames per shot, evenly spread, one shot per row.
const every = Math.max(1, Math.floor((shots[0].seconds * shots[0].fps) / 6));
const sheet = join(out, 'sheet.jpg');
ffmpeg(['-i', film, '-vf', `select='not(mod(n\\,${every}))',scale=640:-1,tile=6x${shots.length}`, '-frames:v', '1', '-q:v', '3', sheet]);
writeFileSync(join(out, 'film.json'), `${JSON.stringify({ city: city.id, shots: report, film, sheet }, null, 2)}\n`);
console.log(`film: ${film}\nsheet: ${sheet}`);
