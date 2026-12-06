"""Encode two independent 1080p/60 fps clips and inspectable contact frames; no film edit."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def run(*args):
    subprocess.run(args, check=True)


def probe(path):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path),
    ])
    return json.loads(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--seconds", type=float, default=4.5)
    parser.add_argument("--prefix", default="gloomy-old-seattle")
    parser.add_argument("--font", type=Path, default=Path(FONT))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    title = args.out / "title.txt"
    title.write_text("Seattle, Washington")
    report = {"native_fps": args.fps, "delivery_fps": 60, "seconds": args.seconds, "clips": []}
    for shot in ("helicopter", "water"):
        inputs = list((args.frames / shot).glob("[0-9][0-9][0-9][0-9].png"))
        assert len(inputs) == round(args.fps * args.seconds), (shot, len(inputs))
        native = probe(args.frames / shot / "0001.png")["streams"][0]
        assert native["width"] >= 1920 and native["height"] >= 1080, "Native 1080p quality floor; no upscaled final"
        for titled in (False, True):
            suffix = "" if titled else "-clean"
            output = args.out / f"{args.prefix}-{shot}{suffix}.mp4"
            filters = "scale=1920:1080:flags=lanczos,setsar=1"
            if titled:
                filters += (
                    f",drawtext=fontfile='{args.font}':textfile='{title.resolve()}':fontsize=104:fontcolor=white:"
                    "x=128:y=145:shadowcolor=black@0.5:shadowx=2:shadowy=3:alpha='min(1,t/0.25)'"
                )
            filters += ",fps=60,format=yuv420p"
            run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-filter_threads", "1",
                "-framerate", str(args.fps), "-start_number", "1", "-i", str(args.frames / shot / "%04d.png"),
                "-vf", filters, "-t", str(args.seconds), "-an", "-c:v", "libx264", "-crf", "17",
                "-preset", "fast", "-threads", "2", "-movflags", "+faststart", str(output))
            metadata = probe(output)
            streams = metadata["streams"]
            assert len(streams) == 1 and streams[0]["codec_type"] == "video"
            video = streams[0]
            assert (video["width"], video["height"], video["r_frame_rate"]) == (1920, 1080, "60/1")
            assert int(video["nb_read_frames"]) == round(args.seconds * 60)
            assert abs(float(metadata["format"]["duration"]) - args.seconds) < 0.002
            run("ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", str(output), "-f", "null", "-")
            with output.open("rb") as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
            report["clips"].append({"path": str(output.resolve()), "sha256": sha, "probe": metadata, "full_decode_errors": 0})
            if titled:
                for i, seconds in enumerate((0.5, 2.25, 4.25)):
                    frame = args.out / f"{args.prefix}-{shot}-contact-{i}.jpg"
                    run("ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", str(seconds), "-i", str(output),
                        "-frames:v", "1", "-vf", "scale=640:360", "-q:v", "2", str(frame))
    files = [args.out / f"{args.prefix}-{shot}-contact-{i}.jpg" for shot in ("helicopter", "water") for i in range(3)]
    sheet = args.out / f"{args.prefix}-contact.jpg"
    command = ["ffmpeg", "-v", "error", "-y", "-threads", "2", "-filter_complex_threads", "1"]
    for frame in files:
        command.extend(["-i", str(frame)])
    command.extend(["-filter_complex", "[0:v][1:v][2:v]hstack=inputs=3[a];[3:v][4:v][5:v]hstack=inputs=3[b];[a][b]vstack=inputs=2[v]",
                    "-map", "[v]", "-frames:v", "1", "-q:v", "2", str(sheet)])
    run(*command)
    report["contact_sheet"] = str(sheet.resolve())
    (args.out / f"{args.prefix}-receipt.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
