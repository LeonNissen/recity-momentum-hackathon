// Fixed east/north/up cameras. Substitute only camera presets, using the actual viewer and GLBs.
import { chromium } from 'playwright-core';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { gunzipSync, gzipSync } from 'node:zlib';
const [url, out, mode, additional] = process.argv.slice(2);
const views = (
  mode === 'wide'
    ? [
        ['Waterfront', [-800, -280, 700], [240, 720, 65]],
        ['Skyline', [-1020, 1970, 314], [460, -125, 100]],
        ['Housing', [-236, 955, 155], [-144, 1097, 48]],
        ['Lakeside', [2630, -145, 445], [3450, 740, 70]],
      ]
    : [
        ['Estuary', [1740, -6950, 820], [1812, -6474, 6]],
        ['Valley', [950, -5650, 1540], [1270, -5380, 12]],
        ['Housing', [-236, 955, 155], [-144, 1097, 48]],
        ['Waterfront', [-800, -280, 700], [240, 720, 65]],
        ['North', [2930, 12210, 495], [3310, 12570, 60]],
        ['Lakeside', [2630, -145, 445], [3450, 740, 70]],
        ['Downtown', [420, 650, 960], [520, 235, 55]],
        ['City', [-900, -4100, 42700], [0, 0, 0]],
        ['Banks', [2030, -6280, 170], [1812, -6474, 6]],
      ]
).map(([name, eye, target]) => ({ name, eye, target }));
// Supply extra fixed cameras as JSON to reproduce close inspections in both exports.
if (additional) views.push(...JSON.parse(await readFile(additional, 'utf8')));
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({
    viewport: mode === 'wide' ? { width: 1600, height: 900 } : { width: 1440, height: 960 },
  });
  page.setDefaultTimeout(180000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => {
    if (m.type() === 'error') console.error(m.text());
  });
  await page.route('**/seattle-plan.json', async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), views } });
  });
  // The streamed viewer reads a gzipped plan. Playwright may already have
  // decoded it when the server supplied Content-Encoding. Return a raw archive
  // so the viewer uses the same decompression path as a static host.
  await page.route('**/browser-*/plan.json.gz', async (route) => {
    const bytes = await (await route.fetch()).body();
    const plan = JSON.parse(bytes[0] === 0x1f ? gunzipSync(bytes) : bytes);
    await route.fulfill({
      contentType: 'application/gzip',
      body: gzipSync(JSON.stringify({ ...plan, views })),
    });
  });
  const start = Date.now();
  await page.goto(new URL('/future.html', url).href);
  await page.locator('html.ready').waitFor();
  console.log('Viewer ready in ms', Date.now() - start);
  await page.addStyleTag({
    content:
      'body > :not(canvas):not(:has(canvas)), nav, header, aside, article, footer, #pins {visibility:hidden!important}',
  });
  for (const v of views) {
    await page
      .locator('nav button')
      .filter({ hasText: new RegExp('^' + v.name + '$') })
      .first()
      .evaluate((b) => b.click());
    await page.waitForFunction(() => {
      const stream = window.seattleStream;
      if (stream?.error) throw Error(stream.error);
      return (
        (!stream || (stream.coarseComplete && stream.nearComplete)) &&
        !document.querySelector('canvas').hasAttribute('data-detail-pending')
      );
    });
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    await page.screenshot({ path: out + '/' + v.name + '.jpg', quality: 94 });
    console.log(v.name);
  }
  await page
    .locator('nav button')
    .filter({ hasText: /^Waterfront$/ })
    .first()
    .evaluate((b) => b.click());
  await page.locator('canvas').focus();
  await page.keyboard.down('w');
  const frames = await page.evaluate(async () => {
    const samples = [];
    for (let i = 0; i < 46; i++) samples.push(await new Promise((done) => requestAnimationFrame(done)));
    return samples
      .slice(1)
      .map((t, i) => t - samples[i])
      .sort((a, b) => a - b);
  });
  await page.keyboard.up('w');
  console.log('Waterfront flight median frame interval in ms', frames[22]);
  await page.locator('#today').evaluate((b) => b.click());
  await page.locator('#today[aria-pressed=true]').waitFor({ state: 'attached' });
  await page.locator('#plan').evaluate((b) => b.click());
  await page.locator('#plan[aria-pressed=true]').waitFor({ state: 'attached' });
  if (errors.length) throw Error(errors.join('\n'));
  await writeFile(out + '/cameras.json', JSON.stringify(views, null, 2));
} finally {
  await browser.close();
}
