import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { StaticSource } from '../static/pmtiles.js';

for (const ranges of [false, true]) test(`static PMTiles on a server with Range=${ranges}`, async () => {
  const bytes = Buffer.alloc(65536);
  for (let i = 0; i < bytes.length; i++) bytes[i] = i % 251;
  let requests = 0;
  const server = createServer((req, res) => {
    requests++;
    const [, start, end] = req.headers.range.match(/bytes=(\d+)-(\d+)/).map(Number);
    res.writeHead(ranges ? 206 : 200, { 'Content-Type': 'application/octet-stream' });
    res.end(ranges ? bytes.subarray(start, end + 1) : bytes);
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  try {
    const source = new StaticSource(`http://127.0.0.1:${server.address().port}/city.pmtiles`);
    const results = await Promise.all([source.getBytes(0, 127), source.getBytes(30000, 200), source.getBytes(50000, 500)]);
    for (const [i, [start, length]] of [[0, 127], [30000, 200], [50000, 500]].entries()) {
      assert.deepEqual(Buffer.from(results[i].data), bytes.subarray(start, start + length));
    }
    assert.equal(requests, ranges ? 3 : 1, 'a basic server downloads the archive once, not once per tile');
  } finally { await new Promise(done => server.close(done)); }
});
