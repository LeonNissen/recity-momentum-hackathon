"""Freeze one model and optional reporting cutoffs using validation data exclusively."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

MODELS = ('resnet18.a1_in1k', 'resnet50.a1_in1k', 'convnext_tiny.in12k_ft_in1k')

def reporting_thresholds(examples, classes):
    thresholds, evidence = {}, {}
    for name in classes:
        support = sum(row['truth'] == name for row in examples)
        predictions = [row for row in examples if row['prediction'] == name]
        candidates = []
        for cutoff in sorted({row['confidence'] for row in predictions}):
            selected = [row for row in predictions if row['confidence'] >= cutoff]
            tp = sum(row['truth'] == name for row in selected)
            if len(selected) >= 10 and tp / len(selected) >= .9 and support and tp / support >= .2:
                candidates.append((len(selected), cutoff, tp))
        if candidates:
            n, cutoff, tp = max(candidates, key=lambda row: (row[0], -row[1]))
            thresholds[name] = cutoff
            evidence[name] = {'selected': n, 'true_positive': tp, 'support': support,
                              'precision': tp / n, 'recall': tp / support}
        else:
            thresholds[name] = None
            evidence[name] = {'selected': 0, 'support': support,
                              'reason': 'No validation cutoff meets precision >= .90, n >= 10, recall >= .20'}
    return thresholds, evidence


def choose(reports, validation_ids):
    if len(reports) != 6:
        raise ValueError('All six predeclared model/seed trials must complete before selection')
    identities = {(r['setup']['model'], r['setup']['seed']) for r in reports}
    if identities != {(model, seed) for model in MODELS for seed in (0, 1)}:
        raise ValueError('Missing, duplicate or undeclared model/seed trial')
    for report in reports:
        setup = report['setup']
        if setup.get('smoke') is not False:
            raise ValueError('Smoke or unverified trials cannot enter model selection')
        if setup['fresh_test_evaluated'] is not False or setup['test_images_opened'] != 0 or 'test_metrics' in report:
            raise ValueError('Trial exposed final test results before model selection')
        if any(row['split'] != 'val' for row in report['validation_examples']):
            raise ValueError('Only validation examples may fit reporting thresholds')
        examples = report['validation_examples']
        if (len(examples) != len(validation_ids)
                or report['validation_metrics']['samples'] != len(validation_ids)
                or {row['id'] for row in examples} != set(validation_ids)):
            raise ValueError('Every trial must evaluate the complete manifest validation set exactly once')
    return sorted(reports, key=lambda r: (-r['validation_metrics']['macro_f1'],
                                         -r['validation_metrics']['accuracy'],
                                         r['setup']['model'], r['setup']['seed']))[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('trials', type=Path)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to replace a frozen selection')
    paths = sorted(args.trials.rglob('validation.json'))
    reports = [json.loads(path.read_text()) for path in paths]
    digest = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if any(r['setup']['dataset_manifest_sha256'] != digest for r in reports):
        raise ValueError('Trials used a different dataset manifest')
    manifest = json.loads(args.manifest.read_text())
    validation_ids = {row['id'] for row in manifest['samples'] if row['split'] == 'val'}
    selected = choose(reports, validation_ids)
    thresholds, evidence = reporting_thresholds(selected['validation_examples'], selected['classes'])
    setup = selected['setup']
    result = {'frozen': True, 'frozen_utc': datetime.now(timezone.utc).isoformat(),
              'model': setup['model'], 'seed': setup['seed'], 'classes': selected['classes'],
              'checkpoint_sha256': selected['checkpoint_sha256'],
              'dataset_manifest_sha256': digest,
              'baseline_checkpoint_sha256': hashlib.sha256(args.baseline.read_bytes()).hexdigest(),
              'thresholds': thresholds, 'threshold_validation_evidence': evidence,
              'selection_rule': 'Highest validation macro F1; ties validation accuracy, model name, then seed',
              'reporting_rule': 'Validation precision >= .90, at least 10 predictions, recall >= .20; maximise coverage. Null means abstain for class. Not calibrated probabilities or guaranteed test precision.',
              'validation_metrics': selected['validation_metrics'],
              'selected_trial': str(paths[reports.index(selected)].parent.relative_to(args.trials)),
              'trial_report_sha256': {str(p.relative_to(args.trials)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
