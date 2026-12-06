"""Six bounded H100 trials; fresh test materialises only for an explicit frozen final evaluation."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
VOLUME_NAME = os.environ.get("MOMENTUM_PARALLEL_VOLUME", "momentum-bonus-landuse-parallel-v1")
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-landuse-parallel")
MODELS = ("resnet18.a1_in1k", "resnet50.a1_in1k", "convnext_tiny.in12k_ft_in1k")
CACHE_ENV = {"HF_HOME": "/volume/hf-cache", "HF_HUB_CACHE": "/volume/hf-cache/hub"}
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(PROJECT), "--frozen", "--no-hashes", "--no-header"], text=True)
    requirements_file = Path(tempfile.gettempdir()) / "momentum-parallel-locked-requirements.txt"
    requirements_file.write_text(requirements)
    image = image.pip_install_from_requirements(str(requirements_file))
    for filename in ("train.py", "parallel_train.py"):
        image = image.add_local_file(HERE / filename, f"/root/landuse/{filename}")


def safe_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", value) or value in (".", ".."):
        raise ValueError("Use a plain filename/run ID, without directory components")
    return value


def trial_slug(model: str, seed: int) -> str:
    return f"{model.replace('.', '-')}-seed{seed}"


@app.function(image=image, volumes={"/volume": volume}, env=CACHE_ENV,
              cpu=4, memory=8192, timeout=300, retries=0, max_containers=3)
def preflight_weights(model_name: str):
    import hashlib
    import torch
    import timm

    if model_name not in MODELS:
        raise ValueError("Unplanned pretrained model")
    volume.reload()
    torch.set_num_threads(4)
    torch.manual_seed(0)
    started = time.monotonic()
    model = timm.create_model(model_name, pretrained=True, num_classes=5).eval()
    with torch.no_grad():
        output = model(torch.ones(1, 3, 224, 224))
    if tuple(output.shape) != (1, 5) or not bool(torch.isfinite(output).all()):
        raise ValueError("Pretrained model failed finite five-class output preflight")
    repository = model.pretrained_cfg["hf_hub_id"].rstrip("/")
    cache = Path(CACHE_ENV["HF_HUB_CACHE"])
    repository_cache = cache / ("models--" + repository.replace("/", "--"))
    weights = []
    for path in sorted((repository_cache / "snapshots").glob("*/*")):
        if path.is_file() and path.suffix in (".safetensors", ".bin", ".pth"):
            weights.append({"path": str(path.relative_to(Path("/volume"))), "revision": path.parent.name,
                            "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    if not weights:
        raise ValueError("Model loaded but no auditable pretrained weight cache was found")
    report = {"model": model_name, "hf_repository": repository, "license": "Apache-2.0",
              "model_card": f"https://huggingface.co/timm/{model_name}", "device": "cpu",
              "output_shape": list(output.shape), "weights": weights,
              "seconds": round(time.monotonic() - started, 3)}
    directory = Path("/volume/preflight")
    directory.mkdir(exist_ok=True)
    (directory / f"{model_name}.json").write_text(json.dumps(report, indent=2) + "\n")
    volume.commit()
    return report


@app.function(image=image, volumes={"/volume": volume}, cpu=8, memory=16384,
              env={**CACHE_ENV, "HF_HUB_OFFLINE": "1"}, timeout=1200, retries=0, max_containers=6)
def trial(run_id: str, model: str, seed: int, archive: str, manifest_sha: str, smoke: bool):
    import sys
    sys.path.insert(0, "/root/landuse")
    from parallel_train import run_trial, unpack_archive

    volume.reload()
    output = Path("/volume/runs") / safe_name(run_id) / trial_slug(model, seed)
    with tempfile.TemporaryDirectory(prefix="landuse-trial-") as directory:
        root = Path(directory)
        start = time.monotonic()
        isolation = unpack_archive(Path("/volume") / safe_name(archive), root, manifest_sha, include_test=False)
        seconds = time.monotonic() - start
        print(f"{model} seed {seed}: extracted train/val only in {seconds:.3f}s", flush=True)
        report = run_trial(root, output, model, seed, manifest_sha, smoke=smoke, require_cuda=not smoke, workers=4)
        if not smoke:
            report["setup"]["pretrained_cache_preflight"] = json.loads(
                (Path("/volume/preflight") / f"{model}.json").read_text())
        report["setup"]["extraction_seconds"] = round(seconds, 3)
        report["setup"]["archive_isolation"] = isolation
        (output / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    volume.commit()
    return {"trial": str(output), "setup": report["setup"], "checkpoint_sha256": report["checkpoint_sha256"],
            "validation_metrics": report["validation_metrics"]}


@app.function(image=image, volumes={"/volume": volume}, cpu=8, memory=16384,
              env=CACHE_ENV, timeout=300, retries=0, max_containers=1)
def final_evaluation(run_id: str, archive: str, selection_file: str, checkpoint_file: str,
                     baseline_file: str, manifest_sha: str):
    import sys
    sys.path.insert(0, "/root/landuse")
    from parallel_train import contained_path, evaluate_frozen_selection, unpack_archive

    started = time.monotonic()
    volume.reload()
    root_volume = Path("/volume")
    selection_path = root_volume / safe_name(selection_file)
    selection = json.loads(selection_path.read_text())
    if not selection.get("frozen") or selection["dataset_manifest_sha256"] != manifest_sha:
        raise ValueError("Final evaluation requires the matching frozen selection")
    # Checkpoint paths are relative to this volume and must not escape it.
    def volume_path(value):
        return contained_path(root_volume, value)

    with tempfile.TemporaryDirectory(prefix="landuse-final-") as directory:
        root = Path(directory)
        unpack_archive(root_volume / safe_name(archive), root, selection["dataset_manifest_sha256"], include_test=True)
        try:
            report = evaluate_frozen_selection(root, selection_path, volume_path(checkpoint_file),
                                               root_volume / "runs" / safe_name(run_id) / "final",
                                               volume_path(baseline_file) if baseline_file else None,
                                               require_cuda=True)
            report["setup"]["final_remote_seconds"] = round(time.monotonic() - started, 3)
            (root_volume / "runs" / safe_name(run_id) / "final" / "metrics.json").write_text(
                json.dumps(report, indent=2) + "\n")
        finally:
            # Preserve the once-only marker even if an evaluation fails part-way through.
            volume.commit()
    return {"setup": report["setup"], "test_metrics": report["test_metrics"],
            "baseline_test_metrics": report.get("baseline", {}).get("test_metrics"),
            "thresholded_metrics": report.get("thresholded_metrics")}


@app.local_entrypoint()
def main(run_id: str, manifest_sha: str = "", archive: str = "expanded.tar.gz", gpu: str = "H100",
         smoke: bool = True, final: bool = False, selection_file: str = "selection.json",
         checkpoint_file: str = "", baseline_file: str = "", preflight: bool = False):
    safe_name(run_id)
    safe_name(archive)
    if gpu not in ("T4", "L4", "H100") or (not preflight and not re.fullmatch(r"[0-9a-f]{64}", manifest_sha)):
        raise ValueError("Use a predeclared GPU and exact manifest SHA-256")
    start = time.monotonic()
    if preflight:
        for report in preflight_weights.map(MODELS):
            print(json.dumps(report), flush=True)
    elif final:
        if smoke or not checkpoint_file:
            raise ValueError("Final evaluation requires --no-smoke and the frozen checkpoint path")
        print(json.dumps(final_evaluation.with_options(gpu=gpu).remote(
            run_id, archive, selection_file, checkpoint_file, baseline_file, manifest_sha)), flush=True)
    else:
        tasks = [(run_id, model, seed, archive, manifest_sha, smoke)
                 for model in MODELS for seed in (0, 1)]
        if smoke:
            tasks = tasks[:1]
        function = trial if smoke else trial.with_options(gpu=gpu)
        for result in function.starmap(tasks):
            print(json.dumps(result), flush=True)
    print(f"Finished in {time.monotonic() - start:.3f}s; volume={VOLUME_NAME}, runs/{run_id}")
