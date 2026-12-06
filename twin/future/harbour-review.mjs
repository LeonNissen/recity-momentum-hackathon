// Use identical cameras and wait for streamed geometry on each side of the comparison.
import { chromium } from 'playwright-core';
import { mkdir, writeFile } from 'node:fs/promises';
import { gzipSync, gunzipSync } from 'node:zlib';
const [url, out, filter = '.', phases = 'plan,today'] = process.argv.slice(2);
const views = [
  ['ElliottTrail', [-2140, 2520, 630], [-1780, 1540, 0]],
  ['LowBank', [-1740, 1320, 58], [-1530, 1360, 4]],
  ['Alki', [-6700, -2850, 385], [-5530, -3660, 3]],
  ['Golden', [-6400, 8450, 450], [-4610, 9040, 5]],
  ['LakeUnion', [1500, 2800, 520], [450, 3520, 3]],
  ['GreenLake', [890, 6850, 460], [190, 7830, 48]],
  ['Canal', [-4100, 5460, 480], [-3060, 5990, 8]],
  ['Shore', [-1920, 720, 470], [-1120, 1030, 4]],
  ['Rainier', [6580, -5680, 685], [5580, -4950, 4]],
  ['Wheel', [-161, -269, 79], [-34, -149, 18]],
  ['Berth', [-86, -2745, 123], [-295, -2920, 24]],
  ['Slips', [-3880, 2110, 97], [-3770, 2330, 3]],
  ['Park', [-1310, 747, 151], [-1050, 1010, 15]],
  ['Pier62', [-362, -61, 130], [-128, 84, 6]],
  ['Downtown', [-525, -440, 273], [25, -63, 14]],
  ['Aquarium', [-340, 55, 139], [-38, 7, 10]],
  ['Colman', [-215, -765, 178], [232, -570, 8]],
  ['Terminals', [-900, -1420, 655], [-570, -2770, 15]],
  ['Marina', [-3980, 1520, 335], [-3720, 2410, 7]],
  ['Bell', [-1160, 110, 251], [-540, 345, 12]],
  ['Duwamish', [230, -4900, 480], [-565, -3610, 10]],
  ['West', [-3930, -1000, 590], [-2340, -2420, 12]],
  ['Bay', [-8800, -2300, 6100], [-1150, -830, 0]],
]
  .map(([name, eye, target]) => ({ name, eye, target }))
  .filter((v) => new RegExp(filter).test(v.name));
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport: { width: 1500, height: 940 } });
  const errors = [];
  page.on('pageerror', (e) => {
    console.error(e);
    errors.push(e.message);
  });
  page.on('console', (m) => {
    if (m.type() === 'error') {
      errors.push(m.text());
      console.error(m.text().slice(0, 300));
    }
  });
  page.setDefaultTimeout(180000);
  for (const pattern of ['**/browser-*/plan.json.gz', '**/seattle-plan.json'])
    await page.route(pattern, async (route) => {
      const b = await (await route.fetch()).body(),
        p = JSON.parse(b[0] === 31 ? gunzipSync(b) : b);
      const body = Buffer.from(JSON.stringify({ ...p, views }));
      await route.fulfill({
        body: pattern.endsWith('gz') ? gzipSync(body) : body,
        contentType: pattern.endsWith('gz') ? 'application/gzip' : 'application/json',
      });
    });
  await page.goto(new URL('/future.html' + new URL(url).search, url).href);
  await page.locator('html.ready').waitFor();
  await page.addStyleTag({
    content:
      'body > :not(canvas):not(:has(canvas)), nav, header, aside, article, footer, #pins {visibility:hidden!important}',
  });
  const stats = [];
  for (const phase of phases.split(',')) {
    await page.locator('#' + phase).evaluate((b) => b.click());
    await page.locator('#' + phase + '[aria-pressed=true]').waitFor({ state: 'attached' });
    for (const v of views) {
      await page
        .locator('nav button')
        .filter({ hasText: new RegExp('^' + v.name + '$') })
        .first()
        .evaluate((b) => b.click());
      await page.waitForFunction(() => {
        const s = window.seattleStream;
        if (s?.error) throw Error(s.error);
        const t = window.seattleTodayStream;
        if (t?.error) throw Error(t.error);
        return (
          (!t || (t.coarseComplete && t.nearComplete)) &&
          (!s || (s.coarseComplete && s.nearComplete)) &&
          !document.querySelector('canvas').hasAttribute('data-detail-pending')
        );
      });
      await page.evaluate(
        () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))),
      );
      await page.screenshot({ path: out + '/' + phase + '-' + v.name + '.jpg', quality: 94 });
      const counts = await page.evaluate(() => [
        window.seattleStream?.renderTriangles,
        window.seattleStream?.renderCalls,
      ]);
      console.log(phase, v.name, counts);
      const sample = { phase, ...v, counts };
      stats.push(sample);
      if (process.env.HARBOUR_FLIGHT && ['Downtown', 'Terminals', 'Marina'].includes(v.name)) {
        await page.locator('canvas').focus();
        await page.keyboard.down('w');
        const frames = await page.evaluate(async () => {
          const times = [];
          for (let i = 0; i < 66; i++) times.push(await new Promise((done) => requestAnimationFrame(done)));
          return times
            .slice(6)
            .map((t, i) => t - times[i + 5])
            .sort((a, b) => a - b);
        });
        await page.keyboard.up('w');
        sample.flightMs = { median: frames[30], p95: frames[56] };
        console.log(sample.flightMs);
      }
    }
  }
  await writeFile(out + '/review.json', JSON.stringify(stats, null, 2));
  if (errors.length) throw Error(errors.join('\n'));
} finally {
  await browser.close();
}
