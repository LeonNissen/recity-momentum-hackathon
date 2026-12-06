// Renders a shot of the data explorer to a video file, frame by frame.
//
//   node render.mjs shots/test-san-francisco.json [--out <folder>] [--fps 30] [--seconds 1] [--headed]
//
// It starts the app on its own port, opens it in film mode (?film) in the installed Chrome,
// sets the camera of each frame, waits until the map has drawn everything, takes a screenshot,
// and hands the frames to ffmpeg. A frame never depends on the clock, so a slow machine gives
// the same film, only later. Every run writes into a new folder; nothing is overwritten.

import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';
import { frameCount, frameState } from './src/film.js';

const here = dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const flag = (name) => {
  const at = args.indexOf(`--${name}`);
  return at === -1 ? undefined : args[at + 1];
};
const shotPath = args.find((arg, i) => !arg.startsWith('--') && !(args[i - 1] || '').match(/^--(out|fps|seconds)$/));
if (!shotPath) {
  console.error('usage: node render.mjs <shot.json> [--out <folder>] [--fps <n>] [--seconds <n>] [--headed]');
  process.exit(2);
}

const shot = JSON.parse(readFileSync(resolve(shotPath), 'utf8'));
if (flag('fps')) shot.fps = Number(flag('fps'));
if (flag('seconds')) shot.seconds = Number(flag('seconds'));
const frames = frameCount(shot);
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace('T', '-').slice(0, 15);
const name = shotPath.split('/').pop().replace(/\.json$/, '');
const out = resolve(flag('out') || join(here, '..', 'runs', 'render', `${stamp}-${name}`));
const frameDir = join(out, 'frames');
mkdirSync(frameDir, { recursive: true });

const seconds = (ms) => Number((ms / 1000).toFixed(2));
const clock = () => performance.now();
const began = clock();

// The app, from this checkout, on a port of its own (the explorer keeps 5273).
const server = await createServer({ root: here, logLevel: 'warn', server: { port: 5290, strictPort: false } });
await server.listen();
const url = `${server.resolvedUrls.local[0]}?film`;

// The installed Chrome, not a downloaded test browser: it draws with the Mac's graphics chip.
const browser = await chromium.launch({
  channel: 'chrome',
  headless: !args.includes('--headed'),
  args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--enable-gpu'],
});
const result = { shot: shotPath, city: shot.city, frames, fps: shot.fps, size: [shot.width, shot.height] };
let failed = null;
try {
  const context = await browser.newContext({ viewport: { width: shot.width, height: shot.height }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on('pageerror', (error) => console.error(`page error: ${error.message}`));
  await page.goto(url);
  await page.waitForFunction(() => window.explorer?.film, null, { timeout: 60000 });

  const setupBegan = clock();
  const setup = await page.evaluate(([s, first]) => window.explorer.film.setup(s, first), [shot, frameState(shot, 0)]);
  result.load_s = seconds(clock() - setupBegan);
  Object.assign(result, { renderer: setup.renderer, canvas: setup.canvas, buildings: setup.buildings, load_complete: setup.complete, hazard: setup.hazard ?? null });
  console.log(`loaded in ${result.load_s} s: ${setup.buildings} buildings, canvas ${setup.canvas.join('x')}, ${setup.renderer}`);

  const perFrame = [];
  const incomplete = [];
  const framesBegan = clock();
  for (let i = 0; i < frames; i += 1) {
    const frameBegan = clock();
    const drawn = await page.evaluate((frame) => window.explorer.film.frame(frame), frameState(shot, i));
    const drawnAt = clock();
    await page.screenshot({ path: join(frameDir, `f_${String(i).padStart(5, '0')}.png`), type: 'png' });
    perFrame.push({ draw_ms: Math.round(drawnAt - frameBegan), shot_ms: Math.round(clock() - drawnAt) });
    if (!drawn.complete) incomplete.push(i);
    if ((i + 1) % 30 === 0 || i === frames - 1) console.log(`frame ${i + 1} of ${frames}`);
  }
  result.frames_s = seconds(clock() - framesBegan);
  const sorted = (key) => perFrame.map((f) => f[key]).sort((a, b) => a - b);
  const median = (key) => sorted(key)[Math.floor(perFrame.length / 2)];
  Object.assign(result, {
    draw_ms_median: median('draw_ms'),
    draw_ms_worst: sorted('draw_ms').at(-1),
    screenshot_ms_median: median('shot_ms'),
    // Frames where the map gave up waiting: tiles or a layer may be missing in them.
    incomplete_frames: incomplete,
  });
} catch (error) {
  failed = error;
} finally {
  await browser.close();
  await server.close();
}
if (failed) {
  console.error(`render failed: ${failed.message}`);
  process.exit(1);
}

// H.264 in an MP4, the pixel format every player reads. -crf 16 is visually lossless for a master clip.
const clip = join(out, `${name}.mp4`);
const encodeBegan = clock();
const encode = spawnSync('ffmpeg', [
  '-hide_banner', '-loglevel', 'error', '-y',
  '-framerate', String(shot.fps), '-i', join(frameDir, 'f_%05d.png'),
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
  clip,
], { stdio: 'inherit' });
if (encode.status !== 0) {
  console.error('ffmpeg failed; the frames are in ' + frameDir);
  process.exit(1);
}
result.encode_s = seconds(clock() - encodeBegan);
result.total_s = seconds(clock() - began);
result.clip = clip;
result.clip_bytes = statSync(clip).size;
// What one second of film costs once the city is loaded: drawing, screenshots and encoding.
result.s_per_film_second = Number(((result.frames_s + result.encode_s) / shot.seconds).toFixed(2));
writeFileSync(join(out, 'render.json'), `${JSON.stringify(result, null, 2)}\n`);
console.log(JSON.stringify(result, null, 2));
if (result.incomplete_frames.length) {
  console.error(`INCOMPLETE: ${result.incomplete_frames.length} of ${frames} frames were captured before the map finished loading`);
  process.exit(3);
}
