"""Exact-target warning metrics; reference events never come from sampled forecasts."""

import math

HOUR = 3600


def finite(value):
    return value is not None and math.isfinite(value)


def higher_quantile(values, probability):
    values = sorted(values)
    if not values or not all(map(finite, values)) or not 0 <= probability <= 1:
        raise ValueError('Quantile requires finite nonempty values and a probability')
    return values[math.ceil((len(values) - 1) * probability)]


def calibrate(rows):
    """Caller supplies only declared development rows; never derive margins from MAE."""
    if not rows or any(not finite(r['actual']) or not finite(r['prediction']) for r in rows):
        raise ValueError('Calibration requires complete finite development predictions')
    errors = [r['actual'] - r['prediction'] for r in rows]
    margin = max(0., higher_quantile(errors, .9))
    return {'samples': len(rows), 'margin_m': margin, 'nominal_quantile': .9,
            'development_coverage': sum(e <= margin for e in errors) / len(errors)}


def clusters(times, gap_hours=48):
    groups = []
    for time in sorted(set(times)):
        if not groups or time - groups[-1][-1] > gap_hours * HOUR:
            groups.append([])
        groups[-1].append(time)
    return groups


def reference_events(truth, threshold, first, last):
    """truth is an hourly UTC-seconds->metres mapping, with optional outside-period context."""
    if not finite(threshold) or first > last or any(t % HOUR for t in truth):
        raise ValueError('Reference bounds or hourly timestamps invalid')
    events = []
    positive = [t for t, v in truth.items() if finite(v) and v >= threshold]
    for times in clusters(positive):
        inside = [t for t in times if first <= t <= last]
        if not inside:
            continue
        start, end = times[0], times[-1]
        support = range(start - 48 * HOUR, end + 48 * HOUR + HOUR, HOUR)
        missing = sum(not finite(truth.get(t)) for t in support)
        peak = max(truth[t] for t in times)
        events.append({'id': str(start), 'start': start, 'end': end,
                       'peak_time': next(t for t in times if truth[t] == peak),
                       'peak_times': [t for t in times if truth[t] == peak], 'peak_m': peak,
                       'positive_times': inside, 'positive_hours': len(inside),
                       'left_censored': start < first, 'right_censored': end > last,
                       'missing_context_hours': missing,
                       'complete': start >= first and end <= last and missing == 0})
    return events


def ratio(a, b):
    return a / b if b else None


def evaluate(truth, rows, threshold, horizon, margin, cadence, first, last):
    """Evaluate a fixed point-lead policy without treating missing forecasts as safe."""
    if not rows or horizon <= 0 or cadence <= 0 or not finite(margin) or margin < 0 or not finite(threshold):
        raise ValueError('Nonempty predictions, positive horizon/cadence and finite margin required')
    rows = sorted(rows, key=lambda r: r['origin'])
    if len({r['origin'] for r in rows}) != len(rows):
        raise ValueError('Repeated forecast origins')
    if any((r['origin'] - rows[0]['origin']) % (cadence * HOUR) for r in rows):
        raise ValueError('Forecast issues violate declared update cadence')
    for row in rows:
        if row['target'] - row['origin'] != horizon * HOUR:
            raise ValueError('Forecast target and issue horizon differ')
        if not first <= row['origin'] <= last or not first <= row['target'] <= last:
            raise ValueError('Forecast crosses evaluation period')
        if not finite(row['prediction']) or not finite(row['actual']):
            raise ValueError('Nonfinite predictions cannot be silently excluded')
        if not finite(truth.get(row['target'])) or abs(truth[row['target']] - row['actual']) > 1e-6:
            raise ValueError('Forecast reference differs from exact hourly target')
    events = reference_events(truth, threshold, first, last)
    targets = {r['target'] for r in rows}
    alerted = [r for r in rows if r['prediction'] + margin >= threshold]
    correct = [r for r in alerted if r['actual'] >= threshold]
    actual_positive = [r for r in rows if r['actual'] >= threshold]
    tp, fp, fn = len(correct), len(alerted) - len(correct), len(actual_positive) - len(correct)
    point_errors = [r['prediction'] - r['actual'] for r in rows]
    extreme_errors = [r['prediction'] - r['actual'] for r in actual_positive]
    by_origin = {r['origin']: r for r in alerted}
    alert_groups = clusters(by_origin)
    false_groups = sum(not any(by_origin[t]['actual'] >= threshold for t in group) for group in alert_groups)
    episode_rows = []
    for event in events:
        observed_targets = set(event['positive_times']) & targets
        detections = [r for r in correct if r['target'] in observed_targets]
        advance = [r for r in detections if r['origin'] < event['start']]
        earliest = min((r['origin'] for r in advance), default=None)
        window = [r for r in rows if event['start'] - 24 * HOUR <= r['target'] <= event['end'] + 24 * HOUR]
        prediction_peak = max(window, key=lambda r: (r['prediction'], -r['target'])) if window else None
        nearest_peak = min(event['peak_times'], key=lambda t: abs(t - prediction_peak['target'])) if prediction_peak else None
        peak_targets = [r for r in rows if r['target'] in event['peak_times']]
        peak_target = min(peak_targets, key=lambda r: r['target']) if peak_targets else None
        peak_reference = max((r['actual'] for r in window), default=None)
        episode_rows.append({**{k: v for k, v in event.items() if k != 'positive_times'},
                             'covered_positive_targets': len(observed_targets),
                             'evaluable': bool(observed_targets) and event['complete'],
                             'detected': bool(detections), 'first_correct_advance_issue': earliest,
                             'lead_hours': (event['start'] - earliest) / HOUR if earliest is not None else None,
                             'sampled_reference_peak_m': peak_reference,
                             'predicted_peak_m': prediction_peak['prediction'] if prediction_peak else None,
                             'predicted_peak_error_cm': 100 * (prediction_peak['prediction'] - event['peak_m']) if prediction_peak else None,
                             'predicted_peak_timing_error_hours': (prediction_peak['target'] - nearest_peak) / HOUR if prediction_peak else None,
                             'true_peak_target_utc': peak_target['target'] if peak_target else None,
                             'true_peak_target_issue_utc': peak_target['origin'] if peak_target else None,
                             'true_peak_target_prediction_m': peak_target['prediction'] if peak_target else None,
                             'true_peak_target_error_cm': 100 * (peak_target['prediction'] - peak_target['actual']) if peak_target else None,
                             'peak_timing_reference': 'nearest equally high observed hourly peak'})
    eligible = [e for e in episode_rows if e['evaluable']]
    detected = [e for e in eligible if e['detected']]
    advance = [e for e in eligible if e['lead_hours'] is not None]
    total_hours = (last - first) / HOUR + 1
    return {'threshold_m': threshold, 'horizon_hours': horizon, 'margin_m': margin,
            'sampling_hours': cadence,
            'point': {'samples': len(rows), 'reference_pairs': len(actual_positive), 'predicted_pairs': len(alerted),
                      'tp': tp, 'fp': fp, 'fn': fn, 'precision': ratio(tp, tp + fp), 'recall': ratio(tp, tp + fn),
                      'mae_cm': 100 * sum(abs(e) for e in point_errors) / len(rows),
                      'mae_above_threshold_cm': 100 * sum(abs(e) for e in extreme_errors) / len(extreme_errors) if extreme_errors else None,
                      'max_underprediction_above_threshold_cm': max(0., -100 * min(extreme_errors)) if extreme_errors else None,
                      'upper_coverage': sum(r['actual'] <= r['prediction'] + margin for r in rows) / len(rows)},
            'event': {'reference_events': len(events), 'complete_reference_events': sum(e['complete'] for e in episode_rows),
                      'covered_complete_events': len(eligible), 'unevaluable_events': len(events) - len(eligible),
                      'detected_complete_events': len(detected), 'advance_warned_complete_events': len(advance),
                      'detection_recall': ratio(len(detected), len(eligible)), 'advance_recall': ratio(len(advance), len(eligible)),
                      'lead_hours': [e['lead_hours'] for e in advance],
                      'alert_episodes': len(alert_groups), 'false_alarm_episodes': false_groups,
                      'false_alarm_episode_fraction': ratio(false_groups, len(alert_groups)),
                      'warning_hours': len(alerted) * cadence,
                      'false_warning_hours': fp * cadence,
                      'decision_coverage_hours': len(rows) * cadence, 'reference_period_hours': total_hours,
                      'ready_events': {str(h): sum(e['lead_hours'] >= h for e in advance) for h in (1, 3, 6, 12, 24)}},
            'events': episode_rows}
