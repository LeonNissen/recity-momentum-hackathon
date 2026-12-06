"""Isolated Modal backtests of the existing RGB U-Net; never overwrites demo results."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VOLUME_NAME = os.environ.get("MOMENTUM_MODAL_VOLUME", "momentum-bonus-model-v1")
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-bonus-training")

# Export the actual lock, including transitive dependencies and platform markers.
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(HERE), "--frozen", "--no-hashes", "--no-header"], text=True
    )
    requirements_file = Path(tempfile.gettempdir()) / "momentum-bonus-locked-requirements.txt"
    requirements_file.write_text(requirements)
    image = (
        image.pip_install_from_requirements(str(requirements_file))
        .apt_install("libexpat1")
        .add_local_file(HERE / "common.py", "/root/model/common.py")
        .add_local_file(HERE / "train.py", "/root/model/train.py")
        .add_local_file(HERE / "results/metrics.json", "/root/model/original_metrics.json")
    )


def run_fold(city: str, seed: int, steps: int, run_id: str, smoke: bool, expect_gpu: bool):
    import sys

    sys.path.insert(0, "/root/model")
    import common
    import train
    import torch

    volume.reload()
    common.REPO = Path("/volume/input")
    common.MANIFEST = common.REPO / "bonus_model/data/manifest.json"
    common.SCENES = common.REPO / "bonus_model/data/scenes"
    train.REPO = common.REPO
    run_dir = Path("/volume/runs") / run_id / f"{city}-seed{seed}"
    if (run_dir / "fold.json").exists():
        raise RuntimeError(f"Fold already exists: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=True)
    train.PRED = run_dir / "pred"
    train.SEED = seed
    if smoke:
        train.BATCH = 2
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if expect_gpu and device != "cuda":
        raise RuntimeError("GPU requested but PyTorch cannot access CUDA")
    manifest = json.loads(common.MANIFEST.read_text())
    training_cities = [c for c in common.CITIES if c != city]
    if smoke:
        training_cities = ["lisbon"]
    labels, profiles, training = {}, {}, []
    for name in [*training_cities, city]:
        labels[name], profiles[name] = common.read_labels(common.REPO / manifest[name]["labels"]["file"])
        if smoke:
            labels[name] = labels[name][:256, :256]
            profiles[name]["height"] = 256
            profiles[name]["width"] = 256
    for name in training_cities:
        rgb = common.read_scene(name, common.LABEL_YEAR)
        if smoke:
            rgb = rgb[:, :256, :256]
        training.append((train.standardise(rgb), labels[name]))
    start = time.monotonic()
    model = train.train_unet(training, device, steps)
    torch.save(model.state_dict(), run_dir / "model.pt")
    years = {}
    for year in (["2021"] if smoke else common.YEARS):
        rgb = common.read_scene(city, year)
        if smoke:
            rgb = rgb[:, :256, :256]
        valid = rgb.sum(0) > 0
        probs = train.predict_unet(model, train.standardise(rgb), device)
        train.save_prediction(probs, valid, profiles[city], city, year)
        result = {
            "scene_date": manifest[city]["scenes"][year]["date"],
            "scene_call_id": manifest[city]["scenes"][year]["call_id"],
            "unet": train.score(probs.argmax(0), labels[city], valid),
        }
        if not smoke:
            result["ghsl_built_surface_2025"] = train.ghsl_check(
                probs[common.BUILT], common.REPO / manifest[city]["hazards"]["file"], valid
            )
        years[year] = result
    metadata = {"city": city, "seed": seed, "steps": steps, "smoke": smoke, "device": device,
                "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
                "batch": train.BATCH, "training_cities": training_cities,
                "seconds": round(time.monotonic() - start, 2), "years": years}
    (run_dir / "fold.json").write_text(json.dumps(metadata, indent=2) + "\n")
    volume.commit()
    return metadata


@app.function(image=image, volumes={"/volume": volume}, env={"MOMENTUM_MODAL_VOLUME": VOLUME_NAME},
              cpu=4, memory=8192, timeout=1800, retries=1,
              max_containers=8)
def cpu_fold(city: str, seed: int, steps: int, run_id: str, smoke: bool, expect_gpu: bool):
    return run_fold(city, seed, steps, run_id, smoke, expect_gpu)


@app.function(image=image, volumes={"/volume": volume}, env={"MOMENTUM_MODAL_VOLUME": VOLUME_NAME},
              cpu=2, memory=4096, timeout=300, retries=1)
def assemble(run_id: str, seeds: int, smoke: bool):
    import shutil

    volume.reload()
    run_root = Path("/volume/runs") / run_id
    cities = ["hamburg"] if smoke else ["lisbon", "hamburg", "san_francisco", "new_orleans",
                                      "kochi", "jakarta", "wellington", "cape_town"]
    baseline = json.loads(Path("/root/model/original_metrics.json").read_text())
    for seed in ([0] if smoke else range(seeds)):
        target = run_root / f"seed{seed}"
        if (target / "metrics.json").exists():
            raise RuntimeError(f"Refusing to overwrite assembled results: {target}")
        (target / "pred").mkdir(parents=True, exist_ok=True)
        data = {"setup": {"seed": seed, "smoke": smoke, "baseline_source": "original Mac run"}, "folds": {}}
        for city in cities:
            source = run_root / f"{city}-seed{seed}"
            fold = json.loads((source / "fold.json").read_text())
            if fold["seed"] != seed or fold["city"] != city or fold["smoke"] != smoke:
                raise ValueError(f"Unexpected fold metadata: {source}")
            data["folds"][city] = fold["years"]
            data["folds"][city]["seconds"] = fold["seconds"]
            for year in (["2021"] if smoke else ["2018", "2021", "2025"]):
                if not smoke:
                    old = baseline["folds"][city][year]
                    if old["unet"]["cells"] != fold["years"][year]["unet"]["cells"]:
                        raise ValueError(f"Cell counts differ: {city} {year}")
                    data["folds"][city][year]["baseline"] = old["baseline"]
                shutil.copy2(source / "pred" / f"{city}_{year}.tif", target / "pred")
        (target / "metrics.json").write_text(json.dumps(data, indent=1) + "\n")
    volume.commit()
    return str(run_root)


@app.function(image=image, volumes={"/volume": volume}, env={"MOMENTUM_MODAL_VOLUME": VOLUME_NAME},
              cpu=2, memory=4096, timeout=300, retries=1)
def validate_inputs():
    import hashlib
    import rasterio

    volume.reload()
    root = Path("/volume/input")
    manifest = json.loads((root / "bonus_model/data/manifest.json").read_text())
    scenes = grids = 0
    for entry in manifest.values():
        for scene in entry["scenes"].values():
            path = root / scene["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != scene["sha256"]:
                raise ValueError(f"Scene checksum mismatch: {path}")
            scenes += 1
        for layer in ("labels", "hazards"):
            with rasterio.open(root / entry[layer]["file"]) as src:
                if not src.crs or not src.count:
                    raise ValueError(f"Invalid grid: {src.name}")
            grids += 1
    return {"cities": len(manifest), "scenes_sha256_checked": scenes, "grids_opened": grids}


@app.local_entrypoint()
def main(run_id: str, gpu: bool = False, smoke: bool = True, seeds: int = 3, validate_only: bool = False):
    import re

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run_id):
        raise ValueError("run_id must contain only letters, numbers, hyphens and underscores")
    if validate_only:
        print(json.dumps(validate_inputs.remote()))
        return
    if not smoke and not gpu:
        raise ValueError("Full backtest requires --gpu; CPU is limited to the smoke test")
    if not smoke and seeds not in (3, 4, 5):
        raise ValueError("Use 3 to 5 seeds")
    cities = ["hamburg"] if smoke else ["lisbon", "hamburg", "san_francisco", "new_orleans",
                                       "kochi", "jakarta", "wellington", "cape_town"]
    tasks = [(city, seed, 2 if smoke else 1500, run_id, smoke, gpu)
             for city in cities for seed in ([0] if smoke else range(seeds))]
    function = cpu_fold.with_options(gpu="T4") if gpu else cpu_fold
    started = time.monotonic()
    for result in function.starmap(tasks):
        print(json.dumps(result), flush=True)
    print(f"assembled results: {assemble.remote(run_id, seeds, smoke)}")
    print(f"completed {len(tasks)} folds in {time.monotonic() - started:.1f}s; run_id={run_id}")
