"""Four bounded H100 trials followed by a distinct once-only frozen final call."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

HERE = Path(__file__).resolve().parent
VOLUME = "momentum-disaster-damage-v1"
volume = modal.Volume.from_name(VOLUME, create_if_missing=True)
pretrained = modal.Volume.from_name("momentum-bonus-landuse-parallel-v1")
app = modal.App("momentum-disaster-damage")
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    ROOT = HERE.parents[1]
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(ROOT / "bonus_model"), "--frozen", "--no-hashes", "--no-header"], text=True
    )
    path = Path(tempfile.gettempdir()) / "momentum-damage-locked-requirements.txt"
    path.write_text(requirements)
    image = image.pip_install_from_requirements(str(path)).add_local_file(HERE / "train.py", "/root/damage/train.py")

ENV = {"HF_HOME": "/pretrained/hf-cache", "HF_HUB_CACHE": "/pretrained/hf-cache/hub", "HF_HUB_OFFLINE": "1"}


def safe(value):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", value) or value in (".", ".."):
        raise ValueError("Use a plain unique run/file name")
    return value


def inside(value):
    root = Path("/volume").resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Path escapes volume")
    return path


@app.function(
    image=image,
    gpu="H100",
    cpu=8,
    memory=16384,
    timeout=1800,
    retries=0,
    max_containers=4,
    env=ENV,
    volumes={"/volume": volume, "/pretrained": pretrained},
)
def train_one(run_id, method, seed, archive, manifest_sha):
    import sys

    sys.path.insert(0, "/root/damage")
    from train import trial, unpack

    volume.reload()
    pretrained.reload()
    with tempfile.TemporaryDirectory(prefix="damage-trial-") as directory:
        start = time.monotonic()
        test_count = unpack(inside(safe(archive)), directory, manifest_sha, final=False)
        report = trial(directory, inside(f"runs/{safe(run_id)}/{method}-seed{seed}"), method, seed, manifest_sha)
        report["setup"]["materialised_test_regions"] = test_count
        report["setup"]["remote_seconds_including_extraction"] = round(time.monotonic() - start, 3)
        (inside(f"runs/{run_id}/{method}-seed{seed}") / "validation.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
    volume.commit()
    return {
        "method": method,
        "seed": seed,
        "validation_metrics": report["validation_metrics"],
        "setup": report["setup"],
        "checkpoint_sha256": report["checkpoint_sha256"],
    }


@app.function(
    image=image,
    gpu="H100",
    cpu=8,
    memory=16384,
    timeout=600,
    retries=0,
    max_containers=1,
    env=ENV,
    volumes={"/volume": volume, "/pretrained": pretrained},
)
def score_final(run_id, archive, manifest_sha, selection_file):
    import sys

    sys.path.insert(0, "/root/damage")
    from train import final, unpack

    volume.reload()
    selection_path = inside(safe(selection_file))
    selection = json.loads(selection_path.read_text())
    if not selection.get("frozen") or selection["dataset_manifest_sha256"] != manifest_sha:
        raise ValueError("Final evaluation requires matching frozen selection")
    with tempfile.TemporaryDirectory(prefix="damage-final-") as directory:
        unpack(inside(safe(archive)), directory, manifest_sha, final=True)
        try:
            report = final(
                directory,
                inside(f"runs/{safe(run_id)}/final"),
                selection_path,
                inside(f"runs/{run_id}/{selection['selected_trial']}/model.pt"),
                inside(f"runs/{run_id}/post-seed0/model.pt"),
            )
        finally:
            volume.commit()
    return {
        "setup": report["setup"],
        "selected": report["selected"]["test_metrics"],
        "post_baseline": report["post_baseline"]["test_metrics"],
        "majority": report["majority"],
    }


@app.local_entrypoint()
def main(
    run_id: str,
    manifest_sha: str,
    archive: str = "damage-input.tar.gz",
    final: bool = False,
    selection_file: str = "selection.json",
):
    safe(run_id)
    safe(archive)
    if not re.fullmatch(r"[0-9a-f]{64}", manifest_sha):
        raise ValueError("Require exact manifest SHA-256")
    start = time.monotonic()
    if final:
        print(json.dumps(score_final.remote(run_id, archive, manifest_sha, selection_file)), flush=True)
    else:
        inputs = [(run_id, method, seed, archive, manifest_sha) for method in ("post", "paired") for seed in (0, 1)]
        for result in train_one.starmap(inputs):
            print(json.dumps(result), flush=True)
    print(f"Finished in {time.monotonic() - start:.3f}s; volume={VOLUME}; run={run_id}")
