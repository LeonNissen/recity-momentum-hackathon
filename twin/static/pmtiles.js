import { Protocol, PMTiles } from 'pmtiles';

// Static hosts use Range normally. Plain `python -m http.server` answers 200:
// retain that one archive in memory and slice it rather than failing or refetching.
export class StaticSource {
  constructor(url) { this.url = url; }
  getKey() { return this.url; }
  async read(offset, length, signal) {
    const response = await fetch(this.url, { headers: { Range: `bytes=${offset}-${offset + length - 1}` }, signal });
    if (!response.ok) throw Error(`PMTiles HTTP ${response.status}: ${this.url}`);
    const data = await response.arrayBuffer();
    if (response.status === 200) this.whole = data;
    return { data, etag: response.headers.get('etag') ?? undefined };
  }
  async getBytes(offset, length, signal) {
    this.first ??= this.read(0, 16384).catch(error => { this.first = null; throw error; });
    const first = await this.first;
    if (this.whole) return { data: this.whole.slice(offset, offset + length) };
    if (offset === 0 && length <= first.data.byteLength) return { ...first, data: first.data.slice(0, length) };
    return this.read(offset, length, signal);
  }
}

export class PortableProtocol extends Protocol {
  constructor() {
    super();
    const tile = this.tile;
    this.tile = (params, ...rest) => {
      const url = params.type === 'json' ? params.url.slice(10) : params.url.slice(10).replace(/\/\d+\/\d+\/\d+$/, '');
      if (!this.get(url)) this.add(new PMTiles(new StaticSource(url)));
      return tile(params, ...rest);
    };
  }
}
