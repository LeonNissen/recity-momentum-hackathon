"""Fourteen parallel direct-to-Modal source downloads and deterministic crop preparation."""

import json
from pathlib import Path
import time
import tomllib

import modal

VOLUME_NAME = "momentum-disaster-damage-scale-v1"
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
app = modal.App("momentum-damage-scale-data")
image = modal.Image.debian_slim(python_version="3.12")
if modal.is_local():
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    packages = {"numpy", "scipy", "pillow"}
    pins = [
        f"{p['name']}=={p['version']}"
        for p in tomllib.loads((root / "bonus_model/uv.lock").read_text())["package"]
        if p["name"] in packages
    ]
    image = image.pip_install(*pins, "pyarrow==26.0.1")
    for name in ("source.py", "prepare_worker.py"):
        image = image.add_local_file(here / name, f"/root/damage_scale/{name}")


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=8192, timeout=600, retries=0, max_containers=6)
def prepare_one(item):
    import hashlib
    import sys

    sys.path.insert(0, "/root/damage_scale")
    from prepare_worker import build_shard

    volume.reload()
    baseline_path = Path("/volume/baseline_manifest.json")
    if (
        hashlib.sha256(baseline_path.read_bytes()).hexdigest()
        != "5da5862218a9fb8ec4ea46748e87c1e002c6cd5862577c00afc36bfc383bf850"
    ):
        raise ValueError("Baseline exclusions changed")
    start = time.monotonic()
    report = build_shard(item, json.loads(baseline_path.read_text()), Path("/volume/data/shards"))
    volume.commit()
    return {
        "source": item["path"],
        "samples": len(report["samples"]),
        "tiles": len(report["tiles"]),
        "counts": {
            split: [sum(r["split"] == split and r["class"] == i for r in report["samples"]) for i in range(4)]
            for split in ("train", "val", "test")
        },
        "seconds": round(time.monotonic() - start, 3),
    }


@app.function(image=image, volumes={"/volume": volume}, cpu=4, memory=8192, timeout=300, retries=0, max_containers=1)
def freeze_data():
    import hashlib
    import sys

    sys.path.insert(0, "/root/damage_scale")
    from prepare_worker import assemble

    volume.reload()
    root = Path("/volume")
    inventory = json.loads((root / "inventory.json").read_text())
    reports = [
        json.loads((root / "data/shards" / (Path(item["path"]).stem + ".json")).read_text())
        for item in inventory["shards"][3:]
    ]
    manifest = assemble(reports, json.loads((root / "baseline_manifest.json").read_text()), root / "data")
    volume.commit()
    return {
        "sha256": hashlib.sha256((root / "data/manifest.json").read_bytes()).hexdigest(),
        "counts": manifest["counts"],
        "tiles": len(manifest["tiles"]),
        "audit": manifest["audit"],
    }


@app.local_entrypoint()
def main(probe: bool = False, verify_resume: bool = False):
    inventory = json.loads((Path(__file__).resolve().parent.parent / "damage/inventory.json").read_text())
    start = time.monotonic()
    if verify_resume:
        item = next(row for row in inventory["shards"] if "00006-of" in row["path"])
        print(json.dumps(controlled_resume.remote(item)), flush=True)
    elif probe:
        print(json.dumps(probe_sources.remote(inventory["shards"][3:])), flush=True)
    else:
        failed = []
        for result in prepare_one.map(inventory["shards"][3:], return_exceptions=True):
            if isinstance(result, Exception):
                failed.append(str(result))
            else:
                print(json.dumps(result), flush=True)
        if failed:
            raise ValueError("Source preparation failures: " + json.dumps(failed))
        print(json.dumps(freeze_data.remote()), flush=True)
    print(f"Preparation finished in {time.monotonic() - start:.3f}s")


@app.function(image=image, cpu=2, memory=1024, timeout=180, retries=0, max_containers=1)
def probe_sources(items):
    from urllib.request import urlopen

    results = []
    for item in items:
        url = (
            "https://huggingface.co/datasets/EVER-Z/torchange_xView2/resolve/cda47e44377258222166dac63a85068e8bdca446/"
            + item["path"]
        )
        with urlopen(url, timeout=30) as response:
            results.append(
                {
                    "file": item["path"],
                    "status": response.status,
                    "content_length": response.headers.get("Content-Length"),
                    "content_range": response.headers.get("Content-Range"),
                    "expected_bytes": item["size"],
                    "first16_hex": response.read(16).hex(),
                }
            )
    return results


@app.function(image=image, volumes={"/volume": volume}, cpu=2, memory=2048, timeout=180, retries=0, max_containers=1)
def controlled_resume(item):
    """Simulate an early EOF, then validate the origin's real Range response and full SHA."""
    import hashlib
    import sys
    import tempfile

    sys.path.insert(0, "/root/damage_scale")
    import source

    original_open = source.urlopen
    count = 0

    class LimitedBody:
        def __init__(self, response):
            self.response = response
            self.status, self.headers = response.status, response.headers
            self.remaining = 8 * 1024 * 1024

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.response.close()

        def read(self, n):
            if not self.remaining:
                return b""
            data = self.response.read(min(n, self.remaining))
            self.remaining -= len(data)
            return data

    def interrupt_first(request, timeout):
        nonlocal count
        response = original_open(request, timeout=timeout)
        count += 1
        return LimitedBody(response) if count == 1 else response

    source.urlopen = interrupt_first
    try:
        with tempfile.TemporaryDirectory(prefix="damage-range-check-") as directory:
            path = source.download_shard(item, Path(directory))
            result = {
                "type": "controlled interruption after8MiB, real origin HTTP Range resume",
                "source": item["path"],
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": path.stat().st_size,
                "attempts": json.loads(path.with_suffix(".transfer.json").read_text()),
            }
    finally:
        source.urlopen = original_open
    target = Path("/volume/data/controlled_resume_audit.json")
    target.write_text(json.dumps(result, indent=2) + "\n")
    volume.commit()
    return result
