import { defineConfig } from 'vite';
import { resolve } from 'node:path';
import { browserPublic } from './future/browser-public.mjs';

// Serve only city page navigations through the shell. Missing assets must still return 404.
function cityPages(server) {
  server.middlewares.use((req, _res, next) => {
    const url = new URL(req.url, 'http://localhost');
    if (/^\/[a-z0-9_]{1,40}\/?$/.test(url.pathname) && !/^\/api\/?$/.test(url.pathname)
        && (req.headers.accept?.includes('text/html') || /^\/(new|seattle)\/?$/.test(url.pathname))) req.url = '/index.html' + url.search;
    next();
  });
}

// A fixed port, so the URL in the README is always the one that opens.
export default defineConfig({
  // Keep missing assets as 404s, including optional model JSON.
  appType: 'mpa',
  publicDir: process.env.NODE_ENV === 'production' ? false : 'public',
  plugins: [browserPublic(), { name: 'city-pages', configureServer: cityPages, configurePreviewServer: cityPages }],
  // npm ci replaces node_modules during make check, even while a viewer is open.
  cacheDir: '.vite',
  // /api is the autocity harness (tools/autocity/server.py, `make autocity`); AUTOCITY_API points elsewhere.
  // AUTOCITY_HOSTS: the public names the twin answers to behind a proxy (Docker, #i174); Vite refuses others.
  server: { port: 5273, strictPort: true, allowedHosts: process.env.AUTOCITY_HOSTS === 'all' ? true : process.env.AUTOCITY_HOSTS ? process.env.AUTOCITY_HOSTS.split(',') : undefined, proxy: { '/api': process.env.AUTOCITY_API || 'http://127.0.0.1:5274' } },
  preview: { port: 5273, strictPort: true },
  build: { chunkSizeWarningLimit: 2500, rolldownOptions: { input: {
    main: resolve(import.meta.dirname, 'index.html'),
    explorer: resolve(import.meta.dirname, 'explorer.html'),
    future: resolve(import.meta.dirname, 'future.html'),
    waterfront: resolve(import.meta.dirname, 'waterfront-2080.html'),
    waterfrontLandmark: resolve(import.meta.dirname, 'waterfront-landmark.html'),
    satellite: resolve(import.meta.dirname, 'satellite.html'),
    landuse: resolve(import.meta.dirname, 'landuse.html'),
    ml: resolve(import.meta.dirname, 'ml.html'),
    autocity: resolve(import.meta.dirname, 'autocity.html'),
  } } },
});
