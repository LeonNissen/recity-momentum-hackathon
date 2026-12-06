// Real Chrome integration run; default plays both paths at their authored speed.
// Connects to Felix's separate DevTools profile, owns one background tab only.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';

const base = process.argv[2] || 'http://127.0.0.1:5287';
const out = process.argv[3] || '../runs/flythrough-review';
const playbackSpeed = Number(process.argv[4] || 1);
await mkdir(out, { recursive: true });
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333');
const cdp = await browser.newBrowserCDPSession();
const url = base + '/future.html?path=seattle-pitch-2080&autoplay=0';
const { targetId } = await cdp.send('Target.createTarget', { url, background: true });
let page;
try {
  const context = browser.contexts()[0];
  for (let i = 0; i < 50 && !page; i++) {
    page = context.pages().find((p) => p.url() === url);
    if (!page) await new Promise((done) => setTimeout(done, 100));
  }
  assert(page, 'owned background page exists');
  await page.setViewportSize({ width: 1600, height: 1000 });
  page.setDefaultTimeout(180000);
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('console', (message) => { if (message.type() === 'error') console.error('BROWSER', message.text()); });
  await page.waitForFunction(() => Boolean(window.twinFlythrough));
  const originalStorage = await page.evaluate(() => localStorage.getItem('twin-camera-paths-v1'));
  console.log('Viewer ready');
  const call = (method, argument) => page.evaluate(([method, argument]) => window.twinFlythrough[method](argument), [method, argument]);
  const snapshot = () => page.evaluate(() => window.twinFlythrough.snapshot());

  // Browser authoring, validation, reordering and import/export round-trip.
  const initial = await call('getPath');
  await call('fresh');
  await page.locator('canvas').focus();
  await page.keyboard.press('k');
  assert.equal((await call('getPath')).keyframes.length, 2);
  await page.getByTitle('Move keyframe earlier', { exact: true }).click();
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  assert.equal((await call('getPath')).keyframes.length, 1);
  await page.locator('#fly-name').fill('Browser round trip');
  await page.getByRole('button', { name: 'Save draft', exact: true }).click();
  assert.match(await page.locator('#fly-message').textContent(), /Draft saved/);
  // Turn off the native save picker for the download fallback test only.
  await page.evaluate(() => { window.showSaveFilePicker = undefined; });
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Export / save file', exact: true }).click();
  const download = await downloadPromise;
  const imported = out + '/browser-round-trip.json';
  await download.saveAs(imported);
  await page.locator('input[type=file]').setInputFiles(imported);
  assert.equal((await call('getPath')).name, 'Browser round trip');
  await page.locator('#fly-name').focus();
  await page.keyboard.press('h');
  assert.equal(await page.locator('body').evaluate((el) => el.classList.contains('clean')), false, 'typing h never hides viewer');
  await page.locator('canvas').focus();
  await page.keyboard.press('f');
  assert.equal(await page.locator('#fly-panel').isVisible(), false);
  await page.keyboard.press('f');
  assert.equal(await page.locator('#fly-panel').isVisible(), true);
  console.log('Authoring and download/import verified');

  // Play real wall-clock time, with per-frame telemetry and visual beat captures.
  const report = { errors, authoring: true, paths: [] };
  for (const name of ['seattle-pitch-2080', 'seattle-film-2080']) {
    await call('choose', name);
    await call('speed', playbackSpeed);
    await page.locator('canvas').focus();
    await page.evaluate(() => {
      window.flySamples = [];
      window.flySampling = true;
      const collect = () => {
        const s = window.twinFlythrough.snapshot();
        window.flySamples.push({ ...s, wall: performance.now(), caption: document.getElementById('fly-caption').textContent });
        if (window.flySampling) requestAnimationFrame(collect);
      };
      requestAnimationFrame(collect);
    });
    const began = Date.now(), seen = new Set();
    await call('play');
    let state;
    do {
      await page.waitForTimeout(1000);
      state = await snapshot();
      const beat = await page.locator('#fly-panel').getAttribute('data-index');
      if (!seen.has(beat)) {
        seen.add(beat);
        await page.screenshot({ path: `${out}/${name}-${String(beat).padStart(2, '0')}.jpg`, quality: 87 });
        console.log(name, 'beat', beat, 'time', state.time.toFixed(2));
      }
      assert(Date.now() - began < (state.duration + 180) * 1000, 'real playback completes without hanging');
    } while (state.playing || state.pending);
    assert.equal(state.time, state.duration);
    assert.equal(state.state.simulation.id, 'physical_river');
    assert.equal(state.state.simulation.time, 1);
    assert.match(await page.locator('#flythrough-simulation-status').textContent(), /500-year comparison target.*own hydraulic model/);
    const samples = await page.evaluate(() => { window.flySampling = false; return window.flySamples; });
    assert(samples.length > state.duration * 4, 'enough real animation frames to inspect motion');
    assert(samples.every((s) => s.position.every(Number.isFinite) && s.target.every(Number.isFinite) && s.position[2] >= 3));
    const continuous = samples.slice(1).filter((s, i) => s.time > samples[i].time);
    const maxStep = Math.max(...continuous.map((s) => {
      const i = samples.indexOf(s), prev = samples[i - 1];
      return Math.hypot(...s.position.map((n, axis) => n - prev.position[axis]));
    }));
    report.paths.push({ name, seconds: state.duration, wallSeconds: (Date.now() - began) / 1000, frames: samples.length, maxStepMetres: maxStep, screenshots: seen.size, final: state });
    await writeFile(`${out}/${name}-samples.json`, JSON.stringify(samples));
    console.log(name, 'complete', samples.length, 'frames', 'max step', maxStep.toFixed(2));
  }
  // Presentation stops exactly at the next keyframe, then waits for the speaker.
  await call('choose', 'seattle-film-2080');
  await call('speed', 4);
  await call('nextBeat');
  await page.waitForFunction(() => !window.twinFlythrough.snapshot().playing);
  const beat = await snapshot();
  assert(beat.time > 0 && beat.time < beat.duration);
  await page.waitForTimeout(300);
  assert.equal((await snapshot()).time, beat.time);
  await call('presentation', false);
  await call('scrub', 25);
  const scrub = await snapshot();
  assert.equal(scrub.time, 25);
  await page.keyboard.press('Space');
  await page.waitForTimeout(400);
  await page.keyboard.press('Space');
  assert.equal((await snapshot()).playing, false);
  await page.keyboard.press('h');
  await page.keyboard.press('f');
  await page.screenshot({ path: out + '/clean-recording.jpg', quality: 90 });

  // Loop return keeps a resumable clock; speed changes cannot rescale its past.
  const short = { version: 1, name: 'Loop regression', city: 'seattle', coordinates: 'local-enu', keyframes: [
    { name: 'A', position: [950, -5650, 1540], target: [1270, -5380, 12], duration: .4, hold: .2 },
    { name: 'B', position: [1150, -5650, 1540], target: [1470, -5380, 12], duration: 0, hold: .2 },
  ] };
  await page.evaluate((raw) => window.twinFlythrough.import(new File([JSON.stringify(raw)], 'loop.json')), short);
  await call('presentation', false); await call('speed', 1); await call('loop', true); await call('play');
  await page.waitForFunction(() => window.twinFlythrough.snapshot().returning && window.twinFlythrough.snapshot().returnTime > .3);
  await call('pause');
  const held = await snapshot();
  await page.waitForTimeout(150);
  assert.deepEqual((await snapshot()).position, held.position);
  await call('speed', 2); await call('play');
  await page.waitForTimeout(150);
  const resumed = await snapshot();
  assert(resumed.returning && resumed.returnTime > held.returnTime && resumed.returnTime < held.returnTime + .8);
  await page.waitForFunction(() => !window.twinFlythrough.snapshot().returning && window.twinFlythrough.snapshot().time < .8);
  await call('pause'); await call('loop', false);
  await call('from', 0);
  await call('from', 1);
  assert.equal((await snapshot()).playing, true, 'Play here while playing starts the selected frame');
  await call('pause');
  const unchanged = await call('getPath');
  await assert.rejects(page.evaluate((raw) => window.twinFlythrough.import(new File([JSON.stringify({ ...raw, city: 'kochi' })], 'wrong-city.json')), short), /belongs to kochi/);
  assert.deepEqual(await call('getPath'), unchanged, 'wrong-city import leaves editor intact');
  await page.evaluate(() => localStorage.setItem('twin-camera-paths-v1', 'null'));
  await page.reload();
  await page.waitForFunction(() => Boolean(window.twinFlythrough));
  assert.equal((await call('getPath')).city, 'seattle', 'corrupt stored value cannot block the editor');
  await page.evaluate((value) => {
    if (value == null) localStorage.removeItem('twin-camera-paths-v1'); else localStorage.setItem('twin-camera-paths-v1', value);
  }, originalStorage);
  assert.deepEqual(errors, []);
  report.presentation = true;
  report.scrubPause = true;
  report.loopResume = true;
  report.invalidImportAndStorage = true;
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report.paths.map(({ name, seconds, frames, maxStepMetres }) => ({ name, seconds, frames, maxStepMetres }))));
} finally {
  if (page) await page.close();
  else await cdp.send('Target.closeTarget', { targetId });
  await cdp.detach();
  // Disconnect from the shared browser; never close it or another session's tab.
  await browser.close();
}
