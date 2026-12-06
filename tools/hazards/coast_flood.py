"""Coastal flood as rising water: a bathtub model on the toolkit's elevation, ending on the toolkit's zone (#i26).

Data: the toolkit's elevation (Copernicus GLO-30, a surface model), water occurrence, population and
its own coastal flood zone (`flood_coast`), and from check_city the level that zone is built on:
sea-level rise by 2100 plus the 1-in-1000-year storm tide.

Model (ours): the sea is the permanent water lying below 1 m that forms the largest connected body.
At each level a cell is flooded when it lies below the level and is connected to the sea; depth is
level minus elevation. The toolkit's zone also lowers the level by 0.5 m per km inland; ours does not.

Check: overlap (intersection over union) of our flooded land with the toolkit's zone at every level.
Residents per level are sums of the toolkit's population band over our mask: model output, not the
scored count. The scored count stays check_city's.

Run:  uv run python tools/hazards/coast_flood.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import json

import numpy as np
from scipy import ndimage

import hazcommon as common

SEA_MAX_ELEVATION_M = 1.0  # assumption: permanent water below this is sea, not a lake
EIGHT = np.ones((3, 3), dtype=bool)


def sea_mask(elevation: np.ndarray, permanent_water: np.ndarray) -> np.ndarray:
    """The largest connected body of permanent water lying below SEA_MAX_ELEVATION_M."""
    low_water = permanent_water & (np.nan_to_num(elevation, nan=9999.0) < SEA_MAX_ELEVATION_M)
    labels, count = ndimage.label(low_water, structure=EIGHT)
    if count == 0:
        return np.zeros_like(low_water)
    sizes = ndimage.sum(low_water, labels, index=np.arange(1, count + 1))
    return labels == (int(np.argmax(sizes)) + 1)


def bathtub(elevation: np.ndarray, sea: np.ndarray, level_m: float) -> np.ndarray:
    """Depth of water on land at a still sea level: below the level and connected to the sea."""
    below = (np.nan_to_num(elevation, nan=9999.0) < level_m) | sea
    labels, _ = ndimage.label(below, structure=EIGHT)
    connected = np.isin(labels, np.unique(labels[sea])) & (labels > 0)
    return np.where(connected & ~sea, level_m - np.nan_to_num(elevation), 0.0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    coastal = common.check_city(city)["coastal"]
    rise, tide, top = coastal["sea_level_m"], coastal["storm_tide_m"], coastal["level_m"]
    levels = sorted({0.0, 0.5, round(rise, 3), 1.5, 2.0, 2.5, 3.0, round(top, 3)})

    grid = common.read_mosaic(city["grids_20m"])
    inside = common.inside_boundary(grid, city)
    residents = np.where(inside, grid.zero("population"), 0.0)
    km2 = np.where(inside, grid.cell_km2(), 0.0)
    permanent = grid.zero("water_occurrence") >= common.PERMANENT_WATER_PERCENT
    sea = sea_mask(grid["elevation"], permanent)
    toolkit_zone = (grid.zero("flood_coast") >= 0.5) & ~permanent & inside
    folder = common.out_dir(city)

    plan = common.read_plan(city)
    after = common.plan_on_fine(plan, grid, residents) if plan is not None else None
    buildings = common.building_points(city)
    kept = common.buildings_kept(plan, buildings["lon"], buildings["lat"])
    steps, design_steps = [], []
    for level in levels:
        depth = np.where(inside & ~permanent, bathtub(grid["elevation"], sea, level), 0.0)
        wet = depth > 0
        name = f"coast_{int(round(level * 100)):03d}cm"
        common.overlay_png(folder / "img" / f"{name}.png", depth, 3.0)
        steps.append({
            "level_m": level, "overlay": f"img/{name}.png",
            "is": "sea-level rise by 2100" if level == round(rise, 3) else
                  "sea-level rise by 2100 plus 1-in-1000-year storm tide (the toolkit's worst case)" if level == round(top, 3) else "in between",
            "wet_km2": round(float(km2[wet].sum()), 2),
            "residents_in_water_model": round(float(residents[wet].sum())),
            "overlap_with_toolkit_zone": common.iou(wet, toolkit_zone),
        })
        in_water = np.nan_to_num(common.Grid({"x": depth}, grid.transform, []).sample("x", buildings["lon"], buildings["lat"])) > 0
        steps[-1]["buildings_in_water_model"] = int(in_water.sum())
        if after is not None:
            design_steps.append({"level_m": level, "residents_in_water_today": steps[-1]["residents_in_water_model"],
                                 "residents_in_water_plan": round(float(after[wet].sum())),
                                 "buildings_in_water_today": int(in_water.sum()),
                                 "buildings_in_water_plan": None if kept is None else round(float(kept[in_water].sum()))})
    last_depth = depth

    official = common.zone_residents(city, "flood_coast")
    best = max(steps, key=lambda s: s["overlap_with_toolkit_zone"])
    check = {
        "check_city_residents_in_zone": round(official, 1),
        "toolkit_zone_km2_on_land": round(float(km2[toolkit_zone].sum()), 2),
        "toolkit_zone_residents_20m": round(float(residents[toolkit_zone].sum())),
        "overlap_at_top_level": steps[-1]["overlap_with_toolkit_zone"],
        "best_overlap": {"level_m": best["level_m"], "overlap": best["overlap_with_toolkit_zone"]},
        "note": "Our still-water level floods more than the toolkit's zone, which falls 0.5 m per km inland; "
                "the last frame shown should be the toolkit's own zone, not ours.",
    }
    common.depth_picture(
        folder / "img" / "coast_flood_top.png", grid["elevation"], last_depth, grid.bounds,
        f"{city['name']}: bathtub at +{top} m (blue), toolkit coastal zone outlined in red. Overlap {steps[-1]['overlap_with_toolkit_zone']}",
        3.0, outline=toolkit_zone)

    result = {
        "city": city["key"], "hazard": "flood_coast", "kind": "own model (bathtub) on toolkit elevation, checked against the toolkit's zone",
        "inputs": {"export_grid_20m": city["grids_20m"], "check_city": city["check_city"], "files": grid.sources,
                   "sea_level_2100_m": rise, "storm_tide_rp1000_m": tide, "level_m": top},
        "bounds": grid.bounds, "cell_m": 20, "source_grain_m": 30, "timestep": "none: one still water level per step",
        "steps": steps, "check": check,
        "assumptions": [
            f"The sea is the largest connected body of permanent water (water in 75% of months or more) below {SEA_MAX_ELEVATION_M} m.",
            "Still water: no waves, no flow, no drainage, no defences, no fall of the level inland.",
            "The steps between 0 m and the top level are ours; the toolkit gives the two parts of the top level only.",
            "Elevation is a surface model on EGM2008: buildings and trees stand in the water's way, and 0 m is not local mean sea level.",
        ],
        "design": None if after is None else {
            "plan": city["plan"], "steps": design_steps,
            "note": "The same bathtub masks over the residents after the plan (our own model, spread from 100 m to 20 m cells "
                    "by plan/today) and over today's buildings that still stand after it (our rule, see river_flood.json). "
                    "The plan bars new homes from the toolkit's coastal zone and 100 m around it; the bathtub floods more "
                    "than that zone, so residents can remain in its water.",
        },
        "use": "Picture of water rising. No exposure count comes from it: the counted residents are check_city's.",
    }
    if args.log:
        numbers = {f"{city['key']}.sim.coast.overlap_at_top_level": (steps[-1]["overlap_with_toolkit_zone"], "share"),
                   f"{city['key']}.sim.coast.best_overlap": (best["overlap_with_toolkit_zone"], "share"),
                   f"{city['key']}.sim.coast.best_overlap_level_m": (best["level_m"], "m")}
        for row in design_steps:
            tag = f"{city['key']}.sim.coast.level{int(round(row['level_m'] * 100)):03d}cm"
            numbers[f"{tag}.residents_in_water"] = (row["residents_in_water_today"], "residents")
            numbers[f"{tag}.buildings_in_water"] = (row["buildings_in_water_today"], "buildings")
            numbers[f"{tag}.plan.residents_in_water"] = (row["residents_in_water_plan"], "residents")
            if row["buildings_in_water_plan"] is not None:
                numbers[f"{tag}.plan.buildings_in_water"] = (row["buildings_in_water_plan"], "buildings")
        result["receipt_record"] = common.log_own(
            "tools/hazards/coast_flood.py: bathtub flood on the elevation band (below the level and 8-connected to the "
            "sea), intersection over union of its land mask with the flood_coast band at 0.5 or more, inside the boundary; "
            "per level the population band and the building centres under that mask, today and after the plan raster "
            "named in tools/hazards/cities.json", grid.sources + (plan.sources if plan else []), numbers)
    path = common.write_result(city, "coast_flood", result)
    for step in steps:
        print(f"+{step['level_m']:5.3f} m  {step['wet_km2']:6.2f} km2  {step['residents_in_water_model']:6,} residents (model)  "
              f"overlap {step['overlap_with_toolkit_zone']}")
    print("check", json.dumps(check))
    print("wrote", common.rel(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
