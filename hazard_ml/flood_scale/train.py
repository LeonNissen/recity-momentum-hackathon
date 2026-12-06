"""Larger full-context SAR models; new STURM observations are scored once."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import time

import numpy as np
import segmentation_models_pytorch as smp
import torch
from torch.utils.data import DataLoader, Dataset

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('flood_baseline', HERE.parent / 'flood/train.py')
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
MODELS = ('unet101', 'deeplab50')


def make_model(name, pretrained=True):
    weights = 'imagenet' if pretrained else None
    if name == 'unet101':
        return smp.Unet(encoder_name='resnet101', encoder_weights=weights, in_channels=2, classes=1)
    if name == 'deeplab50':
        return smp.DeepLabV3Plus(encoder_name='resnet50', encoder_weights=weights, in_channels=2, classes=1,
                               encoder_output_stride=16)
    raise ValueError('Unplanned larger architecture')


class FullChips(Dataset):
    def __init__(self, images, labels):
        self.images, self.labels = images, labels

    def __len__(self):
        return len(self.images)

    def __getitem__(self, index):
        x, y = self.images[index], self.labels[index]
        if random.random() < .5:
            x, y = x[:, :, ::-1], y[:, ::-1]
        if random.random() < .5:
            x, y = x[:, ::-1], y[::-1]
        return torch.from_numpy(x.copy()), torch.from_numpy(y.copy())


def train(root, output, model_name, seed, protocol_path):
    protocol = json.loads(protocol_path.read_text())
    if model_name not in MODELS or seed not in (0, 1) or not torch.cuda.is_available():
        raise ValueError('A declared trial and actual CUDA GPU are required')
    output.mkdir(parents=True, exist_ok=False)
    manifest = base.manifest_at(root, protocol['train_manifest_sha256'])
    if any((root / row['file']).exists() for row in manifest['samples'] if row['split'] == 'test'):
        raise ValueError('Old Bolivia development images must remain unopened by training')
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(8)
    started = time.monotonic()
    train_rows = [r for r in manifest['samples'] if r['split'] == 'train']
    val_rows = [r for r in manifest['samples'] if r['split'] == 'val']
    train_x, train_y = base.load_arrays(root, train_rows)
    val_x, val_y = base.load_arrays(root, val_rows)
    model = make_model(model_name).to('cuda')
    initial = hashlib.sha256()
    for name, value in model.encoder.state_dict().items():
        initial.update(name.encode())
        initial.update(value.detach().cpu().numpy().tobytes())
    optimizer = torch.optim.AdamW(model.parameters(), lr=protocol['learning_rate'], weight_decay=protocol['weight_decay'])
    loader = DataLoader(FullChips(train_x, train_y), batch_size=protocol['batch_size'], shuffle=True, num_workers=0)
    best, best_epoch, history = (-1, float('-inf')), 0, []
    for epoch in range(protocol['epochs']):
        model.train()
        losses = []
        for x, y in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = base.masked_loss(model(x.cuda())[:, 0], y.cuda())
            if not torch.isfinite(loss):
                raise ValueError('Nonfinite training loss')
            loss.backward()
            optimizer.step()
            losses.append(float(loss.detach()))
        score, val_loss, _, chip_scores = base.evaluate(model, val_x, val_y, 'cuda')
        history.append({'epoch': epoch + 1, 'training_loss': float(np.mean(losses)), 'validation_loss': val_loss, **score})
        print(f'{model_name} seed{seed} epoch{epoch+1} valIoU={score["water_iou"]:.5f}', flush=True)
        current = (score['water_iou'], -val_loss)
        if current > best:
            best, best_epoch = current, epoch + 1
            torch.save({'state_dict': {k: v.detach().cpu() for k, v in model.state_dict().items()}, 'model': model_name,
                        'seed': seed, 'protocol_sha256': base.sha(protocol_path), 'best_epoch': best_epoch}, output / 'model.pt')
        if epoch + 1 - best_epoch >= protocol['patience']:
            break
    state = torch.load(output / 'model.pt', map_location='cuda', weights_only=True)
    model.load_state_dict(state['state_dict'])
    score, val_loss, _, chip_scores = base.evaluate(model, val_x, val_y, 'cuda')
    result = {'setup': {'model': model_name, 'seed': seed, 'device': 'cuda', 'gpu': torch.cuda.get_device_name(),
                         'parameters': sum(p.numel() for p in model.parameters()), 'train_chips': len(train_rows),
                         'validation_chips': len(val_rows), 'training_input_size': 512, 'batch_size': protocol['batch_size'],
                         'best_epoch': best_epoch, 'epochs_completed': len(history), 'fresh_test_opened': False,
                         'old_bolivia_opened': False, 'smoke': False, 'protocol_sha256': base.sha(protocol_path),
                         'dataset_manifest_sha256': base.sha(root / 'manifest.json'), 'training_source_sha256': base.sha(__file__),
                         'initial_encoder_state_sha256': initial.hexdigest(), 'smp_version': smp.__version__,
                         'torch_version': str(torch.__version__), 'seconds': round(time.monotonic() - started, 3)},
              'checkpoint_sha256': base.sha(output / 'model.pt'), 'validation_metrics': score, 'validation_loss': val_loss,
              'history': history, 'validation_chips': [{'id': r['id'], **m} for r, m in zip(val_rows, chip_scores)]}
    (output / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def freeze(trials, output, protocol_path, old_manifest_path, fresh_manifest_path):
    if output.exists():
        raise FileExistsError('Frozen scale selection already exists')
    paths = sorted(trials.glob('*/validation.json'))
    reports = [json.loads(path.read_text()) for path in paths]
    expected = {(model, seed) for model in MODELS for seed in (0, 1)}
    if len(reports) != 4 or {(r['setup']['model'], r['setup']['seed']) for r in reports} != expected:
        raise ValueError('All four predeclared larger trials must finish')
    expected_ids = {r['id'] for r in json.loads(old_manifest_path.read_text())['samples'] if r['split'] == 'val'}
    for report in reports:
        setup = report['setup']
        if (setup['smoke'] is not False or setup['fresh_test_opened'] is not False or setup['old_bolivia_opened'] is not False
                or setup['protocol_sha256'] != base.sha(protocol_path) or setup['dataset_manifest_sha256'] != base.sha(old_manifest_path)
                or len(report['validation_chips']) != len(expected_ids)
                or {r['id'] for r in report['validation_chips']} != expected_ids):
            raise ValueError('Incomplete or exposed selection candidate')
    selected = sorted(reports, key=lambda r: (-r['validation_metrics']['water_iou'], r['validation_loss'], r['setup']['model'], r['setup']['seed']))[0]
    protocol = json.loads(protocol_path.read_text())
    fresh = json.loads(fresh_manifest_path.read_text())
    expected_fresh = {Path(row['tile_id']).stem for row in protocol['fresh_dataset']['tiles']} - {row['id'] for row in fresh['excluded']}
    if (fresh['protocol_sha256'] != base.sha(protocol_path) or fresh['old_manifest_sha256'] != base.sha(old_manifest_path)
            or len(fresh['samples']) != len(expected_fresh) or {r['id'] for r in fresh['samples']} != expected_fresh
            or any(r['sar_date'] < '2021' for r in fresh['samples'])):
        raise ValueError('Fresh metadata/geographic audit differs from the predeclared protocol')
    result = {'frozen': True, 'model': selected['setup']['model'], 'seed': selected['setup']['seed'],
              'checkpoint_sha256': selected['checkpoint_sha256'], 'selected_trial': paths[reports.index(selected)].parent.name,
              'protocol_sha256': base.sha(protocol_path), 'training_manifest_sha256': base.sha(old_manifest_path),
              'fresh_manifest_sha256': base.sha(fresh_manifest_path), 'validation_metrics': selected['validation_metrics'],
              'baseline_checkpoint_sha256': protocol['baseline_checkpoint_sha256'],
              'baseline_vh_threshold_db': protocol['baseline_vh_threshold_db'], 'prediction_threshold': .5,
              'trial_reports_sha256': {str(p.relative_to(trials)): base.sha(p) for p in paths}}
    output.write_text(json.dumps(result, indent=2) + '\n')
    return result


def final(fresh_root, output, selection_path, checkpoint, baseline_checkpoint, protocol_path):
    selection = json.loads(selection_path.read_text())
    if (not selection.get('frozen') or selection['protocol_sha256'] != base.sha(protocol_path)
            or base.sha(checkpoint) != selection['checkpoint_sha256']
            or base.sha(baseline_checkpoint) != selection['baseline_checkpoint_sha256']
            or base.sha(fresh_root / 'manifest.json') != selection['fresh_manifest_sha256']):
        raise ValueError('Frozen final source/hash mismatch')
    with (output.parent / 'fresh-final-started.json').open('x') as handle:
        json.dump({'selection_sha256': base.sha(selection_path)}, handle)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    manifest = json.loads((fresh_root / 'manifest.json').read_text())
    rows = manifest['samples']
    images, labels = base.load_arrays(fresh_root, rows)
    model = make_model(selection['model'], pretrained=False)
    model.load_state_dict(torch.load(checkpoint, map_location='cpu', weights_only=True)['state_dict'])
    model.cuda()
    score, loss, probs, chip_scores = base.evaluate(model, images, labels, 'cuda', batch_size=16)
    del model
    reference = base.make_model('scratch')
    reference.load_state_dict(torch.load(baseline_checkpoint, map_location='cpu', weights_only=True)['state_dict'])
    reference.cuda()
    baseline_score, _, baseline_probs, baseline_chips = base.evaluate(reference, images, labels, 'cuda', batch_size=16)
    vh_chips = [base.metrics(y, x[1] * 30 - 30 < selection['baseline_vh_threshold_db']) for x, y in zip(images, labels)]
    for row, p, b in zip(rows, probs, baseline_probs):
        np.savez_compressed(output / f'{row["id"]}.npz', prediction=(p >= .5).astype(np.uint8), baseline=(b >= .5).astype(np.uint8))
    chips = [{'id': row['id'], 'activation': row['activation'], 'country': row['country'], 'sar_date': row['sar_date'],
              'model': m, 'baseline': b, 'vh': v} for row, m, b, v in zip(rows, chip_scores, baseline_chips, vh_chips)]
    events = {}
    for event in sorted({r['activation'] for r in rows}):
        group = [r for r in chips if r['activation'] == event]
        events[event] = {'chips': len(group), 'model': base.aggregate([r['model'] for r in group]),
                         'baseline': base.aggregate([r['baseline'] for r in group])}
    result = {'setup': {'selection_sha256': base.sha(selection_path), 'protocol_sha256': base.sha(protocol_path),
                        'fresh_manifest_sha256': selection['fresh_manifest_sha256'], 'checkpoint_sha256': selection['checkpoint_sha256'],
                        'baseline_checkpoint_sha256': selection['baseline_checkpoint_sha256'], 'model': selection['model'], 'seed': selection['seed'],
                        'device': 'cuda', 'gpu': torch.cuda.get_device_name(), 'seconds': round(time.monotonic() - started, 3),
                        'test': 'Fresh2021+ STURM activation/date/geometry audited external tiles, not Seattle', 'chips': len(rows)},
              'test_metrics': score, 'test_loss': loss, 'fixed_original_baseline': baseline_score,
              'fixed_vh_baseline': {'threshold_db': selection['baseline_vh_threshold_db'], **base.aggregate(vh_chips)},
              'mean_chip_water_iou': float(np.mean([r['model']['water_iou'] for r in chips])),
              'mean_activation_water_iou': float(np.mean([r['model']['water_iou'] for r in events.values()])),
              'activation_metrics': events, 'test_chips': chips}
    (output / 'metrics.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--fresh-manifest', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(freeze(args.trials, args.output, HERE / 'protocol.json', HERE.parent / 'flood/manifest.json', args.fresh_manifest), indent=2))
