// Readiness probe: loads the twin app like record_web.mjs does (10x time dilation),
// clicks San Francisco, and reports when each readiness gate used by the steps passes.
import { createRequire } from 'node:module';
import path from 'node:path';
const require = createRequire(path.join(process.env.HOME, '.cache/demoreel/x.js'));
const puppeteer = require('puppeteer-core');

const browser = await puppeteer.launch({
  executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  headless: true,
  args: ['--hide-scrollbars'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1600, height: 900, deviceScaleFactor: 2 });
await page.evaluateOnNewDocument((K) => {
  const pn = performance.now.bind(performance), p0 = pn(); const dn = Date.now.bind(Date), d0 = dn();
  performance.now = () => p0 + (pn() - p0) / K; Date.now = () => Math.round(d0 + (dn() - d0) / K);
  const st = window.setTimeout.bind(window), si = window.setInterval.bind(window), raf = window.requestAnimationFrame.bind(window);
  window.setTimeout = (fn, d, ...a) => st(fn, (d || 0) * K, ...a); window.setInterval = (fn, d, ...a) => si(fn, (d || 0) * K, ...a);
  window.requestAnimationFrame = (cb) => raf(() => cb(performance.now()));
}, 10);
page.on('console', (m) => m.type() === 'error' && console.log('console error:', m.text().slice(0, 200)));
page.on('pageerror', (e) => console.log('pageerror:', String(e).slice(0, 300)));

const t0 = Date.now();
const el = () => ((Date.now() - t0) / 1000).toFixed(1) + 's';
await page.goto('http://localhost:5280/', { waitUntil: 'domcontentloaded', timeout: 30000 });
console.log('domcontentloaded at', el());

const state = () => page.evaluate(() => ({
  tabs: document.querySelectorAll('#tabs button').length,
  explorer: !!window.explorer,
  loaded: !!(window.explorer && window.explorer.map && window.explorer.map.loaded()),
  busyHidden: !!document.querySelector('#busy') && document.querySelector('#busy').hidden,
  tiles: !!(window.explorer && window.explorer.map && window.explorer.map.areTilesLoaded()),
}));

let clicked = false;
for (let i = 0; i < 120; i++) {
  const s = await state();
  console.log(el(), JSON.stringify(s));
  if (!clicked && s.tabs > 1) {
    await page.evaluate(() => {
      [...document.querySelectorAll('#tabs button')].find((b) => b.textContent.includes('San Francisco')).click();
    });
    clicked = true;
    console.log(el(), 'clicked San Francisco');
  }
  if (clicked && s.explorer && s.loaded && s.busyHidden && s.tiles) {
    console.log('ALL READY at', el());
    break;
  }
  await new Promise((r) => setTimeout(r, 5000));
}
await browser.close();
