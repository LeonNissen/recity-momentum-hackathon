// Hazards panel of the Future view (#i124, #i125): real key and slider events, the numbers against the
// run files, several hazards at once, and a visible change in the canvas.
// Usage: node future/check-hazards.mjs [url] [screenshot folder]
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';

const url = process.argv[2] ?? 'http://localhost:5273/future.html';
const shots = process.argv[3];
const step = (text) => console.error('· ' + text);
const browser = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu'] });
// A killed check must not leave its Chrome (and the loaded model) behind.
for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => browser.close().finally(() => process.exit(1)));
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.setDefaultTimeout(90000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  step('open ' + url);
  await page.goto(url);
  await page.locator('html.ready').waitFor({ timeout: 240000 });
  const panel = page.locator('#hazard-panel');
  assert(await panel.isVisible(), 'hazard panel open for Seattle');
  const frame = () => page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  const idle = async () => {
    await page.waitForFunction(() => document.querySelector('[role=status]').hidden);
    await frame();
  };
  const row = (id) => page.locator(`.hz-row[data-id=${id}]`);
  const toggle = async (id) => {
    await row(id).locator('.hz-switch').click();
    await idle();
  };
  const caption = (id) => row(id).locator('.hz-caption').innerText();
  const slide = async (id, value) => {
    const input = row(id).locator('input[type=range]');
    await input.fill(String(value));
    await input.dispatchEvent('input');
    await idle();
  };
  const pixels = () => page.locator('canvas').screenshot();
  const snap = async (name) => shots && (await page.screenshot({ path: `${shots}/${name}.png` }));
  const view = async (name) => {
    const button = page.locator('nav button, #views button', { hasText: name }).first();
    if (!(await button.isVisible())) await page.locator('#views-toggle').click();
    await button.click();
    await idle();
    await page.waitForTimeout(1500);
  };
  const fly = () => page.locator('canvas').focus();

  step("await view('Whole city');");
  await view('Whole city');
  const dry = await pixels();

  step('// No dropdown');
  // No dropdown: one switch per hazard.
  assert.equal(await page.locator('#hazard-panel select').count(), 0, 'no dropdown in the panel');
  assert.deepEqual(await page.locator('.hz-switch').allInnerTexts(), ['Sea level and storm tide', 'River flood', 'Earthquake', 'Landslide']);

  step('// Sea:');
  // Sea: [ ] walk the runs of the hazard touched last.
  await toggle('sea');
  assert.match(await caption('sea'), /\+0\.50 m still water/, 'sea opens on its first run above 0 m');
  await fly();
  for (let i = 0; i < 7; i++) await page.keyboard.press(']');
  await idle();
  let text = await caption('sea');
  assert.match(text, /\+3\.52 m/);
  assert.match(text, /2,727/, 'today at the top level, coast_flood.json');
  assert.match(text, /934/, 'new city at the top level');
  assert.match(text, /#i123/, 'the lake connection is flagged at the top level');
  // Buffers are compared with equals: a failing deepEqual on megabyte PNGs builds a diff that exhausts memory.
  assert.ok(!(await pixels()).equals(dry), 'sea water changes the picture');
  await snap('sea-10-plan');

  step('// River on');
  // River on as well: two hazards at once, each with its own numbers.
  await toggle('river');
  await slide('river', 7);
  assert.match(await caption('river'), /1 in 100 years[\s\S]*9,303/);
  assert.match(await caption('sea'), /2,727/, 'sea stays on while the river is on');
  await page.click('#today');
  // The Today model loads after the click: wait for the switch itself, not only the status line.
  await page.locator('#today[aria-pressed=true]').waitFor();
  await idle();
  assert.match(await row('river').locator('dt.shown').first().innerText(), /today/, 'today marked');
  await snap('sea-and-river-today');
  await slide('river', 1.5);
  assert.match(await caption('river'), /No numbers/);
  await toggle('river');
  await toggle('sea');
  assert(await row('sea').locator('.hz-body').isHidden(), 'switch off hides the slider');
  assert.deepEqual(
    await page.evaluate(() => document.querySelectorAll('.hz-on').length),
    0,
    'both off: no hazard left on',
  );

  step('// Earthquake');
  // Earthquake: the zone notch carries the scored zone and the inspection queue.
  await toggle('quake');
  assert.match(await caption('quake'), /Very high liquefaction class[\s\S]*28,804/);
  await fly();
  await page.keyboard.press(']');
  await idle();
  text = await caption('quake');
  assert.match(text, /liquefaction zone/);
  assert.match(text, /81,020/);
  assert.match(text, /654/);
  assert.match(text, /56/, 'days to inspect every building today');
  assert.match(text, /0\.283-0\.355 g/, 'the shaking is one city value');
  await page.waitForTimeout(4000); // let the shake burst end before the picture
  await snap('quake-6-today');

  step('// Landslide:');
  // Landslide: the storm day by day; quake still on.
  await toggle('landslide');
  await slide('landslide', 1 + (10 * 9) / 14); // day 11: 1 January 1997
  text = await caption('landslide');
  assert.match(text, /1997-01-01/);
  assert.match(text, /187/, 'landslides recorded on 1 January 1997');
  assert.match(text, /evacuate/);
  assert.match(text, /toolkit landslide zone/, 'fixed zone rows shown');
  assert.match(await caption('quake'), /81,020/, 'quake stays on');
  await view('Skyline');
  await snap('landslide-day11-quake-today');

  step('// Z hides');
  // Z hides and shows the panel; the keys still fly after the slider was used.
  await fly();
  await page.keyboard.press('z');
  assert(await panel.isHidden(), 'Z hides the panel');
  await page.keyboard.press('z');
  assert(await panel.isVisible(), 'Z shows the panel');
  const input = row('landslide').locator('input[type=range]');
  await input.focus();
  await input.dispatchEvent('change');
  assert.notEqual(await page.evaluate(() => document.activeElement?.type), 'range', 'slider hands keys back');
  assert.deepEqual(errors, []);
  console.log('hazards panel: sea 8 runs, river 3, quake 3, landslide 15 days; switches, keys, several at once, numbers and picture checked');
} finally {
  await browser.close();
}
