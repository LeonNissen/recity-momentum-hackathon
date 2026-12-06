// Build-time adaptation only: Florian's model/viewer sources remain untouched.
import { build } from 'vite';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';

const outDir = resolve(process.argv[2]);
const dataOrigin = process.argv[3] || './data/';
const root = resolve(import.meta.dirname, '..');
const roots = /(["'`])\/(data(?:\/|(?=["'`]))|landmarks(?:\/|(?=["'`]))|satellite(?:\/|(?=["'`]))|landuse(?:-v2)?(?:\/|(?=["'`]))|hazard-ml(?:\/|(?=["'`]))|(?:future|explorer|satellite|landuse|ml|autocity|waterfront-2080|waterfront-landmark)\.html|\?(?=city=))/g;
function relative(code) {
  return code.replace(roots, (_, quote, path) => quote + (path.startsWith('data/') ? dataOrigin + path.slice(5) : './' + path))
    .replace(/href=(["'])\/(?=["'])/g, 'href=$1./');
}
await build({
  root,
  configFile: resolve(root, 'vite.config.js'),
  base: './',
  // Avoid reading personal VITE_* keys from local environment files.
  envDir: resolve(root, 'static/no-env'),
  define: { 'import.meta.env.VITE_GOOGLE_MAP_TILES_KEY': '""' },
  plugins: [{
    name: 'portable-static-paths', enforce: 'pre',
    async transform(code, id) {
      if (!id.startsWith(root + '/') || id.includes('/node_modules/')) return;
      if (id === resolve(root, 'src/autocity.js')) code = await readFile(resolve(root, 'static/autocity.js'), 'utf8');
      if (id === resolve(root, 'src/main.js')) {
        for (const contract of ["import { Protocol } from 'pmtiles';", '`${import.meta.env.BASE_URL}data/`',
          "const BASEMAP = 'https://tiles.openfreemap.org/styles/dark';", 'showScene: false,']) {
          assert(code.includes(contract), 'Explorer entry changed: update the static build adapter for ' + contract);
        }
        code = code.replace("import { Protocol } from 'pmtiles';", "import { PortableProtocol as Protocol } from '../static/pmtiles.js';");
        code = code.replace('`${import.meta.env.BASE_URL}data/`', JSON.stringify(dataOrigin));
        code = code.replace("const BASEMAP = 'https://tiles.openfreemap.org/styles/dark';",
          `const BASEMAP = new URLSearchParams(location.search).get('basemap') === 'online'
            ? 'https://tiles.openfreemap.org/styles/dark'
            : { version: 8, sources: {}, layers: [{ id: 'offline-background', type: 'background', paint: { 'background-color': '#101b28' } }] };`);
        code = code.replace('showScene: false,', 'showScene: true,');
      }
      if (/\.[jm]s$/.test(id)) return relative(code);
    },
    transformIndexHtml: { order: 'pre', handler: relative },
  }],
  build: { outDir, emptyOutDir: false },
});
