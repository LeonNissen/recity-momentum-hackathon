"""Encode separate storm clips and extract a contact sheet; never assemble a film."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wide", type=Path, required=True)
    p.add_argument("--close", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--prefix", default="")
    p.add_argument("--native-fps", type=int, default=24)
    p.add_argument("--frames", type=int, default=84)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fps = json.loads((ROOT / "film/edit-v3.json").read_text())["fps"]
    duration = args.frames / args.native_fps
    receipt = {"delivery_fps": fps, "native_fps": args.native_fps, "seconds_each": duration, "clips": {}}
    receipt["source_manifests"] = {
        str(path.relative_to(args.out)): json.loads(path.read_text())
        for path in [args.out / "quality/rain-grove.json", args.out / "quality/rain-grove-route.json", args.out / "wide-quality/skyline.json"]
        if path.exists()
    }
    for name, frames in [("storm-wide", args.wide), ("storm-rain-grove", args.close)]:
        assert all((frames / f"{i:06}.png").is_file() for i in range(1, args.frames + 1)), frames
        out = args.out / f"{args.prefix}{name}.mp4"
        run("ffmpeg", "-v", "error", "-y", "-threads", "2", "-framerate", args.native_fps, "-i", frames / "%06d.png",
            "-vf", f"scale=1920:1080:flags=lanczos,fps={fps},setsar=1", "-t", duration, "-an",
            "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", out)
        probe = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", out).stdout)
        video = probe["streams"][0]
        assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (1920, 1080, f"{fps}/1", round(duration * fps))
        assert len(probe["streams"]) == 1
        assert abs(float(probe["format"]["duration"]) - duration) < 0.001
        run("ffmpeg", "-v", "error", "-threads", "2", "-i", out, "-f", "null", "-")
        receipt["clips"][name] = {"path": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "probe": probe,
                                   "frame_folder": str(frames), "full_decode_errors": 0}
        receipt["clips"][name]["native_pixels"] = struct.unpack(">II", (frames / "000001.png").read_bytes()[16:24])
        assert receipt["clips"][name]["native_pixels"] == (1920, 1080), "Final inputs must be native1080p"
        receipt["clips"][name]["frame_sha256"] = {
            f"{i:06}.png": hashlib.sha256((frames / f"{i:06}.png").read_bytes()).hexdigest() for i in range(1, args.frames + 1)
        }
        for report in ("receipt.json", "render.json", "manifest.json"):
            if (frames / report).exists():
                receipt["clips"][name][report] = json.loads((frames / report).read_text())
        # The wide middle sample includes the intracloud flash around frame62.
        for i, time in enumerate((0.2, 2.57 if name == "storm-wide" else 1.7, 3.2)):
            run("ffmpeg", "-v", "error", "-threads", "2", "-y", "-ss", time, "-i", out,
                "-frames:v", "1", "-vf", "scale=640:360", args.out / f"{args.prefix}{name}-{i}.jpg")
    images = [args.out / f"{args.prefix}{name}-{i}.jpg" for name in ("storm-wide", "storm-rain-grove") for i in range(3)]
    # Each row is one clip; chronological left-to-right samples extracted from MP4s.
    run("ffmpeg", "-v", "error", "-threads", "2", "-y", *[x for f in images for x in ("-i", f)],
        "-filter_complex_threads", "1", "-filter_complex",
        "[0:v][1:v][2:v]hstack=inputs=3[top];[3:v][4:v][5:v]hstack=inputs=3[bottom];[top][bottom]vstack=inputs=2",
        "-frames:v", "1", args.out / f"{args.prefix}contact-sheet.jpg")
    (args.out / f"{args.prefix}receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
