// Browser regression test. Measure the projected planning markers in the real scene.
import assert from 'node:assert/strict';
import { chromium, firefox } from 'playwright-core';

const url = process.argv[2] || 'http://localhost:5348/future.html';
const browser =
  process.argv[3] === 'chrome'
    ? await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] })
    : await firefox.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, offline: url.startsWith('file:') });
  page.setDefaultTimeout(120000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(url);
  await page.locator('html.ready').waitFor();
  await page.selectOption('#systems', 'shelter');
  const marker = (name) => page.locator('#pins').getByRole('button', { name, exact: true, includeHidden: true });
  const pos = (name) =>
    marker(name).evaluate((b) => [
      (parseFloat(b.style.left) * innerWidth) / 100,
      (parseFloat(b.style.top) * innerHeight) / 100,
    ]);
  const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const span = async () => distance(await pos('S01'), await pos('S02'));
  const heading = () => page.locator('#north').getAttribute('title');
  const frame = () => page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  const drag = async (p, dx, dy, key, button = 'left') => {
    if (key) await page.keyboard.down(key);
    await page.mouse.move(...p);
    await page.mouse.down({ button });
    await page.mouse.move(p[0] + dx, p[1] + dy, { steps: 4 });
    await page.mouse.up({ button });
    if (key) await page.keyboard.up(key);
    await frame();
  };
  // Let the pointer reach the terrain immediately below the reference marker.
  await page.addStyleTag({ content: '#pins button {pointer-events:none}' });
  const whole = () => page.getByRole('button', { name: 'Whole city', exact: true }).click();
  const start = await pos('S01');
  const initial = await heading();
  const width = await span();
  await drag(start, 90, 45);
  assert(distance(await pos('S01'), [start[0] + 90, start[1] + 45]) < 2, 'grab follows pointer');
  assert.equal(await heading(), initial);
  assert.equal(await page.locator('article').isVisible(), false);
  for (const key of ['Meta', 'Control', 'Shift', null]) {
    await whole();
    await drag(start, 75, 50, key, key ? 'left' : 'right');
    assert.notEqual(await heading(), initial, key || 'right drag');
    assert(distance(await pos('S01'), start) < 3, 'rotation pivot ' + key);
    await page.locator('#north').click();
    assert.match(await heading(), /Heading 0°/);
  }
  await whole();
  await page.mouse.move(...start);
  await page.mouse.wheel(36, 19);
  await frame();
  assert(distance(await pos('S01'), [start[0] - 36, start[1] - 19]) < 2, 'two-axis trackpad pan');
  assert(Math.abs((await span()) - width) < 2);
  await whole();
  await page.mouse.move(...start);
  await page.mouse.wheel(0, -120);
  await frame();
  assert((await span()) > width * 1.2, 'wheel zoom');
  assert(distance(await pos('S01'), start) < 2);
  await whole();
  await page
    .locator('canvas')
    .dispatchEvent('wheel', { clientX: start[0], clientY: start[1], deltaY: -28, ctrlKey: true, cancelable: true });
  assert((await span()) > width * 1.2, 'pinch-shaped Ctrl+wheel zoom');
  assert(distance(await pos('S01'), start) < 2);
  await whole();
  await page.mouse.dblclick(...start);
  assert((await span()) > width * 1.8, 'double click zoom');
  assert(distance(await pos('S01'), start) < 2);
  assert.match(await page.locator('#cell').innerText(), /Grid cell/i);
  await whole();
  await page.keyboard.press('ArrowRight');
  await frame();
  assert((await pos('S01'))[0] < start[0] - 50, 'keyboard pan');
  await whole();
  await page.getByRole('button', { name: 'Map controls' }).click();
  const mode = page.locator('#wheel-mode');
  await mode.selectOption('pan');
  await page.keyboard.press('Escape');
  await page.mouse.move(...start);
  await page.mouse.wheel(0, 100);
  await frame();
  assert(distance(await pos('S01'), [start[0], start[1] - 100]) < 2, 'force trackpad for a wheel-sized step');
  await whole();
  await page.getByRole('button', { name: 'Map controls' }).click();
  await mode.selectOption('zoom');
  await page.keyboard.press('Escape');
  await page.mouse.move(...start);
  await page.mouse.wheel(0, -37);
  await frame();
  assert((await span()) > width * 1.05, 'force wheel for a smooth delta');
  await page.getByRole('button', { name: 'Map controls' }).click();
  await mode.selectOption('auto');
  await page.getByRole('button', { name: 'Map controls' }).click();
  await page.selectOption('#places', 'S01');
  assert.match(await page.locator('#cell').innerText(), /S01/);
  await page.locator('#views-toggle').click();
  await page.getByRole('button', { name: 'New homes', exact: true }).click();
  assert.match(await page.locator('#cell').innerText(), /Plan footprint \(scoring\)/);
  assert.equal(await page.locator('#views').isVisible(), false);
  await page.locator('#close').click();
  await page.setViewportSize({ width: 375, height: 667 });
  await page.locator('#views-toggle').click();
  const menu = page.locator('#views');
  const names = await page.locator('nav [data-view]').allTextContents();
  assert.equal(new Set(names).size, names.length, 'each camera appears once');
  const fits = async (locator) => locator.evaluate((el) => {
    const r = el.getBoundingClientRect();
    return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight && el.scrollWidth <= el.clientWidth;
  });
  assert(await fits(page.locator('nav')) && await fits(menu), 'compact camera menu fits a phone');
  await page.locator('#fly-launcher').click();
  assert(await page.locator('#fly-panel').isVisible());
  await page.getByRole('button', { name: 'Close fly-through editor' }).click();
  await page.getByRole('button', { name: 'Map controls' }).click();
  assert(await fits(page.locator('#controls')), 'gesture guide fits a phone');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#controls').isVisible(), false);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.locator('canvas').focus();
  await page.keyboard.press('Space');
  await page.waitForFunction(() => window.twinFlythrough.snapshot().playing);
  await drag([700, 450], 35, 20);
  const pose = () => page.evaluate(() => window.twinFlythrough.snapshot());
  const stopped = await pose();
  assert.equal(stopped.playing, false, 'manual drag interrupts the fly-through');
  await page.waitForFunction(() => !window.twinFlythrough.snapshot().pending);
  await frame();
  assert.deepEqual((await pose()).position, stopped.position, 'playback cannot reclaim the camera after release');
  assert.deepEqual(errors, []);
  console.log(
    'Verified anchored pan, modifier and right drag, compass, wheel, trackpad events, double-click, arrows, sites and cameras',
  );
} finally {
  await browser.close();
}
