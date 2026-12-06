"""Retrieve validation reports and the complete final gallery without model weights."""

import argparse
from pathlib import Path
import re
import subprocess
import tarfile

from spec import CONFIGS, MODEL_PINS

VOLUME = "momentum-disaster-damage-scale-v1"


def get(remote, target):
    if target.exists():
        raise ValueError(f"Refusing to replace {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["modal", "volume", "get", VOLUME, remote, str(target)], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.run_id) or args.run_id in (".", ".."):
        raise ValueError("Unsafe run ID")
    if args.preflight:
        for model in MODEL_PINS:
            get(f"pretrained/{model}.json", args.output / "preflight" / f"{model}.json")
    elif args.final:
        for name in ("metrics.json", "once_marker.json", "gallery.tar.gz"):
            get(f"runs/{args.run_id}/final/{name}", args.output / "final" / name)
        gallery = args.output.parent / "gallery"
        gallery.mkdir(parents=True, exist_ok=True)
        with tarfile.open(args.output / "final/gallery.tar.gz", "r:gz") as source:
            for member in source:
                path = (gallery / member.name).resolve()
                if not member.isfile() or not path.is_relative_to(gallery.resolve()) or path.exists():
                    raise ValueError("Unsafe or existing gallery entry")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.extractfile(member).read())
    else:
        for config in CONFIGS:
            for seed in (0, 1):
                slug = f"{config}-seed{seed}"
                get(f"runs/{args.run_id}/{slug}/validation.json", args.output / "trials" / slug / "validation.json")


if __name__ == "__main__":
    main()
