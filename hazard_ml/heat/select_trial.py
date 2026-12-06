"""Freeze a complete six-trial validation comparison before final upload/scoring."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    reports = [(p.parent.name, json.loads(p.read_text())) for p in args.trials.rglob('validation.json')]
    if len(reports) != 6 or {(r['leaves'], r['seed']) for _, r in reports} != {(n, s) for n in (7, 15, 31) for s in (0, 1)}:
        raise ValueError('Need all six predeclared validation trials')
    input_sha = digest(args.data / 'trainval.json')
    manifest = json.loads((args.data / 'manifest.json').read_text())
    val_ids = {r['id'] for r in json.loads((args.data / 'trainval.json').read_text())['rows'] if r['split'] == 'val'}
    for _, r in reports:
        if r['test_rows_seen'] != 0 or r['trainval_sha256'] != input_sha:
            raise ValueError('Trial exposed test data or used another input')
        if set(r['validation_ids']) != val_ids or len(r['validation_ids']) != len(val_ids):
            raise ValueError('Incomplete or repeated validation observations')
    selected_name, selected = min(reports, key=lambda pair: (pair[1]['validation_metrics']['mae_c'], pair[1]['leaves'], pair[1]['seed']))
    result = {**selected, 'frozen': True, 'selected_trial': selected_name,
              'frozen_utc': datetime.now(timezone.utc).isoformat(),
              'test_sha256': manifest['test.json_sha256'], 'manifest_sha256': digest(args.data / 'manifest.json'),
              'selection_rule': manifest['selection'],
              'all_validation_results': {name: r['validation_metrics'] for name, r in reports}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as handle:
        json.dump(result, handle, indent=2)
        handle.write('\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'validation_ids'}, indent=2))


if __name__ == '__main__':
    main()
