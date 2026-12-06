// Verify native /future.html mouse picking, direct links, projector layout and paused clean mode (#i211).
// node twin/check-why-3d.mjs http://127.0.0.1:5286 /absolute/runs/why-3d
import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';
import { evidenceIndex, format } from './src/plan-explanation.js';
import { WHY_STOPS } from './future/why-content.js';

const base = process.argv[2] || 'http://127.0.0.1:5286', output = resolve(process.argv[3] || 'runs/why-3d');
await mkdir(output, {recursive: true});
const data = JSON.parse(await readFile(new URL('../data/plan-explanations/seattle.json', import.meta.url)));
const index = evidenceIndex(data);
const browser = await chromium.launch({channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist']});
const report = {base, browser: browser.version(), errors: [], clicks: [], screenshots: [], glbs: []};
const page = await browser.newPage({viewport: {width: 1920, height: 1080}, deviceScaleFactor: 1});
page.setDefaultTimeout(120000);
page.on('pageerror', error => report.errors.push(error.message));
page.on('response', response => { if (/\.glb(?:\?|$)/.test(response.url())) report.glbs.push({url: response.url(), status: response.status()}); });
try {
  for (const [name, stop] of Object.entries(WHY_STOPS)) {
    console.log('Opening native stop', name);
    await page.goto(`${base}/future.html?why=${name}&clean=1`);
    await page.waitForFunction(id => window.twinWhy?.snapshot().id === id && document.querySelector('#future-why')?.dataset.cell === id, stop.cell);
    await page.waitForFunction(() => !window.seattleStream || (window.seattleStream.nearComplete && !document.querySelector('canvas').hasAttribute('data-detail-pending')));
    const snap = await page.evaluate(() => window.twinWhy.snapshot());
    assert.equal(await page.locator('#future-why .fw-sources').getAttribute('open'), null);
    await page.getByRole('button', {name: 'Close why panel'}).click();
    console.log('Clicking actual model', name, snap.point);
    const clickStart = Date.now();
    await page.mouse.click(snap.point.x, snap.point.y);
    console.log('Pointer click returned', await page.evaluate(() => window.twinWhy.snapshot()));
    await page.waitForFunction(() => window.twinWhy.snapshot().visible && document.querySelector('#future-why [data-why-today]'), null, {timeout: 12000});
    const actual = await page.locator('#future-why').getAttribute('data-cell');
    const cell = index.get(actual);
    assert.equal(actual, stop.cell, 'The real mesh raycast should select the bookmarked cell');
    assert.equal(await page.locator('#future-why [data-why-today]').innerText(), format(cell.today));
    assert.equal(await page.locator('#future-why [data-why-after]').innerText(), format(cell.after));
    assert.equal(await page.locator('#future-why .fw-hazard').count(), 5);
    assert.equal(await page.locator('body').evaluate(el => el.classList.contains('clean')), true);
    assert.equal(await page.locator('#future-why').isVisible(), true);
    const sizes = await page.locator('#future-why').evaluate(el => ({
      headline: parseFloat(getComputedStyle(el.querySelector('h2')).fontSize),
      count: parseFloat(getComputedStyle(el.querySelector('strong')).fontSize),
      reason: parseFloat(getComputedStyle(el.querySelector('.fw-reason')).fontSize),
      movesVisible: el.querySelector('.fw-moves').getBoundingClientRect().bottom <= innerHeight,
    }));
    assert(sizes.headline >= 34 && sizes.count >= 52 && sizes.reason >= 20);
    assert(sizes.movesVisible, 'Move destinations must fit on the initial projector view');
    const screenshot = resolve(output, name + '.png');
    await page.screenshot({path: screenshot});
    report.screenshots.push(screenshot);
    report.clicks.push({name, expected: stop.cell, actual, pointer: snap.point, today: cell.today, after: cell.after, sizes, clickAndScreenshotMs: Date.now() - clickStart});
    await page.locator('#future-why summary').click();
    assert.match(await page.locator('#future-why').innerText(), /population_today \/ population_plan/);
    await page.locator('#future-why summary').click();
  }
  report.switches = [];
  for (const name of ['landslide', 'receiving', 'heritage']) {
    const start = Date.now();
    await page.locator(`[data-why-stop="${name}"]`).click();
    await page.waitForFunction(id => document.querySelector('#future-why')?.dataset.cell === id && window.twinWhy.snapshot().id === id, WHY_STOPS[name].cell);
    report.switches.push({name, milliseconds: Date.now() - start});
  }
  report.presentations = [];
  for (const [path, screenshot] of [['seattle-pitch-2080', 'paused-presentation.png'], ['seattle-pitch-2min', 'paused-two-minute.png']]) {
    console.log('Verifying Space pause and click during presentation', path);
    await page.goto(`${base}/future.html?path=${path}&presentation=1&t=55`);
    await page.waitForFunction(() => window.twinFlythrough?.snapshot().playing === true && window.twinWhy);
    await page.keyboard.press('Space');
    await page.waitForFunction(() => window.twinFlythrough.snapshot().playing === false);
    const paused = await page.evaluate(() => window.twinFlythrough.snapshot());
    await page.locator('canvas').click({position: {x: 900, y: 650}});
    await page.locator('#future-why [data-why-today]').waitFor();
    assert.equal(await page.locator('#future-why').isVisible(), true);
    assert.equal(await page.locator('body').evaluate(el => el.classList.contains('clean')), true);
    const result = {path, pausedTime: paused.time, cell: await page.locator('#future-why').getAttribute('data-cell'), panelVisibleInCleanMode: true};
    await page.screenshot({path: resolve(output, screenshot)});
    await page.locator('[data-why-stop="receiving"]').click();
    await page.waitForFunction(() => document.querySelector('#future-why').dataset.cell === 'r144c142');
    // The example button hands focus back to the canvas, so Space resumes the original route.
    await page.keyboard.press('Space');
    await page.waitForFunction(() => window.twinFlythrough.snapshot().playing && document.querySelector('#future-why').hidden);
    result.resumedAndClosedAfterDemoButton = true;
    report.presentations.push(result);
    await page.keyboard.press('Space');
  }
  assert(report.glbs.some(r => r.status === 200));
  assert.deepEqual(report.errors, []);
  report.result = 'three real 3D clicks and camera links; sources folded; large type and visible moves; Space pause/click/resume verified on both pitch paths';
  console.log(report.result);
} catch (error) {
  report.failure = error.message;
  await page.screenshot({path: resolve(output, 'failure.png')}).catch(() => {});
  throw error;
} finally {
  await writeFile(resolve(output, 'browser-report.json'), JSON.stringify(report, null, 2) + '\n');
  await browser.close();
}
