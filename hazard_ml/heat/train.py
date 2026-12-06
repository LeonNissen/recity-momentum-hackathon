"""Train/validate without test rows; score one frozen Seattle heat-map emulator."""

import hashlib
import json
from pathlib import Path
import time

import lightgbm as lgb
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def arrays(rows):
    return np.asarray([r['features'] for r in rows], dtype=float), np.asarray([r['reference_evening_c'] for r in rows])


def metrics(truth, predicted):
    error = np.asarray(predicted) - truth
    return {'samples': len(truth), 'mae_c': float(np.abs(error).mean()),
            'rmse_c': float(np.sqrt(np.square(error).mean())), 'bias_c': float(error.mean())}


def run_trial(trainval_path, leaves, seed, output):
    start = time.monotonic()
    output = Path(output)
    if (output / 'validation.json').exists():
        previous = json.loads((output / 'validation.json').read_text())
        if previous['trainval_sha256'] != sha(trainval_path) or (previous['leaves'], previous['seed']) != (leaves, seed):
            raise ValueError('Existing trial has another input/configuration')
        return previous
    data = json.loads(Path(trainval_path).read_text())
    if any(r['split'] not in ('train', 'val') for r in data['rows']):
        raise ValueError('A trial may not receive test data')
    train = [r for r in data['rows'] if r['split'] == 'train']
    val = [r for r in data['rows'] if r['split'] == 'val']
    if {r['group'] for r in train} & {r['group'] for r in val}:
        raise ValueError('Spatial group leakage')
    x, y = arrays(train)
    vx, vy = arrays(val)
    model = lgb.LGBMRegressor(n_estimators=500, learning_rate=.03, num_leaves=leaves,
                             min_child_samples=40, random_state=seed, n_jobs=4,
                             subsample=.9, subsample_freq=1, deterministic=True,
                             force_col_wise=True, verbosity=-1)
    model.fit(x, y, eval_set=[(vx, vy)], eval_metric='l1', callbacks=[lgb.early_stopping(30, verbose=False)])
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / 'model.txt'
    model.booster_.save_model(str(checkpoint))
    # Only training rows fit both the mean and linear baselines.
    linear = np.linalg.lstsq(np.column_stack((np.ones(len(x)), x)), y, rcond=None)[0]
    report = {'leaves': leaves, 'seed': seed, 'features': data['features'],
              'validation_metrics': metrics(vy, model.predict(vx)), 'validation_ids': [r['id'] for r in val],
              'train_rows': len(train), 'val_rows': len(val), 'test_rows_seen': 0,
              'trainval_sha256': sha(trainval_path), 'checkpoint_sha256': sha(checkpoint),
              'baseline': {'constant_c': float(y.mean()), 'linear_coefficients': linear.tolist()},
              'best_iteration': model.best_iteration_, 'lightgbm_version': lgb.__version__,
              'seconds': round(time.monotonic() - start, 3)}
    (output / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def final(selection_path, trainval_path, test_path, checkpoint_path, output):
    selection = json.loads(Path(selection_path).read_text())
    if not selection.get('frozen') or sha(checkpoint_path) != selection['checkpoint_sha256']:
        raise ValueError('Checkpoint differs from frozen selection')
    if sha(trainval_path) != selection['trainval_sha256'] or sha(test_path) != selection['test_sha256']:
        raise ValueError('Data differs from frozen selection')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'once-only.json').open('x') as handle:
        json.dump({'selection_sha256': sha(selection_path)}, handle)
    trainval = json.loads(Path(trainval_path).read_text())['rows']
    rows = json.loads(Path(test_path).read_text())['rows']
    if any(r['split'] != 'test' for r in rows) or {r['group'] for r in rows} & {r['group'] for r in trainval}:
        raise ValueError('Final data contains non-test rows or shared spatial groups')
    x, y = arrays(rows)
    model = lgb.Booster(model_file=str(checkpoint_path))
    predicted = model.predict(x)
    baseline = selection['baseline']
    linear = np.column_stack((np.ones(len(x)), x)) @ np.asarray(baseline['linear_coefficients'])
    report = {'task': 'Seattle published evening heat-map emulation, not independently measured future heat risk',
              'city': 'Seattle', 'reference_date': '2020-07-27', 'units': 'Celsius',
              'selection_sha256': sha(selection_path), 'selection': selection,
              'test_metrics': metrics(y, predicted),
              'constant_baseline': metrics(y, np.full(len(y), baseline['constant_c'])),
              'linear_baseline': metrics(y, linear),
              'groups': len({r['group'] for r in rows}),
              'examples': [{**row, 'prediction_c': float(prediction), 'linear_prediction_c': float(linear_prediction)}
                           for row, prediction, linear_prediction in zip(rows, predicted, linear)]}
    (output / 'metrics.json').write_text(json.dumps(report, indent=2) + '\n')
    return report
