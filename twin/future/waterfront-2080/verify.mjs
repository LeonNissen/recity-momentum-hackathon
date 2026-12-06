// Real Chrome rendering and portable-asset contracts. Always stops its server.
// node twin/future/waterfront-2080/verify.mjs /absolute/output/directory
import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';

const root = fileURLToPath(new URL('../../', import.meta.url));
const repo = resolve(root, '..');
const output = resolve(process.argv[2] || resolve(repo, 'runs/sync/waterfront-2080'));
await mkdir(output, { recursive: true });
for (const file of ['design.js', 'city.js', 'geometry.js', 'view.js', 'view.css']) {
  const original = execFileSync('git', ['show', `c6c098f4:twin/future/${file}`], { cwd: repo });
  assert.deepEqual(await readFile(new URL(file, import.meta.url)), original, `${file} changed`);
}
const oldBuild = execFileSync('git', ['show', 'c6c098f4:twin/future/build.mjs'], { cwd: repo, encoding: 'utf8' });
assert.equal(await readFile(new URL('build.mjs', import.meta.url), 'utf8'), oldBuild
  .replace("new URL('../public/data/seattle/', import.meta.url)", "new URL('../../public/data/seattle/', import.meta.url)")
  .replace("new URL('seattle-2080.glb', dir)", "new URL('../waterfront-2080/waterfront-2080.glb', dir)"));
const assetDir = resolve(root, 'public/landmarks/waterfront-2080');
const manifest = JSON.parse(await readFile(resolve(assetDir, 'manifest.json'), 'utf8'));
assert.equal(manifest.assets.length, 13);
let total = 0;
for (const asset of manifest.assets) {
  const bytes = await readFile(resolve(assetDir, asset.file)); total += bytes.length;
  assert.equal(bytes.readUInt32LE(0), 0x46546c67);
  assert.equal(bytes.readUInt32LE(4), 2);
  assert.equal(bytes.readUInt32LE(8), bytes.length);
  assert.equal(bytes.length, asset.bytes);
  assert.equal(createHash('sha256').update(bytes).digest('hex'), asset.sha256);
  const json = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)).toString());
  assert.ok(json.materials.every(m => m.name?.startsWith('waterfront.')));
  assert.ok(json.meshes.every(m => m.primitives.every(p => p.attributes.COLOR_0 !== undefined)));
  assert.ok(json.buffers.every(b => !b.uri), 'asset must be self-contained');
  const positions = json.meshes.flatMap(m => m.primitives.map(p => json.accessors[p.attributes.POSITION]));
  for (const axis of [0, 1, 2]) {
    const lo = Math.min(...positions.map(p => p.min[axis]));
    const hi = Math.max(...positions.map(p => p.max[axis]));
    assert.ok(Number.isFinite(lo) && Number.isFinite(hi));
    assert.ok(Math.abs(lo - asset.bounds.min[axis]) < 0.0001);
    assert.ok(Math.abs(hi - asset.bounds.max[axis]) < 0.0001);
  }
  const extras = json.nodes.find(n => n.name === asset.id).extras;
  assert.equal(extras.units, 'metres'); assert.equal(extras.up, 'Y');
  assert.ok(Math.abs(asset.bounds.min[1]) < 0.0001);
  for (const axis of [0, 2]) assert.ok(Math.abs(asset.bounds.min[axis] + asset.bounds.max[axis]) < 0.0001);
}
assert.equal(total, manifest.totalBytes); assert.ok(total < 30_000_000);
const fullSceneSha256 = createHash('sha256').update(await readFile(resolve(root,
  'public/data/waterfront-2080/waterfront-2080.glb'))).digest('hex');
assert.equal(fullSceneSha256, 'aebd667caef7446602503f3467f70b670a6f11d22b6c287a806b3eefa05543ea',
  'full snippet differs from the saved original GLB');
const server = await createServer({ root, logLevel: 'warn', server: { host: '127.0.0.1', port: 5298, strictPort: true } });
let browser;
const errors = [], results = [];
try {
  await server.listen();
  browser = await chromium.launch({ channel: 'chrome', headless: true,
    args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--enable-gpu'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => errors.push(e.message));
  page.on('response', r => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto('http://127.0.0.1:5298/waterfront-2080.html');
  await page.locator('[role=status]').waitFor({ state: 'hidden', timeout: 120000 });
  for (const view of ['Skyline', 'Sky gardens', 'Bay line', 'Space Needle', 'Plan']) {
    await page.getByRole('button', { name: view, exact: true }).click();
    await page.screenshot({ path: resolve(output, `${view.replaceAll(' ', '-')}.png`) });
    results.push({ view, rendered: true });
  }
  await page.getByRole('button', { name: 'Daylight', exact: true }).click();
  await page.screenshot({ path: resolve(output, 'Daylight.png') });
  for (const asset of manifest.assets) {
    await page.goto(`http://127.0.0.1:5298/waterfront-landmark.html?asset=${asset.id}`);
    await page.waitForFunction(id => document.body.dataset.loaded === id, asset.id, { timeout: 60000 });
    await page.screenshot({ path: resolve(output, `${asset.id}.png`) });
    results.push({ asset: asset.id, rendered: true, bytes: asset.bytes });
  }
  assert.deepEqual(errors, []);
  await writeFile(resolve(output, 'verification.json'), JSON.stringify({
    chrome: browser.version(), sourceFilesIdentical: 5, assets: manifest.assets.length,
    totalBytes: total, fullSceneSha256, errors, results,
  }, null, 2) + '\n');
  console.log(`Chrome ${browser.version()}: 5 original-source matches; 5 scene views + daylight; ${manifest.assets.length} GLBs loaded/rendered; ${total} bytes; 0 page/HTTP errors`);
} finally { try { await browser?.close(); } finally { await server.close(); } }
