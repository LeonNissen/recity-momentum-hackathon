"""Geographic crops and shared camera definitions, using the current canonical model."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "film"), str(ROOT / "tools/model3d")]
from crop_city import crop  # noqa: E402
from prep import Projector  # noqa: E402


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--hazards", default="river,coast,wildfire")
    p.add_argument("--no-crops", action="store_true", help="Prepare grids/cameras for full-model quality rendering")
    args = p.parse_args()
    out = args.out
    model = out / "model"
    plan = json.loads((model / "seattle-plan.json").read_text())
    producer = json.loads((model / "model-source.json").read_text())["producer_model_commit"]
    for relative, fingerprint in plan["sha256"].items():
        if digest(ROOT / relative) != fingerprint:
            raise ValueError(f"Stale model source: {relative}")
    project = Projector(32610, *plan["origin"])
    shots_path = out / "shots.json"
    shots = json.loads(shots_path.read_text()) if shots_path.exists() else {}
    (out / "grids").mkdir(exist_ok=True)
    cells = [dict(zip(plan["fields"], row)) for row in plan["cells"]]
    cell_lon, cell_lat = project.inverse(np.asarray([[c["x"], c["y"]] for c in cells]))
    for hazard in args.hazards.split(","):
        name = "wildfire_spread" if hazard == "wildfire" else "physical_" + hazard
        result = json.loads((out / "simulations" / f"{name}.json").read_text())
        current_plan = digest(ROOT / "data/rehousing/seattle-plan-compact_sponge.tif")
        if result["inputs"]["plan_sha256"] != current_plan:
            raise ValueError(f"Stale {hazard} scenario")
        data = dict(np.load(out / "simulations" / f"{name}.npz"))
        shape = data["elevation_m"].shape
        west, south, east, north = data["bounds"]
        r, c = np.indices((shape[0] + 1, shape[1] + 1))
        data["corners_xy"] = project(west + c * (east - west) / shape[1], north - r * (north - south) / shape[0])
        r, c = np.indices(shape)
        data["centres_xy"] = project(west + (c + .5) * (east - west) / shape[1], north - (r + .5) * (north - south) / shape[0])
        if hazard == "river":
            centre = [1812.398, -6474.187]
            start, end = 8, 72
        else:
            # Choose an actually occupied present-day cell that is emptied by
            # the plan and reached by this scenario. No invented failure site.
            options = []
            for cell, lon, lat in zip(cells, cell_lon, cell_lat):
                if cell["before"] < 10 or cell["after"] > .1 or cell["z"] > 180:
                    continue
                row = int((north - lat) / (north - south) * shape[0])
                col = int((lon - west) / (east - west) * shape[1])
                if not (0 <= row < shape[0] and 0 <= col < shape[1]):
                    continue
                reached = data["state"][:, row, col] >= 2 if hazard == "wildfire" else data["depth_m"][:, row, col] >= .2
                if not reached.any():
                    continue
                # Prefer a clear local cluster over the northern model edge.
                score = cell["before"]
                if abs(cell["y"]) > 11000:
                    score *= .1
                options.append((score, cell, int(np.flatnonzero(reached)[0])))
            if not options:
                raise ValueError(f"No source-backed occupied/emptied {hazard} site")
            _, cell, arrival = max(options, key=lambda v: v[0])
            centre = [cell["x"], cell["y"]]
            start, end = (max(0, arrival - 2), min(72, arrival + 5)) if hazard == "wildfire" else (0, 72)
        distance = np.square(data["centres_xy"] - centre).sum(2)
        data["crop_mask"] = distance < 1050 ** 2
        np.savez_compressed(out / "grids" / f"{hazard}.npz", **data)
        near = min(cells, key=lambda c: (c["x"] - centre[0]) ** 2 + (c["y"] - centre[1]) ** 2)
        ground = near["z"]
        # A low oblique, not a citywide map: both portrait panels see the same
        # local block and real terrain. Nearby building heights remain untouched.
        offset = [-310, -390, 85] if hazard != "wildfire" else [-350, -440, 125]
        eye = [centre[0] + offset[0], centre[1] + offset[1], ground + offset[2]]
        target = [*centre, ground + 7]
        shots[hazard] = dict(centre=centre, eye=eye, target=target, lens=36,
                             start_index=start, end_index=end, cell=near["id"],
                             source=str(out / "simulations" / f"{name}.npz"),
                             scenario_manifest=str(out / "simulations" / f"{name}.json"),
                             plan_sha256=current_plan,
                             model_plan_id=plan["planId"],
                             model_id=plan["modelId"], model_sources=plan["sha256"],
                             model_source_commit=producer,
                             preparation_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                             labels=["Today", "2080"], numbers_shown=[])
        if not args.no_crops:
            for source, suffix in [("seattle-2080.glb", "city"), ("seattle-today-delta.glb", "today")]:
                crop(model / source, out / "crops" / f"{hazard}-{suffix}.glb", centre, 1200)
        shots_path.write_text(json.dumps(shots, indent=2) + "\n")


if __name__ == "__main__":
    main()
