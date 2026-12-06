"""Prepare complete timestamp-aligned forecast curves, never fitted/smoothed data."""

import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Forecast timestamps must include a timezone')
    return int(parsed.astimezone(timezone.utc).timestamp() * 1000)


def initial_curves(base):
    summary = json.loads((base / 'timeseries/results/final_summary.json').read_text())
    studies = {}
    for report in summary['results']:
        study = 'water' if report['kind'] == 'water' else report['variant']
        horizon = str(report['horizon_hours'])
        path = base / 'timeseries/results/final' / f"{report['task']}.csv.gz"
        if hashlib.sha256(path.read_bytes()).hexdigest() != report['predictions_sha256']:
            raise ValueError('Forecast curve CSV differs from its scored receipt')
        with gzip.open(path, 'rt') as handle:
            rows = list(csv.DictReader(handle))
        origins = [timestamp(r['']) for r in rows]
        targets = [timestamp(r['target_utc']) for r in rows]
        if len(rows) != report['model']['samples'] or len(set(origins)) != len(rows):
            raise ValueError('Incomplete or repeated forecast origins')
        if any(t - o != int(horizon) * 3600000 for o, t in zip(origins, targets)):
            raise ValueError('Forecast horizon and plotted target timestamp differ')
        actual = [float(r['actual']) for r in rows]
        group = studies.setdefault(study, {'units': report['units'], 'horizons': {}})
        curve = group['horizons'].setdefault(horizon, {'origin_utc': origins, 'target_utc': targets,
                                                      'actual': actual, 'models': {}})
        if (curve['origin_utc'], curve['target_utc'], curve['actual']) != (origins, targets, actual):
            raise ValueError('Compared models use different plotted observations')
        name = report['variant'] if study == 'water' else 'lightgbm'
        curve['models'][name] = [float(r['prediction']) for r in rows]
        names = ['surge_persistence', 'tide_only'] if study == 'water' else ['persistence', 'seasonal_day', 'seasonal_week']
        for name in names:
            curve['models'][name] = [float(r[name]) for r in rows]
    return {'id': 'initial', 'label': 'Initial · water 2024–25 / power 2025', 'studies': studies,
            'note': 'Earlier frozen test cohort, now development evidence. Values are the saved, scored predictions.'}


def normalise(dataset):
    for study in dataset['studies'].values():
        for horizon, curve in study['horizons'].items():
            for key in ('origin_utc', 'target_utc'):
                curve[key] = [timestamp(t) if isinstance(t, str) else t for t in curve[key]]
            size = len(curve['actual'])
            arrays = [curve['origin_utc'], curve['target_utc'], *curve['models'].values()]
            if any(len(array) != size for array in arrays):
                raise ValueError('Forecast plot arrays have different lengths')
            if any(not math.isfinite(value) for array in [curve['actual'], *curve['models'].values()] for value in array):
                raise ValueError('Nonfinite actual or forecast values cannot enter the plots')
            if any(t - o != int(horizon) * 3600000 for o, t in zip(curve['origin_utc'], curve['target_utc'])):
                raise ValueError('Incorrect plot origin/target alignment')
            if any(b <= a for a, b in zip(curve['target_utc'], curve['target_utc'][1:])):
                raise ValueError('Forecast plot target timestamps must be strictly increasing')
    return dataset


def export_curves(base: Path, output: Path):
    datasets = [normalise(initial_curves(base))]
    scale = base / 'timeseries_scale/results/curves.json'
    if scale.exists():
        data = json.loads(scale.read_text())
        datasets.append(normalise({**data, 'id': 'scale', 'label': 'Larger models · fresh 2026 test',
                                   'note': 'January–October 2026, excluded from our fine-tuning and validation. Pretrained-corpus overlap is separately documented.'}))
    output.write_text(json.dumps({'datasets': datasets}, separators=(',', ':')) + '\n')
    return len(datasets)
