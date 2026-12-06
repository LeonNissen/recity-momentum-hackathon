"""Render all independent fresh cases, including the stronger fixed original comparator."""

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.transform import Affine

HERE = Path(__file__).resolve().parent


def confusion(y, prediction):
    positive = prediction == 1
    return {'tp': int(((y == 1) & positive).sum()), 'fp': int(((y == 0) & positive).sum()),
            'fn': int(((y == 1) & ~positive).sum()), 'tn': int(((y == 0) & ~positive).sum())}


def main():
    raw_manifest = (HERE / 'results/fresh_manifest.json').read_bytes()
    manifest = json.loads(raw_manifest)
    result = json.loads((HERE / 'results/fresh-final/metrics.json').read_text())
    if hashlib.sha256(raw_manifest).hexdigest() != result['setup']['fresh_manifest_sha256']:
        raise ValueError('Fresh review dataset differs from scored data')
    rows = {r['id']: r for r in manifest['samples']}
    if len(result['test_chips']) != len(rows) or {r['id'] for r in result['test_chips']} != set(rows):
        raise ValueError('The review must retain all fresh predictions and failures')
    output, rasters = HERE / 'results/review', HERE / 'results/pred'
    output.mkdir(exist_ok=True)
    rasters.mkdir(exist_ok=True)
    examples = []
    for score in result['test_chips']:
        key, row = score['id'], rows[score['id']]
        source = HERE / row['file']
        if hashlib.sha256(source.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Fresh prepared input hash differs')
        with np.load(source) as values:
            x, y = values['x'], values['y']
        with np.load(HERE / 'results/fresh-final' / f'{key}.npz') as values:
            prediction, baseline = values['prediction'], values['baseline']
        for label, mask in [('model', prediction), ('baseline', baseline)]:
            if any(value != score[label][name] for name, value in confusion(y, mask).items()):
                raise ValueError('Review does not reproduce canonical final confusion counts')
        valid = y >= 0
        sar = np.repeat((x[1] * 255).astype(np.uint8)[..., None], 3, axis=2)
        images = {'sar': sar}
        for suffix, mask, colour in [('reference', y == 1, [34, 143, 230]),
                                     ('prediction', prediction == 1, [36, 192, 210]),
                                     ('baseline', baseline == 1, [109, 206, 139])]:
            pixels = np.full((*y.shape, 3), [28, 34, 41], dtype=np.uint8)
            pixels[mask & valid] = colour
            pixels[~valid] = [112, 112, 112]
            images[suffix] = pixels
        for suffix, pixels in images.items():
            Image.fromarray(pixels).save(output / f'{key}_{suffix}.png')
        for suffix, mask in [('larger', prediction), ('original', baseline)]:
            with rasterio.open(rasters / f'{key}_{suffix}.tif', 'w', driver='GTiff', width=y.shape[1], height=y.shape[0],
                               count=1, dtype='uint8', crs=row['crs'], transform=Affine(*row['transform'][:6]),
                               nodata=255, compress='lzw') as target:
                target.write(np.where(valid, mask, 255).astype(np.uint8), 1)
        examples.append({**score, 'sar_image': f'{key}_sar.png', 'reference_image': f'{key}_reference.png',
                         'prediction_image': f'{key}_prediction.png', 'baseline_image': f'{key}_baseline.png',
                         'event': row['activation'], 'country': row['country'], 'split': 'test',
                         'source_url': 'https://doi.org/10.5281/zenodo.12748983',
                         'delta_water_iou': score['model']['water_iou'] - score['baseline']['water_iou']})
    gallery = {'task': 'Fresh external surface-water comparison, not Seattle flood prediction',
               'source': 'Notarangelo, Wirion & van Winsen (2025), STURM-Flood, doi:10.5281/zenodo.12748983; CEMS reference',
               'license': 'CC-BY-4.0 dataset author record', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
               'image_modifications': 'Publisher VV/VH minmax reversed to dB, fixed [-30,0] grayscale; water masks coloured; no labels used to choose examples',
               'geography': '233 tiles, 15 2021+ activation IDs, no intersection with earlier Sen1 chip footprints; activation IDs are not independent storms',
               'caveat': 'Publisher retains water-containing tiles; CEMS masks combine permanent and flood water. Metadata floodmap_date/sentinel_date offsets exceed48h for103/233 cases (max299.8h); exact acquisition meanings unverified, not guaranteed contemporaneous ground truth. All cases retained. Not representative all-land search.',
               'promotion': {'status': 'not_promoted', 'recommended': 'Fixed original ResNet18 U-Net',
                             'reason': 'Larger validation-selected model has lower fresh pooled water IoU than the original'},
               'test_metrics': result['test_metrics'], 'fixed_original_baseline': result['fixed_original_baseline'],
               'fixed_vh_baseline': result['fixed_vh_baseline'], 'examples': examples}
    (output / 'data.json').write_text(json.dumps(gallery, indent=2) + '\n')
    print(f'Review exported all {len(examples)} fresh cases and both georeferenced model masks')


if __name__ == '__main__':
    main()
