"""Measure inexpensive film grain and per-act grades with paired exported stills."""

import argparse
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
OUT = PRIMARY / "runs/film/look"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, default=PRIMARY / "runs/film/v2-frames")
    src = parser.parse_args().frames / "aftermath/0024.png"
    measurements = json.loads((OUT / "measurements.json").read_text())
    measurements["pairs"] = [
        p for p in measurements["pairs"] if p["effect"] not in ["grain", "grade-warm", "grade-cold"]
    ]
    for effect, filters in [
        ("grain", "noise=alls=2:allf=t"),
        ("grade-warm", "colorbalance=rs=.045:bs=-.025,eq=saturation=1.06"),
        ("grade-cold", "colorbalance=bs=.06:rs=-.04,eq=saturation=.72"),
    ]:
        pair = []
        for state, filt in [("before", "null"), ("after", filters)]:
            path = OUT / f"{effect}-{state}.png"
            t = time.monotonic()
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-threads",
                    "4",
                    "-filter_threads",
                    "2",
                    "-i",
                    str(src),
                    "-vf",
                    filt,
                    "-frames:v",
                    "1",
                    str(path),
                ],
                check=True,
            )
            pair.append({"file": str(path), "seconds": round(time.monotonic() - t, 4)})
        # Repeated 100-frame encode isolates steady filter cost from process startup.
        cost = []
        for filt in ["null", filters]:
            t = time.monotonic()
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-threads",
                    "4",
                    "-filter_threads",
                    "2",
                    "-loop",
                    "1",
                    "-i",
                    str(src),
                    "-vf",
                    filt,
                    "-frames:v",
                    "100",
                    "-f",
                    "null",
                    "-",
                ],
                check=True,
            )
            cost.append(round((time.monotonic() - t) / 100, 5))
        measurements["pairs"].append(
            {
                "effect": effect,
                "before": pair[0],
                "after": pair[1],
                "steady_seconds_per_frame": cost,
                "note": "Filter cost measured separately from Blender render",
            }
        )
    (OUT / "measurements.json").write_text(json.dumps(measurements, indent=2))
    # Pure-ffmpeg montage of all A/B images, preserving each file separately too.
    pairs = measurements["pairs"]
    for i, pair in enumerate(pairs):
        for j, state in enumerate(["before", "after"]):
            target = OUT / f"panel-{i * 2 + j:02d}.jpg"
            filt = f"scale=480:270,drawbox=x=0:y=0:w=iw:h=29:color=black@.8:t=fill,drawtext=fontfile=/System/Library/Fonts/Helvetica.ttc:text='{pair['effect']} / {state}':fontsize=18:fontcolor=white:x=12:y=6"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", pair[state]["file"], "-vf", filt, "-frames:v", "1", str(target)],
                check=True,
            )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-framerate",
            "1",
            "-i",
            str(OUT / "panel-%02d.jpg"),
            "-vf",
            f"tile=4x{(len(pairs) + 1) // 2}:padding=6:margin=6:color=0x101414",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(OUT / "look-contact.jpg"),
        ],
        check=True,
    )
    print(json.dumps(measurements, indent=2))


if __name__ == "__main__":
    main()
