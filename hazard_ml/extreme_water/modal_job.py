"""Bounded ephemeral historical Seattle trials; no deployment or account changes."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
VOLUME_NAME = "momentum-seattle-extreme-water-v2"
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-seattle-extreme-water")
image = modal.Image.debian_slim(python_version="3.12").apt_install("libgomp1")
if modal.is_local():
    ROOT = HERE.parents[1]
    requirements = subprocess.check_output(["uv", "export", "--project", str(ROOT / "response_agent"),
                                            "--frozen", "--no-hashes", "--no-header"], text=True)
    lock = Path(tempfile.gettempdir()) / "momentum-extreme-water-locked.txt"
    lock.write_text(requirements)
    image = image.pip_install_from_requirements(str(lock))
    for relative in ("hazard_ml/extreme_water/history.py", "hazard_ml/extreme_water/modal_job.py", "hazard_ml/extreme_water/historical_protocol.json",
                     "hazard_ml/timeseries/train.py", "response_agent/tide.py"):
        image = image.add_local_file(ROOT / relative, "/root/project/" + relative)
CACHE = {"HF_HOME": "/volume/hf-cache", "HF_HUB_CACHE": "/volume/hf-cache/hub"}


def safe_run(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Use a plain run identifier")
    return value


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, cpu=4, memory=8192,
              timeout=300, retries=0, max_containers=1)
def warm():
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    started = time.monotonic()
    model = history.pipeline(device="cpu")
    report = {"cpu_only": True, "quality": "INCONCLUSIVE", "test_opened": False,
              "parameters": sum(p.numel() for p in model.model.parameters()),
              "wall_seconds": time.monotonic() - started,
              "protocol_sha256": history.sha(Path("/root/project/hazard_ml/extreme_water/historical_protocol.json"))}
    history.write(Path("/volume/warm.json"), report)
    volume.commit()
    return report


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=180, retries=0, max_containers=1)
def smoke(run_id):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    result = history.trial(Path("/volume/data"), Path("/volume/runs") / safe_run(run_id) / "smoke", 0, 1e-6, smoke=True)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=900, retries=0, max_containers=4)
def neural_trial(run_id, seed, lr):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    slug = f"chronos2-seed{seed}-lr{lr:g}"
    result = history.trial(Path("/volume/data"), Path("/volume/runs") / safe_run(run_id) / "trials" / slug, seed, lr)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096,
              timeout=300, retries=0, max_containers=6)
def baseline_trial(run_id, horizon, leaves):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    slug = f"gbm-h{horizon}-leaves{leaves}"
    result = history.baseline_trial(Path("/volume/data"), Path("/volume/runs") / safe_run(run_id) / "trials" / slug,
                                    horizon, leaves)
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096,
              timeout=180, retries=0, max_containers=1)
def freeze(run_id):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    result = history.freeze(Path("/volume/data"), Path("/volume/runs") / safe_run(run_id))
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, env=CACHE, gpu="H100", cpu=8, memory=16384,
              timeout=900, retries=0, max_containers=3)
def evaluate(run_id, year):
    import sys
    sys.path.insert(0, "/root/project")
    from hazard_ml.extreme_water import history
    volume.reload()
    try:
        return history.evaluate_year(Path("/volume/data"), Path("/volume/runs") / safe_run(run_id), year)
    finally:
        volume.commit()


@app.local_entrypoint()
def main(run_id: str, stage: str = "prepare", results: str = str(HERE / "historical_results")):
    safe_run(run_id)
    local = Path(results)
    local.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    def save(relative, report):
        target = local / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2) + "\n")
    def upload_years(years, manifest=False):
        data = HERE / "historical_data"
        names = (["manifest.json"] if manifest else []) + [f"water-{year}.csv.gz" for year in years]
        with volume.batch_upload() as upload:
            for name in names:
                upload.put_file(data / name, "/data/" + name)
    def fetch_folder(folder, names):
        destination = local / folder
        destination.mkdir(parents=True, exist_ok=True)
        for name in names:
            target = destination / name
            if target.exists():
                continue
            subprocess.run(["modal", "volume", "get", VOLUME_NAME, f"runs/{run_id}/{folder}/{name}", str(target)], check=True)
    if stage in ("prepare", "warm"):
        if stage == "prepare":
            upload_years(range(2015, 2021), manifest=True)
        report = warm.remote()
        save("warm.json", report)
        print(json.dumps(report), flush=True)
    elif stage == "smoke":
        report = smoke.remote(run_id)
        save("smoke.json", report)
        print(json.dumps({"steps": report["steps"], "gpu": report["gpu"], "quality": report["quality"]}), flush=True)
    elif stage == "train":
        baselines = [(h, leaves, baseline_trial.spawn(run_id, h, leaves)) for h in (1, 6, 24) for leaves in (15, 31, 63)]
        for report in neural_trial.starmap([(run_id, seed, lr) for seed in (0, 1) for lr in (1e-6, 1e-5)]):
            slug = f"chronos2-seed{report['seed']}-lr{report['learning_rate']:g}"
            save(f"trials/{slug}/validation.json", report)
            print(json.dumps({"trial": slug, "steps": report["steps"], "validation_mae": report["validation"]["mean_mae"],
                              "wall_seconds": report["wall_seconds_including_checkpoint_hash"]}), flush=True)
        for horizon, leaves, call in baselines:
            report = call.get()
            save(f"trials/gbm-h{horizon}-leaves{leaves}/validation.json", report)
            print(json.dumps({"baseline": [horizon, leaves], "validation_mae": report["validation"]["mae"]}), flush=True)
    elif stage == "select":
        report = freeze.remote(run_id)
        save("selection.json", report)
        fetch_folder("selection_2020", ["metrics.json", *[f"{name}.csv.gz" for name in (
            "chronos2_finetuned", "chronos2_native_q90", "lightgbm_weather", "tide_only", "surge_persistence", "level_persistence")]])
        print(json.dumps(report), flush=True)
    elif stage in ("calibrate", "test"):
        years = (2021,) if stage == "calibrate" else (2022, 2023, 2024)
        if stage == "calibrate":
            if not (local / "selection.json").exists():
                raise FileNotFoundError("Freeze selection before releasing2021 observations")
            upload_years((2021,))
        else:
            from hazard_ml.extreme_water import history
            release_path = local / "final_release.json"
            release = history.read(release_path)
            calibration = (HERE / release["calibration_path"]).resolve(strict=True)
            if not calibration.is_relative_to(HERE.resolve()):
                raise ValueError("Calibration artifact escapes experiment folder")
            if (release["analysis_protocol_sha256"] != history.sha(HERE / "analysis_protocol.json")
                    or release["calibration_sha256"] != history.sha(calibration)
                    or release["selection_sha256"] != history.sha(local / "selection.json")
                    or not release.get("frozen_utc")):
                raise ValueError("Parent must freeze event protocol and calibration before releasing2022–24")
            with volume.batch_upload() as upload:
                upload.put_file(release_path, f"/runs/{run_id}/final_release.json")
                upload.put_file(HERE / "analysis_protocol.json", f"/runs/{run_id}/release-analysis-protocol.json")
                upload.put_file(calibration, f"/runs/{run_id}/release-calibration.json")
            upload_years(years)
        for report in evaluate.starmap([(run_id, year) for year in years]):
            save(f"year-{report['year']}/metrics.json", report)
            fetch_folder(f"year-{report['year']}", [f"{name}.csv.gz" for name in report["models"]])
            print(json.dumps({"year": report["year"], "origins": report["origins"], "models": {k: v["mean_mae"] for k, v in report["models"].items()},
                              "wall_seconds": report["wall_seconds_excludes_initial_integrity_reads"]}), flush=True)
    else:
        raise ValueError("Use prepare, warm, smoke, train, select, calibrate or test")
    elapsed = time.monotonic() - started
    save(f"{stage}-entrypoint.json", {"stage": stage, "entrypoint_wall_seconds": elapsed, "run_id": run_id,
                                    "volume": VOLUME_NAME, "excluded": "image builds and Modal app setup"})
    print(f"Finished {stage} in {elapsed:.3f}s; volume={VOLUME_NAME}; run={run_id}", flush=True)
