"""Crop the current real city export and copy Rain Grove's actual walk coordinates."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "film"), str(ROOT / "tools")]
from crop_city import crop  # noqa: E402
from model3d.future_grove import DECK, TREES, loop  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--source-commit", help="Commit used for a shared read-only export")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    crop(a.source, a.out / "rain-grove.glb", (1200, -2700), 680)
    sources = ["tools/model3d/future_grove.py", "tools/model3d/future_trees.py", "film/morning_scene.py"]
    receipt = {
        "source_commit": a.source_commit
        or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "scene_script_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_files": {s: hashlib.sha256((ROOT / s).read_bytes()).hexdigest() for s in sources},
        "path": loop().tolist(),
        "deck_z": DECK,
        "collectors": TREES,
        "geometry": "Unmodified original model triangles, materials, images and tree cards",
        "animation": "v3 Kenney Mini Characters child figures and original downloaded walk action",
        "caveat": "Illustrative children on the conceptual Rain Grove skywalk; no safe-refuge, access or school-route claim",
    }
    (a.out / "route.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
