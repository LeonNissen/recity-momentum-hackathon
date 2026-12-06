"""Independent development-only calibration/release audit before historical evaluation."""

import csv
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def csv_rows(path):
    with gzip.open(path, 'rt') as handle:
        return list(csv.DictReader(handle))


def stamp(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    assert result.tzinfo is not None
    return result


def main():
    folder = BASE / 'historical_results'
    calibration_path = folder / 'warning_calibration.json'
    release = read(folder / 'final_release.json')
    calibration = read(calibration_path)
    selection_path = folder / 'selection.json'
    selection = read(selection_path)
    assert sha(calibration_path) == '6b8442e970640e202904b17489f45506c7c26e23b07717a597c2e0d41c89e82c'
    assert sha(selection_path) == '11bf38294c7e4d56596ed6ac71529144ce7510991629286d54e9705371ad2db7'
    assert release['calibration_sha256'] == sha(calibration_path)
    assert release['selection_sha256'] == sha(selection_path) == calibration['selection_sha256']
    assert release['analysis_protocol_sha256'] == sha(BASE / 'analysis_protocol.json') == calibration['analysis_protocol_sha256']
    assert selection['protocol_sha256'] == sha(BASE / 'historical_protocol.json')
    assert selection['maximum_opened_year'] == 2020 and selection['selection_year'] == 2020
    assert stamp(selection['frozen_utc']) < stamp(calibration['created_utc']) <= stamp(release['frozen_utc'])
    assert calibration['period'] == '2021' and calibration['test_predictions_opened'] is False
    for path in (folder / 'trials').glob('*/validation.json'):
        trial = read(path)
        assert trial['local_training_years'] == [2016, 2019]
        assert trial['maximum_opened_year'] == trial['selection_year'] == 2020
        assert trial['test_opened'] is False and trial['smoke'] is False
    manifest = read(BASE / 'historical_data/manifest.json')
    raw_path = BASE / 'historical_data/water-2021.csv.gz'
    assert sha(raw_path) == manifest['data_sha256'][raw_path.name]
    truth = {stamp(r['']): float(r['level']) for r in csv_rows(raw_path)}
    assert len(truth) == 8760
    report = read(folder / 'year-2021/metrics.json')
    assert report['year'] == 2021 and report['split'] == 'calibration'
    assert report['selection_sha256'] == sha(selection_path)
    common = None
    margins, compared_rows = {}, 0
    for model, receipt in report['models'].items():
        path = folder / 'year-2021' / receipt['file']
        assert sha(path) == receipt['sha256'] == calibration['source_sha256'][str(path.relative_to(BASE))]
        rows = csv_rows(path)
        assert len(rows) == receipt['origins'] == 8711
        signature = [(r['origin_utc'], *(r[f'actual_h{h}'] for h in (1, 6, 24))) for r in rows]
        if common is not None:
            assert common == signature
        common = signature
        mapped = 'lightgbm_refit' if model == 'lightgbm_weather' else model
        if mapped != 'chronos2_native_q90':
            margins[mapped] = {}
        for horizon in (1, 6, 24):
            errors = []
            for row in rows:
                origin, target = stamp(row['origin_utc']), stamp(row[f'target_h{horizon}_utc'])
                assert origin.year == target.year == 2021
                assert target - origin == timedelta(hours=horizon)
                actual = float(row[f'actual_h{horizon}'])
                prediction = float(row[f'prediction_h{horizon}'])
                assert math.isfinite(actual) and math.isfinite(prediction)
                assert abs(actual - truth[target]) < 1e-10
                errors.append(actual - prediction)
            compared_rows += len(errors)
            if mapped == 'chronos2_native_q90':
                continue
            errors.sort()
            margin = max(0., errors[math.ceil((len(errors) - 1) * .9)])
            expected = calibration['models'][mapped][str(horizon)]
            assert expected['samples'] == 8711 and abs(margin - expected['margin_m']) < 1e-12
            assert abs(sum(e <= margin for e in errors) / len(errors) - expected['development_coverage']) < 1e-12
            margins[mapped][str(horizon)] = margin
    assert set(margins) == set(calibration['models'])
    local_future = [str(p) for year in (2022, 2023, 2024) for p in folder.glob(f'year-{year}*')]
    assert not local_future, local_future
    entry = read(folder / 'calibrate-entrypoint.json')
    raw_remote = subprocess.check_output(['modal', 'volume', 'ls', entry['volume'],
                                          f"/runs/{entry['run_id']}", '--json'], text=True)
    remote = json.loads(raw_remote)
    assert not any(f'year-{year}' in raw_remote for year in (2022, 2023, 2024)), remote
    HERE.joinpath('pretest_remote_listing.json').write_text(raw_remote + '\n')
    result = {'audited_utc': datetime.now(timezone.utc).isoformat(),
              'selection_sha256': sha(selection_path), 'calibration_sha256': sha(calibration_path),
              'release_sha256': sha(folder / 'final_release.json'),
              'analysis_protocol_sha256': release['analysis_protocol_sha256'],
              'origins_per_model': 8711, 'model_csvs': len(report['models']),
              'exact_source_target_pairs_checked': compared_rows, 'independently_checked_margins': margins,
              'training_and_selection_before_2021': True, 'local_test_outputs_present': False,
              'remote_test_outputs_present': False, 'all_checks_successful': True,
              'caveat': 'Local fitting/time separation only; foundation-pretraining overlap remains unknown'}
    HERE.joinpath('history_release_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
