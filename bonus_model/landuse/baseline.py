"""Fixed six-colour-feature baseline on the same held-out functional-category crops."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.ensemble import HistGradientBoostingClassifier

from train import GROUP_NAMES, group_for, metrics, validate_manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.data / 'manifest.json').read_text())
    validate_manifest(manifest, args.data)
    features, labels = {}, {}
    for split in ('train', 'test'):
        features[split], labels[split] = [], []
        for sample in manifest['samples']:
            if sample['split'] != split:
                continue
            with Image.open(args.data / sample['image']) as src:
                image = np.asarray(src.convert('RGB'), dtype='float32') / 255
            features[split].append(np.concatenate([image.mean((0, 1)), image.std((0, 1))]))
            labels[split].append(GROUP_NAMES.index(group_for(sample['category'])))
    model = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0)
    model.fit(features['train'], labels['train'])
    predictions = model.predict(features['test']).tolist()
    majority = int(np.bincount(labels['train']).argmax())
    report = {'setup': {'model': 'HistGradientBoosting', 'features': 'RGB channel mean and standard deviation (6)',
                        'seed': 0, 'max_iter': 200, 'learning_rate': 0.1,
                        'selection': 'fixed settings; no test tuning'},
              'test_metrics': metrics(labels['test'], predictions, GROUP_NAMES),
              'majority_train_class': GROUP_NAMES[majority],
              'majority_test_metrics': metrics(labels['test'], [majority] * len(predictions), GROUP_NAMES)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
