"""Check saved 2026 report against independent source counts and hand-timed event facts."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def main():
    source_path = HERE / 'data_audit.json'
    report_path = HERE.parent / 'results/review/data.json'
    if not report_path.exists():
        report_path = HERE.parent / 'results/data.json'
    audit = json.loads(source_path.read_text())
    report = json.loads(report_path.read_text())
    dataset = next(d for d in report['datasets'] if d['id'] == 'posthoc-2026')
    reports = {(r['model'], r['horizon_hours'], r['policy'], r['threshold_name']): r['evaluation']
               for r in dataset['reports']}
    checked = 0
    for filename, source in audit['forecasts'].items():
        model = filename.removesuffix('-water.csv.gz')
        for horizon, expected in source['horizons'].items():
            result = reports[model, int(horizon), 'median', 'minor']
            independent = expected['posthoc_minor_no_margin_points']
            assert result['point']['samples'] == 2424
            for key in ('tp', 'fp', 'fn'):
                assert result['point'][key] == independent[key], (model, horizon, key)
            assert result['event']['reference_events'] == 1
            if horizon == '1':
                assert result['event']['covered_complete_events'] == 0
                assert result['point']['recall'] is None
                assert result['event']['advance_recall'] is None
            checked += 1
    for model in ('chronos2_finetuned', 'lightgbm_refit'):
        six = reports[model, 6, 'median', 'minor']
        assert six['event']['lead_hours'] == [5.]
        assert six['event']['ready_events'] == {'1': 1, '3': 1, '6': 0, '12': 0, '24': 0}
        median = reports[model, 24, 'median', 'minor']
        assert median['event']['detection_recall'] == 1.
        assert median['event']['advance_recall'] == 0.
        assert median['event']['lead_hours'] == []
        upper = reports[model, 24, 'development_q90', 'minor']
        assert upper['point']['tp'] == 2 and upper['point']['fp'] == 0 and upper['point']['fn'] == 0
        assert upper['event']['lead_hours'] == [23.]
        assert upper['event']['ready_events'] == {'1': 1, '3': 1, '6': 1, '12': 1, '24': 0}
        checked += 3
    for (model, horizon, policy, threshold), result in reports.items():
        if threshold in ('moderate', 'major'):
            assert result['event']['reference_events'] == 0
            assert result['event']['advance_recall'] is None
        if 'zero_shot' in model:
            assert policy == 'median'
        assert result['event']['warning_hours'] == result['point']['predicted_pairs'] * 3
    output = {'created_utc': datetime.now(timezone.utc).isoformat(),
              'evaluated_report_path': str(report_path.relative_to(HERE.parent)),
              'data_audit_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
              'evaluated_report_sha256': hashlib.sha256(report_path.read_bytes()).hexdigest(),
              'independently_checked_case_count': checked, 'report_rows': len(reports),
              'all_checks_successful': True,
              'interpretation': 'Only one minor episode in2026;1h unevaluable.6h nominal lead gives5h preparation.24h empirical-margin gives23h preparation;median misses first crossing. No moderate/major warning validation possible.'}
    HERE.joinpath('report_audit.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
