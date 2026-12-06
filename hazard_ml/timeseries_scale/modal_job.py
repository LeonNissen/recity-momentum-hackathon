"""Four parallel H100 fine-tunes and a separately guarded 2026 final test per study."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
VOLUME_NAME = "momentum-seattle-timeseries-scale-v1"
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-seattle-timeseries-scale")
image = modal.Image.debian_slim(python_version="3.12").apt_install("libgomp1")
if modal.is_local():
    ROOT = HERE.parents[1]
    requirements = subprocess.check_output(["uv", "export", "--project", str(ROOT / "response_agent"),
                                            "--frozen", "--no-hashes", "--no-header"], text=True)
    path = Path(tempfile.gettempdir()) / "momentum-timeseries-scale-locked.txt"
    path.write_text(requirements)
    image = image.pip_install_from_requirements(str(path))
    for relative in ("hazard_ml/timeseries_scale/train.py", "hazard_ml/timeseries_scale/data.py",
                     "hazard_ml/timeseries_scale/protocol.json", "hazard_ml/timeseries_scale/aux.py",
                     "hazard_ml/timeseries_scale/aux_protocol.json", "hazard_ml/timeseries/train.py",
                     "hazard_ml/timeseries/prepare.py", "response_agent/tide.py"):
        image = image.add_local_file(ROOT / relative, "/root/project/" + relative)

CACHE = {"HF_HOME": "/volume/hf-cache", "HF_HUB_CACHE": "/volume/hf-cache/hub"}


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Use a plain run identifier")
    return value


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096, timeout=300, retries=0, max_containers=1)
def prepare():
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.data import prepare_remote
    volume.reload()
    result = prepare_remote(Path("/volume/base"), Path("/volume/data"))
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=180, retries=0, max_containers=1)
def preflight(run_id):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.train import preflight as run_preflight
    volume.reload()
    result = run_preflight(Path("/volume/base"), Path("/volume/runs") / safe_id(run_id) / "preflight", original_development=True)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=1800, retries=0, max_containers=4)
def neural_trial(run_id, seed, lr):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.train import neural_trial as run_trial, task_slug
    volume.reload()
    result = run_trial(Path("/volume/data"), Path("/volume/runs") / safe_id(run_id) / "trials" / task_slug(seed, lr), seed, lr)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096,
              timeout=600, retries=0, max_containers=6)
def baseline_trial(run_id, study, horizon, leaves):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.train import baseline_trial as run_trial
    volume.reload()
    slug = f"gbm-{study}-h{horizon}-leaves{leaves}"
    result = run_trial(Path("/volume/data"), Path("/volume/runs") / safe_id(run_id) / "trials" / slug, study, horizon, leaves)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=600, retries=0, max_containers=3)
def final_study(run_id, study):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.train import final_study as evaluate
    if study not in ("water", "load_mw", "solar_mw"):
        raise ValueError("Unknown study")
    volume.reload()
    try:
        return evaluate(Path("/volume/data"), Path("/volume/runs") / safe_id(run_id), study)
    finally:
        volume.commit()


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096, timeout=120, retries=0, max_containers=1)
def freeze_selection(run_id):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.train import select
    volume.reload()
    run = Path("/volume/runs") / safe_id(run_id)
    report = select(Path("/volume/data"), run / "trials", run / "selection.json")
    volume.commit()
    return report


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=180, retries=0, max_containers=1)
def aux_preflight(run_id):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.aux import preflight as smoke
    volume.reload()
    report = smoke(Path("/volume/base"), Path("/volume/runs") / safe_id(run_id) / "aux_preflight")
    volume.commit()
    return report


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=600, retries=0, max_containers=3)
def aux_final(run_id, study):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.timeseries_scale.aux import final_study as evaluate
    volume.reload()
    try:
        return evaluate(Path("/volume/data"), Path("/volume/runs") / safe_id(run_id), study)
    finally:
        volume.commit()


@app.local_entrypoint()
def main(run_id: str, stage: str = "train", results: str = str(HERE / "results")):
    safe_id(run_id)
    local = Path(results)
    local.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    if stage == "prepare":
        base = HERE.parent / "timeseries/data-v2"
        manifest = json.loads((base / "manifest.json").read_text())
        with volume.batch_upload() as upload:
            for name in ("manifest.json", *manifest["data_sha256"]):
                upload.put_file(base / name, "/base/" + name)
        report = prepare.remote()
        folder = HERE / "data"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"fresh_source_bytes": report["fresh_source_bytes"], "counts": report["counts"]}), flush=True)
    elif stage == "preflight":
        report = preflight.remote(run_id)
        (local / "preflight.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)
    elif stage == "aux_preflight":
        report = aux_preflight.remote(run_id)
        (local / "aux_preflight.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)
    elif stage == "train":
        calls = [(study, h, leaves, baseline_trial.spawn(run_id, study, h, leaves))
                 for study in ("water", "load_mw", "solar_mw") for h in (1, 6, 24) for leaves in (15, 31, 63)]
        def save(slug, report):
            folder = local / "trials" / slug
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        for report in neural_trial.starmap([(run_id, seed, lr) for seed in (0, 1) for lr in (1e-6, 1e-5)]):
            slug = f"chronos2-seed{report['seed']}-lr{report['learning_rate']:g}"
            save(slug, report)
            print(json.dumps({"trial": slug, "steps": report["steps"], "seconds": report["seconds"],
                              "validation_mae": {k: v["mean_mae"] for k, v in report["validation"].items()}}), flush=True)
        for study, h, leaves, call in calls:
            report = call.get()
            save(f"gbm-{study}-h{h}-leaves{leaves}", report)
            print(json.dumps({"baseline": [study, h, leaves], "validation_mae": report["validation"]["mae"]}), flush=True)
    elif stage == "select":
        report = freeze_selection.remote(run_id)
        if (local / "selection.json").exists():
            raise FileExistsError("Refusing to replace local frozen selection")
        (local / "selection.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)
    elif stage == "final":
        for report in final_study.starmap([(run_id, study) for study in ("water", "load_mw", "solar_mw")]):
            (local / f"final_{report['study']}.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps({"study": report["study"], "origins": report["origins"], "seconds": report["seconds"],
                              "mae": {k: v["mean_mae"] for k, v in report["models"].items()}}), flush=True)
    elif stage == "aux_final":
        for report in aux_final.starmap([(run_id, study) for study in ("water", "load_mw", "solar_mw")]):
            (local / f"aux_final_{report['study']}.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps({"study": report["study"], "seconds": report["seconds"], "mae": report["model"]["mean_mae"]}), flush=True)
    else:
        raise ValueError("Stage must be prepare, preflight, train, select or final")
    print(f"Finished {stage} in {time.monotonic() - started:.3f}s; volume={VOLUME_NAME}; run={run_id}", flush=True)
