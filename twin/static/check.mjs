// Real Chrome, owned background tabs. Cold HTTP cache for every navigation.
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const base = (process.argv[2] || 'http://127.0.0.1:5487/twin-static/').replace(/\/?$/, '/');
const output = resolve(process.argv[3] || '../runs/static-browser');
const playbackSpeed = Number(process.argv[4] || 1);
await mkdir(output, { recursive: true });
const browser = await chromium.connectOverCDP('http://127.0.0.1:9333');
const root = await browser.newBrowserCDPSession();
const context = browser.contexts()[0];
const report = { base, date: new Date().toISOString(), browser: browser.version(),
  profile: 'local loopback, HTTP cache disabled each navigation, no bandwidth throttle, 1440×900',
  byteMethod: 'CDP encoded dataReceived chunks include in-flight bodies; loadingFinished reconciles completed-response totals/overhead',
  externalRequestsBlocked: process.env.STATIC_OFFLINE === '1', playbackSpeed, pages: [] };
let page;
try {
  const opened = context.waitForEvent('page');
  await root.send('Target.createTarget', { url: 'about:blank', background: true });
  page = await opened;
  await page.setViewportSize({ width: 1440, height: 900 });
  if (report.externalRequestsBlocked) await page.route('**/*', route =>
    new URL(route.request().url()).origin === new URL(base).origin ? route.continue() : route.abort());
  page.setDefaultTimeout(240000);
  const cdp = await context.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  let requests = new Map(), received = new Map(), timeline = [], finished = [], errors = [], failures = [], epoch;
  cdp.on('Network.requestWillBeSent', event => {
    requests.set(event.requestId, event.request.url); epoch ??= event.wallTime - event.timestamp;
  });
  const bytes = (event, amount) => {
    if (!requests.has(event.requestId)) return;
    received.set(event.requestId, (received.get(event.requestId) || 0) + amount);
    timeline.push({ url: requests.get(event.requestId), bytes: amount, epochMs: (event.timestamp + epoch) * 1000 });
  };
  cdp.on('Network.dataReceived', event => bytes(event, event.encodedDataLength));
  cdp.on('Network.loadingFinished', event => {
    if (!requests.has(event.requestId)) return;
    bytes(event, event.encodedDataLength - (received.get(event.requestId) || 0));
    finished.push({ url: requests.get(event.requestId), bytes: event.encodedDataLength,
      epochMs: (event.timestamp + epoch) * 1000 });
  });
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', response => { if (response.status() >= 400) failures.push({ url: response.url(), status: response.status() }); });
  await page.addInitScript(() => {
    window.staticFirstFrame = null;
    new MutationObserver(() => {
      if (document.documentElement.classList.contains('ready') && !window.staticFirstFrame) {
        requestAnimationFrame(() => { window.staticFirstFrame ??= performance.now(); });
      }
    }).observe(document, { attributes: true, subtree: true, attributeFilter: ['class'] });
  });
  async function visit(name, check) {
    requests = new Map(); received = new Map(); timeline = []; finished = []; errors = []; failures = []; epoch = undefined;
    const began = Date.now();
    const response = await page.goto(new URL(name, base).href, { waitUntil: 'domcontentloaded' });
    assert.equal(response.status(), 200);
    const navigationOrigin = await page.evaluate(() => performance.timeOrigin);
    const details = await check();
    const checkSeconds = (Date.now() - began) / 1000;
    // Observe late resource failures and force a real rendered screenshot.
    await page.waitForTimeout(800);
    await page.screenshot({ path: `${output}/${name.split('?')[0].replace('.html', '') || 'index'}.jpg`, quality: 80 });
    const localFailures = failures.filter(entry => new URL(entry.url).origin === new URL(base).origin);
    assert.deepEqual(localFailures, [], 'all local assets resolve under the deployment prefix');
    assert.deepEqual(errors, [], 'no uncaught browser errors');
    const entry = { page: name || 'index.html', checkSeconds,
      transferredBytes: timeline.reduce((n, r) => n + r.bytes, 0),
      localTransferredBytes: timeline.filter(r => r.url?.startsWith(new URL(base).origin)).reduce((n, r) => n + r.bytes, 0),
      ...(details.loadReadySeconds ? { loadReadyTransferredBytes: timeline.filter(r => r.epochMs <= navigationOrigin + details.loadReadySeconds * 1000).reduce((n, r) => n + r.bytes, 0) } : {}),
      requests: finished.length, errors, failures, ...details };
    report.pages.push(entry);
    await writeFile(`${output}/report.json`, JSON.stringify(report, null, 2));
    console.log(JSON.stringify(entry));
  }
  await visit('', async () => {
    await page.locator('#known a').first().waitFor();
    const loadReadySeconds = await page.evaluate(() => performance.now() / 1000);
    assert.equal(await page.locator('form button').count(), 0);
    return { loadReadySeconds, savedCityLinks: await page.locator('#known a').count(), serverActions: false };
  });
  await visit('satellite.html?city=seattle', async () => {
    await page.waitForFunction(() => ['rgb', 'prediction', 'reference'].every(id => document.getElementById(id).naturalWidth > 0));
    return { loadReadySeconds: await page.evaluate(() => performance.now() / 1000), imagesLoaded: 3 };
  });
  await visit('landuse.html', async () => {
    await page.locator('#examples img').first().waitFor();
    await page.waitForFunction(() => document.querySelector('#examples img').naturalWidth > 0);
    const loadReadySeconds = await page.evaluate(() => performance.now() / 1000);
    const expanded = await page.locator('#count').innerText();
    await page.selectOption('#experiment', 'v1');
    await page.waitForFunction(() => document.querySelector('#count').textContent.includes('300 of 300'));
    await page.waitForFunction(() => document.querySelector('#examples img')?.naturalWidth > 0);
    return { loadReadySeconds, expanded, initial: await page.locator('#count').innerText() };
  });
  await visit('ml.html', async () => {
    await page.locator('#content svg').first().waitFor();
    const loadReadySeconds = await page.evaluate(() => performance.now() / 1000);
    for (const id of ['extreme', 'energy', 'flood', 'damage', 'heat']) {
      await page.locator(`[data-tab=${id}]`).click();
      await page.locator('#content h2').waitFor();
      await page.waitForTimeout(250);
      if (await page.locator('#content img').count()) await page.waitForFunction(() => [...document.querySelectorAll('#content img')].filter(e => e.getBoundingClientRect().top < innerHeight).every(e => e.naturalWidth > 0));
    }
    return { loadReadySeconds, tabsOpened: 6 };
  });
  await visit('waterfront-2080.html', async () => {
    await page.waitForFunction(() => document.querySelector('[role=status]').hidden);
    return { loadReadySeconds: await page.evaluate(() => performance.now() / 1000), modelLoaded: true };
  });
  await visit('waterfront-landmark.html', async () => {
    await page.waitForFunction(() => Boolean(document.body.dataset.loaded));
    const loadReadySeconds = await page.evaluate(() => performance.now() / 1000);
    const choices = await page.locator('select option').count();
    const last = await page.locator('select option').last().getAttribute('value');
    await Promise.all([page.waitForNavigation(), page.selectOption('select', last)]);
    await page.waitForFunction(id => document.body.dataset.loaded === id, last);
    return { loadReadySeconds, landmarkChoices: choices, finalLandmarkLoaded: last };
  });
  await visit('explorer.html?city=seattle', async () => {
    await page.waitForFunction(() => window.explorer?.map.isStyleLoaded() && window.explorer.state.deckLayers?.length > 0);
    await page.waitForFunction(() => window.explorer.map.queryRenderedFeatures({ layers: ['tile-buildings'] }).length > 0);
    const loadReadySeconds = await page.evaluate(() => performance.now() / 1000);
    for (const id of ['flood_river', 'flood_coast', 'quake_pga', 'liquefaction', 'landslide', 'hot_days', 'wildfire']) {
      await page.locator(`button[data-layer=${id}]`).first().click();
      await page.waitForFunction(id => window.explorer.state.raster?.layer.id === id, id);
      await page.waitForTimeout(300);
    }
    for (const id of ['river', 'coast']) {
      await page.selectOption('#sim-set', id);
      await page.locator('[data-sim-step]').last().click();
      assert.equal(await page.locator('[data-sim-step].on').count(), 1);
    }
    await page.selectOption('#sim-set', 'wave');
    await page.waitForFunction(() => Boolean(window.explorer.state.simLoaded?.end));
    await page.locator('[data-sim-play]').click();
    await page.waitForFunction(() => window.explorer.state.sim.time > 0);
    const advancingTime = await page.evaluate(() => window.explorer.state.sim.time);
    await page.waitForFunction(() => !window.explorer.state.simPlaying);
    const final = await page.evaluate(() => ({ time: window.explorer.state.sim.time, end: window.explorer.state.simLoaded.end }));
    assert.equal(final.time, final.end);
    return { loadReadySeconds, worstCaseLayers: 7, floodSteps: 'last/worst river and coast', wavePlayback: { advancingTime, ...final },
      pmtilesLoaded: finished.some(r => r.url?.endsWith('.pmtiles')) };
  });
  await visit('future.html?path=seattle-pitch-2080&autoplay=0', async () => {
    await page.locator('html.ready').waitFor();
    await page.waitForFunction(() => window.staticFirstFrame !== null);
    const first = await page.evaluate(() => ({ ms: window.staticFirstFrame, origin: performance.timeOrigin }));
    const at = ms => timeline.filter(r => r.epochMs <= first.origin + ms).reduce((n, r) => n + r.bytes, 0);
    await page.waitForFunction(() => window.seattleStream?.coarseComplete && window.seattleStream?.nearComplete);
    const stream = await page.evaluate(() => ({ ...window.seattleStream }));
    const coarseBytes = at(stream.coarseCompleteMs);
    await page.screenshot({ path: `${output}/future-initial.jpg`, quality: 80 });
    await page.locator('#today').click();
    await page.waitForFunction(() => window.seattleTodayStream?.coarseComplete && window.seattleTodayStream?.nearComplete);
    await page.locator('#plan').click();
    const severityChecks = [];
    if (await page.locator('#severity-panel').count()) {
      assert(await page.locator('#severity-panel').isVisible(), 'hazard geometry and metadata included');
      for (const id of ['sea', 'river']) {
        await page.selectOption('#severity-hazard', id);
        await page.locator('#severity').fill('10');
        await page.locator('#severity').dispatchEvent('input');
        await page.waitForFunction(() => document.querySelector('[role=status]').hidden);
        const caption = await page.locator('#severity-caption').innerText();
        assert.match(caption, id === 'sea' ? /\+3\.52 m/ : /1 in 500 years/);
        severityChecks.push({ id, notch: 10, caption });
      }
      await page.selectOption('#severity-hazard', '');
    }
    const pitchBegan = Date.now();
    await page.evaluate(speed => { window.twinFlythrough.choose('seattle-pitch-2080'); window.twinFlythrough.speed(speed); window.twinFlythrough.play(); }, playbackSpeed);
    await page.waitForFunction(() => window.twinFlythrough.snapshot().time > 1);
    await page.waitForFunction(() => {
      const state = window.twinFlythrough.snapshot();
      return state.time === state.duration && !state.playing && !state.pending;
    }, null, { timeout: 420000 });
    const final = await page.evaluate(() => window.twinFlythrough.snapshot());
    assert.equal(final.state.simulation.id, 'river');
    assert.equal(final.state.simulation.time, 1);
    assert.match(await page.locator('#flythrough-simulation-status').innerText(), /1 in 500 years/);
    return { firstFrameSeconds: first.ms / 1000, firstFrameTransferredBytes: at(first.ms),
      overviewSeconds: stream.coarseCompleteMs / 1000, overviewTransferredBytes: coarseBytes,
      stream, todayStream: await page.evaluate(() => ({ ...window.seattleTodayStream })),
      severityChecks,
      pitch: { authoredSeconds: final.duration, completedAt: final.time, playbackSpeed, wallSeconds: (Date.now() - pitchBegan) / 1000, finalSimulation: final.state.simulation },
      monolithicDownloaded: finished.some(r => /seattle-(2080|today)-browser\.glb/.test(r.url)) };
  });
  errors = []; failures = [];
  const directURL = new URL('future.html?path=seattle-pitch-2080', base).href;
  await page.goto(directURL, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.twinFlythrough?.snapshot().time > 1);
  const direct = await page.evaluate(() => { const state = window.twinFlythrough.snapshot(); window.twinFlythrough.pause(); return state; });
  assert(direct.playing, 'the documented URL starts without an extra Play click');
  assert.deepEqual(errors, []);
  assert.deepEqual(failures.filter(r => new URL(r.url).origin === new URL(base).origin), []);
  report.directPathAutoplay = { url: directURL, time: direct.time, playing: direct.playing, errors, failures };
  await writeFile(`${output}/report.json`, JSON.stringify(report, null, 2));
  console.log('Documented direct pitch URL autoplays');
} finally {
  if (page) await page.close();
  await browser.close();
}
