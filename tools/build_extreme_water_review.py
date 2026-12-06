"""Export complete registered extreme-water comparisons, including every reference event."""

import json
import hashlib
from pathlib import Path
import shutil
import tempfile


def export_iteration(folder, destination):
    """Publish all frozen #i200 comparisons without modifying the baseline datasets."""
    folder, destination = Path(folder), Path(destination)
    def digest(name):
        return hashlib.sha256((folder / name).read_bytes()).hexdigest()
    def read(name):
        return json.loads((folder / name).read_text())
    replay, audit, release = read('replay.json'), read('audit.json'), read('replay.started.json')
    selection, calibration, protocol = read('selection.json'), read('calibration.json'), read('protocol.json')
    if (audit['replay_sha256'] != digest('replay.json') or replay['release_sha256'] != digest('replay.started.json')
            or release['protocol_sha256'] != digest('protocol.json')
            or release['selection_sha256'] != digest('selection.json')
            or release['calibration_sha256'] != digest('calibration.json')
            or selection['protocol_sha256'] != digest('protocol.json')
            or calibration['selection_sha256'] != digest('selection.json')
            or selection['selection_year'] != 2020 or calibration['margin_year'] != 2021
            or protocol['replay_years'] != [2022, 2023, 2024] or not audit['frozen_inputs_verified']):
        raise ValueError('Frozen iteration provenance chain mismatch')
    reports = replay['reports']
    expected = {(model, horizon, threshold, policy)
                for model in ('chronos2_finetuned', 'lightgbm_weather', 'blend_mae', 'blend_surge', 'chronos2_native_q90')
                for horizon in (1, 6, 24) for threshold in ('minor', 'moderate', 'major')
                for policy in ('unaltered', 'development_q90')}
    keys = [(row['model'], row['horizon_hours'], row['threshold_name'], row['policy']) for row in reports]
    if set(keys) != expected or len(keys) != 90 or audit['reports'] != 90:
        raise ValueError('Iteration must preserve all 90 model/horizon/threshold/policy comparisons')
    compact = [{**{key: row[key] for key in ('model', 'horizon_hours', 'threshold_name', 'policy', 'calibration')},
                'evaluation': {key: row['evaluation'][key] for key in ('point', 'event')}} for row in reports]
    output = {'evidence_boundary': replay['evidence_boundary'], 'reports': compact,
              'selection_year': 2020, 'margin_year': 2021, 'replay_years': [2022, 2023, 2024],
              'selection': selection['models'],
              'source_sha256': {name: digest(name) for name in ('protocol.json', 'selection.json', 'calibration.json', 'replay.started.json', 'replay.json', 'audit.json')}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, allow_nan=False) + '\n')
    return len(reports)


def export_extreme_water(source, destination):
    source, destination = Path(source), Path(destination)
    if not source.exists():
        return 0
    data = json.loads(source.read_text())
    if not data.get('protocol_sha256') or not data.get('datasets'):
        raise ValueError('Extreme-water review lacks protocol/datasets')
    ids = [d['id'] for d in data['datasets']]
    if len(ids) != len(set(ids)):
        raise ValueError('Repeated extreme-water datasets')
    count = 0
    assets = []
    for dataset in data['datasets']:
        reports = dataset['reports']
        keys = [(r['model'], r['horizon_hours'], r['threshold_name'], r['policy']) for r in reports]
        if not reports or len(keys) != len(set(keys)):
            raise ValueError('Missing or repeated warning comparisons')
        expected = {(r['threshold_name'], r['horizon_hours'], e['id']) for r in reports for e in r['evaluation']['events']}
        plotted = [(p['threshold_name'], p['horizon_hours'], p['id']) for p in dataset['event_plots']]
        if len(plotted) != len(set(plotted)) or set(plotted) != expected:
            raise ValueError('Extreme-water gallery must retain every reference event and horizon')
        for plot in dataset['event_plots']:
            for image in [plot['image'], *([plot['peak_image']] if plot.get('peak_image') else [])]:
                relative = Path(image)
                asset = (source.parent / relative).resolve(strict=True)
                if relative.is_absolute() or not asset.is_relative_to(source.parent.resolve()):
                    raise ValueError('Extreme-water asset escapes review folder')
                assets.append((asset, relative))
        count += len(plotted)
    destination.mkdir(parents=True, exist_ok=True)
    for asset, relative in assets:
        output = destination / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(asset, output)
    with tempfile.NamedTemporaryFile(mode='w', dir=destination, prefix='.data-', suffix='.json', delete=False) as handle:
        handle.write(json.dumps(data, separators=(',', ':'), allow_nan=False) + '\n')
        temporary = Path(handle.name)
    temporary.replace(destination / 'data.json')
    return count
