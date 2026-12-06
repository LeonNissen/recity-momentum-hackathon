"""Retrieve completed trial/final reports without downloading or replacing checkpoints."""

import argparse
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.run_id) or args.run_id in (".", ".."):
        raise ValueError("Unsafe run ID")
    names = (
        ["final/metrics.json", "final/once_marker.json"]
        if args.final
        else [f"trials/{method}-seed{seed}/validation.json" for method in ("post", "paired") for seed in (0, 1)]
    )
    for name in names:
        remote = name.removeprefix("trials/")
        target = args.output / name
        if target.exists():
            raise ValueError("Refusing to replace a downloaded report")
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["modal", "volume", "get", "momentum-disaster-damage-v1", f"runs/{args.run_id}/{remote}", str(target)],
            check=True,
        )


if __name__ == "__main__":
    main()
