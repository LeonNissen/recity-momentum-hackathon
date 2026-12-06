"""Reconstruct frozen development predictions, never refit or tune on 2026."""

import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCALE = HERE.parent / 'timeseries_scale'
HORIZONS = (1, 6, 24)


def read_json(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seconds(value):
    value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if value.tzinfo is None:
        raise ValueError('UTC/timezone offset is required')
    return int(value.timestamp())


def iso(value):
    return datetime.fromtimestamp(value, timezone.utc).isoformat().replace('+00:00', 'Z')


def csv_rows(path):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt') as handle:
        return list(csv.DictReader(handle))


def full_truth():
    values = {}
    for split in ('train', 'val', 'test'):
        path = SCALE / 'data' / f'water_{split}.csv.gz'
        manifest = read_json(SCALE / 'data/manifest.json')
        if sha(path) != manifest['data_sha256'][path.name]:
            raise ValueError('Gauge source hash changed')
        for row in csv_rows(path):
            timestamp = seconds(row[''])
            if timestamp in values:
                raise ValueError('Repeated gauge reference hour')
            values[timestamp] = float(row['level']) if row['level'] else None
    return values


def wide_rows(path):
    output = {h: [] for h in HORIZONS}
    for row in csv_rows(path):
        origin = seconds(row.get('origin_utc', row.get('origin', row.get(''))))
        for h in HORIZONS:
            output[h].append({'origin': origin, 'target': origin + h * 3600,
                              'actual': float(row[f'actual_h{h}']), 'prediction': float(row[f'prediction_h{h}'])})
    return output


def prepare():
    import lightgbm as lgb
    import numpy as np
    from hazard_ml.timeseries import train as base
    from hazard_ml.timeseries_scale import data
    from hazard_ml.extreme_water.events import calibrate

    target = HERE / 'posthoc_data'
    receipt_path = target / 'receipt.json'
    if receipt_path.exists():
        raise FileExistsError('Frozen development reconstruction already exists')
    selected = read_json(SCALE / 'results/selection.json')['selected']['water']
    neural_csv = target / 'chronos2-validation-2025.csv.gz'
    if sha(neural_csv) != selected['validation']['predictions_sha256']:
        raise ValueError('Downloaded neural development predictions differ from frozen receipt')
    models = {'chronos2_finetuned': wide_rows(neural_csv),
              **{name: {h: [] for h in HORIZONS} for name in
                 ('lightgbm_refit', 'surge_persistence', 'level_persistence', 'tide_only')}}
    # No 2026 file is opened in the development baseline reconstruction.
    water, _, studies = data.series_frames(SCALE / 'data', final=False)
    origins = studies['water'].index[data.common_mask(studies['water'], 'val')]
    hashes = {neural_csv.name: sha(neural_csv)}
    for h in HORIZONS:
        matrices, _, offset, actual, _, baselines = base.water_features(water, h)
        checkpoint = target / f'gbm-h{h}.txt'
        config = selected['baselines'][str(h)]
        if sha(checkpoint) != config['checkpoint_sha256']:
            raise ValueError('Downloaded LightGBM checkpoint differs from frozen selection')
        booster = lgb.Booster(model_file=str(checkpoint))
        prediction = booster.predict(matrices['gauge_weather'].loc[origins]) + offset.loc[origins].to_numpy()
        error = float(np.abs(prediction - actual.loc[origins].to_numpy()).mean())
        if abs(error - config['validation']['mae']) > 1e-9:
            raise ValueError('Reconstructed baseline fails its frozen development MAE')
        for i, timestamp in enumerate(origins):
            origin = int(timestamp.timestamp())
            reference = float(actual.loc[timestamp])
            neural = models['chronos2_finetuned'][h][i]
            if neural['origin'] != origin or abs(neural['actual'] - reference) > 1e-9:
                raise ValueError('Development comparison cohorts differ')
            for name, value in [('lightgbm_refit', prediction[i]),
                                *[(name, baselines.loc[timestamp, name]) for name in
                                  ('surge_persistence', 'level_persistence', 'tide_only')]]:
                models[name][h].append({'origin': origin, 'target': origin + h * 3600,
                                        'actual': reference, 'prediction': float(value)})
        hashes[checkpoint.name] = sha(checkpoint)
    calibration = {name: {str(h): calibrate(rows[h]) for h in HORIZONS} for name, rows in models.items()}
    serialized = {name: {str(h): rows[h] for h in HORIZONS} for name, rows in models.items()}
    path = target / 'development-2025.json.gz'
    with gzip.GzipFile(filename=path, mode='wb', mtime=0) as handle:
        handle.write((json.dumps(serialized, separators=(',', ':')) + '\n').encode())
    calibration_path = target / 'calibration.json'
    calibration_path.write_text(json.dumps({'period': '2025', 'historical_minor_reference_hours': 0,
                                           'caveat': 'Also used for original checkpoint selection; no independent extreme-tail coverage guarantee',
                                           'models': calibration}, indent=2) + '\n')
    receipt_path.write_text(json.dumps({'created_utc': datetime.now(timezone.utc).isoformat(),
                                        'source_volume': 'momentum-seattle-timeseries-scale-v1',
                                        'source_run': 'chronos-scale-20261205-v1',
                                        'selection_sha256': sha(SCALE / 'results/selection.json'),
                                        'protocol_sha256': sha(HERE / 'analysis_protocol.json'),
                                        'downloaded_sha256': hashes, 'development_sha256': sha(path),
                                        'calibration_sha256': sha(calibration_path),
                                        'refit': False, 'fresh_test_opened_for_reconstruction': False,
                                        'sampling_hours': 3, 'origins': len(origins)}, indent=2) + '\n')
    print(json.dumps({'development_origins': len(origins), 'calibration': calibration}))


def frozen_2026():
    """Retain every already-fixed model, with no re-selection on extreme-event outcomes."""
    import pandas as pd
    from hazard_ml.timeseries import train as base
    from hazard_ml.timeseries_scale import data

    output = {}
    report = read_json(SCALE / 'results/final_water.json')
    for name in ('chronos2_finetuned', 'chronos2_zero_shot', 'chronos3_zero_shot', 'lightgbm_refit'):
        path = SCALE / f'results/final/water/{name}-water.csv.gz'
        if sha(path) != report['models'][name]['predictions_sha256']:
            raise ValueError('Frozen final forecast CSV differs from original scoring receipt')
        output[name] = wide_rows(path)
    path = SCALE / 'results/aux_final/water/chronos3_large_zero_shot-water.csv.gz'
    if sha(path) != read_json(SCALE / 'results/aux_final_water.json')['model']['predictions_sha256']:
        raise ValueError('Frozen auxiliary CSV differs from original scoring receipt')
    output['chronos3_large_zero_shot'] = wide_rows(path)
    for name, horizons in output.items():
        for h, rows in horizons.items():
            expected = [(r['origin'], r['actual']) for r in output['chronos2_finetuned'][h]]
            if [(r['origin'], r['actual']) for r in rows] != expected:
                raise ValueError(f'Frozen model cohort differs: {name}')
    water, _, _ = data.series_frames(SCALE / 'data', final=True)
    for name in ('surge_persistence', 'level_persistence', 'tide_only'):
        output[name] = {h: [] for h in HORIZONS}
    for h in HORIZONS:
        _, _, _, _, _, baselines = base.water_features(water, h)
        for row in output['chronos2_finetuned'][h]:
            origin = pd.Timestamp(row['origin'], unit='s', tz='UTC')
            for name in ('surge_persistence', 'level_persistence', 'tide_only'):
                output[name][h].append({**row, 'prediction': float(baselines.loc[origin, name])})
    return output


if __name__ == '__main__':
    prepare()
