"""Copy the exact current Rain Grove route and crop original current-city triangles."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "film"), str(ROOT / "tools")]
from crop_city import crop  # noqa: E402
from model3d.future_grove import DECK, loop  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--route-only", action="store_true")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if not args.route_only:
        crop(args.source, args.out / "rain-grove.glb", (1200, -2700), 650)
    (args.out / "rain-grove-route.json").write_text(json.dumps({
        "deck_z": DECK, "path": loop().tolist(),
        "route_source": "tools/model3d/future_grove.py",
        "route_source_sha256": hashlib.sha256((ROOT / "tools/model3d/future_grove.py").read_bytes()).hexdigest(),
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
