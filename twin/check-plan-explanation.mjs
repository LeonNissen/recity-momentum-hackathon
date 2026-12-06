// Real pointer clicks against an already running, isolated dev/preview server (#i206).
// node twin/check-plan-explanation.mjs http://127.0.0.1:5286 /absolute/path/to/runs/clickable-why
import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';
import { cellCentre, evidenceIndex, format, modelPopulationDiffers } from './src/plan-explanation.js';

const base = process.argv[2] || 'http://127.0.0.1:5286';
const output = resolve(process.argv[3] || 'runs/clickable-why');
const data = JSON.parse(await readFile(new URL('../data/plan-explanations/seattle.json', import.meta.url)));
const index = evidenceIndex(data);
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=gl'] });
const report = { base, browser: browser.version(), sourceCells: index.size, screenshots: [], clicks: [], pageErrors: [] };
try {
  const page = await browser.newPage({ viewport: { width: 1680, height: 1080 }, deviceScaleFactor: 1 });
  page.setDefaultTimeout(90000);
  page.on('pageerror', error => report.pageErrors.push(error.message));
  const cases = [['emptied-landslide', 'r121c125', 'Emptied of residents'], ['receiving', 'r144c142', 'Receives residents'], ['untouched', 'r149c139', 'Residents kept']];
  for (const [name, id, decision] of cases) {
    console.log('Checking pointer click:', name, id);
    const cell = index.get(id), centre = cellCentre(data, cell);
    await page.goto(`${base}/explorer.html?city=seattle&style=compact_sponge&view=plan&cell=${id}`);
    await page.waitForFunction(() => window.explorer?.map?.loaded() && window.explorer.state.style === 'compact_sponge');
    // Keep the target to the left of the panel, which covers the right side after the click.
    const position = await page.evaluate(async ({centre}) => {
      const {map} = window.explorer;
      map.stop();
      map.jumpTo({center: centre, zoom: 15.8, pitch: 0, bearing: 0, padding: {top: 0, bottom: 0, left: 0, right: 400}});
      await Promise.race([new Promise(resolve => map.once('idle', resolve)), new Promise(resolve => setTimeout(resolve, 3000))]);
      const p = map.project(centre), r = document.querySelector('#map').getBoundingClientRect();
      return {x: p.x + r.x, y: p.y + r.y};
    }, {centre});
    await page.mouse.click(position.x, position.y);
    const card = page.locator(`[data-why-cell="${id}"]`);
    await card.waitFor();
    assert.equal(await card.locator('h2').innerText(), decision);
    assert.equal(await card.locator('[data-why-today]').innerText(), format(cell.today));
    assert.equal(await card.locator('[data-why-after]').innerText(), format(cell.after));
    assert.equal(await card.locator('table tr').count(), 5);
    assert.match(await card.innerText(), /District totals|No move larger/);
    await card.locator('summary').filter({hasText: 'Sources for every number'}).click();
    assert.match(await card.innerText(), /data\/rehousing\/seattle-plan-compact_sponge.tif/);
    // Restore the top, leaving the card open with its source list available below.
    await page.locator('#plan-why').evaluate(el => { el.scrollTop = 0; });
    const screenshot = resolve(output, name + '.png');
    await page.screenshot({path: screenshot});
    report.screenshots.push(screenshot);
    report.clicks.push({name, id, centre, pointer: position, today: cell.today, after: cell.after, zoneShares: cell.zoneShares,
      populationSource: 'data/rehousing/seattle-plan-compact_sponge.tif', district: cell.district,
      flows: data.flows.filter(f => f[cell.after > cell.today ? 'destination_district' : 'origin_district'] === cell.district)});
    await card.getByRole('button', {name: 'Close plan explanation'}).click();
    assert.equal(await page.locator('#plan-why').isVisible(), false);
  }
  // Regression: the unchanged model still loads and the existing 3D inspector appends the same evidence card.
  const modelResponses = [];
  page.on('response', response => { if (/\.glb(?:\?|$)/.test(response.url())) modelResponses.push({url: response.url(), status: response.status()}); });
  await page.goto(`${base}/future.html`);
  await page.locator('div[role=status]').first().waitFor({state: 'hidden'});
  assert.equal(await page.getByRole('alert').isVisible(), false);
  await page.locator('#views-toggle').click();
  await page.getByRole('button', {name: 'New homes', exact: true}).click();
  const why3d = page.locator('#future-why');
  await why3d.waitFor();
  await why3d.locator('summary').click();
  assert.match(await why3d.innerText(), /Scored relocation plan/);
  assert.match(await why3d.innerText(), /Sources and planning rules/);
  assert(modelResponses.some(r => r.status === 200), 'A GLB model must actually load');
  report.modelResponses = modelResponses;
  report.futureCell = await why3d.getAttribute('data-cell');
  const model = JSON.parse(await readFile(new URL('./public/data/seattle/seattle-plan.json', import.meta.url)));
  const row = model.cells.find(row => row[0] === report.futureCell);
  const shown = Object.fromEntries(model.fields.map((key, i) => [key, row[i]]));
  report.modelPopulationMismatch = modelPopulationDiffers(index.get(report.futureCell), {before: shown.before, after: shown.coastResidents ?? shown.after});
  assert.equal(await why3d.locator('.fw-warning').isVisible(), report.modelPopulationMismatch);
  await page.screenshot({path: resolve(output, 'future-model-and-panel.png')});
  assert.deepEqual(report.pageErrors, []);
  report.result = '3 source-checked map clicks, close/reopen, 5 hazard rows each, future GLB load and shared 3D card verified';
  console.log(JSON.stringify(report, null, 2));
} finally {
  await writeFile(resolve(output, 'browser-report.json'), JSON.stringify(report, null, 2) + '\n');
  await browser.close();
}
