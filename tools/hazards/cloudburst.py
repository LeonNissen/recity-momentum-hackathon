"""A cloudburst over one district: where the water collects, with landlab OverlandFlow (#i26).

Data from the toolkit: elevation (Copernicus GLO-30 surface model) and water occurrence at 20 m,
population for the caption, the river flood zone for comparison. The rain is not toolkit data:
it is passed in with its source (`--rain-mm`, `--rain-hours`, `--rain-source`).

Model: shallow-water flow (de Almeida scheme) on the box, reprojected to 20 m UTM cells, uniform
rain, Manning's n 0.05, no drains, no infiltration, no river inflow, closed edges.
Optional --sponge-mode adds finite local storage and an infiltration sensitivity (#i119, sponge.py).

Check: water balance. Rain that fell must equal the water standing on the grid at the end (the edges
are closed), within a stated error. No exposure count comes from this run: it is a picture of where
water collects on the surface model.

Run:  uv run --with landlab python tools/hazards/cloudburst.py --city seattle --rain-mm 40 --rain-hours 1 --rain-source "..." [--log]
"""

from __future__ import annotations

import argparse
import json
import time

import numpy as np
from rasterio.warp import Resampling, calculate_default_transform, reproject

import hazcommon as common
from evacuation import BOX_HALF_KM, densest_box

CELL_M = 20.0
MANNING_N = 0.05  # assumption: one roughness for the whole box
SIM_HOURS = 2.0
FRAME_EVERY_S = 600
DEEP_M = 0.3


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--rain-mm", type=float, required=True, help="rain depth in mm over --rain-hours")
    parser.add_argument("--rain-hours", type=float, default=1.0)
    parser.add_argument("--rain-source", required=True, help="where the rain depth comes from, or 'assumption: ...'")
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--sponge-mode", choices=("control", "storage", "infiltration", "full"),
                        help="#i119 paired experiment, written separately as sponge_<mode>; assumptions in sponge.py")
    args = parser.parse_args()
    from landlab import RasterModelGrid
    from landlab.components import OverlandFlow

    city = common.city_config(args.city)
    folder = common.out_dir(city)
    grid = common.read_mosaic(city["grids_20m"])
    inside = common.inside_boundary(grid, city)
    people = np.where(inside, grid.zero("population"), 0.0)
    box = densest_box(people * np.where(inside, grid.zero("flood_river:in_zone"), 0.0), grid, BOX_HALF_KM)
    west, south, east, north = box
    inv = ~grid.transform
    c0, r0 = (int(round(v)) for v in inv * (west, north))
    c1, r1 = (int(round(v)) for v in inv * (east, south))
    window = (slice(r0, r1), slice(c0, c1))
    src_transform = grid.transform * grid.transform.translation(c0, r0)
    rows, cols = r1 - r0, c1 - c0
    transform, width, height = calculate_default_transform("EPSG:4326", city["utm"], cols, rows, west, south, east, north, resolution=CELL_M)

    def to_utm(array: np.ndarray, how: Resampling) -> np.ndarray:
        dst = np.full((height, width), np.nan, dtype="float64")
        reproject(array[window].astype("float64"), dst, src_transform=src_transform, src_crs="EPSG:4326",
                  dst_transform=transform, dst_crs=city["utm"], resampling=how, src_nodata=np.nan, dst_nodata=np.nan)
        return dst

    z = to_utm(grid["elevation"], Resampling.bilinear)
    z[~np.isfinite(z)] = np.nanmax(z)
    water = np.nan_to_num(to_utm(grid.zero("water_occurrence"), Resampling.nearest)) >= common.PERMANENT_WATER_PERCENT
    pop = np.nan_to_num(to_utm(people, Resampling.nearest))
    pop *= people[window].sum() / max(pop.sum(), 1)  # keep the box total; cells are approximate
    river_zone = np.nan_to_num(to_utm(grid.zero("flood_river:in_zone"), Resampling.nearest)) >= 0.5
    plan = common.read_plan(city)
    pop_plan = None
    if plan is not None:
        after = common.plan_on_fine(plan, grid, people)
        pop_plan = np.nan_to_num(to_utm(after, Resampling.nearest))
        pop_plan *= after[window].sum() / max(pop_plan.sum(), 1)

    mg = RasterModelGrid((height, width), xy_spacing=CELL_M)
    mg.add_field("topographic__elevation", np.flipud(z).ravel().copy(), at="node")
    mg.add_zeros("surface_water__depth", at="node")
    mg.set_closed_boundaries_at_grid_edges(True, True, True, True)
    intensity = args.rain_mm / 1000 / (args.rain_hours * 3600)
    flow = OverlandFlow(mg, steep_slopes=True, mannings_n=MANNING_N, rainfall_intensity=intensity)
    start_depth = float(mg.at_node["surface_water__depth"][mg.core_nodes].sum())
    output_name = "cloudburst" if args.sponge_mode is None else f"sponge_{args.sponge_mode}"
    retention = None
    if args.sponge_mode:
        import sponge

        if plan is None:
            raise ValueError("Sponge experiment requires the shown plan raster")
        coarse, ledger = sponge.prepare(city, plan)
        parts = {k: np.nan_to_num(to_utm(coarse.onto(grid, k), Resampling.nearest)) for k in coarse.bands}
        for array in parts.values():
            array[water] = 0.
            array[[0, -1], :] = 0.
            array[:, [0, -1]] = 0.
        capacity = np.flipud(parts["street"] + parts["court"] + parts["basin"]).ravel().copy()
        installed_m3 = float(capacity.sum()) * CELL_M**2
        if args.sponge_mode == "control":
            capacity[:] = 0.
        stored = capacity.copy() if args.sponge_mode == "full" else np.zeros_like(capacity)
        initial_storage_m3 = float(stored.sum()) * CELL_M**2
        rate_mm_h = sponge.ASSUMPTIONS["sensitivity_infiltration_mm_h"] if args.sponge_mode == "infiltration" else 0.
        rate = np.flipud(parts["infiltration_area"]).ravel().copy() * rate_mm_h / 1000 / 3600
        infiltrated_m3 = 0.
        for project in ledger["agent_park_connections"]:
            project["in_simulation_box"] = bool(west <= project["lon"] <= east and south <= project["lat"] <= north)
        ledger_path = folder / "sponge_cells.geojson"
        ledger_path.write_text(json.dumps(ledger, indent=1) + "\n")
        retention = {"mode": args.sponge_mode, "assumptions": sponge.ASSUMPTIONS,
                     "infiltration_mm_h_on_receiving_facilities": rate_mm_h,
                     "installed_in_box_m3": round(installed_m3, 2),
                     "active_capacity_m3": round(float(capacity.sum()) * CELL_M**2, 2),
                     "capacity_by_kind_in_box_m3": {k: round(float(parts[k].sum()) * CELL_M**2, 2) for k in ("street", "court", "basin")},
                     "initial_storage_m3": round(initial_storage_m3, 2), "cell_ledger": common.rel(ledger_path),
                     "shown_plan_sha256": ledger["shown_plan_sha256"],
                     "agent_park_connections": ledger["agent_park_connections"],
                     "note": "Finite local off-surface storage. Unlimited inlet rate within each treated cell; no remote routing or terrain excavation. Initially empty except full mode; zero infiltration except sensitivity. Facility water is separate from inhabited surface depth."}

    t0 = time.time()
    elapsed, steps, next_frame, rained_m, series, dt_min, dt_max = 0.0, 0, 0.0, 0.0, [], 1e9, 0.0
    depth = np.zeros((height, width))
    while elapsed < SIM_HOURS * 3600:
        raining = elapsed < args.rain_hours * 3600
        flow.rainfall_intensity = intensity if raining else 0.0
        dt = min(flow.calc_time_step(), 30.0, (args.rain_hours * 3600 - elapsed) if raining else 30.0)
        if retention is not None:
            dt = min(dt, SIM_HOURS * 3600 - elapsed)
        flow.run_one_step(dt=dt)
        if retention is not None:
            infiltrated_m3 += sponge.capture(mg.at_node["surface_water__depth"], stored, capacity, rate, dt) * CELL_M**2
        rained_m += flow.rainfall_intensity * dt
        elapsed += dt
        steps += 1
        dt_min, dt_max = min(dt_min, dt), max(dt_max, dt)
        if elapsed >= next_frame:
            depth = np.flipud(mg.at_node["surface_water__depth"].reshape(height, width))
            deep = (depth > DEEP_M) & ~water
            series.append({"minute": round(elapsed / 60), "km2_over_30cm": round(float(deep.sum()) * CELL_M**2 / 1e6, 3),
                           "residents_in_cells_over_30cm_model": round(float(pop[deep].sum())),
                           "p99_depth_m": round(float(np.percentile(depth[~water], 99)), 2)})
            if pop_plan is not None:
                series[-1]["residents_in_cells_over_30cm_plan"] = round(float(pop_plan[deep].sum()))
            if retention is not None:
                series[-1]["storage_used_m3"] = round(float(stored.sum()) * CELL_M**2, 2)
                series[-1]["infiltrated_m3"] = round(infiltrated_m3, 2)
            next_frame += FRAME_EVERY_S
    depth = np.flipud(mg.at_node["surface_water__depth"].reshape(height, width))
    core = mg.core_nodes
    stored_m3 = (float(mg.at_node["surface_water__depth"][core].sum()) - start_depth) * CELL_M**2
    rain_m3 = rained_m * len(core) * CELL_M**2
    deep = (depth > DEEP_M) & ~water
    if retention is not None:
        retention["final_storage_m3"] = round(float(stored.sum()) * CELL_M**2, 2)
        retention["additional_captured_m3"] = round(float(stored.sum()) * CELL_M**2 - initial_storage_m3 + infiltrated_m3, 2)
        retention["infiltrated_m3"] = round(infiltrated_m3, 2)
        balance_error = (stored_m3 + float(stored.sum()) * CELL_M**2 - initial_storage_m3 + infiltrated_m3) / rain_m3 - 1
        retention["balance_error"] = round(balance_error, 6)
        if abs(balance_error) > .005:
            raise ValueError(f"Water balance outside 0.5%: {balance_error}")
        np.savez_compressed(folder / f"{output_name}.npz", surface_depth_m=depth,
                            storage_depth_equivalent_m=np.flipud(stored.reshape(height, width)),
                            transform=np.asarray(tuple(transform)), crs=city["utm"], box=np.asarray(box))

    shown = np.where(water, 0.0, depth)
    design = None
    if pop_plan is not None:
        from rasterio.warp import transform as warp_points

        b = common.building_points(city)
        in_box = (b["lon"] >= west) & (b["lon"] <= east) & (b["lat"] >= south) & (b["lat"] <= north)
        x, y = warp_points("EPSG:4326", city["utm"], b["lon"][in_box].tolist(), b["lat"][in_box].tolist())
        col, row = ~transform * (np.asarray(x), np.asarray(y))
        col, row = np.clip(np.floor(col).astype(int), 0, width - 1), np.clip(np.floor(row).astype(int), 0, height - 1)
        hit = deep[row, col]
        kept = common.buildings_kept(plan, b["lon"][in_box], b["lat"][in_box])
        design = {
            "plan": city["plan"], "at_minute": series[-1]["minute"],
            "residents_in_box_today": round(float(pop.sum())), "residents_in_box_plan": round(float(pop_plan.sum())),
            "residents_in_cells_over_30cm_today": round(float(pop[deep].sum())),
            "residents_in_cells_over_30cm_plan": round(float(pop_plan[deep].sum())),
            "buildings_in_box": int(in_box.sum()),
            "buildings_in_cells_over_30cm_today": int(hit.sum()),
            "buildings_in_cells_over_30cm_plan": None if kept is None else round(float(kept[hit].sum())),
            "note": "The same water (the ground is not changed by the plan: no sponge measure is modelled here) over the "
                    "residents after the plan and over today's buildings that still stand after it. The plan moves homes "
                    "out of the five hazard zones, not out of hollows where rain ponds, so residents in the box can rise.",
        }
    common.depth_picture(
        folder / "img" / f"{output_name}.png", z, shown, [west, south, east, north],
        f"{city['name']}: {args.rain_mm:.0f} mm of rain in {args.rain_hours:g} h, water after {SIM_HOURS:g} h (landlab OverlandFlow). "
        f"River flood zone outlined in red. Model picture, no count", 1.5, outline=river_zone)
    common.overlay_png(folder / "img" / f"{output_name}_overlay.png", shown, 1.5)
    if retention is not None:
        design["note"] = "Same shown-plan residents, with the stated local storage measure on plan cells. Own model; not scored zone exposure."
        common.overlay_png(folder / "img" / f"{output_name}_storage.png", np.flipud(stored.reshape(height, width)), .15)

    result = {
        "city": city["key"], "hazard": "cloudburst (pluvial flood; not a toolkit hazard layer)",
        "kind": "own model (landlab OverlandFlow) on toolkit elevation",
        "inputs": {"export_grid_20m": city["grids_20m"], "files": grid.sources},
        "box": box, "overlay": f"img/{output_name}_overlay.png",
        "overlay_note": "the overlay is in UTM cells of the box; corners are the box, so it is off by a few metres when placed by its corners",
        "rain": {"mm": args.rain_mm, "hours": args.rain_hours, "source": args.rain_source},
        "grid": {"cells": int(height * width), "cell_m": CELL_M, "crs": city["utm"]},
        "timestep": {"rule": "adaptive (de Almeida stability), capped at 30 s", "min_s": round(dt_min, 2), "max_s": round(dt_max, 2), "steps": steps},
        "simulated_hours": SIM_HOURS, "wall_seconds": round(time.time() - t0, 1),
        "series": series, "design": design,
        "check": {
            "rain_m3": round(rain_m3), "water_on_the_grid_at_the_end_m3": round(stored_m3),
            "balance_error": round(stored_m3 / rain_m3 - 1, 4),
            "overlap_of_water_over_30cm_with_river_zone": common.iou(deep, river_zone & ~water),
            "note": "Closed edges, no drains: all rain must still be on the grid. The overlap with the river zone is low by "
                    "design: a cloudburst ponds in hollows of the surface, a river flood spreads from the channel.",
        },
        "assumptions": [
            "Uniform rain on every cell; no storm drains, no infiltration, no evaporation, no inflow from outside the box.",
            f"Manning's n {MANNING_N} everywhere.",
            "The elevation is a surface model: roofs and tree crowns act as walls and hollows between them fill. Depths in such pits are artefacts.",
        ],
        "use": "Picture for one scene: where water collects. No exposure count comes from it; the cells-over-30-cm series is shown to describe the run, not to score.",
    }
    if retention is not None:
        result["retention"] = retention
        result["check"]["balance_error"] = retention["balance_error"]
        result["check"]["note"] = "Rain = surface-water increase + storage increase + infiltration; closed edges. Storage initially full is subtracted from the balance."
        result["assumptions"][0] = "Uniform rain; no storm drains, evaporation or outside inflow. Local storage and optional infiltration as stated in retention."
        result["inputs"]["shown_plan"] = city["plan"]
        result["inputs"]["storage_plan"] = coarse.sources
        result["software"] = {"landlab": __import__("landlab").__version__, "numpy": np.__version__}
        if args.log:
            result["receipt_record"] = common.log_own(
                f"tools/hazards/cloudburst.py --sponge-mode {args.sponge_mode}; finite local storage from sponge.py; rain balance includes held storage and infiltration",
                grid.sources + plan.sources + coarse.sources,
                {f"{city['key']}.sim.{output_name}.residents_over_30cm_plan": (design["residents_in_cells_over_30cm_plan"], "residents"),
                 f"{city['key']}.sim.{output_name}.storage_used": (retention["final_storage_m3"], "m3"),
                 f"{city['key']}.sim.{output_name}.balance_error": (retention["balance_error"], "share")})
    if args.log and retention is None:
        result["receipt_record"] = common.log_own(
            "tools/hazards/cloudburst.py: landlab OverlandFlow on the elevation band of the box, uniform rain as given; "
            "water balance = water stored on core nodes divided by rain volume, minus 1", grid.sources,
            {f"{city['key']}.sim.cloudburst.balance_error": (result["check"]["balance_error"], "share"),
             f"{city['key']}.sim.cloudburst.km2_over_30cm": (series[-1]["km2_over_30cm"], "km2"),
             **({} if design is None else {
                 f"{city['key']}.sim.cloudburst.residents_over_30cm": (design["residents_in_cells_over_30cm_today"], "residents"),
                 f"{city['key']}.sim.cloudburst.plan.residents_over_30cm": (design["residents_in_cells_over_30cm_plan"], "residents"),
                 f"{city['key']}.sim.cloudburst.buildings_over_30cm": (design["buildings_in_cells_over_30cm_today"], "buildings"),
                 f"{city['key']}.sim.cloudburst.plan.buildings_over_30cm": (design["buildings_in_cells_over_30cm_plan"], "buildings")})})
    path = common.write_result(city, output_name, result)
    print(json.dumps({k: result[k] for k in ("rain", "grid", "timestep", "wall_seconds", "check")}))
    print(series[-1])
    if retention is not None:
        print(json.dumps(retention))
    print("wrote", common.rel(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
