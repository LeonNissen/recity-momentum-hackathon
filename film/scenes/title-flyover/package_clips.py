"""Encode clean new-city flyovers and contact sheet, never a full film.

Render source frames first with render_scene.py. Delivery fps comes from v3's EDL.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

FILM = Path(__file__).resolve().parents[2]


def run(command):
    subprocess.run([str(x) for x in command], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--prefix", default="")
    p.add_argument("--shots", default="skyline", help="Comma-separated skyline,morning")
    p.add_argument("--blend-info", type=Path, help="Packed blend JSON when --frames is a farm download")
    args = p.parse_args()
    fps = json.loads((FILM / "edit-v3.json").read_text())["fps"]
    args.out.mkdir(parents=True, exist_ok=True)
    info = []
    shots = args.shots.split(",")
    assert shots and all(s in {"skyline", "morning"} for s in shots)
    for shot in shots:
        if args.blend_info:
            assert len(shots) == 1
            receipt = json.loads(args.blend_info.read_text())
            assert receipt["shot"] == shot
            source, pattern = args.frames / "frames", "%06d.png"
            farm = json.loads((args.frames / "receipt.json").read_text())
            expected = round(receipt["seconds"] * receipt["native_fps"])
            assert (farm["width"], farm["height"], farm["samples"], farm["fps"], farm["frames"]) == (
                1920, 1080, receipt["samples"], receipt["native_fps"], expected
            )
            frames = []
            for batch in farm["batches"]:
                assert batch["backend"] in {"OPTIX", "CUDA"}
                assert batch["model_source_commit"] == receipt["model"]["model_commit"]
                frames.extend(batch["frames"])
            assert sorted(f["frame"] for f in frames) == list(range(1, expected + 1))
            for f in frames:
                with (source / f"{f['frame']:06d}.png").open("rb") as handle:
                    assert hashlib.file_digest(handle, "sha256").hexdigest() == f["sha256"]
            receipt = {**receipt, "farm": farm, "frames": sorted(frames, key=lambda f: f["frame"])}
        else:
            source, pattern = args.frames / shot, "%04d.png"
            receipt = json.loads((source / "receipt.json").read_text())
            expected = round(receipt["seconds"] * receipt["native_fps"])
            assert len(list(source.glob("[0-9][0-9][0-9][0-9].png"))) == expected
        assert (receipt["width"], receipt["height"]) == (1920, 1080) and receipt["samples"] >= 64
        duration = receipt["seconds"]
        filters = [f"fps={fps}"]
        output = args.out / f"{args.prefix}{shot}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-threads", "2", "-filter_threads", "1",
             "-framerate", receipt["native_fps"], "-i", source / pattern,
             "-vf", ",".join(filters), "-t", duration, "-an", "-c:v", "libx264",
             "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "2",
             "-movflags", "+faststart", output])
        probe = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)
        ]))
        video = next(s for s in probe["streams"] if s["codec_type"] == "video")
        assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (
            1920, 1080, f"{fps}/1", round(duration * fps)
        )
        assert len(probe["streams"]) == 1
        run(["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", output, "-f", "null", "-"])
        for j, t in enumerate([duration * v for v in [0.1, 0.5, 0.9]]):
            run(["ffmpeg", "-y", "-v", "error", "-threads", "1", "-filter_threads", "1",
                 "-ss", t, "-i", output, "-vf", "scale=640:360", "-frames:v", "1", "-threads", "1",
                 args.out / f"{args.prefix}panel-{len(info)*3+j}.jpg"])
        info.append({"file": str(output), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                     "probe": probe, "render": receipt})
    run(["ffmpeg", "-y", "-v", "error", "-threads", "1", "-filter_threads", "1", "-framerate", "1", "-i",
         args.out / f"{args.prefix}panel-%d.jpg", "-vf", f"tile=3x{len(shots)}", "-frames:v", "1",
         "-threads", "1", args.out / f"{args.prefix}contact-sheet.jpg"])
    (args.out / f"{args.prefix}delivery.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
