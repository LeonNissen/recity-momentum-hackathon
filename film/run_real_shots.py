"""Serial local renders of actual-city replacement shots; binaries remain in runs/film."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", default="storm,park,aftermath,landslide")
    args = parser.parse_args()
    for shot in args.shots.split(","):
        log = PRIMARY / "runs/film" / f"v3-{shot}-render.log"
        print("Rendering", shot, flush=True)
        with log.open("w") as handle:
            output = PRIMARY / "runs/film/v3-slope-final" if shot == "landslide" else PRIMARY / "runs/film/v3-frames"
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
                    str(ROOT / "film/real_scene.py"),
                    "--shot",
                    shot,
                    "--out",
                    str(output),
                ],
                cwd=ROOT,
                stdout=handle,
                stderr=subprocess.STDOUT,
                check=True,
            )


if __name__ == "__main__":
    main()
