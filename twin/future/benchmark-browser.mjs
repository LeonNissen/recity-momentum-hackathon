// Uses an isolated background target in Felix's shared DevTools Chrome, never an existing tab.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { chromium } from 'playwright-core';

const url = process.argv[2] || 'http://localhost:5362/future.html';
const output = resolve(process.argv[3] || '../runs/browser-weight/benchmark.json');
const browser = await chromium.connectOverCDP('http://localhost:9333');
const root = await browser.newBrowserCDPSession();
const context = browser.contexts()[0];
const opened = context.waitForEvent('page');
await root.send('Target.createTarget', { url: 'about:blank', background: true });
const page = await opened;
try {
  await page.setViewportSize({ width: 1440, height: 900 });
  page.setDefaultTimeout(240000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', message => { if (message.type() === 'error') console.error(message.text()); });
  page.on('requestfailed', request => console.error('Request failed', request.url(), request.failure()));
  const cdp = await context.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  const mbps = Number(process.argv[4] || 0);
  if (mbps) await cdp.send('Network.emulateNetworkConditions', {
    offline: false, latency: 20, downloadThroughput: mbps * 1e6 / 8, uploadThroughput: mbps * 1e6 / 8,
  });
  const requests = new Map(), finished = [];
  let epochOffset;
  cdp.on('Network.requestWillBeSent', e => {
    requests.set(e.requestId, e.request.url);
    epochOffset ??= e.wallTime - e.timestamp;
  });
  cdp.on('Network.loadingFinished', e => finished.push({
    url: requests.get(e.requestId), bytes: e.encodedDataLength, endedEpochMs: (e.timestamp + epochOffset) * 1000,
  }));
  await page.addInitScript(() => {
    window.browserBench = { firstFrameMs: null, draws: 0, renderedFrames: 0 };
    const observer = new MutationObserver(() => {
      if (document.documentElement.classList.contains('ready') && !window.browserBench.firstFrameMs) {
        requestAnimationFrame(() => { window.browserBench.firstFrameMs ??= performance.now(); });
      }
    });
    observer.observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    for (const type of [WebGLRenderingContext, WebGL2RenderingContext]) {
      for (const key of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) {
        if (!type.prototype[key]) continue;
        const original = type.prototype[key];
        type.prototype[key] = function (...args) { window.browserBench.draws++; return original.apply(this, args); };
      }
    }
  });
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  await page.locator('html.ready, html.unavailable').waitFor();
  assert.equal(await page.locator('html.unavailable').count(), 0, 'City failed: ' + JSON.stringify(errors));
  await page.waitForFunction(() => window.browserBench.firstFrameMs !== null);
  const firstFrame = await page.evaluate(() => window.browserBench.firstFrameMs);
  const origin = await page.evaluate(() => performance.timeOrigin);
  if (await page.evaluate(() => Boolean(window.seattleStream))) {
    await page.waitForFunction(() => window.seattleStream.coarseComplete || window.seattleStream.error);
    assert.equal(await page.evaluate(() => window.seattleStream.error), undefined);
    await page.waitForFunction(() => window.seattleStream.nearComplete);
  }
  const full = await page.evaluate(() => ({
    seconds: (window.seattleStream?.coarseCompleteMs ?? window.browserBench.firstFrameMs) / 1000,
    stream: window.seattleStream && JSON.parse(JSON.stringify(window.seattleStream)),
  }));
  const at = ms => finished.filter(r => r.endedEpochMs <= origin + ms).reduce((n,r) => n+r.bytes, 0);
  const firstBytes = at(firstFrame), fullBytes = at(full.seconds * 1000);
  const nearDetailBytes = finished.reduce((n,r) => n+r.bytes, 0);
  await mkdir(dirname(output), { recursive: true });
  await page.screenshot({ path: output.replace(/\.json$/, '-skyline.png') });
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'New homes', exact: true }).click();
  if (full.stream) await page.waitForFunction(() => window.seattleStream.nearComplete);
  await page.screenshot({ path: output.replace(/\.json$/, '-housing.png') });
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'Skyline', exact: true }).click();
  if (full.stream) await page.waitForFunction(() => window.seattleStream.nearComplete);
  // Synthetic pointer moves on animation frames keep the input rate independent of Node/CDP round trips.
  await page.keyboard.down('Control');
  const headingBefore = await page.locator('#north').getAttribute('title');
  if (process.env.BROWSER_PROFILE) {
    await cdp.send('Profiler.enable');
    await cdp.send('Profiler.start');
  }
  await page.mouse.move(850, 470);
  await page.mouse.down();
  const orbit = await page.evaluate(() => new Promise(resolve => {
    const canvas = document.querySelector('canvas');
    let start, previous, lastDraws = window.browserBench.draws, rendered = 0;
    const intervals = [];
    function step(now) {
      start ??= now;
      if (previous && window.browserBench.draws !== lastDraws) { rendered++; intervals.push(now - previous); }
      previous = now;
      lastDraws = window.browserBench.draws;
      canvas.dispatchEvent(new PointerEvent('pointermove', {
        pointerId: 1, pointerType: 'mouse', isPrimary: true, buttons: 1,
        clientX: 850 + 220 * Math.sin((now - start) / 2600), clientY: 470,
        ctrlKey: true, bubbles: true,
      }));
      if (now - start < 6000) requestAnimationFrame(step);
      else resolve({ renderedFrames: rendered, seconds: (now - start) / 1000,
        fps: rendered * 1000 / (now - start), p95FrameMs: intervals.sort((a,b) => a-b)[Math.floor(intervals.length * .95)] });
    }
    requestAnimationFrame(step);
  }));
  await page.mouse.up();
  await page.keyboard.up('Control');
  const headingAfter = await page.locator('#north').getAttribute('title');
  assert.notEqual(headingBefore, headingAfter, 'Orbit must actually change the heading');
  if (process.env.BROWSER_PROFILE) {
    const { profile } = await cdp.send('Profiler.stop');
    await writeFile(output.replace(/\.json$/, '.cpuprofile'), JSON.stringify(profile));
  }
  const functionalChecks = [];
  if (process.argv.includes('--verify')) {
    await page.getByRole('button', { name: 'Whole city', exact: true }).click();
    if (full.stream) assert((await page.evaluate(() => window.seattleStream.detailResident)) <= 12);
    functionalChecks.push('detail residency');
    await page.getByRole('button', { name: 'Today', exact: true }).click();
    await page.locator('#today[aria-pressed=true]').waitFor();
    if (full.stream) {
      await page.waitForFunction(() => window.seattleTodayStream.coarseComplete || window.seattleTodayStream.error);
      assert.equal(await page.evaluate(() => window.seattleTodayStream.error), undefined);
    }
    functionalChecks.push('Today streamed coverage');
    await page.getByRole('button', { name: 'Proposed', exact: true }).click();
    await page.locator('#plan[aria-pressed=true]').waitFor();
    functionalChecks.push('return to Proposed');
    await page.getByRole('button', { name: 'Show population change' }).click();
    assert(await page.locator('#legend').isVisible());
    functionalChecks.push('population overlay');
    const photos = page.locator('#photoToggle input');
    await photos.uncheck();
    await photos.check();
    functionalChecks.push('imagery toggle');
    await page.locator('#views-toggle').click();
    await page.getByRole('button', { name: 'New homes', exact: true }).click();
    assert.match(await page.locator('#cell').innerText(), /Residents/);
    functionalChecks.push('cell inspection');
    await page.reload();
    await page.locator('html.ready').waitFor();
    functionalChecks.push('reload');
  }
  const report = { url, browser: browser.version(), viewport: [1440, 900], cache: 'disabled', mbps: mbps || 'loopback',
    firstFrameSeconds: firstFrame / 1000, firstFrameTransferredBytes: firstBytes,
    fullCitySeconds: full.seconds, fullCityTransferredBytes: fullBytes,
    nearbyDetailSeconds: full.stream?.nearCompleteMs / 1000 || full.seconds,
    nearbyDetailTransferredBytes: nearDetailBytes, orbit, stream: full.stream,
    functionalChecks, errors, requests: finished.filter(r => /\/data\/seattle\//.test(r.url)) };
  assert.deepEqual(errors, []);
  assert(orbit.renderedFrames > 10, 'Orbit did not render enough frames to measure');
  await writeFile(output, JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ ...report, requests: report.requests.length }));
} finally {
  await page.close();
  await browser.close(); // Disconnects this CDP client; leaves Chrome and every other tab running.
}
