"""Export every final chip, including failures, as a georeferenced mask and review PNGs."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio
from rasterio.transform import Affine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root
    report = json.loads((root / 'results/final/metrics.json').read_text())
    manifest_bytes = (root / 'manifest.json').read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != report['setup']['manifest_sha256']:
        raise ValueError('Final review manifest differs from scored data')
    manifest = json.loads(manifest_bytes)
    rows = {r['id']: r for r in manifest['samples'] if r['split'] == 'test'}
    if len(report['test_chips']) != len(rows) or {r['id'] for r in report['test_chips']} != set(rows):
        raise ValueError('All final examples must remain in the gallery')
    output = root / 'results/review'
    output.mkdir(exist_ok=True)
    pred_dir = root / 'results/pred'
    pred_dir.mkdir(exist_ok=True)
    examples = []
    for score in report['test_chips']:
        key = score['id']
        row = rows[key]
        source = root / row['file']
        if hashlib.sha256(source.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Prepared input was replaced after scoring')
        with np.load(source) as data:
            x, y = data['x'], data['y']
        with np.load(root / 'results/final' / f'{key}.npz') as data:
            prediction = data['prediction']
        if prediction.shape != y.shape:
            raise ValueError('Prediction/reference alignment differs')
        valid = y >= 0
        predicted_water = prediction == 1
        counts = {'tp': int(((y == 1) & predicted_water).sum()),
                  'fp': int(((y == 0) & predicted_water).sum()),
                  'fn': int(((y == 1) & ~predicted_water).sum()),
                  'tn': int(((y == 0) & ~predicted_water).sum())}
        if any(counts[key] != score[key] for key in counts):
            raise ValueError('Review mask does not reproduce the final per-chip confusion counts')
        sar = np.repeat((x[1] * 255).astype(np.uint8)[..., None], 3, axis=2)
        truth = np.full((*y.shape, 3), [28, 34, 41], dtype=np.uint8)
        predicted = truth.copy()
        truth[y == 1] = [34, 143, 230]
        predicted[(prediction == 1) & valid] = [36, 192, 210]
        truth[~valid] = [112, 112, 112]
        predicted[~valid] = [112, 112, 112]
        for suffix, pixels in [('sar', sar), ('reference', truth), ('prediction', predicted)]:
            Image.fromarray(pixels).save(output / f'{key}_{suffix}.png')
        masked = np.where(valid, prediction, 255).astype(np.uint8)
        path = pred_dir / f'{key}.tif'
        with rasterio.open(path, 'w', driver='GTiff', height=y.shape[0], width=y.shape[1], count=1,
                           dtype='uint8', nodata=255, crs=row['crs'], transform=Affine(*row['transform'][:6]), compress='lzw') as target:
            target.write(masked, 1)
        examples.append({**score, 'sar_image': f'{key}_sar.png', 'reference_image': f'{key}_reference.png',
                         'prediction_image': f'{key}_prediction.png', 'prediction_raster': f'../pred/{key}.tif',
                         'event': 'Bolivia', 'split': 'test', 'source_url': row['source_sar_url']})
    data = {'task': 'Post-event SAR surface water, not flood depth or newly flooded-only land',
            'geography': 'Bolivia external event test; no Seattle accuracy measured',
            'source': 'Yadav (2023), Modified Sen1Floods11, doi:10.5281/zenodo.7946594; Bonafilia et al. (2020)',
            'license': 'CC-BY-4.0 as declared in author release',
            'license_url': 'https://creativecommons.org/licenses/by/4.0/',
            'image_modifications': 'VH SAR dB clipped [-30,0] mapped to grayscale; annotations/predictions coloured; invalid reference pixels gray',
            'legend': {'reference_water': '#228fe6', 'predicted_water': '#24c0d2', 'non_water': '#1c2229', 'invalid': '#707070'},
            'test_metrics': report['test_metrics'], 'vh_threshold_baseline': report['vh_threshold_baseline'],
            'examples': examples}
    (output / 'data.json').write_text(json.dumps(data, indent=2) + '\n')
    print(f'Exported all {len(examples)} held-out radar examples and georeferenced masks')


if __name__ == '__main__':
    main()
