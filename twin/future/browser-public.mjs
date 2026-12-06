// Keep film/raw exports in public/ for the local export pipeline, out of the hosted browser bundle.
import { constants } from 'node:fs';
import { cp, readFile } from 'node:fs/promises';
import { basename, join, resolve } from 'node:path';

export function browserPublic() {
  let config;
  return {
    name: 'seattle-browser-assets',
    apply: 'build',
    configResolved(value) { config = value; },
    async closeBundle() {
      const source = join(config.root, 'public');
      const destination = resolve(config.root, config.build.outDir);
      const current = new Set();
      for (const name of ['seattle-browser.json', 'seattle-today-stream.json']) {
        try {
          const manifest = JSON.parse(await readFile(join(source, 'data/seattle', name), 'utf8'));
          for (const file of manifest.files) current.add(file.split('/')[0]);
        } catch (error) { if (error.code !== 'ENOENT') throw error; }
      }
      await cp(source, destination, {
        recursive: true,
        mode: constants.COPYFILE_FICLONE,
        filter(path) {
          const name = basename(path);
          if (/^browser-[0-9a-f]{12}$/.test(name)) return current.has(name);
          return !['seattle-2080.glb', 'seattle-2080-film.glb', 'seattle-today-delta.glb'].includes(name);
        },
      });
    },
  };
}
