"""Development-only blend selection, independent margins, then a known historical replay.

Each stage writes a new exclusive receipt. No training, GPU, network or page edits.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

from hazard_ml.extreme_water import events
from hazard_ml.extreme_water.posthoc import HORIZONS, csv_rows, read_json, seconds, sha

HERE = Path(__file__).resolve().parent
HISTORY = HERE / 'historical_results'
OUTPUT = HERE / 'iteration_results'
INPUTS = ('chronos2_finetuned', 'lightgbm_weather', 'chronos2_native_q90', 'tide_only')
WEIGHTS = tuple(i / 20 for i in range(21))


def now():
    return datetime.now(timezone.utc).isoformat()


def write_new(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def require_year(row, year, horizon):
    if (datetime.fromtimestamp(row['origin'], timezone.utc).year != year
            or datetime.fromtimestamp(row['target'], timezone.utc).year != year
            or row['target'] - row['origin'] != horizon * events.HOUR
            or any(not math.isfinite(row[k]) for k in ('actual', 'prediction'))):
        raise ValueError('Wrong year, horizon or nonfinite forecast')


def load_year(year):
    if year not in (2020, 2021, 2022, 2023, 2024):
        raise ValueError('Year outside registered splits')
    folder = HISTORY / ('selection_2020' if year == 2020 else f'year-{year}')
    metrics = read_json(folder / 'metrics.json')
    if metrics['year'] != year:
        raise ValueError('Receipt year differs')
    source = HERE / f'historical_data/water-{year}.csv.gz'
    if sha(source) != read_json(HERE / 'historical_data/manifest.json')['data_sha256'][source.name]:
        raise ValueError('Reference hash differs from original manifest')
    truth = {seconds(r['']): float(r['level']) if r['level'] else None for r in csv_rows(source)}
    models, hashes = {}, {str(folder.relative_to(HERE) / 'metrics.json'): sha(folder / 'metrics.json'),
                         str(source.relative_to(HERE)): sha(source)}
    receipts = dict(metrics['models'])
    if year == 2020:
        # The original selection export indexes trees in metrics.json and copies
        # neural CSVs from the selected trial, whose validation.json owns their hashes.
        selected = read_json(HISTORY / 'selection.json')['neural']
        validation = HISTORY / 'trials' / selected['trial'] / 'validation.json'
        if sha(validation) != selected['validation_report_sha256']:
            raise ValueError('Selected neural validation receipt changed')
        report = read_json(validation)
        hashes[str(validation.relative_to(HERE))] = sha(validation)
        receipts.update(chronos2_finetuned=report['validation'], chronos2_native_q90=report['native_q90'])
    for name in INPUTS:
        receipt = receipts[name]
        path = folder / receipt['file']
        if sha(path) != receipt['sha256']:
            raise ValueError('Prediction hash differs from original receipt')
        hashes[str(path.relative_to(HERE))] = sha(path)
        models[name] = {h: [] for h in HORIZONS}
        for raw in csv_rows(path):
            for h in HORIZONS:
                row = {'origin': seconds(raw['origin_utc']), 'target': seconds(raw[f'target_h{h}_utc']),
                       'actual': float(raw[f'actual_h{h}']), 'prediction': float(raw[f'prediction_h{h}'])}
                require_year(row, year, h)
                if truth.get(row['target']) != row['actual']:
                    raise ValueError('Exact target observation differs')
                models[name][h].append(row)
        for h, rows in models[name].items():
            if len(rows) != receipt['origins'] or len({r['origin'] for r in rows}) != len(rows):
                raise ValueError('Cohort count or unique origins differ')
            expected = [(r['origin'], r['target'], r['actual']) for r in models[INPUTS[0]][h]]
            if [(r['origin'], r['target'], r['actual']) for r in rows] != expected:
                raise ValueError('Comparison cohorts differ')
    return models, hashes


def blend(neural, tree, weight):
    if not 0 <= weight <= 1 or not neural or len(neural) != len(tree):
        raise ValueError('Blend requires aligned nonempty cohorts and convex weights')
    result = []
    for a, b in zip(neural, tree):
        if any(a[k] != b[k] for k in ('origin', 'target', 'actual')):
            raise ValueError('Blend cohorts differ')
        result.append({**a, 'prediction': weight * a['prediction'] + (1 - weight) * b['prediction']})
    return result


def select_weight(neural, tree, tide, objective):
    """Twenty-one predeclared convex weights; exact ties choose less neural weight."""
    if objective not in ('mae', 'surge_weighted_mae'):
        raise ValueError('Unknown selection objective')
    # Use a fixed 10x weight on the top-decile *observed residual* in 2020 only.
    blend(neural, tide, .5)  # Fail closed on tide/reference alignment, too.
    residuals = [r['actual'] - t['prediction'] for r, t in zip(neural, tide)]
    cutoff = events.higher_quantile(residuals, .9)
    importance = [10 if objective == 'surge_weighted_mae' and e >= cutoff else 1 for e in residuals]
    trials = []
    for weight in WEIGHTS:
        rows = blend(neural, tree, weight)
        error = sum(w * abs(r['prediction'] - r['actual']) for w, r in zip(importance, rows)) / sum(importance)
        trials.append({'neural_weight': weight, 'objective_m': error})
    best = min(trials, key=lambda r: (r['objective_m'], r['neural_weight']))
    return {**best, 'trials': trials, 'samples': len(neural), 'surge_cutoff_m': cutoff,
            'high_surge_samples': sum(e >= cutoff for e in residuals)}


def derived(models, selection):
    output = {k: models[k] for k in INPUTS if k != 'tide_only'}
    for name in ('blend_mae', 'blend_surge'):
        output[name] = {h: blend(models['chronos2_finetuned'][h], models['lightgbm_weather'][h],
                                 selection['models'][name][str(h)]['neural_weight']) for h in HORIZONS}
    return output


def verify_protocol(output):
    protocol = read_json(output / 'protocol.json')
    for path, digest in protocol['source_sha256'].items():
        if sha(HERE / path) != digest:
            raise ValueError('Frozen experiment source changed')
    return protocol


def verify_chain(output):
    protocol = verify_protocol(output)
    selection = read_json(output / 'selection.json')
    if selection['protocol_sha256'] != sha(output / 'protocol.json'):
        raise ValueError('Frozen selection protocol changed')
    for path, digest in selection['input_sha256'].items():
        if sha(HERE / path) != digest:
            raise ValueError('Frozen development input changed')
    return protocol, selection


def register(output):
    output.mkdir(parents=True, exist_ok=True)
    paths = ('iteration.py', 'events.py', 'posthoc.py', 'analysis_protocol.json',
             'historical_results/selection.json', 'historical_data/manifest.json')
    write_new(output / 'protocol.json', {
        'ticket': 'i183', 'created_utc': now(), 'local_adaptation_years': [2016, 2017, 2018, 2019],
        'selection_year': 2020, 'margin_year': 2021, 'replay_years': [2022, 2023, 2024],
        'neural_weights': WEIGHTS, 'tie_break': 'less neural weight',
        'objectives': ['all-hour MAE', 'MAE with 10x weight on top-decile observed surge in 2020'],
        'policies': ['point/unaltered native q0.9', 'nonnegative 2021 empirical q0.9 residual margin'],
        'event_rules': 'Unchanged analysis_protocol.json and events.py; all three thresholds and horizons',
        'source_sha256': {path: sha(HERE / path) for path in paths},
        'evidence_boundary': 'Follow-up on already-known 2022–2024 replay, not a fresh blind test. '
                             'No new training, foundation-pretraining overlap unknown, no operational promotion.',
        'budget': {'new_modal_apps': 0, 'planned_new_metered_compute_usd': 0,
                   'task_ceiling_usd': 40, 'workspace_stop_usd': 150, 'felix_hackathon_cap_usd': 170}})


def select(output):
    verify_protocol(output)
    models, hashes = load_year(2020)
    choices = {}
    for name, objective in [('blend_mae', 'mae'), ('blend_surge', 'surge_weighted_mae')]:
        choices[name] = {str(h): select_weight(models['chronos2_finetuned'][h], models['lightgbm_weather'][h],
                                              models['tide_only'][h], objective) for h in HORIZONS}
    write_new(output / 'selection.json', {'created_utc': now(), 'selection_year': 2020,
              'protocol_sha256': sha(output / 'protocol.json'), 'input_sha256': hashes, 'models': choices})


def calibrate(output):
    _, selection = verify_chain(output)
    models, hashes = load_year(2021)
    values = {name: {str(h): events.calibrate(rows[h]) for h in HORIZONS}
              for name, rows in derived(models, selection).items()}
    write_new(output / 'calibration.json', {'created_utc': now(), 'margin_year': 2021,
              'selection_sha256': sha(output / 'selection.json'), 'input_sha256': hashes, 'models': values})


def replay(output):
    protocol, selection = verify_chain(output)
    calibration = read_json(output / 'calibration.json')
    if calibration['selection_sha256'] != sha(output / 'selection.json'):
        raise ValueError('Frozen calibration selection changed')
    for path, digest in calibration['input_sha256'].items():
        if sha(HERE / path) != digest:
            raise ValueError('Frozen calibration input changed')
    write_new(output / 'replay.started.json', {'created_utc': now(),
              'protocol_sha256': sha(output / 'protocol.json'), 'selection_sha256': sha(output / 'selection.json'),
              'calibration_sha256': sha(output / 'calibration.json'), 'prior_replay_known': True})
    models, hashes = {}, {}
    truth = {}
    manifest = read_json(HERE / 'historical_data/manifest.json')
    # Context year 2021 supports event completeness, never selects replay policies.
    for year in (2021, *protocol['replay_years']):
        path = HERE / f'historical_data/water-{year}.csv.gz'
        if sha(path) != manifest['data_sha256'][path.name]:
            raise ValueError('Gauge source hash changed')
        hashes[str(path.relative_to(HERE))] = sha(path)
        truth.update({seconds(r['']): float(r['level']) if r['level'] else None for r in csv_rows(path)})
        if year == 2021:
            continue
        year_models, year_hashes = load_year(year)
        hashes.update(year_hashes)
        for name, horizons in derived(year_models, selection).items():
            for h, rows in horizons.items():
                models.setdefault(name, {}).setdefault(h, []).extend(rows)
    first, last = seconds('2022-01-01T00:00:00Z'), seconds('2024-12-31T23:00:00Z')
    thresholds = read_json(HERE / 'analysis_protocol.json')['thresholds_msl_m']
    reports = []
    for name, horizons in models.items():
        for h, rows in horizons.items():
            for threshold_name, threshold in thresholds.items():
                for policy in ('unaltered', 'development_q90'):
                    cal = calibration['models'][name][str(h)]
                    margin = cal['margin_m'] if policy == 'development_q90' else 0.
                    result = events.evaluate(truth, rows, threshold, h, margin, 1, first, last)
                    reports.append({'model': name, 'horizon_hours': h, 'threshold_name': threshold_name,
                                    'policy': policy, 'calibration': cal, 'evaluation': result})
    write_new(output / 'replay.json', {'created_utc': now(), 'evidence_boundary': protocol['evidence_boundary'],
              'release_sha256': sha(output / 'replay.started.json'), 'input_sha256': hashes, 'reports': reports})
    print_table(reports)


def print_table(reports):
    print('model | h | policy | MAE cm | advance n/N | false/all episodes | FP pairs | warning h')
    for r in reports:
        if r['threshold_name'] != 'minor' or r['horizon_hours'] not in (6, 24):
            continue
        e, p = r['evaluation']['event'], r['evaluation']['point']
        print(f"{r['model']} | {r['horizon_hours']} | {r['policy']} | {p['mae_cm']:.3f} | "
              f"{e['advance_warned_complete_events']}/{e['covered_complete_events']} | "
              f"{e['false_alarm_episodes']}/{e['alert_episodes']} | {p['fp']} | {e['warning_hours']}")


def audit(output):
    """Independent alert-hour counting and comparison to the previously published baseline."""
    verify_chain(output)
    result = read_json(output / 'replay.json')
    release = read_json(output / 'replay.started.json')
    if result['release_sha256'] != sha(output / 'replay.started.json'):
        raise ValueError('Replay release changed')
    for filename in ('protocol', 'selection', 'calibration'):
        if release[f'{filename}_sha256'] != sha(output / f'{filename}.json'):
            raise ValueError('Release receipt changed')
    for path, digest in result['input_sha256'].items():
        if sha(HERE / path) != digest:
            raise ValueError('Replay input changed')
    existing = read_json(HERE / 'results/review/data.json')
    old = next(d for d in existing['datasets'] if d['id'] == 'historical-2022-24')['reports']
    compared = 0
    selection = read_json(output / 'selection.json')
    calibration = read_json(output / 'calibration.json')
    years = [derived(load_year(y)[0], selection) for y in (2022, 2023, 2024)]
    for report in result['reports']:
        h, name = report['horizon_hours'], report['model']
        rows = [row for year in years for row in year[name][h]]
        margin = calibration['models'][name][str(h)]['margin_m'] if report['policy'] == 'development_q90' else 0.
        threshold = report['evaluation']['threshold_m']
        positives = [r for r in rows if r['actual'] >= threshold]
        alerted = [r for r in rows if r['prediction'] + margin >= threshold]
        true = [r for r in alerted if r['actual'] >= threshold]
        expected = {'samples': len(rows), 'reference_pairs': len(positives), 'predicted_pairs': len(alerted),
                    'tp': len(true), 'fp': len(alerted) - len(true), 'fn': len(positives) - len(true)}
        if any(report['evaluation']['point'][k] != v for k, v in expected.items()):
            raise ValueError('Independent alert-hour count differs')
        event = report['evaluation']['event']
        if event['warning_hours'] != len(alerted) or event['false_warning_hours'] != expected['fp']:
            raise ValueError('Warning duty differs')
        for episode in report['evaluation']['events']:
            # Exact positive targets in this episode; issue must precede its first crossing.
            advance = [r['origin'] for r in true if episode['start'] <= r['target'] <= episode['end']
                       and r['origin'] < episode['start']]
            earliest = min(advance, default=None)
            if episode['first_correct_advance_issue'] != earliest:
                raise ValueError('Independent first advance warning differs')
        if report['model'] not in ('chronos2_finetuned', 'lightgbm_weather'):
            continue
        model = 'lightgbm_refit' if report['model'] == 'lightgbm_weather' else report['model']
        policy = 'median' if report['policy'] == 'unaltered' else 'development_q90'
        prior = next(r for r in old if r['model'] == model and r['policy'] == policy
                     and r['horizon_hours'] == report['horizon_hours']
                     and r['threshold_name'] == report['threshold_name'])
        if prior['evaluation']['event'] != report['evaluation']['event']:
            raise ValueError('Baseline event metrics changed')
        for k, v in prior['evaluation']['point'].items():
            actual = report['evaluation']['point'][k]
            if v is None and actual is None:
                continue
            if v is None or actual is None or abs(v - actual) > 1e-10:
                raise ValueError(f'Baseline point metrics changed: {k}')
        compared += 1
    canonical = json.dumps(result['reports'], sort_keys=True, separators=(',', ':')).encode()
    write_new(output / 'audit.json', {'created_utc': now(), 'reports': len(result['reports']),
              'independent_point_and_advance_checks': len(result['reports']),
              'original_baseline_reports_matched': compared, 'replay_sha256': sha(output / 'replay.json'),
              'reports_sha256': hashlib.sha256(canonical).hexdigest(), 'frozen_inputs_verified': True,
              'new_training_or_modal_apps': 0})
    print(json.dumps(read_json(output / 'audit.json'), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['register', 'select', 'calibrate', 'replay', 'audit'])
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    globals()[args.stage](args.output)
