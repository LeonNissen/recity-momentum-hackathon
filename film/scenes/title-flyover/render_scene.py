"""Bright new-city flyover with the shared film look, packed for local or farm rendering.

The current model is imported read-only. Only lighting, optical water, distant DEM
context and the animated camera are staged here; no shared EDL is written.
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

FILM = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FILM))
from rough_scene import camera, setup  # noqa: E402

SHOTS = {
    "skyline": {
        "start": [-1180, -1050, 70],
        "end": [-1000, -900, 185],
        "target_start": [380, 850, 205],
        "target_end": [440, 900, 215],
        "lens": 36,
        "landmarks": ["Cascade towers", "Elliott Bay waterfront", "Great Wheel"],
    },
    "morning": {
        "start": [970, -3000, 88],
        "end": [1040, -2910, 108],
        "target_start": [1204, -2698, 53],
        "target_end": [1210, -2680, 55],
        "lens": 34,
        "landmarks": ["Rain Grove"],
    },
}


def build(args):
    provenance = json.loads(args.provenance.read_text())
    with args.source.open("rb") as handle:
        source_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    if source_hash != provenance["model_sha256"]:
        raise ValueError("Scene source differs from the verified current model")
    if args.width != 1920 or args.samples < 64:
        raise ValueError("Felix's quality floor is native 1920x1080 and 64+ samples")
    terrain_provenance = json.loads(args.terrain.with_suffix(".json").read_text())
    if any(abs(a - b) > 1e-5 for a, b in zip(provenance["origin_utm"], terrain_provenance["origin_utm"], strict=True)):
        raise ValueError("Model and regional DEM use different coordinate origins")
    sys.path.insert(0, str(args.look_root.resolve()))
    from look import apply

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.source.resolve()), merge_vertices=False)
    scene = setup(args.width, args.samples)
    scene.unit_settings.system = "METRIC"
    scene.render.threads = 2
    scene.render.fps = args.fps
    frames = round(args.seconds * args.fps)
    assert frames >= 2 and abs(frames / args.fps - args.seconds) < 1e-6
    scene.frame_start, scene.frame_end = 1, frames
    shot = SHOTS[args.shot]
    cam = camera(shot["start"], shot["target_start"], shot["lens"])
    cam.data.clip_end = 400000
    # Subframe animation is real, so Cycles can calculate camera motion blur.
    # Extra endpoints preserve constant velocity through each shutter interval.
    for frame in [0, 1, frames, frames + 1]:
        u = (frame - 1) / (frames - 1)
        cam.location = Vector(shot["start"]) + (Vector(shot["end"]) - Vector(shot["start"])) * u
        target = Vector(shot["target_start"]) + (Vector(shot["target_end"]) - Vector(shot["target_start"])) * u
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    for curve in cam.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    scene.frame_set(1)
    bpy.context.view_layer.update()
    look = apply(scene, model_commit=provenance["model_commit"],
                 required_commit=provenance["required_model_commit"],
                 terrain_path=args.terrain.resolve(), mode="proposed", samples=args.samples)
    if not look["water_materials"]:
        raise ValueError("The shared reflective water shader was not applied")
    scene["model_provenance"] = json.dumps(provenance)
    info = {
        "shot": args.shot, "source": str(args.source), "source_sha256": source_hash,
        "model": provenance, "look": look, "camera": shot,
        "terrain": {k: terrain_provenance[k] for k in ["source", "attribution", "crs", "npz_sha256", "scope"]},
        "seconds": args.seconds, "native_fps": args.fps, "width": args.width,
        "height": scene.render.resolution_y, "samples": args.samples, "cpu_threads": 2,
        "boundary": "Real proposed city; optical water depth, lighting and camera illustrative; no safety claim",
    }
    return scene, frames, info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--provenance", type=Path, required=True)
    p.add_argument("--terrain", type=Path, required=True)
    p.add_argument("--look-root", type=Path, default=FILM / "modal_render")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shot", choices=list(SHOTS), default="skyline")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--seconds", type=float, default=3.0)
    p.add_argument("--frame", type=int)
    p.add_argument("--save-blend", type=Path)
    p.add_argument("--prepare-only", action="store_true")
    args = p.parse_args()
    if args.prepare_only and not args.save_blend:
        p.error("--prepare-only requires --save-blend")
    scene, frames, info = build(args)
    folder = args.out / args.shot
    folder.mkdir(parents=True, exist_ok=True)
    if args.save_blend:
        args.save_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend.resolve()), compress=True)
        info["packed_blend"] = str(args.save_blend.resolve())
        args.save_blend.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
    timings = []
    for frame in [] if args.prepare_only else [args.frame] if args.frame else range(1, frames + 1):
        assert 1 <= frame <= frames
        scene.frame_set(frame)
        scene.render.filepath = str(folder / f"{frame:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": frame, "seconds": round(time.monotonic() - started, 3)})
        (folder / "receipt.json").write_text(json.dumps({**info, "frames": timings}, indent=2) + "\n")


if __name__ == "__main__":
    main()
