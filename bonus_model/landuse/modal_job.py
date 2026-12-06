"""Bounded three-seed T4 experiment for the explicit high-resolution fMoW labels."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal


def archive_manifest_digest(archive: Path) -> str:
    import hashlib
    import tarfile

    with tarfile.open(archive, "r:gz") as source:
        matches = [member for member in source.getmembers() if member.name.lstrip("./") == "manifest.json"]
        if len(matches) != 1 or not matches[0].isfile():
            raise ValueError("Archive must contain exactly one regular manifest.json")
        with source.extractfile(matches[0]) as manifest:
            return hashlib.sha256(manifest.read()).hexdigest()


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
VOLUME_NAME = os.environ.get("MOMENTUM_LANDUSE_VOLUME", "momentum-bonus-landuse-v1")
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-bonus-landuse")
stage_image = modal.Image.debian_slim(python_version="3.12")
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(PROJECT), "--frozen", "--no-hashes", "--no-header"], text=True)
    requirements_file = Path(tempfile.gettempdir()) / "momentum-landuse-locked-requirements.txt"
    requirements_file.write_text(requirements)
    image = image.pip_install_from_requirements(str(requirements_file)).add_local_file(HERE / "train.py", "/root/landuse/train.py")


@app.function(image=stage_image, volumes={"/volume": volume}, cpu=2, memory=2048,
              timeout=300, retries=1, max_containers=1)
def stage_data(archive_name: str):
    volume.reload()
    archive = Path("/volume") / archive_name
    digest = archive_manifest_digest(archive)
    return {"manifest_sha256": digest, "archive": str(archive)}


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=8192,
              timeout=1200, retries=1, max_containers=3)
def train_seed(run_id: str, seed: int, smoke: bool, archive_name: str):
    import sys
    import tarfile
    sys.path.insert(0, "/root/landuse")
    from train import run
    volume.reload()
    with tempfile.TemporaryDirectory(prefix="landuse-") as directory:
        dataset = Path(directory)
        extraction_start = time.monotonic()
        print(f"seed {seed}: extracting local dataset", flush=True)
        with tarfile.open(Path("/volume") / archive_name, "r:gz") as source:
            source.extractall(dataset, filter="data")
        extraction_seconds = time.monotonic() - extraction_start
        print(f"seed {seed}: local data ready in {extraction_seconds:.3f}s, validating and training", flush=True)
        report = run(dataset, Path("/volume/runs") / run_id / f"seed{seed}", seed,
                     epochs=15, smoke=smoke, require_cuda=not smoke)
        report["setup"]["dataset_extraction_seconds"] = round(extraction_seconds, 3)
        (Path("/volume/runs") / run_id / f"seed{seed}" / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    volume.commit()
    return {"seed": seed, "setup": report["setup"], "test_metrics": report["test_metrics"]}


@app.local_entrypoint()
def main(run_id: str, smoke: bool = True, seeds: int = 3, archive: str = ""):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Use a unique run ID containing letters, digits, hyphens and underscores")
    if seeds != 3 and not smoke:
        raise ValueError("This bounded experiment runs exactly 3 seeds")
    archive_name = archive or "input-landuse.tar.gz"
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", archive_name):
        raise ValueError("Archive must be a filename at the volume root")
    if archive:
        print(json.dumps(stage_data.remote(archive)), flush=True)
    function = train_seed if smoke else train_seed.with_options(gpu="T4")
    tasks = [(run_id, seed, smoke, archive_name) for seed in ([0] if smoke else range(seeds))]
    started = time.monotonic()
    for result in function.starmap(tasks):
        print(json.dumps(result), flush=True)
    print(f"Completed {len(tasks)} seeds in {time.monotonic() - started:.2f}s; volume={VOLUME_NAME}, runs/{run_id}")
