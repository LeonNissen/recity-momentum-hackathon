// Offline smoke test; synthetic answers stay in /tmp, never delivered as a human review
// Run: node bonus_model/check_review_pack.mjs
import { createRequire } from 'node:module';
import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
const pack = new URL('../docs/bonus-review/review.html', import.meta.url);
const { chromium } = createRequire(new URL('../twin/package.json', import.meta.url))('playwright-core');
const manifest = JSON.parse(readFileSync(new URL('../docs/bonus-review/manifest.json', import.meta.url)));
const out = '/tmp/bonus-review-smoke-' + Date.now();
mkdirSync(out);
const browser = await chromium.launch({ channel: 'chrome', headless: true });
const errors = [], network = [];
try {
  const context = await browser.newContext({ viewport: { width: 1200, height: 1000 }, offline: true });
  const page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (/^https?:/.test(request.url())) network.push(request.url()); });
  await page.goto(pack.href);
  assert.equal(await page.locator('article').count(), manifest.population.length);
  assert.equal(await page.locator('input[type=radio]:checked').count(), 0);
  assert.equal(await page.locator('article:not(details article)').count(), 10);
  assert.equal(await page.locator('img').evaluateAll(images => images.filter(i => !i.complete || !i.naturalWidth).length), 0);
  assert.equal(await page.locator('svg image').count(), manifest.population.length);
  const first = page.locator('#' + manifest.draw[0]);
  await first.screenshot({ path: out + '/card.png' });
  const toggle = first.locator('[data-hazard]').first();
  const hazard = await toggle.getAttribute('data-hazard');
  await toggle.uncheck();
  assert.equal(await first.locator(`[data-zone="${hazard}"]`).evaluate(el => getComputedStyle(el).display), 'none');
  await toggle.check();
  await page.locator('#reviewer').fill('SYNTHETIC UI TEST ONLY');
  await page.locator('#date').fill('2026-12-06');
  await page.locator('#outside').check();
  await first.locator('[value=pass]').check();
  const second = page.locator('#' + manifest.draw[1]);
  await second.locator('[value=unsure]').check();
  await second.locator('textarea').fill('SYNTHETIC TEST: comma, quotes "and"\nnew line');
  assert.match(await page.locator('#status').textContent(), /2\/10/);
  const downloadPromise = page.waitForEvent('download');
  await page.locator('#download').click();
  const download = await downloadPromise;
  await download.saveAs(out + '/SYNTHETIC-TEST-ONLY.csv');
  const csv = readFileSync(out + '/SYNTHETIC-TEST-ONLY.csv', 'utf8');
  assert.match(csv, /SYNTHETIC UI TEST ONLY/);
  assert.match(csv, /quotes ""and""/);
  await first.locator('.clear').click();
  assert.equal(await first.locator('[type=radio]:checked').count(), 0);
  await page.reload();
  assert.equal(await page.locator('input[type=radio]:checked').count(), 0);
  assert.equal(await page.locator('#reviewer').inputValue(), '');
  const last = manifest.population.findLast(id => !manifest.draw.includes(id));
  await page.locator(`a[href="#${last}"]`).click();
  assert.equal(await page.locator('details').getAttribute('open'), '');
  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  const instructions = await context.newPage();
  await instructions.goto(new URL('../docs/bonus-review/instructions.html', import.meta.url).href);
  await instructions.pdf({ path: out + '/instructions.pdf', format: 'A4' });
  assert.deepEqual(errors, []);
  assert.deepEqual(network, []);
  console.log(JSON.stringify({ cards: manifest.population.length, random: 10, initialAnswers: 0,
    networkRequests: network.length, errors: errors.length, offline: true, syntheticOnly: true,
    screenshot: out + '/card.png', instructionsPdf: out + '/instructions.pdf', csv: out + '/SYNTHETIC-TEST-ONLY.csv',
    html: fileURLToPath(pack) }, null, 2));
  await context.close();
} finally { await browser.close(); }
