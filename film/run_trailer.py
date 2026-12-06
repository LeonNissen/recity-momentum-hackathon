"""Render v4's new shots serially, one four-thread local CPU job at a time."""

import argparse
import subprocess

from render import PRIMARY, ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shots", default="transformation,river,stress,storm,aftermath")
    p.add_argument("--probe", action="store_true")
    args = p.parse_args()
    for shot in args.shots.split(","):
        command = ["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==4.5.*", "python", str(ROOT / "film/trailer_scene.py"), "--shot", shot]
        suffix = "probe-final" if args.probe else "render"
        if args.probe:
            command += ["--frame", str({"transformation": 42, "river": 32, "stress": 40, "storm": 12, "aftermath": 32}[shot]), "--out", str(PRIMARY / "runs/film/v4-probe-final")]
        print("Rendering", shot, suffix, flush=True)
        with (PRIMARY / "runs/film" / f"v4-{shot}-{suffix}.log").open("w") as handle:
            subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, check=True)


if __name__ == "__main__":
    main()
