"""Build the inspection gallery from a predeclared or validation-frozen test run."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=Path, default=ROOT / 'bonus_model/landuse/data')
    parser.add_argument('--metrics', type=Path, default=ROOT / 'bonus_model/landuse/results/seed0/metrics.json')
    parser.add_argument('--output', type=Path, default=ROOT / 'twin/public/landuse')
    parser.add_argument('--selection', type=Path, help='Frozen validation-selected expanded experiment')
    args = parser.parse_args()
    if not args.metrics.exists():
        print('Functional-category review: no completed seed-0 metrics yet')
        return
    data = json.loads(args.metrics.read_text())
    manifest = json.loads((args.dataset / 'manifest.json').read_text())
    if args.selection:
        selection = json.loads(args.selection.read_text())
        if not selection.get('frozen') or hashlib.sha256(args.selection.read_bytes()).hexdigest() != data['setup']['selection_sha256']:
            raise ValueError('Final report does not match the frozen selection')
        if hashlib.sha256((args.dataset / 'manifest.json').read_bytes()).hexdigest() != selection['dataset_manifest_sha256']:
            raise ValueError('Gallery images do not match the frozen final dataset')
        if data['setup']['checkpoint_sha256'] != selection['checkpoint_sha256']:
            raise ValueError('Final report uses another checkpoint')
        data['classes'] = selection['classes']
        data['frozen_selection'] = selection
    elif data['setup']['seed'] != 0:
        raise ValueError('The gallery uses predeclared seed 0, not a seed selected on test scores')
    if data['setup'].get('smoke') or len(data['examples']) != data['test_metrics']['samples']:
        raise ValueError('The gallery requires a complete test run, not smoke or selected examples')
    expected = {row['id']: row for row in manifest['samples'] if row['split'] == 'test'}
    if len(data['examples']) != len(expected) or {row['id'] for row in data['examples']} != set(expected):
        raise ValueError('Gallery must include every manifest test example exactly once')
    args.output.mkdir(parents=True, exist_ok=True)
    for i, example in enumerate(data['examples']):
        if example['split'] != 'test':
            raise ValueError('Review examples must be held-out test predictions')
        source = (args.dataset / example['image']).resolve(strict=True)
        row = expected[example['id']]
        if example['image'] != row['image'] or hashlib.sha256(source.read_bytes()).hexdigest() != row['image_sha256']:
            raise ValueError('Gallery crop does not match its manifest observation')
        if not source.is_relative_to(args.dataset.resolve()):
            raise ValueError('Example outside the prepared dataset')
        name = f'example_{i:04d}.jpg'
        shutil.copy2(source, args.output / name)
        example['image'] = name
    (args.output / 'data.json').write_text(json.dumps(data, indent=1) + '\n')
    print(f'Functional-category review: {len(data["examples"])} test predictions')


if __name__ == '__main__':
    main()
