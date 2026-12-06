"""Native 1080p/64+ sample local Metal proof; no cloud call or CPU fallback."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import bpy

from farm_scene import build_scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frames", default="proof", help="proof: first/middle/last; all: full sequence; or comma-separated frames")
    parser.add_argument("--samples", type=int, default=64)
    args = parser.parse_args()
    if args.samples < 64:
        parser.error("Review stills require at least 64 full samples before denoising")
    if args.out.exists() and any(args.out.iterdir()):
        raise FileExistsError("Use a fresh proof folder")
    args.out.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    if args.frames == "proof":
        frames = [1, (config["native_frames"] + 1) // 2, config["native_frames"]]
    elif args.frames == "all":
        frames = list(range(1, config["native_frames"] + 1))
    else:
        frames = [int(f) for f in args.frames.split(",")]
    job = dict(source=str(args.config), asset_root=str(args.assets), width=1920, height=1080,
               samples=args.samples, fps=config["fps"], backend="METAL", frames=frames)
    started = time.monotonic()
    scene = build_scene(job)
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    devices = [d for d in preferences.devices if d.type == "METAL"]
    if not devices:
        raise RuntimeError("No local Metal GPU; refusing CPU fallback")
    for device in preferences.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.denoiser, scene.cycles.denoising_use_gpu = "OPENIMAGEDENOISE", False
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    receipt = dict(job=job, devices=[d.name for d in devices], build_seconds=time.monotonic() - started,
                   model_source_commit=scene["model_source_commit"], frames=[],
                   look=json.loads(scene["shared_look_receipt"]))
    frame_folder = args.out / "frames"
    frame_folder.mkdir()
    for frame in frames:
        scene.frame_set(frame)
        path = frame_folder / f"{frame:06d}.png"
        scene.render.filepath = str(path)
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt["frames"].append(dict(frame=frame, source_index=scene["source_frame_index"],
                                      source_minute=scene["source_minute"], seconds=time.monotonic() - start,
                                      sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size))
        (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
