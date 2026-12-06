"""Serial local rendering of the prepared quality blend; never starts a cloud job."""

import argparse
import json
import time
from pathlib import Path

import bpy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blend", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int)
    args = p.parse_args()
    info = json.loads(args.blend.with_suffix(".json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    assert (scene.render.resolution_x, scene.render.resolution_y) == (1920, 1080)
    assert scene.cycles.samples >= 64 and scene.render.use_motion_blur
    scene.cycles.device = "CPU"
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    end = args.end or scene.frame_end
    assert scene.frame_start <= args.start <= end <= scene.frame_end
    folder = args.out / info["shot"]
    folder.mkdir(parents=True, exist_ok=True)
    times = []
    for frame in range(args.start, end + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(folder / f"{frame:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        times.append({"frame": frame, "seconds": round(time.monotonic() - started, 3)})
        (folder / "receipt.json").write_text(json.dumps({**info, "frames": times}, indent=2) + "\n")


if __name__ == "__main__":
    main()
