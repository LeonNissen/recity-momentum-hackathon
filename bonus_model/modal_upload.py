"""List or upload the exact local data needed by the Modal bonus-model backtest."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "bonus_model/data"


def safe_file(path: Path) -> Path:
    path = path.resolve(strict=True)
    if not path.is_relative_to(ROOT.resolve()) or not path.is_file():
        raise ValueError(f"Not a file inside the repository: {path}")
    return path


def main():
    parser = argparse.ArgumentParser(description="Dry-run by default; --execute uploads without overwriting")
    parser.add_argument("--execute", action="store_true", help="Upload to an existing Modal volume")
    parser.add_argument("--volume", default=os.environ.get("MOMENTUM_MODAL_VOLUME", "momentum-bonus-model-v1"))
    args = parser.parse_args()
    manifest = json.loads((DATA / "manifest.json").read_text())
    paths = {safe_file(p) for p in DATA.rglob("*") if p.is_file()}
    scenes, grids = set(), set()
    for entry in manifest.values():
        for scene in entry["scenes"].values():
            p = safe_file(ROOT / scene["file"])
            if not p.is_relative_to(DATA.resolve()):
                raise ValueError(f"Scene outside bonus_model/data: {p}")
            if hashlib.sha256(p.read_bytes()).hexdigest() != scene["sha256"]:
                raise ValueError(f"Scene checksum mismatch: {p}")
            scenes.add(p)
        for kind in ("labels", "hazards"):
            p = safe_file(ROOT / entry[kind]["file"])
            if not p.is_relative_to((ROOT / "data/toolkit").resolve()):
                raise ValueError(f"Grid outside data/toolkit: {p}")
            grids.add(p)
    paths.update(grids)
    for p in sorted(paths):
        relative = p.relative_to(ROOT.resolve()).as_posix()
        destination = "input/" + relative
        print(f"{relative} -> {args.volume}:{destination}", flush=True)
        if args.execute:
            # The CLI's default is no overwrite; never pass --force.
            subprocess.run(["modal", "volume", "put", args.volume, str(p), destination], check=True)
    print(f"{'Uploaded' if args.execute else 'Dry run:'} {len(paths)} files, "
          f"{len(scenes)} scene SHA-256 checks, {len(grids)} manifest grids, "
          f"{sum(p.stat().st_size for p in paths)} bytes", flush=True)


if __name__ == "__main__":
    main()
