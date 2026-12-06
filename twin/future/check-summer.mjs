// Exercise real GLBs with identical camera poses for each build.
import { chromium } from 'playwright-core';
import { mkdir, writeFile } from 'node:fs/promises';
const [url, out, mode] = process.argv.slice(2);
const views = [
  ['Skyline', [-1020, 1970, 314], [460, -125, 100]],
  ['Housing', [-236, 955, 155], [-144, 1097, 48]],
  ['District', [530, -3850, 620], [1100, -3300, 5]],
  ['Yards', [890, -3250, 190], [1090, -3080, 6]],
  ['Close', [944, -2543, 53], [995, -2490, 7]],
  ['Roofs', [840, -2600, 115], [995, -2490, 7]],
  ['North', [2820, 12110, 270], [3110, 12390, 65]],
  ['City', [-900, -4100, 42700], [0, 0, 0]],
].map(([name, eye, target]) => ({ name, eye, target }));
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(150000);
  const errors = [];
  page.on('pageerror', (e) => {
    console.error(e);
    errors.push(e.message);
  });
  page.on('console', (m) => {
    if (m.type() === 'error') {
      console.error(m.text());
      errors.push(m.text());
    }
  });
  await page.route('**/seattle-plan.json', async (r) => {
    const response = await r.fetch();
    await r.fulfill({ response, json: { ...(await response.json()), views } });
  });
  await page.route('**/plan.json.gz', async (r) => {
    const response = await r.fetch();
    const bytes = await response.body();
    const z = await import('node:zlib');
    const plan = JSON.parse(bytes[0] === 31 ? z.gunzipSync(bytes) : bytes);
    const body = z.gzipSync(JSON.stringify({ ...plan, views }));
    await r.fulfill({ status: 200, contentType: 'application/gzip', body });
  });
  let start = Date.now();
  await page.goto(new URL('/future.html' + (mode === 'stream' ? '' : '?full=1'), url).href);
  await page.locator('html.ready').waitFor();
  const stats = { loadMs: Date.now() - start };
  await page.addStyleTag({
    content: 'body > :not(canvas):not(:has(canvas)),nav,header,aside,article,footer,#pins{visibility:hidden!important}',
  });
  const click = async (s) =>
    page
      .locator(s)
      .first()
      .evaluate((b) => b.click());
  for (const phase of ['plan', 'today']) {
    await click('#' + phase);
    await page.locator('#' + phase + '[aria-pressed=true]').waitFor({ state: 'attached' });
    for (const { name } of views) {
      await page
        .locator('nav button')
        .filter({ hasText: new RegExp('^' + name + '$') })
        .first()
        .evaluate((b) => b.click());
      if (mode === 'stream')
        await page.waitForFunction(
          (phase) =>
            [window.seattleStream, ...(phase === 'today' ? [window.seattleTodayStream] : [])].every(
              (s) => s?.nearComplete && s?.coarseComplete && !s.error,
            ),
          phase,
        );
      await page.waitForFunction(() => !document.querySelector('canvas').hasAttribute('data-detail-pending'));
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
      await page.screenshot({ path: out + '/' + phase + '-' + name + '.jpg', quality: 95 });
      console.log(phase, name);
      if (name === 'District') {
        await page.locator('canvas').focus();
        await page.keyboard.down('w');
        const frames = await page.evaluate(async () => {
          const a = [];
          for (let i = 0; i < 36; i++) a.push(await new Promise((r) => requestAnimationFrame(r)));
          return a
            .slice(1)
            .map((v, i) => v - a[i])
            .sort((a, b) => a - b);
        });
        await page.keyboard.up('w');
        stats[phase] = { medianMs: frames[17], p90Ms: frames[31] };
      }
    }
  }
  await click('#photoToggle input');
  await click('#plan');
  await click('#photoToggle input');
  await page.locator('#plan[aria-pressed=true]').waitFor({ state: 'attached' });
  console.log(stats);
  await writeFile(out + '/results.json', JSON.stringify({ views, stats, errors }, null, 2));
  if (errors.length) throw Error(errors.join('\n'));
} finally {
  await browser.close();
}
