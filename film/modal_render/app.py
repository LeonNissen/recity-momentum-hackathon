"""Bounded, ephemeral GPU Cycles frame farm. See the adjacent README."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
VOLUME = "momentum-film-render-v1"
volume = modal.Volume.from_name(VOLUME, create_if_missing=True)
app = modal.App("momentum-film-render")
image = (modal.Image.debian_slim(python_version="3.11")
         .apt_install("xorg", "libxkbcommon0", "ffmpeg")
         .uv_pip_install("bpy==4.5.17", "numpy==1.26.4")
         .add_local_dir(HERE.parent, "/opt/film", ignore=["__pycache__", "*.pyc"]))


def frame_list(value: str) -> list[int]:
    result = []
    for part in value.split(","):
        if "-" in part:
            a, b = map(int, part.split("-"))
            if a > b:
                raise ValueError("Frame ranges must ascend")
            result.extend(range(a, b + 1))
        else:
            result.append(int(part))
    if not result or len(result) > 2400 or min(result) < 0 or len(set(result)) != len(result):
        raise ValueError("Need 1–2400 unique nonnegative frames")
    return sorted(result)


def upload_once(local: Path, remote: str) -> dict:
    """Immutable content-addressed files; reusing a model never uploads it again."""
    with local.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    key = f"assets/{digest}/{local.name}"
    try:
        entries = volume.listdir(f"assets/{digest}")
    except (FileNotFoundError, modal.exception.NotFoundError):
        entries = []
    reused = any(e.path.lstrip("/") == key for e in entries)
    if not reused:
        with volume.batch_upload() as batch:
            batch.put_file(str(local), "/" + key)
    return {"path": "/vol/" + key, "sha256": digest, "bytes": local.stat().st_size, "alias": remote, "reused": reused}


@app.function(image=image, volumes={"/vol": volume}, gpu="H100", cpu=8, memory=32768,
              timeout=900, max_containers=4, retries=0, scaledown_window=2)
def render_batch(job: dict) -> dict:
    import os
    import shutil
    import subprocess
    volume.reload()
    folder = Path("/vol/runs") / job["run_id"]
    folder.mkdir(parents=True, exist_ok=True)
    config = folder / f"job-{job['batch']}.json"
    config.write_text(json.dumps(job))
    start = time.monotonic()
    # NVIDIA requires a local cache filesystem. Copy immutable cache snapshots
    # from the Volume, never point OptiX's live database at a network mount
    caches = Path("/vol/kernel-cache")
    snapshots = list(caches.glob("*")) if caches.exists() else []
    latest = max(snapshots, key=lambda p: p.stat().st_mtime) if snapshots else None
    for kind in ("optix", "cuda"):
        target = Path("/tmp") / f"film-{kind}-cache"
        if latest and (latest / kind).exists():
            shutil.copytree(latest / kind, target, dirs_exist_ok=True)
        target.mkdir(exist_ok=True)
    try:
        subprocess.run(["python", "/opt/film/modal_render/worker.py", str(config)],
                       env={**os.environ, "OPTIX_CACHE_PATH": "/tmp/film-optix-cache",
                            "CUDA_CACHE_PATH": "/tmp/film-cuda-cache"},
                       check=True, timeout=job["timeout"] - 30)
    finally:
        snapshot = caches / f"{job['run_id']}-{job['batch']}"
        for kind in ("optix", "cuda"):
            source = Path("/tmp") / f"film-{kind}-cache"
            shutil.copytree(source, snapshot / kind, dirs_exist_ok=True)
        volume.commit()
    result = json.loads((folder / f"receipt-{job['batch']}.json").read_text())
    result["batch_wall_seconds"] = round(time.monotonic() - start, 3)
    result["kernel_cache_snapshot"] = str(latest) if latest else None
    return result


@app.function(image=image, volumes={"/vol": volume}, cpu=4, memory=8192,
              timeout=300, retries=0, max_containers=1, scaledown_window=2)
def encode(run_id: str, frames: list[int], fps: int) -> str:
    import subprocess
    import tempfile
    volume.reload()
    folder = Path("/vol/runs") / run_id
    target = folder / "clip.mp4"
    # A numbered local symlink sequence gives image2 an exact frame timebase,
    # including sparse input numbers. No concat-demuxer 25fps rounding
    with tempfile.TemporaryDirectory(prefix="film-encode-") as temporary:
        sequence = Path(temporary)
        for ordinal, frame in enumerate(frames):
            (sequence / f"{ordinal:06d}.png").symlink_to(folder / "frames" / f"{frame:06d}.png")
        subprocess.run(["ffmpeg", "-n", "-v", "error", "-framerate", str(fps), "-i", str(sequence / "%06d.png"),
                        "-frames:v", str(len(frames)), "-c:v", "libx264", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)], check=True, timeout=270)
    volume.commit()
    return f"runs/{run_id}/clip.mp4"


def fetch(remote: str, target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as output:
        for chunk in volume.read_file(remote):
            output.write(chunk)


@app.local_entrypoint()
def main(scene: str = "storm-approach", script: str = "", blend: str = "", source: str = "",
         assets: str = "", frames: str = "1", width: int = 1920, height: int = 1080,
         samples: int = 128, containers: int = 4, timeout: int = 900, fps: int = 24,
         mp4: bool = False, out: str = "", run_id: str = "", max_cost: float = 5.0,
         upload_models: bool = False, model_root: str = "", model_commit: str = ""):
    if upload_models:
        if not model_root or not re.fullmatch(r"[0-9a-f]{40}", model_commit):
            raise ValueError("--upload-models needs explicit --model-root and full --model-commit from the current producer receipt")
        models = [Path(model_root) / name for name in ("seattle-2080.glb", "seattle-today-delta.glb")]
        for path in models:
            if not path.is_file():
                raise FileNotFoundError(f"Both current city variants must exist before updating models.json: {path}")
        manifest = {p.name: {**upload_once(p, p.name), "model_commit": model_commit} for p in models}
        local = Path(out or "runs/film/model-volume-manifest.json")
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_text(json.dumps(manifest, indent=2) + "\n")
        with volume.batch_upload(force=True) as batch:
            batch.put_file(str(local), "/models.json")
        print(json.dumps(manifest, indent=2))
        return
    todo = frame_list(frames)
    if bool(script) == bool(blend):
        raise ValueError("Supply exactly one --script or --blend (local path or /vol/... path)")
    if not 16 <= width <= 7680 or not 16 <= height <= 4320 or width % 2 or height % 2:
        raise ValueError("Even dimensions, 16–7680 by 16–4320 required")
    if not 1 <= samples <= 4096 or not 1 <= fps <= 120 or not 60 <= timeout <= 1200:
        raise ValueError("Samples 1–4096, fps 1–120, timeout 60–1200")
    containers = min(max(1, containers), 4, len(todo))
    # Current verified rate: H100 4.29/h + 8 CPU*.0473 + 32GiB*.008
    bound = containers * timeout * (4.29 + 8 * .0473 + 32 * .008) / 3600
    bound += .07 if mp4 else 0
    if bound > max_cost:
        raise ValueError(f"Worst-case compute ${bound:.2f} exceeds --max-cost {max_cost}; reduce workers/timeout")
    run_id = run_id or f"{scene}-{time.strftime('%Y%m%dT%H%M%S')}-{time.time_ns() % 1000000}"
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("run-id must contain only letters, numbers, dash or underscore")
    try:
        existing = volume.listdir(f"runs/{run_id}")
    except modal.exception.NotFoundError:
        existing = []
    if existing:
        raise FileExistsError("Remote run-id exists; use a new run-id")
    dest = Path(out or f"runs/film/modal/{run_id}").resolve()
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"Use a fresh output directory: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    def remote_file(path):
        return path if path.startswith("/vol/") else upload_once(Path(path).resolve(), path)["path"]
    config = {"run_id": run_id, "scene": scene, "script": remote_file(script) if script else "",
              "blend": remote_file(blend) if blend else "", "source": remote_file(source) if source else "",
              "width": width, "height": height, "samples": samples, "fps": fps, "timeout": timeout,
              "asset_root": f"/vol/inputs/{run_id}", "frames": todo}
    if assets:
        with volume.batch_upload() as batch:
            batch.put_directory(str(Path(assets).resolve()), f"/inputs/{run_id}")
    (dest / "request.json").write_text(json.dumps({**config, "app_id": app.app_id, "compute_ceiling_usd": bound}, indent=2))
    started = time.monotonic()
    jobs = [{**config, "batch": i, "frames": todo[i::containers]} for i in range(containers)]
    try:
        results = list(render_batch.with_options(timeout=timeout, max_containers=containers).map(jobs))
    except Exception as error:
        (dest / "failure.json").write_text(json.dumps({"run_id": run_id, "error": str(error),
            "wall_seconds": time.monotonic() - started, "compute_ceiling_usd": bound,
            "quality": "INCONCLUSIVE; recover partial frames from Volume"}, indent=2))
        raise
    if mp4:
        fetch(encode.remote(run_id, todo, fps), dest / "clip.mp4")
    for frame in todo:
        fetch(f"runs/{run_id}/frames/{frame:06d}.png", dest / "frames" / f"{frame:06d}.png")
    receipt = {"run_id": run_id, "frames": len(todo), "width": width, "height": height,
               "samples": samples, "fps": fps, "wall_seconds": time.monotonic() - started,
               "compute_ceiling_usd": bound, "batches": results}
    (dest / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))
    print(f"Files: {dest}")
