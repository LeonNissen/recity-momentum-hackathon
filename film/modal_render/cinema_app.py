"""Ephemeral full-detail supersampled twin recorder; never deploy this app."""
import json
import subprocess
import time
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
volume = modal.Volume.from_name('momentum-film-render-v1')
app = modal.App('momentum-pitch-cinema')
image = (modal.Image.debian_slim(python_version='3.12')
         .apt_install('xvfb', 'libgl1', 'libegl1', 'libvulkan1', 'mesa-vulkan-drivers', 'vulkan-tools')
         .uv_pip_install('playwright==1.57.0')
         .run_commands('playwright install --with-deps chromium')
         .apt_install('ffmpeg')
         .env({'NVIDIA_DRIVER_CAPABILITIES': 'all'})
         .add_local_file(HERE/'cinema_worker.py', '/opt/browser_hq_worker.py'))


@app.function(image=image, gpu='H100', cpu=8, memory=32768, timeout=1200,
              max_containers=80, retries=0, scaledown_window=2, volumes={'/vol': volume})
def capture(job):
    volume.reload()
    output = Path('/vol/runs')/job['run_id']/f'batch-{job["batch"]}'
    output.mkdir(parents=True)
    config = output/'job.json'
    config.write_text(json.dumps({**job, 'output':str(output)}))
    try:
        subprocess.run(['python','/opt/browser_hq_worker.py',str(config)],check=True,timeout=job['timeout']-20)
    finally:
        volume.commit()
    return json.loads((output/'receipt.json').read_text())


@app.local_entrypoint()
def main(archive: str, out: str, proof: bool = True, containers: int = 12, timeout: int = 1200,
         start: int = 0, end: int = 3600, max_cost: float = 20, gpu: str = 'L40S', fast: bool = True):
    from film.modal_render.app import fetch, upload_once
    ranges, timeout, bound = capture_plan(proof, containers, timeout, start, end, max_cost, gpu)
    destination = Path(out)
    summary = json.loads(subprocess.check_output(['modal','billing','summary','--json'], text=True, timeout=30))
    if float(summary['billed_cost']) > 0 or float(summary['metered_cost']) >= 235:
        raise RuntimeError('Workspace credit reserve reached; refusing more work')
    prior_bound = sum(json.loads(p.read_text())['compute_ceiling_usd'] for p in destination.parent.glob('*/request.json'))
    if prior_bound + bound > 45:
        raise RuntimeError('Cinema track total function compute bound exceeds 45 USD')
    destination.mkdir(parents=True, exist_ok=True)
    assert not (destination/'request.json').exists()
    uploaded = upload_once(Path(archive).resolve(),'hq-built-twin')
    run_id = 'pitch-cinema-'+str(time.time_ns())
    jobs = [dict(run_id=run_id,archive=uploaded['path'],batch=i,start=a,end=b,proof_only=proof,timeout=timeout,fast_capture=fast) for i,(a,b) in enumerate(ranges)]
    request = dict(run_id=run_id,app_id=app.app_id,compute_ceiling_usd=bound,timeout=timeout,
                   containers=len(ranges),archive=uploaded,jobs=jobs,retries=0,gpu_requested=gpu)
    (destination/'request.json').write_text(json.dumps(request,indent=2))
    results = list(capture.with_options(timeout=timeout,max_containers=len(ranges),gpu=gpu).map(jobs,return_exceptions=True))
    failures = []
    for i,result in enumerate(results):
        if isinstance(result,Exception):
            failures.append({'batch':i,'range':ranges[i],'error':str(result)})
            continue
        remote = f'runs/{run_id}/batch-{i}'
        if not proof:
            if not (destination/f'part-{i:02d}.mp4').exists():
                fetch(remote+'/part.mp4',destination/f'part-{i:02d}.mp4')
        for image in result['proof']:
            if not (destination/image['file']).exists():
                fetch(remote+'/'+image['file'],destination/image['file'])
    complete = [r for r in results if not isinstance(r,Exception)]
    (destination/'receipt.json').write_text(json.dumps({**request,'batches':complete,'failures':failures},indent=2))
    print(json.dumps({'frames':sum(r['frames'] for r in complete),'compute_ceiling':bound,'failures':failures}))


def capture_plan(proof, containers, timeout, start, end, max_cost, gpu='H100'):
    """Validate the complete bounded submission before any upload or paid call."""
    if not 1 <= containers <= 80 or not 120 <= timeout <= 1200:
        raise ValueError('Need 1–80 containers and 120–1200 second timeout')
    if not 0 <= start < end <= 3600 or (not proof and end-start < containers):
        raise ValueError('Need nonempty unique frame shards within 0–3599')
    if proof:
        ranges, timeout = [(150,151),(180,181),(1200,1201),(2150,2151)], 480
    else:
        ranges = [(start+i*(end-start)//containers,start+(i+1)*(end-start)//containers) for i in range(containers)]
    rates = {'H100':4.29,'L40S':1.99}
    if gpu not in rates:
        raise ValueError('Only the authorised H100/L40S recorder GPUs are supported')
    bound = len(ranges)*timeout*(rates[gpu]+8*.0473+32*.008)/3600
    if not 0 < max_cost <= 235 or bound > max_cost:
        raise ValueError(f'Function compute ceiling {bound:.5f} exceeds allowed {max_cost}; excludes build/storage/transfer')
    return ranges, timeout, bound
