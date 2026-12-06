"""Private paired-scenario reruns; never write the shared data/hazards outputs."""

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/hazards"))
import hazcommon as common  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--hazard", choices=["river", "coast", "wildfire"], required=True)
    args = parser.parse_args()
    folder = args.out.resolve() / "simulations"
    folder.mkdir(parents=True, exist_ok=True)
    original_rel = common.rel
    common.out_dir = lambda city: folder
    common.rel = lambda path: original_rel(path) if Path(path).resolve().is_relative_to(ROOT) else str(Path(path).resolve())
    if args.hazard == "wildfire":
        import wildfire_spread

        sys.argv = ["wildfire_spread", "--city", "seattle"]
        wildfire_spread.main()
    else:
        import physical_flood

        command = ["physical_flood", "--city", "seattle", "--hazard", args.hazard]
        if args.hazard == "river":
            source = ROOT / "data/hazards/seattle/physical_river_calibration.json"
            shutil.copy2(source, folder / source.name)
            q = json.loads(source.read_text())["selected"]["peak_discharge_m3_s"]
            command += ["--q", str(q)]
        sys.argv = command
        physical_flood.main()


if __name__ == "__main__":
    main()
