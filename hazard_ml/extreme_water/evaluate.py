"""Run registered event analysis and export actual event figures, never synthetic curves."""

import argparse
from datetime import datetime, timezone
import json

from hazard_ml.extreme_water import events
from hazard_ml.extreme_water.posthoc import HORIZONS, HERE, csv_rows, full_truth, frozen_2026, iso, read_json, seconds, sha, wide_rows

LABELS = {'chronos2_finetuned': 'Fine-tuned Chronos-2', 'lightgbm_refit': 'LightGBM + past weather',
          'surge_persistence': 'Surge persistence + tide', 'level_persistence': 'Last observed level',
          'tide_only': 'Harmonic tide only', 'chronos2_zero_shot': 'Chronos-2 zero-shot',
          'chronos3_zero_shot': 'Chronos-3 473M zero-shot', 'chronos3_large_zero_shot': 'Chronos-3 1.5B zero-shot'}


def registration():
    receipt = read_json(HERE / 'analysis_registration.json')
    if receipt['protocol_sha256'] != sha(HERE / 'analysis_protocol.json'):
        raise ValueError('Registered event protocol changed')
    thresholds = read_json(HERE / 'analysis_protocol.json')['thresholds_msl_m']
    noaa = read_json(HERE / 'noaa/verification.json')
    if receipt['noaa_verification_sha256'] != sha(HERE / 'noaa/verification.json'):
        raise ValueError('Registered NOAA verification changed')
    for name, value in thresholds.items():
        if abs(noaa['thresholds']['nos_' + name]['msl_m'] - value) > 1e-12:
            raise ValueError('Threshold and authoritative datum conversion disagree')
    return receipt, thresholds


def historical_models(year):
    folder = HERE / 'historical_results' / f'year-{year}'
    report = read_json(folder / 'metrics.json')
    selection = HERE / 'historical_results/selection.json'
    if report['selection_sha256'] != sha(selection):
        raise ValueError('Historical predictions use a different selection')
    models, hashes = {}, {}
    for name, receipt in report['models'].items():
        path = folder / receipt['file']
        if sha(path) != receipt['sha256']:
            raise ValueError('Historical prediction hash mismatch')
        hashes[str(path.relative_to(HERE))] = sha(path)
        if name != 'chronos2_native_q90':
            models['lightgbm_refit' if name == 'lightgbm_weather' else name] = wide_rows(path)
    for h in HORIZONS:
        expected = [(r['origin'], r['actual']) for r in models['chronos2_finetuned'][h]]
        for name, horizons in models.items():
            if [(r['origin'], r['actual']) for r in horizons[h]] != expected:
                raise ValueError(f'Historical common cohort differs: {name}, {year}, {h}')
    return models, hashes


def calibrate_history():
    receipt, _ = registration()
    folder = HERE / 'historical_results'
    path = folder / 'warning_calibration.json'
    if path.exists():
        raise FileExistsError('Refusing to recalibrate after release')
    if any((folder / f'year-{year}/metrics.json').exists() for year in (2022, 2023, 2024)):
        raise ValueError('Cannot create a before-test calibration after test predictions exist')
    models, hashes = historical_models(2021)
    source = HERE / 'historical_data/water-2021.csv.gz'
    if sha(source) != read_json(HERE / 'historical_data/manifest.json')['data_sha256'][source.name]:
        raise ValueError('Calibration-year source differs from frozen manifest')
    truth = {seconds(row['']): float(row['level']) if row['level'] else None for row in csv_rows(source)}
    for horizons in models.values():
        for rows in horizons.values():
            for row in rows:
                if (datetime.fromtimestamp(row['origin'], timezone.utc).year != 2021
                        or datetime.fromtimestamp(row['target'], timezone.utc).year != 2021
                        or not events.finite(truth.get(row['target']))
                        or abs(row['actual'] - truth[row['target']]) > 1e-9):
                    raise ValueError('Calibration contains another year or a misaligned reference')
    values = {name: {str(h): events.calibrate(rows[h]) for h in HORIZONS} for name, rows in models.items()}
    report = {'created_utc': datetime.now(timezone.utc).isoformat(), 'period': '2021',
              'analysis_protocol_sha256': receipt['protocol_sha256'],
              'selection_sha256': sha(folder / 'selection.json'), 'source_sha256': hashes,
              'models': values, 'test_predictions_opened': False,
              'caveat': 'Fixed empirical all-hour margins, not a guaranteed extreme-event prediction interval'}
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    release = {'analysis_protocol_sha256': receipt['protocol_sha256'],
               'calibration_sha256': sha(path), 'calibration_path': str(path.relative_to(HERE)),
               'selection_sha256': sha(folder / 'selection.json'), 'frozen_utc': datetime.now(timezone.utc).isoformat()}
    release_path = folder / 'final_release.json'
    with release_path.open('x') as handle:
        json.dump(release, handle, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps({'released': release, 'margins': values}, indent=2))


def figure(dataset, event, horizon, models, calibration, truth, thresholds, threshold_name, output, peak_focus=False):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates

    start, end = event['start'] - 24 * 3600, event['end'] + 24 * 3600
    if peak_focus:
        start, end = event['peak_time'] - 36 * 3600, event['peak_time'] + 36 * 3600
    def dt(t):
        return datetime.fromtimestamp(t, timezone.utc)
    observed = [(t, v) for t, v in sorted(truth.items()) if start <= t <= end and events.finite(v)]
    observed_times = list(range(start, end + 3600, 3600))
    observed_values = [truth[t] if events.finite(truth.get(t)) else float('nan') for t in observed_times]
    def segmented(rows, value):
        times, values, previous = [], [], None
        for row in rows:
            if previous is not None and row['target'] - previous > dataset['sampling_hours'] * 3600:
                times.append(dt(previous + dataset['sampling_hours'] * 3600))
                values.append(float('nan'))
            times.append(dt(row['target']))
            values.append(value(row))
            previous = row['target']
        return times, values
    fig, (ax, error) = plt.subplots(2, 1, figsize=(13, 7.5), sharex=True, gridspec_kw={'height_ratios': [2.2, 1]})
    ax.plot([dt(t) for t in observed_times], observed_values, color='#1c2630', linewidth=2.1, label='Observed hourly NOAA level')
    colors = {'chronos2_finetuned': '#087e66', 'lightgbm_refit': '#d27a13', 'surge_persistence': '#4189c8', 'tide_only': '#8d7898'}
    warning_caption = []
    for name, color in colors.items():
        rows = [r for r in models[name][horizon] if start <= r['target'] <= end]
        times, predictions = segmented(rows, lambda row: row['prediction'])
        _, errors = segmented(rows, lambda row: 100 * (row['prediction'] - row['actual']))
        ax.plot(times, predictions, color=color, linewidth=1.35, label=LABELS[name])
        error.plot(times, errors, color=color, linewidth=1.2)
        if name == 'chronos2_finetuned':
            margin = calibration['models'][name][str(horizon)]['margin_m']
            ax.fill_between(times, predictions, [value + margin for value in predictions], color=color, alpha=.12,
                            label=f'Chronos median → +development q90 margin ({100 * margin:.1f} cm)')
            for policy, extra, marker, y in [('median', 0., 'v', 2.93), ('calibrated q90', margin, '^', 3.04)]:
                # Every alarm is shown at its issue time, including incorrect alarms.
                alarms = [r for r in models[name][horizon] if start <= r['origin'] <= end and r['prediction'] + extra >= thresholds[threshold_name]]
                if alarms:
                    ax.scatter([dt(r['origin']) for r in alarms], [y] * len(alarms), color=color,
                               marker=marker, s=27, label=f'Chronos {policy} warning ISSUE times')
                correct = [r for r in models[name][horizon] if r['prediction'] + extra >= thresholds[threshold_name]
                           and r['actual'] >= thresholds[threshold_name] and r['origin'] < event['start']
                           and event['start'] <= r['target'] <= event['end']]
                lead = (event['start'] - min(r['origin'] for r in correct)) / 3600 if correct else None
                warning_caption.append(f'{policy}: {lead:g} h advance' if lead is not None else f'{policy}: no correct advance warning')
    for name, style, color in [('minor', '--', '#bd3644'), ('moderate', ':', '#b46b3a'), ('major', ':', '#766248')]:
        ax.axhline(thresholds[name], color=color, linestyle=style, linewidth=1.2,
                   label=f'Current NOS {name}: {thresholds[name]:.3f} m MSL')
    for axis in (ax, error):
        axis.axvline(dt(event['start']), color='#bd3644', linestyle='--', linewidth=1, alpha=.7)
        axis.grid(alpha=.18)
    error.set_xlim(dt(start), dt(end))
    error.axhline(0, color='#66737e', linewidth=.8)
    ax.set_ylabel('Water level · m MSL')
    ax.set_ylim(min(-2.5, min(v for _, v in observed) - .15), max(3.15, event['peak_m'] + .25))
    error.set_ylabel('Forecast − observed · cm')
    error.set_xlabel('UTC · lines are rolling fixed-lead target forecasts, triangles are warning issue times')
    error.xaxis.set_major_formatter(mdates.DateFormatter('%d %b\n%H:%M', tz=timezone.utc))
    ax.set_title(f"{dataset['label']} · {horizon} h ahead · {threshold_name} event begins {iso(event['start'])}\n"
                 f"Hourly peak {event['peak_m']:.3f} m MSL · " + ' / '.join(warning_caption), fontsize=11)
    ax.legend(loc='lower center', bbox_to_anchor=(.5, 1.13), ncol=3, fontsize=7.5, frameon=False)
    fig.text(.01, .01, 'Retrospective experiment · current thresholds applied historically · nominal issue clock; publication latency not reconstructed · no inundation/evacuation claim', fontsize=7.8)
    fig.subplots_adjust(top=.72, bottom=.12, left=.075, right=.99, hspace=.12)
    filename = f"{dataset['id']}-{threshold_name}-{event['start']}-h{horizon}{'-peak' if peak_focus else ''}.png"
    path = output / 'plots' / filename
    path.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return {'id': event['id'], 'threshold_name': threshold_name, 'event_start_utc': iso(event['start']), 'event_peak_utc': iso(event['peak_time']),
            'event_peak_msl_m': event['peak_m'], 'horizon_hours': horizon, 'image': 'plots/' + filename,
            'caption': 'Full hourly observations versus sampled rolling fixed-lead forecasts; green triangles mark all Chronos warning issue times, not only correct alarms. '
                       'Shading is a fixed development error margin, not a calibrated event-probability band. Peak timing uses the nearest tied observed peak. '
                       + ('Peak zoom: episode first crossing can be outside this window. ' if peak_focus else '')
                       + ' / '.join(warning_caption)}


def analyse(dataset, models, calibration, truth, thresholds, output):
    first, last = seconds(dataset['period_start_utc']), seconds(dataset['period_end_utc'])
    reports = []
    for threshold_name, threshold in thresholds.items():
        for model, horizons in models.items():
            for h in HORIZONS:
                policies = [('median', 0., None)]
                if model in calibration['models']:
                    cal = calibration['models'][model][str(h)]
                    policies.append(('development_q90', cal['margin_m'], cal))
                for policy, margin, cal in policies:
                    report = events.evaluate(truth, horizons[h], threshold, h, margin, dataset['sampling_hours'], first, last)
                    reports.append({'model': model, 'model_label': LABELS.get(model, model), 'horizon_hours': h,
                                    'threshold_name': threshold_name, 'policy': policy, 'calibration': cal,
                                    'evaluation': report})
    plots = []
    for name, threshold in thresholds.items():
        for event in events.reference_events(truth, threshold, first, last):
            for h in HORIZONS:
                plot = figure(dataset, event, h, models, calibration, truth, thresholds, name, output)
                if event['end'] - event['start'] > 48 * 3600:
                    zoom = figure(dataset, event, h, models, calibration, truth, thresholds, name, output, peak_focus=True)
                    plot.update(peak_image=zoom['image'], peak_caption=zoom['caption'])
                plots.append(plot)
    return {**dataset, 'reports': reports, 'event_plots': plots,
            'calibration_note': calibration.get('caveat', ''),
            'caveat': 'Events are48h-declustered exceedance episodes, not proven independent storms. Advance-warning fractions use only complete events with covered positive target hours; all reference and unevaluable counts remain shown.'}


def run(include_history=True):
    registration_receipt, thresholds = registration()
    output = HERE / 'results/review'
    output.mkdir(exist_ok=True, parents=True)
    truth = full_truth()
    posthoc = {'id': 'posthoc-2026', 'label': 'Existing model · retrospective 2026 event analysis',
               'note': 'Already-opened January–October2026 forecasts, issued every3hours;2025 also selected the checkpoint and has no observed NOS-minor exceedance. Averages do not establish extreme-warning quality. Fixed zero-shot comparisons remain median-only because complete development predictions were not available.',
               'sampling_hours': 3, 'period_start_utc': '2026-01-01T00:00:00Z', 'period_end_utc': '2026-10-31T23:00:00Z'}
    calibration = read_json(HERE / 'posthoc_data/calibration.json')
    receipt = read_json(HERE / 'posthoc_data/receipt.json')
    if receipt['protocol_sha256'] != registration_receipt['protocol_sha256'] or receipt['calibration_sha256'] != sha(HERE / 'posthoc_data/calibration.json'):
        raise ValueError('Posthoc calibration/registration hash mismatch')
    datasets = [analyse(posthoc, frozen_2026(), calibration, truth, thresholds, output)]
    history = HERE / 'historical_results'
    if include_history and (history / 'year-2024/metrics.json').exists():
        model_years = [historical_models(year)[0] for year in (2022, 2023, 2024)]
        models = {name: {h: sum((year[name][h] for year in model_years), []) for h in HORIZONS} for name in model_years[0]}
        historical = {'id': 'historical-2022-24', 'label': 'Pre-2022 local adaptation · historical 2022–2024 holdout',
                      'note': 'Local training2016–19, selection2020, separate margin calibration2021. Learned weights stay fixed; harmonic tides refit causally on the preceding366days. Foundation-pretraining overlap with historical events is unknown. Known historical events, not a blind prospective test.',
                      'sampling_hours': 1, 'period_start_utc': '2022-01-01T00:00:00Z', 'period_end_utc': '2024-12-31T23:00:00Z'}
        calibration = read_json(history / 'warning_calibration.json')
        release = read_json(history / 'final_release.json')
        if release['calibration_sha256'] != sha(history / 'warning_calibration.json') or release['analysis_protocol_sha256'] != registration_receipt['protocol_sha256']:
            raise ValueError('Historical release differs from analysis/calibration')
        datasets.append(analyse(historical, models, calibration, truth, thresholds, output))
    report = {'title': 'Seattle extreme-water warning experiments',
              'created_utc': datetime.now(timezone.utc).isoformat(), 'protocol_sha256': registration_receipt['protocol_sha256'],
              'thresholds': {k: {'value_msl_m': v, 'label': 'Current NOAA/NOS ' + k} for k, v in thresholds.items()},
              'threshold_caveat': 'Current NOS station-datum thresholds converted to MSL, applied retrospectively; NWS severity levels differ. Hourly observations can miss six-minute peaks.',
              'datasets': datasets, 'calibration2025_sha256': sha(HERE / 'posthoc_data/calibration.json'),
              'physical_boundary': 'Warning/readiness proxies only; no inundated areas, evacuated residents or avoided damage are inferred.'}
    (output / 'data.json').write_text(json.dumps(report, separators=(',', ':'), allow_nan=False) + '\n')
    for dataset in datasets:
        chosen = [r for r in dataset['reports'] if r['threshold_name'] == 'minor' and r['model'] in ('chronos2_finetuned', 'lightgbm_refit')]
        print(dataset['id'], json.dumps([{k: r[k] for k in ('model', 'horizon_hours', 'policy')} | {'point': r['evaluation']['point'], 'event': r['evaluation']['event']} for r in chosen]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=['posthoc', 'calibrate-history', 'all'], default='all')
    args = parser.parse_args()
    if args.stage == 'calibrate-history':
        calibrate_history()
    else:
        run(include_history=args.stage == 'all')
