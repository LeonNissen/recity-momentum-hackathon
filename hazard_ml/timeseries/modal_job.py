"""Bounded parallel CPU training and a separate frozen final evaluation, using modal run."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
VOLUME_NAME = "momentum-seattle-timeseries-v1"
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-seattle-timeseries")
image = modal.Image.debian_slim(python_version="3.12").apt_install("libgomp1")
if modal.is_local():
    ROOT = HERE.parents[1]
    exported = subprocess.check_output(["uv", "export", "--project", str(ROOT / "response_agent"),
                                        "--frozen", "--no-hashes", "--no-header"], text=True)
    names = {"joblib", "lightgbm", "numpy", "pandas", "python-dateutil", "scikit-learn", "scipy", "threadpoolctl", "tzdata"}
    locked = [line for line in exported.splitlines() if line.split("==")[0] in names]
    if {line.split("==")[0] for line in locked} != names:
        raise ValueError("Pinned CPU image dependencies missing from response-agent lockfile")
    path = Path(tempfile.gettempdir()) / "momentum-timeseries-locked.txt"
    path.write_text("\n".join(locked) + "\n")
    image = image.pip_install_from_requirements(str(path))
    for filename in ("train.py", "protocol.json"):
        image = image.add_local_file(HERE / filename, f"/root/project/hazard_ml/timeseries/{filename}")
    image = image.add_local_file(ROOT / "response_agent/tide.py", "/root/project/response_agent/tide.py")


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError("Use a plain run identifier")
    return value


@app.function(image=image, volumes={"/volume": volume}, cpu=1, memory=1024,
              timeout=120, retries=0, max_containers=1)
def preflight():
    import sys
    sys.path.insert(0, "/root/project/hazard_ml/timeseries")
    from train import study_arrays

    volume.reload()
    frame, x, _, _, _, _, _ = study_arrays(Path("/volume/input"), "energy", "load_mw", 1)
    return {"validation_only_rows": len(frame), "feature_columns": len(x.columns),
            "fresh_test_opened": False, "purpose": "import/data-shape smoke; INCONCLUSIVE for model quality"}


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096,
              timeout=600, retries=0, max_containers=8)
def trial(run_id, kind, variant, horizon, leaves):
    import sys
    sys.path.insert(0, "/root/project/hazard_ml/timeseries")
    from train import run_trial, slug

    volume.reload()
    output = Path("/volume/runs") / safe_id(run_id) / "trials" / slug(kind, variant, horizon, leaves)
    result = run_trial(Path("/volume/input"), output, kind, variant, horizon, leaves,
                       Path("/root/project/hazard_ml/timeseries/protocol.json"))
    volume.commit()
    return result


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=4096,
              timeout=600, retries=0, max_containers=1)
def final_evaluation(run_id):
    import sys
    sys.path.insert(0, "/root/project/hazard_ml/timeseries")
    from train import final_evaluate

    volume.reload()
    run = Path("/volume/runs") / safe_id(run_id)
    try:
        return final_evaluate(Path("/volume/input"), run / "trials", run / "selection.json", run / "final",
                              Path("/root/project/hazard_ml/timeseries/protocol.json"))
    finally:
        volume.commit()  # Includes the once-only marker even if scoring fails.


@app.local_entrypoint()
def main(run_id: str, stage: str = "train", data: str = str(HERE / "data-v2"),
         results: str = str(HERE / "results")):
    safe_id(run_id)
    started = time.monotonic()
    root, local = Path(data), Path(results)
    local.mkdir(parents=True, exist_ok=True)
    if stage == "preflight":
        print(json.dumps(preflight.remote()), flush=True)
    elif stage == "upload":
        manifest = json.loads((root / "manifest.json").read_text())
        with volume.batch_upload() as batch:
            for name in ["manifest.json", *manifest["data_sha256"]]:
                batch.put_file(root / name, f"/input/{name}")
        print("Uploaded frozen split files; no overwrite requested", flush=True)
    elif stage == "train":
        tasks = [(run_id, kind, variant, horizon, leaves)
                 for kind, variants in (("water", ("gauge_only", "gauge_weather")),
                                         ("energy", ("load_mw", "solar_mw")))
                 for variant in variants for horizon in (1, 6, 24) for leaves in (15, 31, 63)]
        for report in trial.starmap(tasks):
            folder = local / "trials" / f"{report['task']}-leaves{report['num_leaves']}"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps({"task": report["task"], "num_leaves": report["num_leaves"],
                              "validation_mae": report["validation_metrics"]["mae"],
                              "train_samples": report["train_samples"], "validation_samples": report["validation_metrics"]["samples"],
                              "seconds": report["seconds"]}), flush=True)
    elif stage == "final":
        selection = local / "selection.json"
        with volume.batch_upload() as batch:
            batch.put_file(selection, f"/runs/{run_id}/selection.json")
        report = final_evaluation.remote(run_id)
        (local / "final_summary.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)
    else:
        raise ValueError("Stage must be upload, preflight, train or final")
    print(f"Finished {stage} in {time.monotonic() - started:.3f}s; volume={VOLUME_NAME}; run={run_id}", flush=True)
