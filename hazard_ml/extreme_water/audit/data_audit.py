"""Independent, standard-library audit of frozen hourly water references/forecasts."""

import csv
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCALE = ROOT / 'timeseries_scale'


def read_csv(path):
    with gzip.open(path, 'rt') as handle:
        return list(csv.DictReader(handle))


def stamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Unzoned source timestamp')
    return parsed


def main():
    references, summary = {}, {}
    manifest = json.loads((SCALE / 'data/manifest.json').read_text())
    for split in ('train', 'val', 'test'):
        path = SCALE / f'data/water_{split}.csv.gz'
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == manifest['data_sha256'][path.name]
        rows = read_csv(path)
        levels = {stamp(r['']): float(r['level']) for r in rows if r['level']}
        assert len(levels) == len(rows)
        assert all(math.isfinite(v) for v in levels.values())
        assert all(b - a == timedelta(hours=1) for a, b in zip(levels, list(levels)[1:]))
        references.update(levels)
        peak = max(levels, key=levels.get)
        summary[split] = {'rows': len(rows), 'start': rows[0][''], 'end': rows[-1][''],
                          'hourly_peak_utc': peak.isoformat(), 'hourly_peak_m_msl': levels[peak],
                          'sha256': digest}
    record = [t for t in references if t.date().isoformat() == '2022-12-27']
    assert len(record) == 24
    peak = max(record, key=references.get)
    summary['2022-12-27'] = {'hours': len(record), 'hourly_peak_utc': peak.isoformat(),
                             'hourly_peak_m_msl': references[peak], 'old_split': 'train'}
    files = sorted((SCALE / 'results/final/water').glob('*.csv.gz'))
    files += sorted((SCALE / 'results/aux_final/water').glob('*.csv.gz'))
    forecast_summary = {}
    shared_origins = None
    shared_actual = None
    primary_receipt = json.loads((SCALE / 'results/final/water/metrics.json').read_text())
    aux_receipt = json.loads((SCALE / 'results/aux_final/water/metrics.json').read_text())
    for path in files:
        model = path.name.removesuffix('-water.csv.gz')
        expected_receipt = aux_receipt['model'] if model == 'chronos3_large_zero_shot' else primary_receipt['models'][model]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected_receipt['predictions_sha256']
        rows = read_csv(path)
        origins = [stamp(r['']) for r in rows]
        assert len(set(origins)) == len(rows)
        assert all(t.hour % 3 == 0 and t.minute == 0 for t in origins)
        assert all(b - a == timedelta(hours=3) for a, b in zip(origins, origins[1:]))
        actual_signature = [(r['actual_h1'], r['actual_h6'], r['actual_h24']) for r in rows]
        if shared_origins is not None:
            assert shared_origins == origins
            assert shared_actual == actual_signature
        shared_origins, shared_actual = origins, actual_signature
        horizons = {}
        for horizon in (1, 6, 24):
            targets = [o + timedelta(hours=horizon) for o in origins]
            actual = [float(r[f'actual_h{horizon}']) for r in rows]
            assert all(abs(y - references[t]) < 1e-10 for y, t in zip(actual, targets))
            high = max(range(len(actual)), key=actual.__getitem__)
            horizons[str(horizon)] = {'first_target_utc': targets[0].isoformat(),
                                      'last_target_utc': targets[-1].isoformat(),
                                      'covered_hourly_reference_count': len(targets),
                                      'sampled_reference_peak_m_msl': actual[high],
                                      'sampled_reference_peak_utc': targets[high].isoformat()}
            predicted = [float(r[f'prediction_h{horizon}']) for r in rows]
            assert all(math.isfinite(v) for v in predicted)
            positive = [v >= 2.078 for v in actual]
            alert = [v >= 2.078 for v in predicted]
            indices = [i for i in range(len(rows)) if positive[i] and alert[i]]
            horizons[str(horizon)]['posthoc_minor_no_margin_points'] = {
                'tp': sum(t and p for t, p in zip(positive, alert)),
                'fn': sum(t and not p for t, p in zip(positive, alert)),
                'fp': sum(not t and p for t, p in zip(positive, alert)),
                'tn': sum(not t and not p for t, p in zip(positive, alert)),
                'correct_alert_origins_utc': [origins[i].isoformat() for i in indices]}
        forecast_summary[path.name] = {'origins': len(origins), 'horizons': horizons,
                                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    threshold_coverage = {}
    test_truth = {t: v for t, v in references.items() if t.year == 2026}
    for name, threshold in [('minor', 2.078), ('moderate', 2.343), ('major', 2.748)]:
        exceedances = [t for t, v in test_truth.items() if v >= threshold]
        events = []
        for t in exceedances:
            if not events or t - events[-1][-1] > timedelta(hours=48):
                events.append([])
            events[-1].append(t)
        threshold_coverage[name] = {'threshold_m_msl': threshold,
                                    'threshold_provenance': 'Parent fixed current NOAA threshold; see NOAA source audit',
                                    'hourly_positive_targets': len(exceedances), 'events': []}
        for event in events:
            peak = max(event, key=test_truth.get)
            threshold_coverage[name]['events'].append({
                'first': event[0].isoformat(), 'last': event[-1].isoformat(),
                'positive_hours': len(event), 'peak_utc': peak.isoformat(), 'peak_m_msl': test_truth[peak],
                'covered_positive_targets': {str(h): sum(t in {o + timedelta(hours=h) for o in shared_origins}
                                                        for t in event) for h in (1, 6, 24)}})
    threshold_source = Path(__file__).parents[1] / 'noaa/verification.json'
    source = json.loads(threshold_source.read_text())
    assert [source['thresholds'][f'nos_{name}']['msl_m'] for name in ('minor', 'moderate', 'major')] == [2.078, 2.343, 2.748]
    output = {'created_utc': datetime.now(timezone.utc).isoformat(),
              'threshold_verification_sha256': hashlib.sha256(threshold_source.read_bytes()).hexdigest(),
              'reference_audit': summary, 'forecasts': forecast_summary,
              'fixed_threshold_coverage': threshold_coverage,
              'original_scale_trial_csvs_present_locally': [str(p.relative_to(SCALE)) for p in
                                                   (SCALE / 'results/trials').rglob('*.csv.gz')],
              'caveats': ['Hourly maxima are not six-minute or instantaneous maxima',
                          '2026 is January–October, not a full winter or year',
                          'Every third origin means each lead samples only one hour-of-three phase',
                          'All three leads share origins; they do not share identical target timestamps',
                          'Known 2026 outcomes make this post hoc, not a new blind test',
                          'Validation summary errors alone cannot reconstruct quantile margins']}
    historical_counts = {}
    for year in range(2016, 2025):
        truth = {t: v for t, v in references.items() if t.year == year}
        by_threshold = {}
        for name, threshold in [('minor', 2.078), ('moderate', 2.343), ('major', 2.748)]:
            positive = [t for t, v in truth.items() if v >= threshold]
            count = sum(i == 0 or t - positive[i - 1] > timedelta(hours=48) for i, t in enumerate(positive))
            by_threshold[name] = {'positive_hours': len(positive), 'within_year_episodes': count}
        historical_counts[str(year)] = by_threshold
    output['yearly_reference_threshold_counts'] = historical_counts
    selection = json.loads((SCALE / 'results/selection.json').read_text())['selected']['water']
    retrieved = Path(__file__).parents[1] / 'posthoc_data'
    calibration = retrieved / 'chronos2-validation-2025.csv.gz'
    if calibration.exists():
        digest = hashlib.sha256(calibration.read_bytes()).hexdigest()
        assert digest == selection['validation']['predictions_sha256']
        rows = read_csv(calibration)
        assert len(rows) == selection['validation']['origins']
        margins = {}
        for horizon in (1, 6, 24):
            errors = []
            for row in rows:
                origin = stamp(row[''])
                assert origin.year == 2025
                actual = references[origin + timedelta(hours=horizon)]
                assert abs(actual - float(row[f'actual_h{horizon}'])) < 1e-10
                errors.append(actual - float(row[f'prediction_h{horizon}']))
            errors.sort()
            margins[str(horizon)] = max(0., errors[math.ceil((len(errors) - 1) * .9)])
        baseline_hashes = {}
        for horizon in (1, 6, 24):
            path = retrieved / f'gbm-h{horizon}.txt'
            if path.exists():
                baseline_hashes[str(horizon)] = hashlib.sha256(path.read_bytes()).hexdigest()
                assert baseline_hashes[str(horizon)] == selection['baselines'][str(horizon)]['checkpoint_sha256']
        output['retrieved_posthoc_development'] = {'calibration_rows': len(rows),
                                                   'chronos2_validation_sha256': digest,
                                                   'all_actuals_match_source_targets': True,
                                                   'empirical_higher_q90_margins_m': margins,
                                                   'frozen_gbm_checkpoint_sha256': baseline_hashes}
    development_path = retrieved / 'development-2025.json.gz'
    calibration_path = retrieved / 'calibration.json'
    if development_path.exists() and calibration_path.exists():
        saved = json.loads(gzip.decompress(development_path.read_bytes()))
        margins = json.loads(calibration_path.read_text())['models']
        signatures, row_count, verified = {}, 0, {}
        for model, horizons in saved.items():
            verified[model] = {}
            for horizon, rows in horizons.items():
                errors = sorted(r['actual'] - r['prediction'] for r in rows)
                assert all(math.isfinite(e) for e in errors)
                quantile = max(0., errors[math.ceil((len(errors) - 1) * .9)])
                assert abs(quantile - margins[model][horizon]['margin_m']) < 1e-12
                signature = [(r['origin'], r['target'], r['actual']) for r in rows]
                if horizon in signatures:
                    assert signatures[horizon] == signature
                signatures[horizon] = signature
                for row in rows:
                    assert row['target'] - row['origin'] == int(horizon) * 3600
                    assert datetime.fromtimestamp(row['origin'], timezone.utc).year == 2025
                    actual = references[datetime.fromtimestamp(row['target'], timezone.utc)]
                    assert abs(row['actual'] - actual) < 1e-10
                verified[model][horizon] = quantile
                row_count += len(rows)
        output['all_reconstructed_development'] = {'verified_paired_rows': row_count,
                                                     'verified_empirical_q90_margins_m': verified,
                                                     'all_models_same_exact_cohorts': True}
    path = Path(__file__).with_name('data_audit.json')
    path.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
