"""Independent raw-row reconstruction of the historical report after final scoring."""

from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import subprocess

from hazard_ml.extreme_water.audit.history_release_checks import csv_rows, read, sha, stamp


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
HOUR = 3600


def interval_groups(times):
    """Connected components of overlapping 48h rightward intervals, independent of report code."""
    intervals = sorted((t, t + 48 * HOUR) for t in set(times))
    output, right = [], None
    for start, end in intervals:
        if right is None or start > right:
            output.append([])
        output[-1].append(start)
        right = end
    return output


def get_truth():
    truth = {}
    scale = BASE.parent / 'timeseries_scale'
    manifest = read(scale / 'data/manifest.json')
    for split in ('train', 'val', 'test'):
        path = scale / f'data/water_{split}.csv.gz'
        assert sha(path) == manifest['data_sha256'][path.name]
        for row in csv_rows(path):
            time = int(stamp(row['']).timestamp())
            assert time not in truth
            truth[time] = float(row['level'])
    assert all(math.isfinite(value) for value in truth.values())
    return truth


def main():
    root = BASE / 'historical_results'
    release = read(root / 'final_release.json')
    before = read(HERE / 'history_release_audit.json')
    assert sha(root / 'final_release.json') == before['release_sha256']
    assert sha(root / 'selection.json') == before['selection_sha256'] == release['selection_sha256']
    assert sha(root / 'warning_calibration.json') == before['calibration_sha256'] == release['calibration_sha256']
    assert sha(BASE / 'analysis_protocol.json') == release['analysis_protocol_sha256']
    calibration = read(root / 'warning_calibration.json')['models']
    for name, margins in before['independently_checked_margins'].items():
        for h, margin in margins.items():
            assert calibration[name][h]['margin_m'] == margin
    truth, models, origins_per_year, pairs = get_truth(), {}, {}, 0
    entry = read(root / 'calibrate-entrypoint.json')
    markers = {}
    for year in (2022, 2023, 2024):
        report = read(root / f'year-{year}/metrics.json')
        assert report['year'] == year and report['split'] == 'retrospective_local_holdout'
        assert report['selection_sha256'] == release['selection_sha256']
        marker_path = HERE / f'year-{year}.started.json'
        if not marker_path.exists():
            subprocess.check_call(['modal', 'volume', 'get', entry['volume'],
                                   f"runs/{entry['run_id']}/year-{year}.started.json", str(marker_path)])
        marker = read(marker_path)
        assert marker['year'] == year and marker['before_first_evaluation_year_read'] is True
        assert marker['selection_sha256'] == release['selection_sha256']
        assert stamp(marker['started_utc']) > stamp(release['frozen_utc'])
        assert stamp(marker['started_utc']) > stamp(before['audited_utc'])
        markers[str(year)] = marker
        common = None
        for name, receipt in report['models'].items():
            path = root / f'year-{year}' / receipt['file']
            assert sha(path) == receipt['sha256']
            rows = csv_rows(path)
            assert len(rows) == receipt['origins'] == report['origins']
            signature = [(r['origin_utc'], *(r[f'actual_h{h}'] for h in (1, 6, 24))) for r in rows]
            if common is not None:
                assert signature == common
            common = signature
            assert len({r['origin_utc'] for r in rows}) == len(rows)
            mapped = 'lightgbm_refit' if name == 'lightgbm_weather' else name
            if mapped != 'chronos2_native_q90':
                models.setdefault(mapped, {1: [], 6: [], 24: []})
            for h in (1, 6, 24):
                for row in rows:
                    origin, target = stamp(row['origin_utc']), stamp(row[f'target_h{h}_utc'])
                    assert origin.year == target.year == year and target - origin == timedelta(hours=h)
                    actual, predicted = float(row[f'actual_h{h}']), float(row[f'prediction_h{h}'])
                    assert math.isfinite(actual) and math.isfinite(predicted)
                    assert abs(actual - truth[int(target.timestamp())]) < 1e-10
                    if mapped != 'chronos2_native_q90':
                        models[mapped][h].append((int(origin.timestamp()), int(target.timestamp()), actual, predicted))
                    pairs += 1
        origins_per_year[str(year)] = report['origins']
    input_proof = {'audited_utc': datetime.now(timezone.utc).isoformat(),
                   'audit_script_sha256': sha(Path(__file__)),
                   'origins_per_year': origins_per_year, 'exact_source_target_pairs_checked': pairs,
                   'selected_and_calibration_artifacts_unchanged': True,
                   'source_prediction_sha256': {str(p.relative_to(BASE)): sha(p)
                                                for year in (2022, 2023, 2024)
                                                for p in (root / f'year-{year}').glob('*') if p.is_file()},
                   'pre_read_markers': markers, 'all_checks_successful': True}
    HERE.joinpath('historical_predictions_audit.json').write_text(json.dumps(input_proof, indent=2) + '\n')
    final_path = BASE / 'results/review/data.json'
    final = read(final_path)
    dataset = next((d for d in final['datasets'] if d['id'] == 'historical-2022-24'), None)
    if dataset is None:
        print(json.dumps(input_proof, indent=2))
        print('Prediction/source checks complete; waiting for aggregate historical report')
        return
    lookup = {(r['model'], r['horizon_hours'], r['policy'], r['threshold_name']): r['evaluation']
              for r in dataset['reports']}
    first, last = int(stamp(dataset['period_start_utc']).timestamp()), int(stamp(dataset['period_end_utc']).timestamp())
    reference_counts, checked, record_outcomes, decision_summary = {}, 0, [], []
    for threshold_name, threshold in read(BASE / 'analysis_protocol.json')['thresholds_msl_m'].items():
        components = interval_groups(t for t, value in truth.items() if value >= threshold)
        component_lookup = {str(group[0]): group for group in components}
        episodes = []
        for group in components:
            inside = set(t for t in group if first <= t <= last)
            if inside:
                complete = group[0] >= first and group[-1] <= last
                complete &= all(t in truth for t in range(group[0] - 48 * HOUR, group[-1] + 49 * HOUR, HOUR))
                episodes.append((group[0], inside, complete))
        reference_counts[threshold_name] = {'episodes': len(episodes), 'positive_hours': sum(len(s) for _, s, _ in episodes)}
        for name, horizons in models.items():
            for h, rows in horizons.items():
                targets = {r[1] for r in rows}
                eligible = [(start, positive) for start, positive, complete in episodes if complete and positive & targets]
                for policy in ('median', 'development_q90'):
                    margin = 0. if policy == 'median' else calibration[name][str(h)]['margin_m']
                    result = lookup[name, h, policy, threshold_name]
                    warned = [r for r in rows if r[3] + margin >= threshold]
                    counts = Counter((r[2] >= threshold, r[3] + margin >= threshold) for r in rows)
                    assert result['point']['tp'] == counts[True, True]
                    assert result['point']['fp'] == counts[False, True]
                    assert result['point']['fn'] == counts[True, False]
                    tp, fp, fn = counts[True, True], counts[False, True], counts[True, False]
                    assert result['point']['precision'] == (tp / (tp + fp) if tp + fp else None)
                    assert result['point']['recall'] == (tp / (tp + fn) if tp + fn else None)
                    errors = [r[3] - r[2] for r in rows]
                    assert abs(result['point']['mae_cm'] - 100 * sum(abs(v) for v in errors) / len(rows)) < 1e-9
                    assert abs(result['point']['upper_coverage'] - sum(r[2] <= r[3] + margin for r in rows) / len(rows)) < 1e-12
                    assert result['event']['reference_events'] == len(episodes)
                    assert result['event']['covered_complete_events'] == len(eligible)
                    expected_events, leads = {}, []
                    for start, positive in eligible:
                        correct = [r for r in warned if r[1] in positive]
                        early = [r[0] for r in correct if r[0] < start]
                        lead = (start - min(early)) / HOUR if early else None
                        if lead is not None:
                            leads.append(lead)
                        expected_events[str(start)] = (bool(correct), lead)
                    assert result['event']['lead_hours'] == leads
                    assert result['event']['detected_complete_events'] == sum(hit for hit, _ in expected_events.values())
                    assert result['event']['advance_warned_complete_events'] == len(leads)
                    assert result['event']['advance_recall'] == (len(leads) / len(eligible) if eligible else None)
                    for event in result['events']:
                        group = component_lookup[event['id']]
                        peak = max(truth[t] for t in group)
                        peak_times = [t for t in group if truth[t] == peak]
                        assert event['start'] == group[0] and event['end'] == group[-1]
                        assert event['peak_m'] == peak and event['peak_times'] == peak_times
                        literal_targets = [r for r in rows if r[1] in peak_times]
                        literal = min(literal_targets, key=lambda r: r[1]) if literal_targets else None
                        for key, expected in [('true_peak_target_utc', literal[1] if literal else None),
                                              ('true_peak_target_issue_utc', literal[0] if literal else None),
                                              ('true_peak_target_prediction_m', literal[3] if literal else None),
                                              ('true_peak_target_error_cm', 100 * (literal[3] - literal[2]) if literal else None)]:
                            assert event[key] == expected
                        window = [r for r in rows if group[0] - 24 * HOUR <= r[1] <= group[-1] + 24 * HOUR]
                        rolling = sorted(window, key=lambda r: (-r[3], r[1]))[0] if window else None
                        assert event['sampled_reference_peak_m'] == (max(r[2] for r in window) if window else None)
                        assert event['predicted_peak_m'] == (rolling[3] if rolling else None)
                        assert event['predicted_peak_error_cm'] == (100 * (rolling[3] - peak) if rolling else None)
                        nearest = min(peak_times, key=lambda t: abs(t - rolling[1])) if rolling else None
                        assert event['predicted_peak_timing_error_hours'] == ((rolling[1] - nearest) / HOUR if rolling else None)
                        if event['evaluable']:
                            detected, lead = expected_events[event['id']]
                            assert event['detected'] == detected and event['lead_hours'] == lead
                        record = int(stamp('2022-12-27T17:00:00Z').timestamp())
                        if event['start'] <= record <= event['end']:
                            assert abs(event['peak_m'] - 2.570) < 1e-12
                            record_outcomes.append({'model': name, 'horizon': h, 'policy': policy,
                                                    'threshold': threshold_name, 'lead_hours': event['lead_hours'],
                                                    'detected': event['detected'],
                                                    'first_crossing_utc': datetime.fromtimestamp(event['start'], timezone.utc).isoformat(),
                                                    'true_peak_target_utc': event['true_peak_target_utc'],
                                                    'true_peak_target_issue_utc': event['true_peak_target_issue_utc'],
                                                    'true_peak_target_prediction_m': event['true_peak_target_prediction_m'],
                                                    'true_peak_target_error_cm': event['true_peak_target_error_cm'],
                                                    'rolling_peak_error_cm': event['predicted_peak_error_cm'],
                                                    'rolling_peak_timing_error_hours': event['predicted_peak_timing_error_hours']})
                    warning_groups = interval_groups(r[0] for r in warned)
                    correct_issues = {r[0] for r in warned if r[2] >= threshold}
                    assert result['event']['alert_episodes'] == len(warning_groups)
                    assert result['event']['false_alarm_episodes'] == sum(not(set(g) & correct_issues) for g in warning_groups)
                    assert result['event']['warning_hours'] == len(warned)
                    assert result['event']['false_warning_hours'] == counts[False, True]
                    assert result['event']['ready_events'] == {str(k): sum(v >= k for v in leads) for k in (1, 3, 6, 12, 24)}
                    if policy == 'development_q90':
                        decision_summary.append({'model': name, 'horizon': h, 'threshold': threshold_name,
                                                 'covered_complete_events': len(eligible),
                                                 'advance_warned_events': len(leads), 'tp': tp, 'fp': fp, 'fn': fn,
                                                 'false_alarm_episodes': sum(not(set(g) & correct_issues) for g in warning_groups),
                                                 'warning_hours': len(warned), 'false_warning_hours': fp})
                    checked += 1
    source_paths = [BASE / name for name in ('history.py', 'modal_job.py', 'events.py', 'posthoc.py', 'evaluate.py',
                                            'historical_protocol.json', 'analysis_protocol.json', 'analysis_registration.json')]
    source_paths += [BASE.parent / 'timeseries/train.py', BASE.parents[1] / 'response_agent/tide.py']
    source_paths += list(HERE.glob('*.py'))
    output = {'audited_utc': datetime.now(timezone.utc).isoformat(), 'origins_per_year': origins_per_year,
              'exact_source_target_pairs_checked': pairs, 'report_cases_independently_recomputed': checked,
              'reference_counts': reference_counts, 'selected_and_calibration_artifacts_unchanged': True,
              'pre_read_markers': markers, 'record_event_outcomes': record_outcomes,
              'independently_recomputed_decision_summary': decision_summary,
              'selection_sha256': sha(root / 'selection.json'), 'calibration_sha256': sha(root / 'warning_calibration.json'),
              'release_sha256': sha(root / 'final_release.json'),
              'source_code_and_protocol_sha256': {str(p.relative_to(BASE.parents[1])): sha(p) for p in source_paths},
              'review_data_sha256': sha(final_path), 'all_checks_successful': True}
    HERE.joinpath('historical_report_audit.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps({k: v for k, v in output.items() if k != 'record_event_outcomes'}, indent=2))


if __name__ == '__main__':
    main()
