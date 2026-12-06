"""Export complete frozen disaster-ML results to the existing explorer."""

import json
from pathlib import Path
import shutil

from forecast_curves import export_curves
from build_extreme_water_review import export_extreme_water, export_iteration

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'hazard_ml'
OUT = ROOT / 'twin/public/hazard-ml'


def main():
    sources = {'timeseries': BASE / 'timeseries/results/final_summary.json',
               'heat': BASE / 'heat/results/metrics.json',
               'flood': BASE / 'flood/results/review/data.json',
               'damage': BASE / 'damage/gallery/data.json'}
    if not all(path.exists() for path in sources.values()):
        print('Disaster ML review: waiting for all completed experiment reports')
        return
    for name, path in [('flood_scale', BASE / 'flood_scale/results/review/data.json'),
                       ('damage_scale', BASE / 'damage_scale/gallery/data.json')]:
        if path.exists():
            sources[name] = path
    OUT.mkdir(parents=True, exist_ok=True)
    live = BASE / 'live/latest.json'
    if live.exists():
        # Refreshing a replay export must never silently issue a new live forecast.
        shutil.copy2(live, OUT / 'live.json')
    comparisons = export_iteration(BASE / 'extreme_water/iteration_results', OUT / 'forecast-iteration.json')
    for name, source in sources.items():
        data = json.loads(source.read_text())
        kind = name.split('_')[0]
        if kind in ('flood', 'damage'):
            examples = data['examples']
            ids = [r['id'] for r in examples]
            if len(ids) != len(set(ids)) or any(r['split'] != 'test' for r in examples):
                raise ValueError(f'{name}: repeated or non-test gallery observations')
            count = data['test_metrics'].get('samples', len(data['examples']))
            if name == 'flood':
                count = json.loads((BASE / 'flood/results/final/metrics.json').read_text())['setup']['test_chips']
            elif name == 'flood_scale':
                count = len(json.loads((BASE / 'flood_scale/protocol.json').read_text())['fresh_dataset']['tiles'])
            if len(examples) != count:
                raise ValueError(f'{name}: incomplete gallery')
            destination = OUT / name
            destination.mkdir(exist_ok=True)
            for example in examples:
                assets = list(example['images'].values()) if kind == 'damage' else [example[k] for k in ('sar_image', 'reference_image', 'prediction_image')]
                if 'baseline_image' in example:
                    assets.append(example['baseline_image'])
                for relative in assets:
                    src = (source.parent / relative).resolve(strict=True)
                    if not src.is_relative_to(source.parent.resolve()):
                        raise ValueError('Gallery asset escapes source folder')
                    target = destination / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, target)
            (destination / 'data.json').write_text(json.dumps(data) + '\n')
        else:
            if name == 'heat' and len(data['examples']) != data['test_metrics']['samples']:
                raise ValueError('Incomplete heat final results')
            (OUT / f'{name}.json').write_text(json.dumps(data) + '\n')
    cohorts = export_curves(BASE, OUT / 'forecast-curves.json')
    event_plots = export_extreme_water(BASE / 'extreme_water/results/review/data.json', OUT / 'extreme-water')
    print(f'Disaster ML review: {cohorts} complete forecast cohorts; '
          f'{event_plots} extreme-water event plots; {comparisons} frozen follow-up comparisons; exported reports: {", ".join(sources)}')


if __name__ == '__main__':
    main()
