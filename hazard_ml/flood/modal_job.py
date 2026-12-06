"""Four bounded H100 SAR trials and a separate once-only frozen final evaluation."""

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
VOLUME = 'momentum-radar-flood-v1'
app = modal.App('momentum-radar-flood')
volume = modal.Volume.from_name(VOLUME, create_if_missing=True)
image = modal.Image.debian_slim(python_version='3.12')
if modal.is_local():
    ROOT = HERE.parents[1]
    requirements = subprocess.check_output(['uv', 'export', '--project', str(ROOT / 'bonus_model'), '--frozen', '--no-hashes', '--no-header'], text=True)
    requirement_path = Path(tempfile.gettempdir()) / 'momentum-radar-flood-requirements.txt'
    requirement_path.write_text(requirements)
    image = image.pip_install_from_requirements(str(requirement_path))
    image = image.add_local_file(HERE / 'train.py', '/root/flood/train.py')
    image = image.add_local_file(HERE / 'modal_job.py', '/root/flood/modal_job.py')


def safe(value):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', value) or value in ('.', '..'):
        raise ValueError('Expected a plain run/archive filename')
    return value


def unpack(archive, destination, digest, include_test=False):
    with tarfile.open(archive, 'r:gz') as source:
        manifest_bytes = source.extractfile('manifest.json').read()
        if hashlib.sha256(manifest_bytes).hexdigest() != digest:
            raise ValueError('Archived manifest hash differs')
        manifest = json.loads(manifest_bytes)
        names = {'manifest.json', 'protocol.json'} | {row['file'] for row in manifest['samples'] if include_test or row['split'] != 'test'}
        for member in source.getmembers():
            if member.name in names:
                if not member.isfile():
                    raise ValueError('Only regular archive files are accepted')
                source.extract(member, destination, filter='data')
    return manifest


@app.function(image=image, gpu='H100', cpu=8, memory=16384, timeout=900, retries=0, max_containers=4,
              volumes={'/volume': volume}, env={'TORCH_HOME': '/volume/torch-cache', 'HF_HOME': '/volume/hf-cache'})
def trial(run_id, digest, pretraining, seed):
    import sys
    sys.path.insert(0, '/root/flood')
    from train import run_trial
    volume.reload()
    with tempfile.TemporaryDirectory(prefix='radar-trial-') as directory:
        root = Path(directory)
        unpack('/volume/input.tar.gz', root, digest, include_test=False)
        result = run_trial(root, Path('/volume/runs') / safe(run_id) / f'{pretraining}-seed{seed}', digest, pretraining, seed)
    volume.commit()
    return {key: result[key] for key in ('setup', 'validation_metrics', 'checkpoint_sha256')}


@app.function(image=image, gpu='H100', cpu=4, memory=8192, timeout=180, retries=0, max_containers=1,
              volumes={'/volume': volume})
def score_final(run_id, digest, selection_file, checkpoint_file):
    import sys
    sys.path.insert(0, '/root/flood')
    from train import final
    volume.reload()
    base = Path('/volume').resolve()
    selection = base / safe(selection_file)
    checkpoint = (base / checkpoint_file).resolve()
    if not checkpoint.is_relative_to(base):
        raise ValueError('Checkpoint escapes volume')
    with tempfile.TemporaryDirectory(prefix='radar-final-') as directory:
        root = Path(directory)
        unpack(base / 'input.tar.gz', root, digest, include_test=True)
        try:
            result = final(root, base / 'runs' / safe(run_id) / 'final', selection, checkpoint)
        finally:
            volume.commit()
    return result


@app.local_entrypoint()
def main(run_id: str, manifest_sha: str, final: bool = False, selection_file: str = 'selection.json', checkpoint_file: str = ''):
    safe(run_id)
    if not re.fullmatch(r'[0-9a-f]{64}', manifest_sha):
        raise ValueError('Exact manifest SHA-256 required')
    started = time.monotonic()
    if final:
        print(json.dumps(score_final.remote(run_id, manifest_sha, selection_file, checkpoint_file)), flush=True)
    else:
        tasks = [(run_id, manifest_sha, model, seed) for model in ('scratch', 'imagenet') for seed in (0, 1)]
        for result in trial.starmap(tasks):
            print(json.dumps(result), flush=True)
    print(f'Finished in {time.monotonic() - started:.3f}s; volume={VOLUME}, run={run_id}', flush=True)
