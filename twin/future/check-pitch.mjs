// Unattended production/development smoke check. Own background DevTools tab;
// never alters another tab, browser profile settings or persistent path drafts.
// node future/check-pitch.mjs http://127.0.0.1:5294 /absolute/runs/flythrough/run
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';
import { capturePitchActs } from './pitch-captures.mjs';

const base = process.argv[2] || 'http://127.0.0.1:5294';
const out = process.argv[3] || '../runs/flythrough/three-act';
await mkdir(out, { recursive: true });
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333');
const cdp = await browser.newBrowserCDPSession();
const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank', background: true });
let page;
try {
  for (let i = 0; i < 50 && !page; i++) {
    for (const candidate of browser.contexts()[0].pages()) {
      const session = await candidate.context().newCDPSession(candidate);
      const info = await session.send('Target.getTargetInfo'); await session.detach();
      if (info.targetInfo.targetId === targetId) page = candidate;
    }
    if (!page) await new Promise((done) => setTimeout(done, 100));
  }
  assert(page, 'owned background tab exists');
  await page.setViewportSize({ width: 1600, height: 1000 });
  const errors = [], failures = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('response', (response) => { if (response.status() >= 400) failures.push([response.url(), response.status()]); });
  const url = base + '/future.html?path=seattle-pitch-2080&presentation=1';
  const navigationStart = Date.now();
  await page.goto(url);
  await page.waitForFunction(() => window.twinFlythrough?.snapshot().playing, null, { timeout: 180000 });
  const loadSeconds = (Date.now() - navigationStart) / 1000;
  const snapshots = [], seen = new Set();
  let state;
  do {
    state = await page.evaluate(() => window.twinFlythrough.snapshot());
    snapshots.push({ time: state.time, wall: state.playbackWallSeconds, act: state.pitch.act, playing: state.playing });
    if (!seen.has(state.pitch.act)) {
      seen.add(state.pitch.act);
      await page.screenshot({ path: `${out}/act-${state.pitch.act}.png` });
      console.log('Captured act', state.pitch.act, 'at', state.time.toFixed(2));
    }
    assert(state.playbackWallSeconds < 180, 'presentation finishes below 180 measured wall seconds');
    assert(Date.now() - navigationStart < 360000, 'including cold load, playback cannot hang');
    if (state.playing || state.pending) await page.waitForTimeout(750);
  } while (state.playing || state.pending);
  assert.equal(state.time, 174); assert.equal(state.presentation, true); assert.equal(state.speakerPaced, false);
  assert.deepEqual([...seen], [1, 2, 3]);
  assert.deepEqual(state.pitch.zones.sort(), ['flood_coast', 'flood_river', 'landslide', 'liquefaction', 'wildfire']);
  assert(['river', 'physical_river'].includes(state.state.simulation.id)); assert.equal(state.state.simulation.time, 1);
  const simulationStatus = await page.locator('#flythrough-simulation-status').innerText();
  assert.match(simulationStatus, /500/); assert.doesNotMatch(simulationStatus, /unavailable|loading/i);
  assert(state.pitch.lights.count > 0, state.pitch.lights.error);
  assert(Math.abs(state.pitch.lights.total - state.pitch.lights.paired) < 2);
  assert.equal(await page.locator('#fly-panel').isVisible(), false);
  const scoreboard = await page.locator('#fly-scoreboard').innerText();
  const cells = await page.locator('#fly-scoreboard td').evaluateAll((nodes) => nodes.map((n) => ({ text: n.textContent, receipts: n.dataset.receipts })));
  assert.equal(cells.length, 10); assert(cells.every((c) => c.receipts.split(',').length === 2));
  await page.screenshot({ path: out + '/final.png' });
  const representativeScreenshots = await capturePitchActs(page, out);
  // Independent pause/scrub regression: manual checks happen AFTER measured run.
  await page.evaluate(async () => { await window.twinFlythrough.scrub(60); });
  const held = await page.evaluate(() => window.twinFlythrough.snapshot());
  assert.equal(held.time, 60); assert.equal(held.pitch.lights.visible, true);
  await page.screenshot({ path: out + '/move-detail.png' });
  await page.evaluate(() => window.twinFlythrough.scrub(89));
  assert.equal((await page.evaluate(() => window.twinFlythrough.snapshot())).pitch.lights.progress, 1, 'lights reach receivers before they disappear');
  assert.deepEqual(errors, []); assert.deepEqual(failures, []);
  const report = { url, browser: browser.version(), viewport: [1600, 1000], playbackSpeed: 1, loadSeconds, measuredWallSeconds: state.playbackWallSeconds, duration: state.duration,
    screenshots: [...seen].map((act) => `act-${act}.png`), representativeScreenshots, scoreboard, cells, simulationStatus, final: state, snapshots, errors, failures };
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ loadSeconds, measuredWallSeconds: state.playbackWallSeconds, final: state.time, acts: [...seen], errors, failures }));
} finally {
  if (page) await page.close(); else await cdp.send('Target.closeTarget', { targetId });
  await cdp.detach(); await browser.close();
}
