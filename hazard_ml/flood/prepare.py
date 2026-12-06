"""Freeze and prepare the author-released, CC-BY-4.0 modified Sen1Floods11 subset."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile
import zlib

import numpy as np
from rasterio.io import MemoryFile

ROOT = Path(__file__).resolve().parent
RECORD = 'https://zenodo.org/api/records/7946594'
BASE = 'https://storage.googleapis.com/sen1floods11/v1.1/'
PROTOCOL = {
    'dataset': 'Modified Sen1Floods11 Dataset for Change Detection, Zenodo 7946594',
    'doi': '10.5281/zenodo.7946594', 'license': 'CC-BY-4.0 as declared by author release',
    'creator': 'Ritu Yadav, KTH; underlying Sen1Floods11 by Bonafilia et al., Cloud to Street',
    'task': 'Post-event two-channel SAR binary label segmentation; label semantics audited in preparation',
    'split': 'Entire Bolivia event test; entire India event validation; all other events train',
    'models': ['unet-resnet18-scratch', 'unet-resnet18-imagenet'], 'seeds': [0, 1],
    'epochs': 30, 'batch_size': 8, 'crop_size': 256, 'learning_rate': .0003,
    'threshold': .5, 'checkpoint_selection': 'maximum validation water IoU, tie validation loss',
    'trial_selection': 'maximum validation water IoU; tie model name then seed',
    'baseline_selection': 'VH threshold from -30 to -5 dB in 0.5 dB increments, validation IoU only',
    'final_rule': 'Freeze model/checkpoint and baseline threshold hashes before once-only Bolivia score',
    'normalization': 'Fixed clip SAR dB to [-30, 0], map to [0, 1]; nonfinite/invalid input to -30',
    'geography': 'External flood-event benchmark; no Seattle transfer validation',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def download(url, path, max_bytes):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.partial')
    with urllib.request.urlopen(url, timeout=120) as response, temp.open('wb') as target:
        total = 0
        while block := response.read(1024 * 1024):
            total += len(block)
            if total > max_bytes:
                raise ValueError(f'Download exceeds fixed byte cap: {url}')
            target.write(block)
    temp.rename(path)


def split_for(name):
    event = name.split('_')[0]
    return 'test' if event == 'Bolivia' else 'val' if event == 'India' else 'train'


class RemoteZip(io.RawIOBase):
    """Read the public author ZIP central directory without a 730 MB sequential transfer."""
    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        return self.position

    def tell(self):
        return self.position

    def read(self, size=-1):
        size = self.size - self.position if size < 0 else size
        if not size:
            return b''
        request = urllib.request.Request(self.url, headers={'Range': f'bytes={self.position}-{self.position + size - 1}'})
        with urllib.request.urlopen(request, timeout=60) as response:
            if response.status != 206:
                raise ValueError('ZIP metadata request did not honour bounded HTTP range')
            data = response.read(size)
        self.position += len(data)
        return data

    def seekable(self):
        return True


def download_sar_member(item, root):
    key, member = item
    name = Path(member.filename).name
    url = BASE + 'data/flood_events/HandLabeled/S1Hand/' + name
    path = root / 'raw' / 'sar' / name
    download(url, path, member.file_size + 1024)
    payload = path.read_bytes()
    # Check byte count and ZIP integrity against the author release; SHA-256 is recorded separately.
    if len(payload) != member.file_size or zlib.crc32(payload) != member.CRC:
        raise ValueError(f'GCS object differs from the author-released ZIP member: {key}')
    return key, {'path': path, 'zip_member': member.filename, 'url': url, 'zip_crc32': f'{member.CRC:08x}'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True, exist_ok=True)
    protocol = root / 'protocol.json'
    if protocol.exists() and json.loads(protocol.read_text()) != PROTOCOL:
        raise ValueError('Refusing to change frozen protocol')
    protocol.write_text(json.dumps(PROTOCOL, indent=2) + '\n')
    if (root / 'manifest.json').exists():
        raise ValueError('Refusing to overwrite completed preparation')
    record = json.load(urllib.request.urlopen(RECORD, timeout=60))
    (root / 'source_record.json').write_text(json.dumps(record, indent=2) + '\n')
    wanted = {file['key']: file for file in record['files'] if file['key'].startswith(('Labels-', 'POST_S1-'))}
    label_record = next(item for name, item in wanted.items() if name.startswith('Labels-'))
    sar_record = next(item for name, item in wanted.items() if name.startswith('POST_S1-'))
    download(label_record['links']['self'], root / 'raw' / label_record['key'], label_record['size'] + 1024)
    labels_file = root / 'raw' / next(name for name in wanted if name.startswith('Labels-'))
    with zipfile.ZipFile(RemoteZip(sar_record['links']['self'], sar_record['size'])) as sar:
        sar_entries = {Path(info.filename).name.split('_S1')[0]: info for info in sar.infolist() if info.filename.lower().endswith('.tif')}
    with ThreadPoolExecutor(max_workers=12) as pool:
        sar_members = dict(pool.map(lambda item: download_sar_member(item, root), sar_entries.items()))
    with zipfile.ZipFile(labels_file) as labels:
        label_names = {Path(n).name.split('_Label')[0]: n for n in labels.namelist() if n.lower().endswith('.tif')}
        sar_names = {key: item['zip_member'] for key, item in sar_members.items()}
        print('Archives', len(label_names), len(sar_names), list(label_names.items())[:2], list(sar_names.items())[:2], flush=True)
        if set(label_names) != set(sar_names):
            raise ValueError('SAR and label IDs differ; no silent dropping')
        samples = []
        for key in sorted(label_names):
            raw_label, raw_sar = labels.read(label_names[key]), sar_members[key]['path'].read_bytes()
            with MemoryFile(raw_label) as memory, memory.open() as source:
                y = source.read(1)
                transform, crs = list(source.transform), str(source.crs)
            with MemoryFile(raw_sar) as memory, memory.open() as source:
                x = source.read()
                masks = source.read_masks()
                if not np.allclose(list(source.transform), transform, atol=1e-12, rtol=0) or str(source.crs) != crs or x.shape[1:] != y.shape:
                    raise ValueError(f'SAR/label alignment differs: {key}')
            if set(np.unique(y).tolist()) - {-1, 0, 1} or x.shape[0] != 2 or y.shape != (512, 512):
                raise ValueError(f'Unexpected labels/channels/shape: {key}, {np.unique(y)}, {x.shape}')
            valid = np.isin(y, [0, 1]) & np.isfinite(x).all(axis=0) & (masks > 0).all(axis=0)
            y = np.where(valid, y, -1).astype(np.int8)
            x = np.nan_to_num(x, nan=-30, posinf=0, neginf=-30)
            x = ((np.clip(x, -30, 0) + 30) / 30).astype(np.float16)
            relative = f'prepared/{split_for(key)}/{key}.npz'
            output = root / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(output, x=x, y=y)
            samples.append({'id': key, 'event': key.split('_')[0], 'split': split_for(key), 'file': relative,
                            'source_sar_member': sar_names[key], 'source_label_member': label_names[key],
                            'source_sar_url': sar_members[key]['url'], 'author_zip_crc32': sar_members[key]['zip_crc32'],
                            'source_sar_sha256': hashlib.sha256(raw_sar).hexdigest(),
                            'source_label_sha256': hashlib.sha256(raw_label).hexdigest(),
                            'sha256': sha(output), 'shape': [2, 512, 512], 'transform': transform, 'crs': crs,
                            'valid_pixels': int(valid.sum()), 'water_pixels': int((y == 1).sum())})
    counts = {s: sum(row['split'] == s for row in samples) for s in ('train', 'val', 'test')}
    if counts != {'train': 363, 'val': 68, 'test': 15}:
        raise ValueError(f'Unexpected complete event split: {counts}')
    manifest = {'protocol_sha256': sha(protocol), 'dataset': PROTOCOL['dataset'], 'license': PROTOCOL['license'],
                'source_record': RECORD, 'counts': counts, 'samples': samples,
                'source_archives': {labels_file.name: {'sha256': sha(labels_file), 'bytes': labels_file.stat().st_size,
                                                     'url': label_record['links']['self']},
                                    sar_record['key']: {'archive_checksum_from_author': sar_record['checksum'], 'bytes': sar_record['size'],
                                                       'url': sar_record['links']['self'],
                                                       'retrieval': 'ZIP central-directory metadata only; every individual GCS member verified identical by byte count and ZIP CRC32'}},
                'audit': {'event_disjoint': True, 'unique_source_sar_hashes': len({r['source_sar_sha256'] for r in samples}),
                          'unique_source_label_hashes': len({r['source_label_sha256'] for r in samples})}}
    (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'counts': counts, 'manifest_sha256': sha(root / 'manifest.json'), 'bytes': sum(x['bytes'] for x in manifest['source_archives'].values())}), flush=True)


if __name__ == '__main__':
    main()
