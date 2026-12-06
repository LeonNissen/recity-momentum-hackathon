// Run against either the dev server or the production preview with Playwright Firefox installed.
import assert from 'node:assert/strict';
import { firefox } from 'playwright-core';

const url = new URL('/future.html', process.argv[2] ?? 'http://localhost:5273').href;
const browser = await firefox.launch();
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(120000);
  const status = page.locator('[role=status]');
  const fallback = page.getByRole('alert');
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));

  // Dev serves Three separately. Production bundles it into the viewer entry.
  const moduleURL = /\/(three|future-[\w-]+)\.js(?:\?|$)/;
  await page.route(moduleURL, (route) => route.fulfill({ status: 504, body: '' }));
  await page.goto(url);
  await fallback.waitFor();
  assert.equal(await status.isVisible(), false);
  assert.equal(await page.getByText('Download GLB').isVisible(), true);
  assert.match(await page.locator('body').evaluate((body) => getComputedStyle(body).backgroundImage), /preview/);

  await page.unroute(moduleURL);
  errors.length = 0;
  await page.getByRole('link', { name: 'Try again' }).click();
  await status.waitFor({ state: 'hidden' });
  await page.getByRole('button', { name: 'Compare waterfront designs' }).click();
  const slider = page.getByRole('slider');
  await slider.press('End');
  assert.equal(await slider.inputValue(), '100');
  for (const image of await page.locator('dialog img').all()) {
    assert.equal(
      await image.evaluate(async (img) => {
        await img.decode();
        return img.naturalWidth;
      }),
      1600,
    );
  }
  await page.keyboard.press('Escape');
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'Waterfront', exact: true }).click();
  assert.equal(await page.locator('#hazard option').count(), 7);
  await page.waitForFunction(() => window.twinFlythrough);
  const zones = () => page.evaluate(() => window.twinFlythrough.snapshot().pitch.zones);
  assert.deepEqual(await zones(), []);
  await page.selectOption('#hazard', 'all');
  assert.equal((await zones()).length, 5);
  await page.selectOption('#hazard', 'liquefaction');
  assert.deepEqual(await zones(), []);
  assert.match(await page.locator('#hazard + .estimate').innerText(), /Reconstructed from cell shares/);
  await page.selectOption('#hazard', '');
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'New homes' }).click();
  assert.match(await page.locator('#cell').innerText(), /Plan footprint \(scoring\)/);
  const grove = page.getByRole('button', { name: 'Rain Grove', exact: true });
  await page.locator('#views-toggle').click();
  await grove.click();
  assert.match(await page.locator('#cell').innerText(), /liquefaction/);
  await page.locator('#today').click();
  await page.locator('#today[aria-pressed=true]').waitFor();
  assert.equal(await page.locator('article').isVisible(), false);
  await page.locator('#views-toggle').click();
  await grove.click();
  await page.locator('#plan[aria-pressed=true]').waitFor();
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'Rain court', exact: true }).click();
  assert.match(await page.locator('#cell').innerText(), /F03/);
  const toggle = page.locator('#courtToggle input');
  await toggle.uncheck();
  await toggle.check();
  await page.selectOption('#systems', 'shelter');
  await page.selectOption('#places', 'S01');
  assert.match(await page.locator('#cell').innerText(), /seattle-shelters.geojson/);
  await page.selectOption('#systems', '');
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'Lakeside' }).click();
  const photos = page.locator('#photoToggle input');
  const clip = { x: 450, y: 90, width: 350, height: 500 };
  const photo = await page.screenshot({ clip });
  await photos.uncheck();
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  assert(!photo.equals(await page.screenshot({ clip })));
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'Ring City', exact: true }).click();
  await page.locator('#ring[aria-pressed=true]').waitFor();
  await page.getByRole('button', { name: 'Today', exact: true }).click();
  await page.locator('#today[aria-pressed=true]').waitFor();
  assert.equal(await page.locator('#ring').getAttribute('aria-pressed'), 'false');
  assert.equal(await photos.isChecked(), false);
  await photos.check();
  await page.getByRole('button', { name: 'Proposed', exact: true }).click();
  await page.getByRole('button', { name: 'Show population change' }).click();
  assert.equal(await page.locator('#legend').isVisible(), true);
  await page.reload();
  await status.waitFor({ state: 'hidden' });
  assert.equal(await fallback.isVisible(), false);
  assert.deepEqual(errors, []);
  console.log('Firefox verified module failure, retry, camera selection and reload');
} finally {
  await browser.close();
}
