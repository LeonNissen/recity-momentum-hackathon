"""Prepare a paired view of the shipped Pigeon Point physical runout arrays."""

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "film"), str(Path(__file__).parent)]
from crop_city import crop  # noqa: E402
from views import digest  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--no-crops", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((args.source / "landslide_runout.json").read_text())
    current = digest(ROOT / manifest["inputs"]["plan"])
    assert current == manifest["inputs"]["plan_sha256"]
    source = args.source / manifest["state_stack"]["file"]
    delivery = json.loads((args.source / "delivery.json").read_text())
    assert digest(source) == delivery["state_stacks"][source.name]
    assert digest(args.source / "landslide_runout.json") == delivery["manifest_sha256"]
    a = dict(np.load(source))
    plan = json.loads((args.out / "model/seattle-plan.json").read_text())
    producer = json.loads((args.out / "model/model-source.json").read_text())["producer_model_commit"]
    xy = np.stack([a["easting_m"] - plan["originUTM"][0], a["northing_m"] - plan["originUTM"][1]], axis=2)
    weight = a["release_m"]
    centre = (xy * weight[..., None]).sum((0, 1)) / weight.sum()
    z = float((a["elevation_m"] * weight).sum() / weight.sum())
    a["centres_xy"] = xy
    a["minutes"] = a["seconds"] / 60
    np.savez_compressed(args.out / "grids/landslide.npz", **a)
    shutil.copy2(source, args.out / "simulations/landslide_runout.npz")
    shutil.copy2(args.source / "landslide_runout.json", args.out / "simulations/landslide_runout.json")
    shutil.copy2(args.source / "delivery.json", args.out / "simulations/landslide-producer-delivery.json")
    # Look from low ground back toward the real slope, including the runout toe.
    eye = [centre[0] + 220, centre[1] - 170, z + 35]
    target = [centre[0] + 35, centre[1] + 15, z - 8]
    shots = json.loads((args.out / "shots.json").read_text())
    shots["landslide"] = dict(centre=centre.tolist(), eye=eye, target=target, lens=40,
                               start_index=0, end_index=20, cell=manifest["selected_site"],
                               source=str(args.out / "simulations/landslide_runout.npz"),
                               source_sha256=digest(source), scenario_manifest=str(args.out / "simulations/landslide_runout.json"),
                               plan_sha256=current, model_plan_id=plan["planId"], model_id=plan["modelId"],
                               model_source_commit=producer,
                               labels=["Today", "2080"], numbers_shown=[],
                               assumption=manifest["label"])
    if not args.no_crops:
        for filename, suffix in [("seattle-2080.glb", "city"), ("seattle-today-delta.glb", "today")]:
            crop(args.out / "model" / filename, args.out / "crops" / f"landslide-{suffix}.glb", centre.tolist(), 800)
    (args.out / "shots.json").write_text(json.dumps(shots, indent=2) + "\n")


if __name__ == "__main__":
    main()
