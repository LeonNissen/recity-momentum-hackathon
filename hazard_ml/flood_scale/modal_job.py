"""Larger radar training and independent fresh-data preparation in parallel Modal apps."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
app = modal.App('momentum-radar-scale')
volume = modal.Volume.from_name('momentum-radar-scale-v1', create_if_missing=True)
fresh_volume = modal.Volume.from_name('momentum-radar-fresh-sturm-v1', create_if_missing=True)
baseline_volume = modal.Volume.from_name('momentum-radar-flood-v1')
image = modal.Image.debian_slim(python_version='3.12').apt_install('libexpat1')
if modal.is_local():
    ROOT = HERE.parents[1]
    requirement_path = Path(tempfile.gettempdir()) / 'radar-scale-requirements.txt'
    requirement_path.write_text(subprocess.check_output(['uv', 'export', '--project', str(ROOT / 'bonus_model'),
                                                        '--frozen', '--no-hashes', '--no-header'], text=True))
    image = image.pip_install_from_requirements(str(requirement_path))
    for name in ('train.py', 'fresh_prepare.py', 'protocol.json'):
        image = image.add_local_file(HERE / name, f'/root/project/hazard_ml/flood_scale/{name}')
    image = image.add_local_file(HERE.parent / 'flood/train.py', '/root/project/hazard_ml/flood/train.py')
    image = image.add_local_file(HERE.parent / 'flood/manifest.json', '/root/project/hazard_ml/flood/manifest.json')


def safe(value):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', value):
        raise ValueError('Plain run/selection name required')
    return value


def extract_training(destination, expected_sha):
    with tarfile.open('/baseline/input.tar.gz', 'r:gz') as archive:
        raw = archive.extractfile('manifest.json').read()
        if hashlib.sha256(raw).hexdigest() != expected_sha:
            raise ValueError('Original frozen training archive differs')
        manifest = json.loads(raw)
        names = {'manifest.json', 'protocol.json'} | {r['file'] for r in manifest['samples'] if r['split'] != 'test'}
        for member in archive.getmembers():
            if member.name in names:
                if not member.isfile():
                    raise ValueError('Only declared regular training files accepted')
                archive.extract(member, destination, filter='data')


@app.function(image=image, cpu=8, memory=8192, timeout=900, retries=0, max_containers=1,
              volumes={'/fresh': fresh_volume})
def prepare_fresh():
    import sys
    sys.path.insert(0, '/root/project/hazard_ml/flood_scale')
    from fresh_prepare import prepare
    fresh_volume.reload()
    result = prepare(Path('/fresh/sturm'), Path('/root/project/hazard_ml/flood_scale/protocol.json'),
                     Path('/root/project/hazard_ml/flood/manifest.json'))
    fresh_volume.commit()
    return result


@app.function(image=image, gpu='H100', cpu=8, memory=16384, timeout=1800, retries=0, max_containers=4,
              volumes={'/volume': volume, '/baseline': baseline_volume}, env={'HF_HOME': '/volume/hf-cache', 'TORCH_HOME': '/volume/torch-cache'})
def trial(run_id, model_name, seed):
    import sys
    sys.path.insert(0, '/root/project/hazard_ml/flood_scale')
    from train import train
    volume.reload()
    baseline_volume.reload()
    protocol = Path('/root/project/hazard_ml/flood_scale/protocol.json')
    digest = json.loads(protocol.read_text())['train_manifest_sha256']
    with tempfile.TemporaryDirectory(prefix='radar-scale-') as directory:
        root = Path(directory)
        extract_training(root, digest)
        report = train(root, Path('/volume/runs') / safe(run_id) / f'{model_name}-seed{seed}', model_name, seed, protocol)
    volume.commit()
    return {k: report[k] for k in ('setup', 'validation_metrics', 'checkpoint_sha256')}


@app.function(image=image, gpu='H100', cpu=4, memory=8192, timeout=300, retries=0, max_containers=1,
              volumes={'/volume': volume, '/baseline': baseline_volume, '/fresh': fresh_volume})
def score_final(run_id, selection_name):
    import sys
    sys.path.insert(0, '/root/project/hazard_ml/flood_scale')
    from train import final
    volume.reload()
    baseline_volume.reload()
    fresh_volume.reload()
    base = Path('/volume').resolve()
    selection = base / (safe(selection_name) + '.json')
    config = json.loads(selection.read_text())
    checkpoint = base / 'runs' / safe(run_id) / config['selected_trial'] / 'model.pt'
    if not checkpoint.resolve().is_relative_to(base):
        raise ValueError('Checkpoint escapes scale volume')
    try:
        result = final(Path('/fresh/sturm'), base / 'runs' / safe(run_id) / 'fresh-final', selection, checkpoint,
                       Path('/baseline/runs/radar-unet-event-20261205/scratch-seed0/model.pt'),
                       Path('/root/project/hazard_ml/flood_scale/protocol.json'))
    finally:
        volume.commit()
    return result


@app.local_entrypoint()
def main(run_id: str, stage: str = 'train', selection_name: str = 'scale-selection'):
    safe(run_id)
    started = time.monotonic()
    if stage == 'prepare':
        print(json.dumps(prepare_fresh.remote()), flush=True)
    elif stage == 'train':
        for result in trial.starmap([(run_id, name, seed) for name in ('unet101', 'deeplab50') for seed in (0, 1)]):
            print(json.dumps(result), flush=True)
    elif stage == 'final':
        print(json.dumps(score_final.remote(run_id, selection_name)), flush=True)
    else:
        raise ValueError('Use prepare, train or final stage')
    print(f'Finished {stage} in {time.monotonic()-started:.3f}s', flush=True)
