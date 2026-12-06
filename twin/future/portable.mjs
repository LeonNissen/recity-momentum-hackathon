// Self-contained file:// edition. Decode only the requested state, once.
import { build } from 'vite';
import { readFile, open, mkdir, copyFile } from 'node:fs/promises';
import { gzipSync } from 'node:zlib';
import { resolve, join } from 'node:path';

const out = resolve(process.argv[2] ?? '../runs/seattle-2080');
await mkdir(out, { recursive: true });
const data = 'public/data/seattle';
const [result] = await build({
  configFile: false,
  mode: 'offline',
  publicDir: false,
  build: { write: false, lib: { entry: 'future/view.js', name: 'Seattle', formats: ['iife'] } },
});
const code = result.output.find((chunk) => chunk.type === 'chunk').code.replace(/<\/script/gi, '<\\/script');
const preview = (await readFile('future/preview.jpg')).toString('base64');
const css = (await readFile('future/view.css', 'utf8')).replace(
  /url\(['"]?\.\/preview.jpg['"]?\)/,
  'url(data:image/jpeg;base64,' + preview + ')',
);
function offline() {
  const cache = new Map();
  window.seattleAsset = async (name) => {
    if (!cache.has(name)) {
      const parts = Array.from(document.querySelectorAll('[data-file="' + name + '"]'), (el) => {
        const str = atob(el.textContent);
        el.remove();
        const bytes = new Uint8Array(str.length);
        for (let i = 0; i < str.length; i++) bytes[i] = str.charCodeAt(i);
        return bytes;
      });
      const stream = new Blob(parts).stream().pipeThrough(new DecompressionStream('gzip'));
      cache.set(
        name,
        new Response(stream).blob().then((blob) => URL.createObjectURL(blob)),
      );
    }
    return cache.get(name);
  };
}
let template = await readFile('future.html', 'utf8');
for (const state of ['before', 'after']) {
  const image = 'future/waterfront-' + state + '.jpg';
  template = template.replace('./' + image, 'data:image/jpeg;base64,' + (await readFile(image)).toString('base64'));
}
const html = template
  .replace(/<link rel="stylesheet"[^>]*>/, () => '<style>' + css + '</style>')
  .replace(/<a class="back"[^>]*>.*?<\/a>/, '<span>Seattle · Offline</span>')
  .replace('href="./future.html"', 'href="./Seattle-2080.html"');
const parts = html.split('<script type="module" src="/future/view.js"></script>');
if (parts.length !== 2) throw Error('Offline template did not match');
// Stream the archive so the combined base64 never needs to fit in one JS string.
const file = await open(join(out, 'Seattle-2080.html'), 'w');
try {
  await file.writeFile(parts[0]);
  for (const name of [
    'seattle-plan.json',
    'seattle-2080-browser.glb',
    'seattle-today-browser.glb',
    'seattle-ring-city.glb',
    'seattle-ring-city.json',
  ]) {
    const bytes = gzipSync(await readFile(join(data, name)), { level: 3 });
    // Small independent strings keep each atob allocation bounded.
    for (let i = 0; i < bytes.length; i += 786432) {
      await file.writeFile(
        '<script type="application/octet-stream" data-file="' +
          name +
          '">' +
          bytes.subarray(i, i + 786432).toString('base64') +
          '</script>',
      );
    }
  }
  await file.writeFile('<script>(' + offline.toString() + ')();</script><script>' + code + '</script>' + parts[1]);
} finally {
  await file.close();
}
await copyFile(join(data, 'seattle-2080-film.glb'), join(out, 'Seattle-2080.glb'));
for (const name of ['seattle-plan.json', 'seattle-ring-city.glb', 'seattle-ring-city.json', 'seattle-crossings-review.geojson']) {
  await copyFile(join(data, name), join(out, name));
}
