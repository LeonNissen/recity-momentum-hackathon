"""The shown plan of a city as a raster the hazard simulations read (#i110).

The simulations compare today against "the plan". The plan the README, the twin and the film show is the plan
of one style of tools/designer.py (styles.json rules, the city's own settings, historic districts held), not the
bare solver plan of tools/rehousing.py --write. This script solves that style once more with the same code path
(designer.run) and writes it on the city's 100 m grid:

  population_today   residents per cell today (toolkit population band)
  population_plan    residents per cell after the plan (our own model)
  change             plan minus today
  buildings_kept     share of the cell's buildings of today that stand after the plan: the share of its residents
                     that stay, 1 where nobody lives today and 1 in a historic district (the rule of
                     tools/buildings_after.py; our own rule, the toolkit counts no buildings)

Run:  uv run python tools/hazards/shown_plan.py --city seattle --style compact_sponge
Then point `plan` in tools/hazards/cities.json at the file.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import buildings_after  # noqa: E402
import designer  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--style", required=True)
    args = parser.parse_args()
    cards, _, _, city, _ = designer.run(args.city, ROOT, [args.style])
    card, inputs = cards[1], city["inputs"]
    today, plan, held = inputs["today"], card["_plan"], inputs.get("_held")
    kept = buildings_after.kept_share(today, plan)
    if held is not None:
        kept = np.where(held, 1.0, kept)

    path = ROOT / "data" / "rehousing" / f"{args.city}-plan-{args.style}.tif"
    profile = dict(inputs["profile"], count=4, dtype="float32", nodata=np.nan, compress="deflate", predictor=3)
    with rasterio.open(path, "w", **profile) as dst:
        for band, (name, flat) in enumerate([("population_today", today), ("population_plan", plan),
                                             ("change", plan - today), ("buildings_kept", kept)], start=1):
            full = np.full(inputs["shape"], np.nan, dtype="float32")
            full[inputs["inside"]] = flat
            dst.write(full, band)
            dst.set_band_description(band, name)
    print(json.dumps({
        "wrote": str(path.relative_to(ROOT)), "style": args.style,
        "residents_today": round(float(today.sum())), "residents_plan": round(float(plan.sum())),
        "residents_moving": round(float(np.maximum(0.0, today - plan).sum())),
        "cells_held": int(held.sum()) if held is not None else 0,
        "residents_in_zone_plan": {h: round(float(s @ plan)) for h, s in inputs["shares"].items()},
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
