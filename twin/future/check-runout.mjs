// Real background-tab integration check; no other page/profile is changed.
// node future/check-runout.mjs http://127.0.0.1:5297 /absolute/output/folder
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';

const base = process.argv[2] || 'http://127.0.0.1:5297';
const out = process.argv[3] || '../runs/runout-browser';
await mkdir(out, { recursive: true });
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333');
const cdp = await browser.newBrowserCDPSession();
let page, targetId;
const report = { localFailures: [], pageErrors: [], framesLoaded: 0, route: null };
try {
  const url = base + '/index.html?city=seattle';
  ({ targetId } = await cdp.send('Target.createTarget', { url, background: true }));
  for (let i = 0; i < 100 && !page; i++) {
    page = browser.contexts()[0].pages().find((candidate) => candidate.url() === url);
    if (!page) await new Promise((resolve) => setTimeout(resolve, 100));
  }
  assert(page, 'owned background tab created');
  page.setDefaultTimeout(180000);
  await page.setViewportSize({ width: 1440, height: 1000 });
  page.on('pageerror', (error) => report.pageErrors.push(error.message));
  page.on('response', (response) => {
    if (response.url().startsWith(base) && response.status() >= 400) report.localFailures.push({ url: response.url(), status: response.status() });
  });
  await page.waitForFunction(() => window.explorer?.state?.view === 'seattle');
  await page.locator('#sim-set').selectOption('runout');
  await page.waitForFunction(() => window.explorer.state.simLoaded?.images?.length > 0);
  report.framesLoaded = await page.evaluate(() => window.explorer.state.simLoaded.images.length);
  assert.equal(report.framesLoaded, 121);
  const scrub = async (value) => page.locator('#sim-time').evaluate((element, value) => {
    element.value = String(value);
    element.dispatchEvent(new Event('input', { bubbles: true }));
  }, value);
  await scrub(6);
  await page.waitForFunction(() => window.explorer.state.sim.time === 6);
  assert.match(await page.locator('#sim-clock').textContent(), /12 s/);
  await page.screenshot({ path: out + '/explorer-moving.png' });
  await scrub(120);
  await page.waitForFunction(() => window.explorer.state.sim.time === 120);
  assert.match(await page.locator('#sim-clock').textContent(), /240 s/);
  assert.match(await page.locator('#sim-control').textContent(), /own model/);
  await page.screenshot({ path: out + '/explorer-final.png' });
  await page.goto(base + '/future.html?path=seattle-landslide-runout&autoplay=0');
  await page.waitForFunction(() => Boolean(window.twinFlythrough));
  const model = await fetch(base + '/data/seattle/seattle-plan.json', { cache: 'no-store' }).then((response) => response.json());
  const shownSummary = await page.locator('#summary').textContent();
  assert(shownSummary.includes(model.summary.moved.toLocaleString('en-US')), 'viewer must show the freshly exported plan mover count');
  report.plan = { planId: model.planId, movers: model.summary.moved, shownSummary };
  const invoke = (method, argument) => page.evaluate(([method, argument]) => window.twinFlythrough[method](argument), [method, argument]);
  assert.match((await invoke('getPath')).name, /Pigeon Point/);
  await invoke('scrub', 1);
  await page.waitForFunction(() => document.getElementById('flythrough-simulation-status')?.textContent.includes('Landslide runout'));
  await page.screenshot({ path: out + '/future-moving.png' });
  await invoke('scrub', 0);
  const began = Date.now();
  await invoke('play');
  await page.waitForFunction(() => {
    const state = window.twinFlythrough.snapshot();
    return !state.playing && !state.pending && state.time === state.duration;
  });
  const final = await page.evaluate(() => window.twinFlythrough.snapshot());
  assert.equal(final.duration, 29);
  assert.equal(final.state.simulation.id, 'runout');
  assert.equal(final.state.simulation.time, 1);
  assert.equal(final.state.phase, 'plan');
  assert(Date.now() - began >= 27000, 'real playback must not finish suspiciously fast');
  assert.match(await page.locator('#flythrough-simulation-status').textContent(), /240 s/);
  assert.match(await page.locator('#flythrough-simulation-status').textContent(), /high sensitivity/);
  await page.screenshot({ path: out + '/future-final.png' });
  report.route = { seconds: final.duration, wallSeconds: (Date.now() - began) / 1000, final };
  assert.deepEqual(report.localFailures, []);
  assert.deepEqual(report.pageErrors, []);
  await writeFile(out + '/report.json', JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report));
} finally {
  if (page) await page.close();
  else if (targetId) await cdp.send('Target.closeTarget', { targetId });
  await cdp.detach();
  await browser.close(); // disconnect from CDP; never terminates the shared Chrome
}
