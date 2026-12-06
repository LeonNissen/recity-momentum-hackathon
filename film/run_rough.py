"""Run the POC serially, four CPU threads per render, without a server or paid API."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shots", default="night,connected,evacuation,storm,park,landslide,aftermath,look")
    p.add_argument("--frames", type=Path, default=PRIMARY / "runs/film/v2-frames")
    args = p.parse_args()
    for shot in args.shots.split(","):
        log = PRIMARY / "runs/film" / f"v2-{shot}.log"
        print("RENDER", shot, log, flush=True)
        with log.open("w") as f:
            subprocess.run(
                [
                    "uv",
                    "run",
                    "--no-project",
                    "--python",
                    "3.11",
                    "--with",
                    "bpy==4.5.*",
                    "python",
                    str(ROOT / "film/rough_scene.py"),
                    "--shot",
                    shot,
                    "--out",
                    str(args.frames),
                ],
                cwd=ROOT,
                stdout=f,
                stderr=subprocess.STDOUT,
                check=True,
            )
    print("All requested frames rendered", flush=True)


if __name__ == "__main__":
    main()
