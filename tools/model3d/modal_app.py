"""Render shots of the city model with Cycles on Modal GPUs.

Each container builds the scene from the arrays of `prep.py` (a few seconds, so no 300 MB file travels),
renders its share of the frames to the Volume and returns the timings. Run from the repository root:

    modal run tools/model3d/modal_app.py --upload                       # once, and after every prep.py run
    modal run tools/model3d/modal_app.py --shot downtown_dusk           # one still, frame 0
    modal run tools/model3d/modal_app.py --shot downtown_dusk --frames 120 --containers 6 --gpu L40S
    modal run tools/model3d/modal_app.py --bench "T4,L4,A10,L40S,A100,H100"   # the same frame on each GPU type

Results land in runs/model3d/<city>/modal/<run-id>/ (git-ignored) with a timings.json. Cost: `modal billing report`.
The workspace token never goes into git; the usage limit is never raised from here (docs/modal.md, docs/credits.md).
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
VOLUME = os.environ.get("MODEL3D_VOLUME", "momentum-model3d-v1")
MOUNT = "/vol"

app = modal.App("momentum-model3d")
volume = modal.Volume.from_name(VOLUME, create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("xorg", "libxkbcommon0", "ffmpeg")  # what Blender as a module needs to start, and the encoder
    .uv_pip_install("bpy==4.5.17", "numpy==1.26.4")
    .add_local_dir(HERE, "/root/model3d", ignore=["__pycache__", "*.pyc"])
)

_scene: dict = {}


def _ensure_scene(city: str) -> dict:
    """Build the scene once per container."""
    import sys

    sys.path.insert(0, "/root/model3d")
    if _scene.get("city") != city:
        import scene as scene_builder

        t0 = time.time()
        stats = scene_builder.build(Path(MOUNT) / "input" / city, None)
        _scene.update(city=city, stats=stats, build_seconds=round(time.time() - t0, 1))
    return _scene


@app.function(image=image, volumes={MOUNT: volume}, gpu="L40S", cpu=8, memory=32768, timeout=3600, max_containers=10, retries=0)
def render_frames(job: dict) -> dict:
    import subprocess

    built = _ensure_scene(job["city"])
    import render

    try:
        gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], text=True).strip()
    except Exception as error:  # a CPU container has no nvidia-smi
        gpu = f"none ({type(error).__name__})"
    out_dir = Path(MOUNT) / "runs" / job["run_id"] / job["label"]
    frames = []
    for frame in job["frames"]:
        info = render.render_frame(job["shot"], frame, job["total"], out_dir / f"frame_{frame:04d}.png", tuple(job["res"]), job["samples"],
                                   job.get("device", "auto"), job.get("look"), job.get("scenario"), job.get("caption", True), job.get("shot_spec"))
        frames.append({k: info[k] for k in ("frame", "render_seconds", "device")})
    volume.commit()
    return {"label": job["label"], "gpu": gpu, "requested_gpu": job.get("gpu"), "build_seconds": built["build_seconds"],
            "scene": {k: built["stats"][k] for k in ("faces", "vertices", "objects")}, "frames": frames}


@app.function(image=image, volumes={MOUNT: volume}, cpu=8, memory=8192, timeout=1800)
def encode(run_id: str, label: str, fps: int) -> str:
    import subprocess

    volume.reload()
    folder = Path(MOUNT) / "runs" / run_id / label
    out = folder.parent / f"{label}.mp4"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-pattern_type", "glob", "-i", str(folder / "frame_*.png"),
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", str(out)])
    volume.commit()
    return f"runs/{run_id}/{label}.mp4"


def _fetch(remote: str, local: Path) -> None:
    local.parent.mkdir(parents=True, exist_ok=True)
    with open(local, "wb") as handle:
        for chunk in volume.read_file(remote):
            handle.write(chunk)


@app.local_entrypoint()
def main(shot: str = "downtown_dusk", city: str = "seattle", frames: int = 1, frame: int = 0, fps: int = 24, res: str = "1920x1080",
         samples: int = 128, gpu: str = "L40S", containers: int = 1, look: str = "", scenario: str = "", run_id: str = "",
         upload: bool = False, bench: str = "", device: str = "auto", no_caption: bool = False):
    local_root = Path("runs/model3d") / city
    if upload:
        with volume.batch_upload(force=True) as batch:
            batch.put_directory(str(local_root / "input"), f"/input/{city}")
        print(f"uploaded {local_root / 'input'} to volume {VOLUME}:/input/{city}")
        if not bench and frames == 1 and not run_id:
            return
    run_id = run_id or time.strftime("%Y%m%dT%H%M%S")
    size = [int(v) for v in res.split("x")]
    base = {"city": city, "shot": shot, "total": max(frames, 2) if frames > 1 else 120, "res": size, "samples": samples, "run_id": run_id,
            "look": look or None, "scenario": scenario or None, "device": device, "caption": not no_caption}
    t0 = time.time()
    if bench:
        kinds = [k.strip() for k in bench.split(",") if k.strip()]
        jobs = [{**base, "frames": [frame, frame], "label": f"bench-{kind}", "gpu": kind} for kind in kinds]
        handles = [render_frames.with_options(gpu=job["gpu"]).spawn(job) for job in jobs]
        results = []
        for job, handle in zip(jobs, handles):
            try:
                results.append(handle.get())
            except Exception as error:  # one GPU type failing must not lose the others
                results.append({"label": job["label"], "requested_gpu": job["gpu"], "error": f"{type(error).__name__}: {error}"[:500]})
    else:
        todo = [frame] if frames == 1 else list(range(frames))
        containers = max(1, min(containers, len(todo)))
        label = f"{shot}-{look}" if look else shot
        jobs = [{**base, "frames": todo[i::containers], "label": label, "gpu": gpu} for i in range(containers)]
        results = list(render_frames.with_options(gpu=gpu).map(jobs))
        if frames > 1:
            print("encoded:", encode.remote(run_id, label, fps))
    wall = round(time.time() - t0, 1)

    out = local_root / "modal" / run_id
    for entry in volume.listdir(f"runs/{run_id}", recursive=True):
        if entry.path.endswith((".png", ".mp4")) and (frames == 1 or bench or entry.path.endswith(".mp4") or entry.path.endswith(("_0000.png", f"_{frames - 1:04d}.png"))):
            _fetch(entry.path, out / Path(entry.path).relative_to(f"runs/{run_id}"))
    summary = {"run_id": run_id, "shot": shot, "res": size, "samples": samples, "frames": frames, "containers": len(jobs),
               "wall_seconds": wall, "results": results}
    out.mkdir(parents=True, exist_ok=True)
    (out / "timings.json").write_text(json.dumps(summary, indent=1))
    for result in results:
        if "error" in result:
            print(f"{result['label']}: FAILED {result['error']}")
            continue
        secs = [f["render_seconds"] for f in result["frames"]]
        print(f"{result['label']}: {result['gpu']} | {result['frames'][0]['device']} | build {result['build_seconds']} s | "
              f"frames {len(secs)} | first {secs[0]} s | later mean {round(sum(secs[1:]) / max(len(secs) - 1, 1), 2)} s")
    print(f"wall {wall} s, files in {out}")
