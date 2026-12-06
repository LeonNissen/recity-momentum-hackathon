"""Local, bounded visual pilot of the same packed blend accepted by the GPU farm."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--frames", type=int, nargs="+", default=[51])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    assert scene.render.resolution_x >= 1920 and scene.render.resolution_y >= 1080
    assert scene.cycles.samples >= 64 and scene.render.resolution_percentage == 100
    missing = [im.name for im in bpy.data.images if im.source == "FILE" and not im.packed_file]
    assert not missing, missing
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.cycles.device = "CPU"
    timings = []
    for frame in args.frames:
        assert scene.frame_start <= frame <= scene.frame_end
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"{frame:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": frame, "seconds": time.monotonic() - started})
        with args.blend.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        report = {"blend": str(args.blend), "blend_sha256": digest,
                  "width": scene.render.resolution_x, "height": scene.render.resolution_y,
                  "samples": scene.cycles.samples, "native_fps": scene.render.fps,
                  "model_commit": scene["model_source_commit"],
                  "shared_look": json.loads(scene["shared_look_receipt"]), "timings": timings}
        (args.out / "receipt.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
