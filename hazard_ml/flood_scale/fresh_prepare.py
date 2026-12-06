"""Bounded direct-cloud STURM range retrieval, with metadata/date/geometry exclusion."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import time
import urllib.request
import zipfile

import numpy as np
from rasterio.io import MemoryFile
from rasterio.warp import transform_bounds


class RangeCache(io.RawIOBase):
    BLOCK = 8 * 1024 * 1024

    def __init__(self, url, size, cache):
        self.url, self.size, self.cache, self.position = url, size, cache, 0
        cache.mkdir(parents=True, exist_ok=True)

    def block(self, index):
        path = self.cache / f'{index:06d}.bin'
        start = index * self.BLOCK
        end = min(self.size - 1, start + self.BLOCK - 1)
        if not path.exists():
            for attempt in range(3):
                try:
                    request = urllib.request.Request(self.url, headers={'Range': f'bytes={start}-{end}'})
                    with urllib.request.urlopen(request, timeout=120) as response:
                        if response.status != 206:
                            raise ValueError('Source did not honour bounded HTTP range')
                        data = response.read(end - start + 2)
                    if len(data) != end - start + 1:
                        raise ValueError('Truncated or unbounded source block')
                    path.write_bytes(data)
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(2 * (attempt + 1))
        return path

    def read(self, size=-1):
        size = self.size - self.position if size < 0 else min(size, self.size - self.position)
        if size <= 0:
            return b''
        end = self.position + size
        pieces = []
        while self.position < end:
            index, offset = divmod(self.position, self.BLOCK)
            take = min(end - self.position, self.BLOCK - offset)
            with self.block(index).open('rb') as handle:
                handle.seek(offset)
                pieces.append(handle.read(take))
            self.position += take
        return b''.join(pieces)

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        return self.position

    def tell(self):
        return self.position

    def seekable(self):
        return True


def old_bounds(row):
    a, b, c, d, e, f = row['transform'][:6]
    corners = [(a * x + b * y + c, d * x + e * y + f) for x in (0, 512) for y in (0, 512)]
    return min(x for x, _ in corners), min(y for _, y in corners), max(x for x, _ in corners), max(y for _, y in corners)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def prepare(root, protocol_path, old_manifest_path):
    root.mkdir(parents=True, exist_ok=True)
    if (root / 'manifest.json').exists():
        raise FileExistsError('Fresh preparation already completed')
    started = time.monotonic()
    protocol_bytes = protocol_path.read_bytes()
    protocol = json.loads(protocol_bytes)
    config = protocol['fresh_dataset']
    record = json.load(urllib.request.urlopen(config['record'], timeout=60))
    if record['metadata']['license']['id'] != 'cc-by-4.0':
        raise ValueError('Author dataset licence differs from declared source')
    (root / 'source_record.json').write_text(json.dumps(record, indent=2) + '\n')
    source = RangeCache(config['archive_url'], config['archive_bytes'], root / 'raw')
    archive = zipfile.ZipFile(source)
    metadata = archive.read('Dataset/Sentinel1_metadata.csv')
    if hashlib.sha256(metadata).hexdigest() != config['metadata_sha256']:
        raise ValueError('Sampling metadata changed')
    selected = config['tiles']
    names = [f'Dataset/Sentinel1/{folder}/{row["tile_id"]}' for row in selected for folder in ('S1', 'Floodmaps')]
    blocks = set()
    for name in names:
        member = archive.getinfo(name)
        end = min(source.size - 1, member.header_offset + 30 + len(name.encode()) + 65535 + member.compress_size)
        blocks.update(range(member.header_offset // source.BLOCK, end // source.BLOCK + 1))
    print(f'Preparing {len(selected)} metadata-selected tiles; {len(blocks)} cached 8MiB ZIP ranges', flush=True)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(source.block, sorted(blocks)))
    old_bytes = old_manifest_path.read_bytes()
    if hashlib.sha256(old_bytes).hexdigest() != protocol['train_manifest_sha256']:
        raise ValueError('Original spatial exclusion manifest differs')
    old_rows = json.loads(old_bytes)['samples']
    previous = [(row['id'], old_bounds(row)) for row in old_rows]
    samples, excluded = [], []
    ranges = []
    for row in selected:
        key = Path(row['tile_id']).stem
        image_name = f'Dataset/Sentinel1/S1/{row["tile_id"]}'
        label_name = f'Dataset/Sentinel1/Floodmaps/{row["tile_id"]}'
        image_bytes = archive.read(image_name)
        with MemoryFile(image_bytes) as memory, memory.open() as image:
            x = image.read()
            crs, transform = str(image.crs), list(image.transform)
            bounds = transform_bounds(image.crs, 'EPSG:4326', *image.bounds)
        intersections = [identity for identity, bbox in previous if overlaps(bounds, bbox)]
        if intersections:
            excluded.append({'id': key, 'reason': 'Intersects earlier Sen1 footprint before reading fresh reference', 'previous_ids': intersections, 'bounds': bounds})
            continue
        label_bytes = archive.read(label_name)
        with MemoryFile(label_bytes) as memory, memory.open() as label:
            y = label.read(1)
            if str(label.crs) != crs or not np.allclose(list(label.transform), transform, atol=1e-7, rtol=0):
                raise ValueError('Fresh SAR/reference geometry differs')
        if x.shape != (2, 128, 128) or y.shape != (128, 128) or set(np.unique(y).tolist()) - {0, 1, 2, 3, 4, 5, 99}:
            raise ValueError('Fresh data does not match publisher schema')
        db = x * 40 - 30
        ranges.append({'id': key, 'stored_min_by_band': np.nanmin(x, axis=(1, 2)).tolist(),
                       'stored_max_by_band': np.nanmax(x, axis=(1, 2)).tolist(),
                       'restored_db_mean_by_band': np.nanmean(db, axis=(1, 2)).tolist()})
        valid = (y != 99) & np.isfinite(x).all(axis=0)
        y = np.where(valid, np.isin(y, [1, 2, 3, 4, 5]), -1).astype(np.int8)
        x = ((np.clip(np.nan_to_num(db, nan=-30), -30, 0) + 30) / 30).astype(np.float16)
        relative = f'prepared/{key}.npz'
        output = root / relative
        output.parent.mkdir(exist_ok=True)
        np.savez_compressed(output, x=x, y=y)
        samples.append({'id': key, 'activation': row['ems_code'], 'country': row['country'], 'sar_date': row['sentinel_date'],
                        'reference_date': row['floodmap_date'], 'file': relative, 'split': 'test', 'crs': crs,
                        'transform': transform, 'bounds_lonlat': bounds,
                        'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
                        'source_sar_member': image_name, 'source_reference_member': label_name,
                        'source_sar_sha256': hashlib.sha256(image_bytes).hexdigest(),
                        'source_reference_sha256': hashlib.sha256(label_bytes).hexdigest(),
                        'reference_codes': np.unique(y).tolist(), 'valid_pixels': int(valid.sum())})
    if not samples or any(row['sar_date'] < '2021' for row in samples):
        raise ValueError('No independent later-event samples')
    manifest = {'dataset': 'STURM-Flood, author record12748983', 'license': 'CC-BY-4.0',
                'protocol_sha256': hashlib.sha256(protocol_bytes).hexdigest(), 'old_manifest_sha256': hashlib.sha256(old_bytes).hexdigest(),
                'metadata_sha256': config['metadata_sha256'], 'reference': config['reference'], 'normalization': config['normalization'],
                'counts': {'metadata_selected': len(selected), 'retained': len(samples), 'excluded_geometric_overlap': len(excluded)},
                'samples': samples, 'excluded': excluded, 'radiometry_audit': ranges,
                'cached_source_bytes': sum(p.stat().st_size for p in source.cache.glob('*.bin')),
                'seconds': round(time.monotonic() - started, 3),
                'geography': 'Independent later-event external benchmark, not Seattle',
                'sampling_caveat': config['caveat']}
    path = root / 'manifest.json'
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    return {'counts': manifest['counts'], 'manifest_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'seconds': manifest['seconds'], 'cached_source_bytes': manifest['cached_source_bytes']}
