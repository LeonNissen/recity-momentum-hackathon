"""Encode one isolated eight-second scene and inspectable contact sheet, no film EDL."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True, text=True).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--render-manifest", type=Path)
    parser.add_argument("--gpu-receipt", type=Path)
    parser.add_argument("--digits", type=int, default=4)
    args = parser.parse_args()
    render = json.loads((args.render_manifest or args.frames / "render.json").read_text())
    assert render["width"] >= 1920 and render["samples"] >= 64, "Native 1080p / 64-sample quality floor"
    n = render["native_fps"] * render["seconds"]
    assert all((args.frames / f"{i:0{args.digits}d}.png").exists() for i in range(1, n + 1)), "Incomplete frame sequence"
    gpu = None
    if args.gpu_receipt:
        gpu = json.loads(args.gpu_receipt.read_text())
        assert (gpu["width"], gpu["height"], gpu["fps"], gpu["frames"]) == (1920, 1080, render["native_fps"], n)
        assert gpu["samples"] >= 64
        rows = [row for batch in gpu["batches"] for row in batch["frames"]]
        assert sorted(row["frame"] for row in rows) == list(range(1, n + 1))
        for row in rows:
            path = args.frames / f"{row['frame']:0{args.digits}d}.png"
            with path.open("rb") as handle:
                assert hashlib.file_digest(handle, "sha256").hexdigest() == row["sha256"], path
    run("ffmpeg", "-v", "error", "-y", "-threads", "2", "-framerate", render["native_fps"],
        "-i", args.frames / f"%0{args.digits}d.png", "-vf", "scale=1920:1080:flags=lanczos,setsar=1,fps=60,format=yuv420p",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18", "-an",
        "-movflags", "+faststart", args.out)
    probe = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", args.out))
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (1920, 1080, "60/1", 480)
    assert abs(float(probe["format"]["duration"]) - 8) < 0.001
    assert len(probe["streams"]) == 1
    run("ffmpeg", "-v", "error", "-threads", "2", "-i", args.out, "-f", "null", "-")
    contact = args.out.with_name(args.out.stem + "-contact.jpg")
    run("ffmpeg", "-v", "error", "-y", "-threads", "2", "-i", args.out, "-vf",
        "fps=3/4,scale=640:360,tile=3x2:padding=6:margin=6:color=0x102028", "-frames:v", "1", "-q:v", "2", contact)
    with args.out.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    short_clips = []
    short_prefix = args.out.stem.replace("train-boarding", "train")
    for name, start in (("boarding-3s", 0.75), ("departure-3s", 5)):
        path = args.out.with_name(short_prefix + "-" + name + ".mp4")
        run("ffmpeg", "-v", "error", "-y", "-ss", start, "-i", args.out, "-t", "3",
            "-vf", "fps=60", "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "18",
            "-an", "-movflags", "+faststart", path)
        short = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path))
        stream = short["streams"][0]
        assert (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"])) == (1920, 1080, "60/1", 180)
        assert len(short["streams"]) == 1 and abs(float(short["format"]["duration"]) - 3) < 0.001
        run("ffmpeg", "-v", "error", "-threads", "2", "-i", path, "-f", "null", "-")
        short_clips.append({"mp4": str(path.resolve()), "source_start_s": start, "seconds": 3, "frames": 180})
    receipt = {"mp4": str(args.out.resolve()), "sha256": digest, "probe": probe,
               "contact": str(contact.resolve()), "source_render": render,
               "short_clips": short_clips,
               "gpu_receipt": gpu,
               "checks": {"full_decode_errors": 0, "input_frames": n, "delivery_frames": 480}}
    args.out.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: receipt[k] for k in ("mp4", "sha256", "contact", "checks")}, indent=2))


if __name__ == "__main__":
    main()
