"""Cross-check raw public-source values, local training membership and datum conversion."""

import csv
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load(name):
    return json.loads((HERE / name).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    receipts = load('receipts.json')
    for receipt in receipts:
        assert sha(HERE / receipt['file']) == receipt['sha256'], receipt['file']
    datums = load('datums_metric.json')
    assert datums['units'] == 'meters' and datums['epoch'] == '1983-2001'
    offsets = {row['name']: row['value'] for row in datums['datums']}
    levels = load('floodlevels_metric.json')
    names = ('nos_minor', 'nos_moderate', 'nos_major', 'nws_minor', 'nws_moderate', 'nws_major')
    thresholds = {name: {'station_datum_m': levels[name],
                         'mhhw_m': round(levels[name] - offsets['MHHW'], 3),
                         'msl_m': round(levels[name] - offsets['MSL'], 3)} for name in names}
    # Independent NOAA inundation-table values, not fitted to observed forecast outcomes.
    published_mhhw = (.639, .904, 1.309, .640, .914, 1.036)
    assert tuple(thresholds[name]['mhhw_m'] for name in names) == published_mhhw
    source_peaks = {}
    for day in ('20221227', '20260104'):
        for product in ('hourly_height', 'water_level'):
            filename = f'{product}_{day}_msl.json'
            rows = load(filename)['data']
            assert len(rows) == (24 if product == 'hourly_height' else 240)
            peak = max(rows, key=lambda row: float(row['v']))
            source_peaks[f'{product}_{day}'] = {**peak, 'time_zone': 'UTC', 'units': 'metres MSL',
                                               'source_file': filename}
    record = load('topten_msl_metric.json')['topTenWaterLevels'][0]
    assert record['peakDate'] == '2022-12-27' and record['peakTime'] == '16:42'
    assert record['datum'] == 'MSL' and record['height'] == 2.585
    assert source_peaks['water_level_20221227']['t'] == '2022-12-27 16:42'
    assert float(source_peaks['water_level_20221227']['v']) == record['height']
    local = {}
    for name, day in (('water_train.csv.gz', '2022-12-27'), ('water_test.csv.gz', '2026-01-04')):
        path = ROOT / 'hazard_ml/timeseries_scale/data' / name
        with gzip.open(path, 'rt') as handle:
            rows = list(csv.DictReader(handle))
        valid = [row for row in rows if row['level'] not in ('', 'nan')]
        peak = max(valid, key=lambda row: float(row['level']))
        subset = {row[''][:16]: float(row['level']) for row in rows if row[''][:10] == day}
        assert len(subset) == 24
        direct = load(f'hourly_height_{day.replace("-", "")}_msl.json')['data']
        assert all(subset[row['t']] == float(row['v']) for row in direct)
        local[name] = {'path': str(path.relative_to(ROOT)), 'sha256': sha(path), 'rows': len(rows),
                       'first_utc': rows[0][''], 'last_utc': rows[-1][''],
                       'max_utc': peak[''], 'max_msl_m': float(peak['level']),
                       'event_day_rows': len(subset), 'event_day_exact_hourly_source_match': True}
    report = {'source_receipts_verified': len(receipts), 'station': '9447130',
              'datum_epoch': datums['epoch'], 'datum_accepted': datums['accepted'],
              'datum_offsets_metres_above_station_datum': offsets,
              'thresholds': thresholds,
              'threshold_validity': 'Current snapshot applied retrospectively; metadata has no effective-from/history fields',
              'observed_peaks': source_peaks, 'topten_record': record,
              'local_cohorts': local,
              'limits': ['Tidal datum epoch is not the effective date of flood thresholds',
                         'Hourly maximum is not the six-minute maximum',
                         'No reconstructed publication latency or actual issued warning history',
                         'Station datum conversion is local to this gauge, not a spatial inundation transform']}
    (HERE / 'verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'verified_receipts': len(receipts), 'thresholds_msl': {k: v['msl_m'] for k, v in thresholds.items()},
                      'local_cohorts': local}, indent=2))


if __name__ == '__main__':
    main()
