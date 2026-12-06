import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
const [url, out] = process.argv.slice(2);
await mkdir(out, { recursive: true });
const errors = [];
import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(150000);
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => {
    if (m.type() === 'error') console.error(m.text());
  });
  await page.goto(url.split('#')[0] + '#sky-rail');
  await page.locator('html.ready').waitFor();
  await page.locator('#ring[aria-pressed=true]').waitFor({ state: 'attached' });
  await page.keyboard.press('h');
  for (const name of ['Sky rail', 'Commons', 'Valley', 'Ring City']) {
    await page
      .locator('nav button')
      .filter({ hasText: new RegExp('^' + name + '$') })
      .first()
      .evaluate((b) => b.click());
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    await page.screenshot({ path: out + '/' + name + '.jpg', quality: 93 });
    console.log(name);
  }
  const picker = page.locator('#rail-station');
  const stations = await picker.locator('optgroup option').evaluateAll((options) => options.map((o) => o.value));
  assert.ok(stations.length > 1 && new Set(stations).size === stations.length);
  for (const id of stations) {
    await picker.selectOption(id, { force: true });
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    await page.screenshot({ path: out + '/station-' + id + '.jpg', quality: 93 });
  }
  console.log(stations.length, 'Sky Rail station views');
  await page.locator('#today').evaluate((b) => b.click());
  await page.locator('#today[aria-pressed=true]').waitFor({ state: 'attached' });
  assert.equal(await page.locator('#ring').getAttribute('aria-pressed'), 'false');
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
