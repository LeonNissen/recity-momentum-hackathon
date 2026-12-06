"""Train SAR U-Net candidates on event-disjoint data; score frozen Bolivia once."""

import argparse
import hashlib
import json
from pathlib import Path
import random
import time

import numpy as np
import segmentation_models_pytorch as smp
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

MODELS = ('scratch', 'imagenet')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metrics(truth, prediction):
    truth, prediction = np.asarray(truth), np.asarray(prediction, dtype=bool)
    valid = truth >= 0
    tp = int(((truth == 1) & prediction & valid).sum())
    fp = int(((truth == 0) & prediction & valid).sum())
    fn = int(((truth == 1) & ~prediction & valid).sum())
    tn = int(((truth == 0) & ~prediction & valid).sum())
    return counts_metrics(tp, fp, fn, tn)


def counts_metrics(tp, fp, fn, tn):
    return {'valid_pixels': tp + fp + fn + tn, 'water_pixels': tp + fn,
            'water_iou': tp / (tp + fp + fn) if tp + fp + fn else None,
            'water_f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
            'precision': tp / (tp + fp) if tp + fp else None,
            'recall': tp / (tp + fn) if tp + fn else None,
            'accuracy': (tp + tn) / (tp + fp + fn + tn) if tp + fp + fn + tn else None,
            'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn}


def aggregate(rows):
    return counts_metrics(*(sum(row[key] for row in rows) for key in ('tp', 'fp', 'fn', 'tn')))


def manifest_at(root, digest):
    path = root / 'manifest.json'
    if sha(path) != digest:
        raise ValueError('Dataset manifest SHA differs')
    manifest = json.loads(path.read_text())
    events = {split: {r['event'] for r in manifest['samples'] if r['split'] == split} for split in ('train', 'val', 'test')}
    overlap = any(events[a] & events[b] for a, b in (('train', 'val'), ('train', 'test'), ('val', 'test')))
    if events['test'] != {'Bolivia'} or events['val'] != {'India'} or overlap:
        raise ValueError('Entire-event isolation violated')
    if len({r['id'] for r in manifest['samples']}) != len(manifest['samples']):
        raise ValueError('Repeated chip identity')
    return manifest


def load_arrays(root, rows):
    images, labels = [], []
    for row in rows:
        path = (root / row['file']).resolve()
        if not path.is_relative_to(root.resolve()) or sha(path) != row['sha256']:
            raise ValueError('Prepared image path/hash differs')
        with np.load(path) as array:
            images.append(array['x'].astype(np.float32))
            labels.append(array['y'])
    return images, labels


class Chips(Dataset):
    def __init__(self, images, labels, augment=False):
        self.images, self.labels, self.augment = images, labels, augment

    def __len__(self):
        return len(self.images)

    def __getitem__(self, index):
        x, y = self.images[index], self.labels[index]
        if self.augment:
            for _ in range(4):
                top, left = random.randrange(257), random.randrange(257)
                cropped = y[top:top + 256, left:left + 256]
                if (cropped >= 0).any():
                    break
            x, y = x[:, top:top + 256, left:left + 256], cropped
            if random.random() < .5:
                x, y = x[:, :, ::-1], y[:, ::-1]
            if random.random() < .5:
                x, y = x[:, ::-1], y[::-1]
        return torch.from_numpy(x.copy()), torch.from_numpy(y.copy())


def masked_loss(logits, truth):
    valid = truth >= 0
    targets = (truth == 1).float()
    bce = nn.functional.binary_cross_entropy_with_logits(logits, targets, reduction='none')
    bce = (bce * valid).sum() / valid.sum().clamp_min(1)
    probs = logits.sigmoid() * valid
    dice = 1 - (2 * (probs * targets).sum() + 1) / (probs.sum() + (targets * valid).sum() + 1)
    return bce + dice


def make_model(pretraining):
    if pretraining not in MODELS:
        raise ValueError('Unplanned model')
    return smp.Unet(encoder_name='resnet18', encoder_weights='imagenet' if pretraining == 'imagenet' else None,
                    in_channels=2, classes=1, activation=None)


def evaluate(model, images, labels, device, batch_size=4):
    model.eval()
    results, probabilities, losses = [], [], []
    with torch.no_grad():
        for x, y in DataLoader(Chips(images, labels), batch_size=batch_size):
            x, y = x.to(device), y.to(device)
            logits = model(x)[:, 0]
            losses.append(float(masked_loss(logits, y)))
            probs = logits.sigmoid().cpu().numpy()
            probabilities.extend(probs)
            results.extend(metrics(target, prediction >= .5) for target, prediction in zip(y.cpu().numpy(), probs))
    return aggregate(results), sum(losses) / len(losses), probabilities, results


def run_trial(root, out, manifest_sha, pretraining, seed):
    if not torch.cuda.is_available():
        raise RuntimeError('Quality run requires actual CUDA GPU')
    if out.exists():
        raise FileExistsError('Trial output already exists')
    out.mkdir(parents=True)
    manifest = manifest_at(root, manifest_sha)
    train_rows = [r for r in manifest['samples'] if r['split'] == 'train']
    val_rows = [r for r in manifest['samples'] if r['split'] == 'val']
    if any((root / r['file']).exists() for r in manifest['samples'] if r['split'] == 'test'):
        raise ValueError('Fresh test images must not be materialised in trial container')
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(8)
    started = time.monotonic()
    train_x, train_y = load_arrays(root, train_rows)
    val_x, val_y = load_arrays(root, val_rows)
    model = make_model(pretraining).to('cuda')
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0003, weight_decay=.0001)
    loader = DataLoader(Chips(train_x, train_y, augment=True), batch_size=8, shuffle=True, num_workers=0)
    history, best, best_epoch = [], (-1, float('-inf')), 0
    for epoch in range(30):
        model.train()
        losses = []
        for x, y in loader:
            x, y = x.to('cuda'), y.to('cuda')
            optimizer.zero_grad(set_to_none=True)
            loss = masked_loss(model(x)[:, 0], y)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.detach()))
        score, val_loss, _, _ = evaluate(model, val_x, val_y, 'cuda')
        history.append({'epoch': epoch + 1, 'train_loss': sum(losses) / len(losses), 'validation_loss': val_loss, **score})
        print(f'{pretraining} seed{seed} epoch{epoch+1}: valIoU={score["water_iou"]:.4f}', flush=True)
        current = (score['water_iou'], -val_loss)
        if current > best:
            best, best_epoch = current, epoch + 1
            torch.save({'state_dict': {key: value.detach().cpu() for key, value in model.state_dict().items()}, 'pretraining': pretraining, 'seed': seed,
                        'manifest_sha256': manifest_sha, 'best_epoch': best_epoch}, out / 'model.pt')
        if epoch + 1 - best_epoch >= 6:
            break
    state = torch.load(out / 'model.pt', map_location='cuda', weights_only=True)
    model.load_state_dict(state['state_dict'])
    score, val_loss, _, chip_scores = evaluate(model, val_x, val_y, 'cuda')
    thresholds = []
    for threshold in np.arange(-30, -4.99, .5):
        baseline = aggregate([metrics(y, (x[1] * 30 - 30) < threshold) for x, y in zip(val_x, val_y)])
        thresholds.append({'threshold_db': float(threshold), **baseline})
    baseline = max(thresholds, key=lambda r: (r['water_iou'], -r['threshold_db']))
    report = {'setup': {'pretraining': pretraining, 'seed': seed, 'manifest_sha256': manifest_sha,
                         'device': 'cuda', 'gpu': torch.cuda.get_device_name(), 'torch_version': str(torch.__version__),
                         'smp_version': str(smp.__version__), 'parameters': sum(p.numel() for p in model.parameters()),
                         'train_chips': len(train_rows), 'validation_chips': len(val_rows), 'test_chips_opened': 0,
                         'smoke': False, 'best_epoch': best_epoch, 'epochs_completed': len(history),
                         'loss': 'masked BCE plus soft Dice; invalid labels excluded', 'training_source_sha256': sha(__file__),
                         'seconds': round(time.monotonic() - started, 3)},
              'validation_metrics': score, 'validation_loss': val_loss, 'history': history,
              'checkpoint_sha256': sha(out / 'model.pt'), 'validation_baseline': baseline,
              'validation_chips': [{'id': row['id'], **score} for row, score in zip(val_rows, chip_scores)]}
    (out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def freeze(trials, manifest_sha, output, validation_ids):
    if output.exists():
        raise FileExistsError('Frozen selection already exists')
    paths = sorted(trials.glob('*/validation.json'))
    reports = [json.loads(p.read_text()) for p in paths]
    if {(r['setup']['pretraining'], r['setup']['seed']) for r in reports} != {(m, s) for m in MODELS for s in (0, 1)} or len(reports) != 4:
        raise ValueError('All four predeclared trials must complete')
    for report in reports:
        setup = report['setup']
        if setup['manifest_sha256'] != manifest_sha or setup['smoke'] is not False or setup['test_chips_opened'] != 0 or setup['validation_chips'] != 68:
            raise ValueError('Unverified/incomplete trial')
        if len(report['validation_chips']) != len(validation_ids) or {r['id'] for r in report['validation_chips']} != set(validation_ids):
            raise ValueError('Validation chip identities differ')
    selected = sorted(reports, key=lambda r: (-r['validation_metrics']['water_iou'], r['setup']['pretraining'], r['setup']['seed']))[0]
    result = {'frozen': True, 'manifest_sha256': manifest_sha, 'pretraining': selected['setup']['pretraining'],
              'seed': selected['setup']['seed'], 'checkpoint_sha256': selected['checkpoint_sha256'],
              'selected_trial': paths[reports.index(selected)].parent.name,
              'baseline_threshold_db': selected['validation_baseline']['threshold_db'], 'prediction_threshold': .5,
              'validation_metrics': selected['validation_metrics'],
              'validation_report_sha256': {str(p.relative_to(trials)): sha(p) for p in paths}}
    output.write_text(json.dumps(result, indent=2) + '\n')
    return result


def final(root, out, selection_path, checkpoint):
    selection = json.loads(selection_path.read_text())
    if not selection.get('frozen') or sha(checkpoint) != selection['checkpoint_sha256']:
        raise ValueError('Missing matching frozen checkpoint selection')
    manifest = manifest_at(root, selection['manifest_sha256'])
    marker = out.parent / 'final-started.json'
    with marker.open('x') as handle:
        json.dump({'selection_sha256': sha(selection_path)}, handle)
    if out.exists():
        raise FileExistsError('Final output already exists')
    out.mkdir(parents=True)
    started = time.monotonic()
    rows = [r for r in manifest['samples'] if r['split'] == 'test']
    images, labels = load_arrays(root, rows)
    state = torch.load(checkpoint, map_location='cpu', weights_only=True)
    model = make_model('scratch')
    model.load_state_dict(state['state_dict'])
    model.to('cuda')
    score, loss, probabilities, chip_scores = evaluate(model, images, labels, 'cuda')
    baseline = aggregate([metrics(y, x[1] * 30 - 30 < selection['baseline_threshold_db']) for x, y in zip(images, labels)])
    all_dry = aggregate([metrics(y, np.zeros_like(y, dtype=bool)) for y in labels])
    for row, probabilities in zip(rows, probabilities):
        np.savez_compressed(out / f'{row["id"]}.npz', prediction=(probabilities >= .5).astype(np.uint8))
    result = {'setup': {'selection_sha256': sha(selection_path), 'manifest_sha256': selection['manifest_sha256'],
                        'checkpoint_sha256': sha(checkpoint), 'pretraining': selection['pretraining'], 'seed': selection['seed'],
                        'device': 'cuda', 'gpu': torch.cuda.get_device_name(), 'test_event': 'Bolivia', 'test_chips': len(rows),
                        'seconds': round(time.monotonic() - started, 3), 'geography': 'Not Seattle; external event transfer'},
              'test_metrics': score, 'test_loss': loss, 'vh_threshold_baseline': {'threshold_db': selection['baseline_threshold_db'], **baseline},
              'all_dry_baseline': all_dry, 'test_chips': [{'id': row['id'], **score} for row, score in zip(rows, chip_scores)]}
    (out / 'metrics.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('trials', type=Path)
    parser.add_argument('--manifest-sha', required=True)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name('manifest.json'))
    args = parser.parse_args()
    manifest = manifest_at(args.manifest.parent, args.manifest_sha)
    validation_ids = {r['id'] for r in manifest['samples'] if r['split'] == 'val'}
    print(json.dumps(freeze(args.trials, args.manifest_sha, args.selection, validation_ids), indent=2))
