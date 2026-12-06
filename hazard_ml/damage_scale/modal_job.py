"""Pinned CPU weight preflight, eight larger GPU trials and one final evaluation."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

import modal

if not modal.is_local():
    import sys

    sys.path.insert(0, "/root/damage_scale")

from spec import CONFIGS, MODEL_PINS

VOLUME_NAME = "momentum-disaster-damage-scale-v1"
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
baseline = modal.Volume.from_name("momentum-disaster-damage-v1")
app = modal.App("momentum-damage-scale")
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    requirements = subprocess.check_output(
        ["uv", "export", "--project", str(root / "bonus_model"), "--frozen", "--no-hashes", "--no-header"], text=True
    )
    path = Path(tempfile.gettempdir()) / "momentum-damage-scale-requirements.txt"
    path.write_text(requirements)
    image = image.pip_install_from_requirements(str(path))
    for name in ("base.py", "train_scale.py", "spec.py", "export.py"):
        image = image.add_local_file(here / name, f"/root/damage_scale/{name}")


def safe(value):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", value) or value in (".", ".."):
        raise ValueError("Plain run/file name required")
    return value


def inside(value):
    root = Path("/volume").resolve()
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Path escapes volume")
    return path


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=8192, timeout=300, retries=0, max_containers=3)
def preflight(model_name):
    import sys
    from urllib.request import urlopen

    sys.path.insert(0, "/root/damage_scale")
    import torch
    from train_scale import ScaleNet

    if model_name not in MODEL_PINS:
        raise ValueError("Undeclared model")
    volume.reload()
    pin = MODEL_PINS[model_name]
    revision = pin["revision"]
    directory = inside("pretrained")
    directory.mkdir(exist_ok=True)
    card_url = f"https://huggingface.co/timm/{model_name}/raw/{revision}/README.md"
    card = urlopen(card_url, timeout=60).read()
    expected_license = "apache-2.0" if pin["license"] == "Apache-2.0" else "mit"
    if f"license: {expected_license}" not in card.decode():
        raise ValueError("Pinned model card licence differs")
    tree = json.loads(
        urlopen(f"https://huggingface.co/api/models/timm/{model_name}/tree/{revision}", timeout=60).read()
    )
    info = next(row for row in tree if row["path"] == "model.safetensors")
    expected_sha = info["lfs"]["oid"]
    path = directory / f"{model_name}.safetensors"
    start = time.monotonic()
    if not path.exists():
        temporary = path.with_suffix(".partial")
        with (
            urlopen(
                f"https://huggingface.co/timm/{model_name}/resolve/{revision}/model.safetensors", timeout=180
            ) as response,
            temporary.open("wb") as handle,
        ):
            for chunk in iter(lambda: response.read(8 * 1024 * 1024), b""):
                handle.write(chunk)
                if handle.tell() > info["size"]:
                    raise ValueError("Model transfer exceeds declared size")
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != expected_sha:
            raise ValueError("Downloaded pretrained weight SHA-256 differs")
        temporary.rename(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha:
        raise ValueError("Cached pretrained weights differ")
    torch.set_num_threads(4)
    config = next(
        name for name, value in CONFIGS.items() if value["model"] == model_name and value["method"] == "paired"
    )
    model = ScaleNet(config, weights=path).eval()
    with torch.inference_mode():
        prediction = model(torch.ones(1, 2, 3, 224, 224))
    if tuple(prediction.shape) != (1, 4) or not bool(torch.isfinite(prediction).all()):
        raise ValueError("Pinned pretrained model failed finite shape preflight")
    result = {
        "model": model_name,
        **pin,
        "weight_sha256": expected_sha,
        "weight_bytes": path.stat().st_size,
        "card_sha256": hashlib.sha256(card).hexdigest(),
        "card_url": card_url,
        "preflight_output": prediction.tolist(),
        "seconds": round(time.monotonic() - start, 3),
    }
    (directory / f"{model_name}.json").write_text(json.dumps(result, indent=2) + "\n")
    volume.commit()
    return result


@app.function(
    image=image,
    volumes={"/volume": volume},
    cpu=8,
    memory=16384,
    timeout=1800,
    retries=0,
    max_containers=8,
    env={"HF_HUB_OFFLINE": "1"},
)
def trial(run_id, config, seed, manifest_sha):
    import sys

    sys.path.insert(0, "/root/damage_scale")
    from train_scale import extract_data, train

    volume.reload()
    protocol_path = inside("protocol.json")
    protocol = json.loads(protocol_path.read_text())
    if (
        not protocol.get("frozen")
        or protocol["dataset_manifest_sha256"] != manifest_sha
        or protocol["configs"] != CONFIGS
    ):
        raise ValueError("GPU trials require the matching frozen experiment protocol")
    model = CONFIGS[config]["model"]
    weights = inside(f"pretrained/{model}.safetensors")
    preflight_report = json.loads(inside(f"pretrained/{model}.json").read_text())
    if hashlib.sha256(weights.read_bytes()).hexdigest() != preflight_report["weight_sha256"]:
        raise ValueError("Preflight weights changed")
    start = time.monotonic()
    output = inside(f"runs/{safe(run_id)}/{config}-seed{seed}")
    with tempfile.TemporaryDirectory(prefix="damage-scale-trial-") as directory:
        extract_data(inside("."), directory, manifest_sha)
        report = train(directory, output, config, seed, manifest_sha, weights)
        report["setup"]["pretrained_preflight"] = preflight_report
        report["setup"]["protocol_sha256"] = hashlib.sha256(protocol_path.read_bytes()).hexdigest()
        report["setup"]["remote_seconds_including_extraction"] = round(time.monotonic() - start, 3)
        (output / "validation.json").write_text(json.dumps(report, indent=1) + "\n")
    volume.commit()
    return {
        "config": config,
        "seed": seed,
        "setup": report["setup"],
        "validation_metrics": report["validation_metrics"],
        "checkpoint_sha256": report["checkpoint_sha256"],
    }


@app.function(
    image=image,
    volumes={"/volume": volume, "/baseline": baseline},
    cpu=8,
    memory=16384,
    timeout=600,
    retries=0,
    max_containers=1,
    env={"HF_HUB_OFFLINE": "1"},
)
def final_evaluation(run_id, manifest_sha, selection_file):
    import sys
    import tarfile

    sys.path.insert(0, "/root/damage_scale")
    from train_scale import extract_data, final
    from export import export_gallery

    volume.reload()
    baseline.reload()
    selection_path = inside(safe(selection_file))
    selection = json.loads(selection_path.read_text())
    if not selection.get("frozen") or selection["dataset_manifest_sha256"] != manifest_sha:
        raise ValueError("Final requires frozen matching selection")
    with tempfile.TemporaryDirectory(prefix="damage-scale-final-") as directory:
        extract_data(inside("."), directory, manifest_sha, splits=("test",))
        try:
            report = final(
                directory,
                inside(f"runs/{safe(run_id)}/final"),
                selection_path,
                inside(f"runs/{run_id}/{selection['selected_trial']}/model.pt"),
                "/baseline",
            )
            report["setup"].update(
                {
                    "config": selection["config"],
                    "seed": selection["seed"],
                    **CONFIGS[selection["config"]],
                    "protocol_sha256": selection["protocol_sha256"],
                    "checkpoint_sha256": selection["checkpoint_sha256"],
                }
            )
            (inside(f"runs/{run_id}/final") / "metrics.json").write_text(json.dumps(report, indent=1) + "\n")
            gallery = Path(directory) / "gallery"
            export_gallery(directory, inside(f"runs/{run_id}/final/metrics.json"), selection_path, gallery)
            with tarfile.open(inside(f"runs/{run_id}/final/gallery.tar.gz"), "w:gz", compresslevel=3) as archive:
                for path in sorted(gallery.rglob("*")):
                    if path.is_file():
                        archive.add(path, arcname=str(path.relative_to(gallery)), recursive=False)
        finally:
            volume.commit()
    return {
        "setup": report["setup"],
        **{name: report[name]["test_metrics"] for name in ("selected", "post_baseline", "old_paired_baseline")},
        "majority": report["majority"],
    }


@app.local_entrypoint()
def main(
    run_id: str,
    manifest_sha: str = "",
    gpu: str = "H200",
    weights: bool = False,
    final: bool = False,
    selection_file: str = "selection.json",
):
    safe(run_id)
    if gpu not in ("H200", "H100"):
        raise ValueError("Only predeclared H200/H100 resources")
    start = time.monotonic()
    if weights:
        for result in preflight.map(MODEL_PINS):
            print(json.dumps(result), flush=True)
    elif not re.fullmatch(r"[0-9a-f]{64}", manifest_sha):
        raise ValueError("Exact frozen manifest SHA required")
    elif final:
        print(
            json.dumps(final_evaluation.with_options(gpu=gpu).remote(run_id, manifest_sha, selection_file)), flush=True
        )
    else:
        inputs = [(run_id, config, seed, manifest_sha) for config in CONFIGS for seed in (0, 1)]
        for result in trial.with_options(gpu=gpu).starmap(inputs):
            print(json.dumps(result), flush=True)
    print(f"Finished in {time.monotonic() - start:.3f}s; volume={VOLUME_NAME}")
