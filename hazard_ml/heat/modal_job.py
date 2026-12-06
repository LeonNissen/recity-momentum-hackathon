"""Bounded Modal CPU trials; final test is uploaded only after selection freezes."""

import json
from pathlib import Path
import time
import tomllib

import modal

HERE = Path(__file__).resolve().parent
VOLUME_NAME = 'momentum-seattle-heat-v1'
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App('momentum-seattle-heat')
packages = {'lightgbm', 'numpy', 'scipy', 'scikit-learn', 'joblib', 'threadpoolctl'}
image = modal.Image.debian_slim(python_version='3.12')
if modal.is_local():
    ROOT = HERE.parents[1]
    pins = [f"{p['name']}=={p['version']}" for p in tomllib.loads((ROOT / 'response_agent/uv.lock').read_text())['package'] if p['name'] in packages]
    image = (image.apt_install('libgomp1').pip_install(*pins)
             .add_local_file(HERE / 'train.py', '/root/heat/train.py'))


@app.function(image=image, volumes={'/volume': volume}, cpu=4, memory=4096,
              timeout=300, retries=1, max_containers=6)
def trial(run_id, leaves, seed):
    import sys
    sys.path.insert(0, '/root/heat')
    from train import run_trial
    volume.reload()
    report = run_trial('/volume/trainval.json', leaves, seed,
                       Path('/volume/runs') / run_id / f'leaves{leaves}-seed{seed}')
    volume.commit()
    return report


@app.function(image=image, volumes={'/volume': volume}, cpu=4, memory=4096,
              timeout=300, retries=0, max_containers=1)
def evaluate(run_id, selected_trial):
    import sys
    sys.path.insert(0, '/root/heat')
    from train import final
    volume.reload()
    try:
        result = final('/volume/selection.json', '/volume/trainval.json', '/volume/test.json',
                       Path('/volume/runs') / run_id / selected_trial / 'model.txt',
                       Path('/volume/runs') / run_id / 'final')
    finally:
        volume.commit()
    return {k: v for k, v in result.items() if k != 'examples'}


@app.local_entrypoint()
def main(run_id: str, final: bool = False, selected_trial: str = ''):
    import re
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', run_id):
        raise ValueError('Use a plain run ID')
    start = time.monotonic()
    if final:
        if not re.fullmatch(r'leaves(7|15|31)-seed[01]', selected_trial):
            raise ValueError('Use a predeclared trial')
        print(json.dumps(evaluate.remote(run_id, selected_trial)))
    else:
        for report in trial.starmap([(run_id, leaves, seed) for leaves in (7, 15, 31) for seed in (0, 1)]):
            print(json.dumps(report))
    print(f'End-to-end seconds: {time.monotonic() - start:.3f}')
