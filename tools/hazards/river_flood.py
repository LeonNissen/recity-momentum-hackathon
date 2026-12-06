"""River flood in three steps, from the toolkit's own depth maps (#i26).

Data: the toolkit's river flood depth for 1-in-10, 1-in-100 and 1-in-500 years (JRC, 90 m source,
exported at 20 m), its `flood_river:in_zone` band, the population band and the building footprints.
Nothing is modelled by us: each step IS a toolkit map. Ours are only the sums over it.

Per step: wet area, residents in water by depth class, buildings in water. Per building: the depth at
its centre for each return period. Check: residents in the 500-year zone against check_city.

Assumptions, labelled in the output: the order of the three maps as "time" (the toolkit has no
time axis), any interpolation a viewer draws between them, and the depth classes.

Run:  uv run python tools/hazards/river_flood.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import json

import numpy as np

import hazcommon as common

STEPS = [("rp10", "flood_river_rp10", 10), ("rp100", "flood_river_rp100", 100), ("rp500", "flood_river", 500)]
DEPTH_CLASSES_M = [(0.0, 0.5), (0.5, 1.5), (1.5, float("inf"))]  # assumption: ankle to knee, to chest, above
PICTURE_MAX_M = 4.0


def wet_depth(depth: np.ndarray, permanent_water: np.ndarray) -> np.ndarray:
    """Depth where the toolkit's zone rule holds: depth over 0 and not permanent water. 0 elsewhere."""
    return np.where((np.nan_to_num(depth) > 0) & ~permanent_water, np.nan_to_num(depth), 0.0)


def step_numbers(depth: np.ndarray, residents: np.ndarray, km2: np.ndarray) -> dict:
    wet = depth > 0
    classes = []
    for low, high in DEPTH_CLASSES_M:
        mask = (depth > low) & (depth <= high)
        classes.append({"from_m": low, "to_m": None if high == float("inf") else high,
                        "residents": round(float(residents[mask].sum())), "km2": round(float(km2[mask].sum()), 2)})
    return {
        "wet_km2": round(float(km2[wet].sum()), 2),
        "residents_in_water": round(float(residents[wet].sum())),
        "max_depth_m": round(float(depth.max()), 2),
        "median_depth_m": round(float(np.median(depth[wet])), 2) if wet.any() else 0.0,
        "by_depth": classes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--log", action="store_true", help="log the headline numbers as own-data numbers")
    args = parser.parse_args()
    city = common.city_config(args.city)
    grid = common.read_mosaic(city["grids_20m"])
    inside = common.inside_boundary(grid, city)
    residents = np.where(inside, grid.zero("population"), 0.0)
    km2 = np.where(inside, grid.cell_km2(), 0.0)
    permanent = grid.zero("water_occurrence") >= common.PERMANENT_WATER_PERCENT
    folder = common.out_dir(city)

    steps, depths = [], {}
    for key, band, years in STEPS:
        depth = np.where(inside, wet_depth(grid[band], permanent), 0.0)
        depths[key] = depth
        common.overlay_png(folder / "img" / f"river_{key}.png", depth, PICTURE_MAX_M)
        steps.append({"key": key, "return_period_years": years, "toolkit_layer": band,
                      "overlay": f"img/river_{key}.png", **step_numbers(depth, residents, km2)})

    buildings = common.building_points(city)
    per_building = {key: np.nan_to_num(_sample(grid, depths[key], buildings)) for key, _, _ in STEPS}
    for step in steps:
        step["buildings_in_water"] = int((per_building[step["key"]] > 0).sum())

    # Today against the plan: the same masks over the residents after the re-housing plan.
    plan = common.read_plan(city)
    design = None
    if plan is not None:
        after = common.plan_on_fine(plan, grid, residents)
        coarse_zone = common.read_grid(city["grid_100m_hazards"]).zero("flood_river:in_zone")
        kept = common.buildings_kept(plan, buildings["lon"], buildings["lat"])
        design = {
            "plan": city["plan"], "residents_plan_total_20m": round(float(after.sum())),
            "steps": [{"key": key, "residents_in_water_today": step["residents_in_water"],
                       "residents_in_water_plan": round(float(after[depths[key] > 0].sum())),
                       "buildings_in_water_today": step["buildings_in_water"],
                       "buildings_in_water_plan": None if kept is None else round(float(kept[per_building[key] > 0].sum()))}
                      for (key, _, _), step in zip(STEPS, steps)],
            "zone_residents_plan_100m": round(float((plan.zero("population_plan") * coarse_zone).sum())),
            "note": "The plan is our own model on the 100 m grid (the file named in `plan`); on 20 m cells it is spread by "
                    "plan/today per 100 m cell. The 100 m zone number is the one comparable to check_city. "
                    "buildings_in_water_plan: today's buildings that still stand after the plan (a cell that loses a share "
                    "of its residents loses the same share of its buildings; cells without residents and historic "
                    "districts keep all), our rule; new buildings are not placed and not counted.",
        }

    # Check against the number the judges re-run.
    official = common.zone_residents(city, "flood_river")
    zone20 = float((residents * grid.zero("flood_river:in_zone")).sum())
    coarse = common.read_grid(city["grid_100m_hazards"])
    zone100 = float((coarse.zero("population") * coarse.zero("flood_river:in_zone")).sum())
    check = {
        "check_city_residents_in_zone": round(official, 1),
        "sum_100m_population_x_in_zone": round(zone100, 1),
        "sum_20m_population_x_in_zone": round(zone20, 1),
        "step_rp500_residents_in_water": steps[-1]["residents_in_water"],
        "deviation_20m_from_check_city": round(zone20 / official - 1, 4),
        "deviation_rp500_step_from_check_city": round(steps[-1]["residents_in_water"] / official - 1, 4),
        "note": "The 100 m sum is the toolkit's own counting rule. The 20 m sums cut the boundary by the nearest 100 m "
                "cell and the people band is the same 100 m source spread over 20 m cells, so they differ slightly.",
    }

    wet500 = per_building["rp500"] > 0
    building_rows = [
        {"id": str(buildings["id"][i]), "lon": round(float(buildings["lon"][i]), 6), "lat": round(float(buildings["lat"][i]), 6),
         **{f"depth_{key}_m": round(float(per_building[key][i]), 2) for key, _, _ in STEPS}}
        for i in np.flatnonzero(wet500)
    ]
    (folder / "river_flood_buildings.json").write_text(json.dumps(building_rows, separators=(",", ":")) + "\n")

    common.depth_picture(
        folder / "img" / "river_flood_rp500.png", grid["elevation"], depths["rp500"], grid.bounds,
        f"{city['name']}: toolkit river depth, 1 in 500 years\n{steps[-1]['residents_in_water']:,} residents in water "
        f"(check_city: {official:,.0f} in the zone)", PICTURE_MAX_M)

    result = {
        "city": city["key"], "hazard": "flood_river", "kind": "toolkit maps in sequence, no model of ours",
        "inputs": {"export_grid_20m": city["grids_20m"], "boundary_grid_100m": city["grid_100m_hazards"],
                   "check_city": city["check_city"], "buildings": city["buildings"], "files": grid.sources},
        "bounds": grid.bounds, "cell_m": 20, "source_grain_m": 90,
        "steps": steps, "check": check,
        "buildings": {"total": int(len(buildings["id"])), "file": "river_flood_buildings.json", "rows": len(building_rows),
                      "note": "depth at the building's centre; the depth map's source cells are 90 m, so a building "
                              "takes the depth of its cell, not of its plot"},
        "assumptions": [
            "The three return periods shown one after the other are not a time series: the toolkit gives no hydrograph.",
            "A viewer that fades between the steps interpolates; the in-between frames are not data.",
            "Depth classes 0 to 0.5 m, 0.5 to 1.5 m and above are ours.",
        ],
        "limits": [
            "JRC GloFAS: catchments under 500 km2 are not modelled, defences are not modelled, depths over 10 m are suspect.",
            "Zone rule (toolkit): depth over 0 and water in fewer than 75% of months.",
        ],
        "design": design,
    }
    if args.log:
        numbers = {}
        for step in steps:
            numbers[f"{city['key']}.sim.river.{step['key']}.residents_in_water"] = (step["residents_in_water"], "residents")
            numbers[f"{city['key']}.sim.river.{step['key']}.wet_km2"] = (step["wet_km2"], "km2")
            numbers[f"{city['key']}.sim.river.{step['key']}.buildings_in_water"] = (step["buildings_in_water"], "buildings")
        for row in (design or {}).get("steps", []):
            numbers[f"{city['key']}.sim.river.{row['key']}.plan.residents_in_water"] = (row["residents_in_water_plan"], "residents")
            if row["buildings_in_water_plan"] is not None:
                numbers[f"{city['key']}.sim.river.{row['key']}.plan.buildings_in_water"] = (row["buildings_in_water_plan"], "buildings")
        result["receipt_record"] = common.log_own(
            "tools/hazards/river_flood.py: sum of the population band over 20 m cells inside the boundary where the "
            "toolkit's river depth for the return period is over 0 and water occurrence is under 75%; wet area and "
            "buildings (depth at the centre) by the same mask; plan.*: the same masks over the residents and the "
            "standing buildings of the plan raster named in tools/hazards/cities.json", grid.sources + (plan.sources if plan else []), numbers)
    path = common.write_result(city, "river_flood", result)
    for step in steps:
        print(f"{step['key']:6} {step['wet_km2']:6.2f} km2  {step['residents_in_water']:7,} residents  "
              f"{step['buildings_in_water']:6,} buildings  max {step['max_depth_m']} m")
    print("check", json.dumps(check))
    print("design", json.dumps(design))
    print("wrote", common.rel(path))
    return 0


def _sample(grid: common.Grid, array: np.ndarray, points: dict) -> np.ndarray:
    return common.Grid({"x": array}, grid.transform, []).sample("x", points["lon"], points["lat"])


if __name__ == "__main__":
    raise SystemExit(main())
