"""Encode this scene only, verify its actual stream and extract its contact sheet."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--frame-count", type=int, default=168)
    p.add_argument("--pattern", default="%04d.png")
    p.add_argument("--settings", type=Path)
    a = p.parse_args()
    assert a.frame_count / a.fps == 7
    assert all((a.frames / (a.pattern % i)).is_file() for i in range(1, a.frame_count + 1))
    settings = json.loads((a.settings or a.frames / "timings.json").read_text())
    assert settings["samples"] >= 64, "Native render requires at least 64 samples"
    for i in range(1, a.frame_count + 1):
        with (a.frames / (a.pattern % i)).open("rb") as source:
            header = source.read(24)
        assert header[:8] == b"\x89PNG\r\n\x1a\n", "Expected native PNG frames"
        assert struct.unpack(">II", header[16:24]) == (1920, 1080), "Do not upscale scouts for delivery"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    run(
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-threads",
        "2",
        "-framerate",
        str(a.fps),
        "-i",
        str(a.frames / a.pattern),
        "-vf",
        "fps=60,format=yuv420p",
        "-filter_threads",
        "1",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "slow",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(a.out),
    )
    info = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(a.out)))
    v = info["streams"][0]
    assert (v["width"], v["height"], v["r_frame_rate"], int(v["nb_frames"])) == (1920, 1080, "60/1", 420), v
    assert len(info["streams"]) == 1 and abs(float(info["format"]["duration"]) - 7) < 0.001
    run("ffmpeg", "-v", "error", "-threads", "2", "-i", str(a.out), "-f", "null", "-")
    contact = a.out.with_name(a.out.stem + "-contact.jpg")
    run(
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-threads",
        "2",
        "-i",
        str(a.out),
        "-vf",
        "select='eq(n,0)+eq(n,60)+eq(n,149)+eq(n,180)+eq(n,270)+eq(n,419)',scale=640:360,tile=3x2",
        "-filter_threads",
        "1",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(contact),
    )
    angles = []
    for name, start, seconds in (("follow", 0, 2.5), ("backpacks", 2.5, 2), ("storm", 4.5, 2.5)):
        clip = a.out.with_name(a.out.stem + "-" + name + ".mp4")
        run(
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "2",
            "-ss",
            str(start),
            "-i",
            str(a.out),
            "-t",
            str(seconds),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(clip),
        )
        probe = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(clip)))
        assert int(probe["streams"][0]["nb_frames"]) == seconds * 60, probe
        angles.append({"name": name, "start": start, "seconds": seconds, "path": str(clip.resolve())})
    with a.out.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    receipt = {
        "output": str(a.out.resolve()),
        "sha256": digest,
        "probe": info,
        "contact_sheet": str(contact),
        "full_decode_errors": 0,
        "source_frames": a.frame_count,
        "native_fps": a.fps,
        "cadence": f"{a.fps} native fps; 60 fps delivery duplicates frames, no synthetic motion",
        "settings": settings,
        "angles": angles,
    }
    a.out.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: receipt[k] for k in ("output", "sha256", "full_decode_errors", "source_frames")}, indent=2))


if __name__ == "__main__":
    main()
