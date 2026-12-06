// Exercise real keyboard events against projected shelter markers in the Seattle scene.
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';

const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(120000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(process.argv[2] ?? 'http://localhost:5273/future.html');
  await page.locator('html.ready').waitFor();
  await page.selectOption('#systems', 'shelter');
  const marker = page.locator('#pins button').first();
  const position = () => marker.evaluate((b) => [parseFloat(b.style.left), parseFloat(b.style.top)]);
  const frame = () =>
    page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  const hold = async (key) => {
    await page.keyboard.down(key);
    await frame();
    await page.keyboard.up(key);
    await frame();
  };
  const start = await position();
  await page.locator('#hazard').focus();
  await hold('w');
  assert.deepEqual(await position(), start, 'focused select keeps its keyboard input');
  await page.locator('canvas').focus();
  await page.keyboard.down('w');
  await frame();
  const first = await position();
  assert(first[1] > start[1], 'forward');
  await frame();
  assert((await position())[1] > first[1], 'continuous flight');
  await page.keyboard.up('w');
  const stopped = await position();
  await frame();
  assert.deepEqual(await position(), stopped, 'release stops movement');
  await hold('d');
  assert((await position())[0] < stopped[0], 'strafe right');
  const beforeClimb = await position();
  await hold('e');
  assert.notDeepEqual(await position(), beforeClimb, 'climb');
  await page.keyboard.down('a');
  await frame();
  await page.evaluate(() => window.dispatchEvent(new Event('blur')));
  const blurred = await position();
  await frame();
  assert.deepEqual(await position(), blurred, 'blur stops movement');
  await page.keyboard.up('a');
  await page.locator('#compare').click();
  await hold('s');
  assert.deepEqual(await position(), blurred, 'modal blocks movement');
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Whole city', exact: true }).click();
  assert.deepEqual(await position(), start, 'preset restores original camera');
  assert.deepEqual(errors, []);
  console.log('Verified continuous flight, strafe, climb, release, blur, select, dialog and preset reset in Seattle.');
} finally {
  await browser.close();
}
