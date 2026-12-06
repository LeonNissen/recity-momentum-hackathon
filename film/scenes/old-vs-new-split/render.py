"""Render internal paired scouts; never quality-review clips, a film or an EDL."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
FONT = "/System/Library/Fonts/Helvetica.ttc"


def run(command):
    subprocess.run([str(v) for v in command], check=True, cwd=ROOT)


def encode(out, hazard, version, fps):
    folder = out / version / hazard
    target = out / f"{hazard}-{version}.mp4"
    clocks = [json.loads((folder / side / "timings.json").read_text()) for side in ["today", "plan"]]
    assert len(clocks[0]) == len(clocks[1]) == fps * 6
    assert all((a["frame"], a["source_index"], a["source_minute"]) ==
               (b["frame"], b["source_index"], b["source_minute"]) for a, b in zip(*clocks))
    filters = (
        "[0:v]scale=960:1080:flags=lanczos,setsar=1[l];"
        "[1:v]scale=960:1080:flags=lanczos,setsar=1[r];"
        "[l][r]hstack=inputs=2,"
        "drawbox=x=956:y=0:w=8:h=1080:color=0x101b20:t=fill,"
        f"drawtext=fontfile={FONT}:text=Today:x=44:y=44:fontsize=52:fontcolor=white:box=1:boxcolor=0x101b20@0.72:boxborderw=16,"
        f"drawtext=fontfile={FONT}:text=2080:x=1004:y=44:fontsize=52:fontcolor=white:box=1:boxcolor=0x101b20@0.72:boxborderw=16,"
        "fps=60,format=yuv420p[v]"
    )
    run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-framerate", fps,
         "-i", folder / "today/%04d.png", "-threads", "2", "-framerate", fps,
         "-i", folder / "plan/%04d.png", "-filter_complex_threads", "1", "-filter_complex", filters,
         "-map", "[v]", "-an", "-t", "6", "-c:v", "libx264", "-threads", "2", "-preset", "medium",
         "-crf", "17", "-movflags", "+faststart", target])
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(target)]))
    stream = probe["streams"][0]
    assert (stream["width"], stream["height"], stream["r_frame_rate"], stream["nb_read_frames"]) == (1920, 1080, "60/1", "360")
    assert len(probe["streams"]) == 1 and float(probe["format"]["duration"]) == 6
    run(["ffmpeg", "-v", "error", "-threads", "2", "-i", target, "-f", "null", "-"])
    with target.open("rb") as handle:
        fingerprint = hashlib.file_digest(handle, "sha256").hexdigest()
    receipt = dict(file=str(target), sha256=fingerprint, probe=probe, native_fps=fps,
                   status="scout", for_felix_review=False,
                   quality_note="Internal timing/layout scout; scaling and low samples do not meet the viewing floor",
                   delivery_fps=60, cadence="Repeated source frames; no invented optical-flow motion",
                   shot=json.loads((out / "shots.json").read_text())[hazard],
                   source_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip())
    receipt["model_source"] = json.loads((out / "model-source.json").read_text())
    receipt["input_sha256"] = {}
    for source_path in [receipt["shot"]["source"], receipt["shot"]["scenario_manifest"]]:
        with Path(source_path).open("rb") as handle:
            receipt["input_sha256"][source_path] = hashlib.file_digest(handle, "sha256").hexdigest()
    receipt["render_settings"] = {side: json.loads((folder / side / "settings.json").read_text())
                                  for side in ["today", "plan"] if (folder / side / "settings.json").exists()}
    target.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")


def sheet(out, hazards, version):
    review = out / (version + "-review")
    review.mkdir(exist_ok=True)
    inputs = []
    for hazard in hazards:
        for index, second in enumerate([.3, 3, 5.7]):
            target = review / f"{hazard}-{index}.jpg"
            run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-ss", second, "-i", out / f"{hazard}-{version}.mp4",
                 "-frames:v", "1", "-vf", "scale=640:360", "-threads", "2", target])
            inputs += ["-i", target]
    count = len(hazards) * 3
    layout = "|".join(f"{i % 3 * 640}_{i // 3 * 360}" for i in range(count))
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_threads", "1", "-filter_complex",
         f"xstack=inputs={count}:layout={layout}", "-frames:v", "1", "-threads", "2", out / f"contact-sheet-{version}.jpg"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-scenes/old-vs-new-split")
    p.add_argument("--hazards", default="river,landslide,wildfire")
    p.add_argument("--version", default="scout")
    p.add_argument("--width", type=int, default=576)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--fps", type=int, default=8)
    p.add_argument("--still", type=int)
    p.add_argument("--encode-only", action="store_true")
    args = p.parse_args()
    if args.version != "scout" and not args.version.startswith("scout-"):
        p.error("This low-sample renderer requires --version scout or scout-<name>; use the native-quality pipeline for review outputs")
    hazards = args.hazards.split(",")
    for hazard in hazards:
        if not args.encode_only:
            for side in ["today", "plan"]:
                command = ["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==4.5.*", "python",
                           HERE / "scene.py", "--out", args.out, "--hazard", hazard, "--side", side,
                           "--version", args.version, "--width", args.width, "--samples", args.samples,
                           "--fps", args.fps, "--frames", args.fps * 6]
                if args.still is not None:
                    command += ["--still", args.still]
                log = args.out / f"{hazard}-{side}-{args.version}.log"
                with log.open("w") as handle:
                    subprocess.run([str(v) for v in command], cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, check=True)
        if args.still is None:
            encode(args.out, hazard, args.version, args.fps)
    if args.still is None:
        sheet(args.out, hazards, args.version)


if __name__ == "__main__":
    main()
