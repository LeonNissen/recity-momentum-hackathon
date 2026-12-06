"""Separate Seattle residual-exposure experiments (#i120); never write the shown plan.

Run: uv run python tools/residual_exposure.py
Saved raster baseline, unchanged designer capacity/heritage rules, existing rehousing solver.
No server calls. Outputs only data/residual-exposure/seattle/ and a new own-data receipt.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

import calllog
import citybench
import designer
import energy
import heritage
import rehousing

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/hazards"))
import coast_flood  # noqa: E402
import hazcommon as common  # noqa: E402
import river_flood  # noqa: E402

FOLDER = ROOT / "data/residual-exposure/seattle"

# Deliberately broad, labelled connectivity sensitivity across the Chittenden Locks.
# It represents a closed connection, not surveyed wall geometry or a defence design.
LOCK_BARRIER = (-122.399, 47.662, -122.396, 47.670)


def lock_sensitivity(fine, sea, inside, permanent, level, after):
    west, south, east, north = LOCK_BARRIER
    r, c = np.indices(fine.shape)
    lon, lat = fine.transform * (c + .5, r + .5)
    barrier = (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)
    elevation = np.where(barrier, 9999., fine["elevation"])
    uncut = coast_flood.bathtub(fine["elevation"], sea, level)
    # Do not seed the barrier as sea: a sensitivity must actually close the connection.
    depth = np.where(inside & ~permanent, coast_flood.bathtub(elevation, sea & ~barrier, level), 0.)
    probes = []
    for name, x, y in (("Puget Sound", -122.42, 47.6), ("Lake Union", -122.335, 47.64),
                       ("Lake Washington", -122.26, 47.62), ("Ship canal east of locks", -122.394, 47.666)):
        grid = common.Grid({"elevation": fine["elevation"], "water_occurrence": fine["water_occurrence"],
                            "coastal_zone": fine["flood_coast"], "depth_before_cut": uncut,
                            "connected_after_cut": depth}, fine.transform, [])
        probes.append({"name": name, "lon": x, "lat": y, **{
            k: float(grid.sample(k, np.array([x]), np.array([y]))[0]) for k in grid.bands}})
    return {"kind": "connectivity diagnostic, not validated hydraulics", "barrier_bbox": list(LOCK_BARRIER),
            "barrier_cells": int(barrier.sum()), "water_residents_after_cut": float(after[depth > 0].sum()),
            "probes": probes}


def aggregate(ids, mask, weights, size):
    ok = mask & np.isfinite(ids) & (ids >= 0)
    return np.bincount(ids[ok].astype(int), weights=weights[ok], minlength=size)


def expand(inputs, values):
    out = np.full(inputs["shape"], np.nan)
    out[inputs["inside"]] = values
    return out


def buffer_cells(inputs, mask):
    full = np.zeros(inputs["shape"], bool)
    full[inputs["inside"]] = mask
    return ndimage.binary_dilation(full, structure=np.ones((3, 3), bool))[inputs["inside"]]


def capacities(inputs, style, shared, additional=None, existing=None):
    settings = designer.plan_settings(style, shared, inputs)
    barred = np.logical_or.reduce([inputs["shares"][h] > citybench.TOUCHED for h in settings["receive_outside"]])
    barred |= inputs["to_settled_m"] > settings["edge_m"]
    if settings["also_barred"] is not None:
        barred |= settings["also_barred"]
    barred |= inputs["_held"]
    if additional is not None:
        barred |= additional
    existing = inputs["today"] if existing is None else existing
    return np.maximum(existing, np.where(barred, 0., style["cap"] * inputs["homes_ha"] * (1 - style["green_reserve"])))


def clear_with_solver(baseline, clear, upper, near_rail, blocks=None, xy=None, built=None, held=None):
    """A binary target and zero tolerance empty target cells when feasible.

    The caller bars arrivals from every scored zone and fine-water cell. With no new
    exposure possible, a single clearance objective isolates the requested intervention.
    Stage 2 minimises extra movers, stage 3 shortens those moves with no tolerance loss.
    """
    solved = rehousing.solve_full(
        baseline, {"clearance": clear.astype(float)}, np.maximum(baseline, upper), tolerance=0.,
        built=built, keep={"rail": near_rail}, blocks=blocks, block_xy_km=xy, held=held)
    if solved["plan"][clear].sum() > .01:
        raise ValueError("Clearance infeasible under retained capacity/rail rules")
    return solved


def split_residual(shares, plan, held):
    out = {}
    for h, s in shares.items():
        touched = (s > 0) & (plan > 1e-6)
        partial = touched & (s < .999)
        out[h] = {"residents_in_zone": float(s @ plan), "inhabited_cells_touching": int(touched.sum()),
                  "residents_in_touched_cells": float(plan[touched].sum()),
                  "exposure_partial_cells": float((s * plan)[partial].sum()),
                  "exposure_full_cells": float((s * plan)[touched & ~partial].sum()),
                  "exposure_heritage": float((s * plan)[held].sum()),
                  "min_share": float(s[touched].min()) if touched.any() else None,
                  "max_share": float(s[touched].max()) if touched.any() else None}
    return out


def measure(inputs, population, baseline, style, shared, floor_m2, fine, fine_people, wet_masks):
    grid = common.Grid({"population_today": expand(inputs, inputs["today"]),
                        "population_plan": expand(inputs, population)}, inputs["profile"]["transform"], [])
    after = common.plan_on_fine(grid, fine, fine_people)
    grown = population > inputs["today"] + .5
    floors = designer.floors_needed(population, inputs["homes_ha"], style, shared, floor_m2)
    built = designer.built_of_plan(inputs, population, style, shared)
    return {"residents_city": float(population.sum()),
            "moved_from_today": float(np.maximum(inputs["today"] - population, 0).sum()),
            "extra_moved_from_shown": float(np.maximum(baseline - population, 0).sum()),
            "receiving_ground_ha": float((inputs["homes_ha"][grown] * (1 - style["green_reserve"])).sum()),
            "receiving_cells": int(grown.sum()), "receiving_floors_median": float(np.median(floors[grown])),
            "receiving_floors_max": float(floors[grown].max()),
            "receiving_cells_above_eight_floors": int((floors[grown] > style["max_floors"]).sum()),
            "built_footprint_ha": float(built.sum() / 10000),
            "residents_in_zones": {h: float(s @ population) for h, s in inputs["shares"].items()},
            "built_m2_in_zones": {h: float(s @ built) for h, s in inputs["shares"].items()},
            "fine_water_residents": {h: float(after[m].sum()) for h, m in wet_masks.items()},
            "near_rail_residents": float(population[inputs["near_rail"]].sum())}


def write_csv(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_map(inputs, fine, depth, cells):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 12), layout="constrained")
    west, south, east, north = fine.bounds
    ax.imshow(np.where(depth > 0, depth, np.nan), extent=(west, east, south, north), cmap="Blues", vmin=0, vmax=4)
    rows, cols = np.nonzero(inputs["inside"])
    lon, lat = inputs["profile"]["transform"] * (cols + .5, rows + .5)
    zone = inputs["shares"]["flood_coast"] > 0
    ax.scatter(lon[zone], lat[zone], s=1, c="#d95f02", alpha=.2, label="Toolkit coastal-zone cells")
    ax.scatter([c["lon"] for c in cells], [c["lat"] for c in cells],
               s=[8 + 2 * c["coast_water_residents"] for c in cells], facecolors="none", edgecolors="#a00030",
               linewidths=1, label="Residual residents (circle area scales with exposure)")
    for d in sorted({c["district"] for c in cells}):
        cc = [c for c in cells if c["district"] == d]
        ax.text(np.mean([c["lon"] for c in cc]), np.mean([c["lat"] for c in cc]), str(d), fontsize=8,
                bbox={"facecolor": "white", "alpha": .8, "edgecolor": "none", "pad": 1})
    ax.set(xlabel="Longitude", ylabel="Latitude", title="Seattle residual coastal exposure at +3.517 m\nBlue: bathtub water · labels: solver district IDs")
    ax.set_aspect(1 / np.cos(np.radians(47.6)))
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(FOLDER / "coastal-map.png", dpi=160)
    plt.close(fig)


def main():
    inputs = rehousing.city_inputs("seattle", ROOT)
    inputs["_held"] = heritage.kept_cells(inputs, ROOT)
    shared, styles = designer.load_styles()
    shared = designer.rules_of_city(shared, "seattle")
    floor_m2 = energy.value(energy.load_constants(), "floor_m2_per_person", "US")
    style = designer.city_style("compact_sponge", styles["compact_sponge"], shared, floor_m2)
    cfg = common.city_config("seattle")
    saved = common.read_plan(cfg)
    baseline = saved["population_plan"][inputs["inside"]]
    today = inputs["today"]
    np.testing.assert_allclose(saved["population_today"][inputs["inside"]], today, atol=1e-5, rtol=0)
    fine = common.read_mosaic(cfg["grids_20m"])
    inside = common.inside_boundary(fine, cfg)
    people = np.where(inside, fine.zero("population"), 0.)
    permanent = fine.zero("water_occurrence") >= common.PERMANENT_WATER_PERCENT
    sea = coast_flood.sea_mask(fine["elevation"], permanent)
    level = common.check_city(cfg)["coastal"]["level_m"]
    depth = np.where(inside & ~permanent, coast_flood.bathtub(fine["elevation"], sea, level), 0.)
    river_depth = np.where(inside, river_flood.wet_depth(fine["flood_river"], permanent), 0.)
    wet = {"coast_bathtub": depth > 0, "river_rp500": river_depth > 0}
    ids = common.Grid({"id": expand(inputs, np.arange(today.size, dtype=float))}, inputs["profile"]["transform"], []).onto(fine, "id")
    after = common.plan_on_fine(saved, fine, people)
    coast_exposure = aggregate(ids, wet["coast_bathtub"], after, today.size)
    river_exposure = aggregate(ids, wet["river_rp500"], after, today.size)
    coast_clear = aggregate(ids, wet["coast_bathtub"], np.ones(fine.shape), today.size) > 0
    river_clear = aggregate(ids, wet["river_rp500"], np.ones(fine.shape), today.size) > 0
    zone_clear = np.logical_or.reduce([s > 0 for s in inputs["shares"].values()])
    base_built = designer.built_of_plan(inputs, baseline, style, shared)
    FOLDER.mkdir(parents=True, exist_ok=True)
    rows, cols = np.nonzero(inputs["inside"])
    lon, lat = inputs["profile"]["transform"] * (cols + .5, rows + .5)
    cells, all_cells = [], []
    for i in np.flatnonzero((coast_exposure > 1e-9) | (river_exposure > 1e-9) | (zone_clear & (baseline > 1e-6))):
        cell = {"cell": int(rows[i] * inputs["shape"][1] + cols[i]), "flat_index": int(i),
                "row": int(rows[i]), "col": int(cols[i]), "district": int(inputs["blocks"][i]),
                "lon": float(lon[i]), "lat": float(lat[i]), "today": float(today[i]), "plan": float(baseline[i]),
                "heritage": bool(inputs["_held"][i]), "coast_water_residents": float(coast_exposure[i]),
                "river_water_residents": float(river_exposure[i]),
                **{h + "_share": float(s[i]) for h, s in inputs["shares"].items()}}
        all_cells.append(cell)
        if coast_exposure[i] > 1e-9:
            cells.append(cell)
    write_csv(FOLDER / "residual-cells.csv", all_cells)
    write_csv(FOLDER / "coastal-cells.csv", cells)
    features = [{"type": "Feature", "properties": c, "geometry": {"type": "Polygon", "coordinates":
                designer.cell_polygon(inputs["profile"]["transform"], c["row"], c["col"])}} for c in cells]
    (FOLDER / "coastal-cells.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}) + "\n")
    districts = []
    for d in sorted({c["district"] for c in cells}):
        cc = [c for c in cells if c["district"] == d]
        districts.append({"district": d, "cells": len(cc), "lon": float(np.mean([c["lon"] for c in cc])),
                          "lat": float(np.mean([c["lat"] for c in cc])),
                          "coast_water_residents": sum(c["coast_water_residents"] for c in cc),
                          "residents_in_affected_cells": sum(c["plan"] for c in cc)})
    write_csv(FOLDER / "coastal-districts.csv", districts)
    plot_map(inputs, fine, depth, cells)
    result = {"kind": "own counterfactual experiments; never adopted", "saved_shapes_ref": "100a3899a9ca918e",
              "coast_level_m": level, "district_definition": "rehousing BLOCK_CELLS=20; raster blocks, not municipal districts",
              "baseline_plan": cfg["plan"], "baseline_sha256": hashlib.sha256((ROOT / cfg["plan"]).read_bytes()).hexdigest(),
              "sources": sorted(set(inputs["sources"] + fine.sources)),
              "residual_causes": split_residual(inputs["shares"], baseline, inputs["_held"]),
              "coast": {"today_water_residents": float(people[wet["coast_bathtub"]].sum()),
                        "plan_water_residents": float(coast_exposure.sum()), "affected_cells": len(cells),
                        "residents_in_affected_cells": float(baseline[coast_exposure > 1e-9].sum()),
                        "exposure_in_heritage": float(coast_exposure[inputs["_held"]].sum()),
                        "exposure_in_toolkit_coast_cells": float(coast_exposure[inputs["shares"]["flood_coast"] > 0].sum()),
                        "exposure_in_grown_cells": float(coast_exposure[baseline > today + .5].sum()),
                        "new_arrival_attributed_exposure": float((coast_exposure * np.maximum(baseline - today, 0) / np.maximum(baseline, 1e-30)).sum())},
              "districts": districts, "variants": {}}
    result["normalised_residual_objective"] = float(sum(
        (s @ baseline) / (s @ today) for s in inputs["shares"].values() if s @ today > 0))
    result["allowed_objective_loss"] = rehousing.TOLERANCE * len(inputs["shares"])
    result["lock_connectivity_sensitivity"] = lock_sensitivity(fine, sea, inside, permanent, level, after)
    plans = {"shown": baseline}
    result["variants"]["shown"] = measure(inputs, baseline, baseline, style, shared, floor_m2, fine, people, wet)
    print("Solving diagnostic: original plan rules with zero tolerance", flush=True)
    upper = capacities(inputs, style, shared)
    zero = rehousing.solve_full(today, inputs["shares"], upper, tolerance=0., built=inputs["built"],
                               keep={"rail": inputs["near_rail"]}, blocks=inputs["blocks"],
                               block_xy_km=inputs["block_xy_km"], held=inputs["_held"])
    plans["zero_tolerance"] = zero["plan"]
    result["variants"]["zero_tolerance"] = measure(inputs, zero["plan"], baseline, style, shared, floor_m2, fine, people, wet)
    # Additional arrivals barred from every scored zone, fine-water cell and a coastal cell margin.
    forbidden = zone_clear | river_clear | buffer_cells(inputs, coast_clear)
    safe_upper = capacities(inputs, style, shared, forbidden, baseline)
    for name, clear in (("coastal_setback", coast_clear), ("landslide_clearance", inputs["shares"]["landslide"] > 0),
                        ("five_zone_clearance", zone_clear), ("zones_and_water_clearance", zone_clear | coast_clear | river_clear)):
        print("Solving", name, flush=True)
        solved = clear_with_solver(baseline, clear, safe_upper, inputs["near_rail"], inputs["blocks"],
                                   inputs["block_xy_km"], base_built, inputs["_held"])
        plan = solved["plan"]
        metrics = measure(inputs, plan, baseline, style, shared, floor_m2, fine, people, wet)
        metrics["extra_move_mean_km"] = solved.get("mean_move_km")
        metrics["target_residents_before"] = float(baseline[clear].sum())
        metrics["target_residents_after"] = float(plan[clear].sum())
        metrics["extra_receiving_ground_ha"] = metrics["receiving_ground_ha"] - result["variants"]["shown"]["receiving_ground_ha"]
        np.testing.assert_allclose(plan.sum(), baseline.sum(), atol=.01, rtol=0)
        for h, s in inputs["shares"].items():
            if s @ plan > s @ baseline + .01:
                raise ValueError(f"{name} raises {h}")
            if metrics["built_m2_in_zones"][h] > result["variants"]["shown"]["built_m2_in_zones"][h] + .1:
                raise ValueError(f"{name} raises built area in {h}")
        if metrics["receiving_cells_above_eight_floors"]:
            raise ValueError(f"{name} exceeds height limit")
        plans[name], result["variants"][name] = plan, metrics
    max_depth = np.zeros(today.size)
    ok = wet["coast_bathtub"] & np.isfinite(ids) & (ids >= 0)
    np.maximum.at(max_depth, ids[ok].astype(int), depth[ok])
    affected = coast_exposure > 1e-9
    result["raised_floors"] = {"kind": "geometric thought experiment, not engineered protection",
        "freeboard_m_assumption": .5, "extra_moves": 0, "extra_ground_ha": 0,
        "affected_cells": int(affected.sum()), "residents_in_affected_cells": float(baseline[affected].sum()),
        "max_required_raise_m": float((max_depth[affected] + .5).max()),
        "max_added_nonhabitable_storeys_at_3m": int(np.ceil((max_depth[affected] + .5) / shared["storey_m"]).max()),
        "occupied_floor_area_to_raise_m2_assumption": float(baseline[affected].sum() * floor_m2),
        "occupied_floors_below_model_water_after_assumption": 0,
        "coast_water_residents_after": float(coast_exposure.sum()),
        "scored_coastal_zone_residents_after": float(inputs["shares"]["flood_coast"] @ baseline)}
    np.savez_compressed(FOLDER / "plans.npz", **plans)
    for name, plan in plans.items():
        if name != "shown":
            rehousing.write_grid(inputs, plan, FOLDER / f"{name}.tif")
    sources = result["sources"] + [cfg["plan"], "tools/residual_exposure.py", "tools/rehousing.py", "tools/designer.py",
               "tools/styles.json", "tools/energy_constants.json", "data/heritage/seattle-districts.geojson",
               "tools/hazards/hazcommon.py", "tools/hazards/coast_flood.py", "tools/hazards/river_flood.py",
               "data/residual-exposure/seattle/locks-source.json"]
    numbers, receipts = [], {}

    def receipt_numbers(value, prefix):
        if isinstance(value, dict):
            for k, v in value.items():
                receipt_numbers(v, prefix + "." + k)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            numbers.append((prefix, json.dumps(value), "model output"))
            receipts[prefix] = {"value": value, "unit": "model output", "receipt": prefix}

    for key in ("variants", "coast", "residual_causes", "raised_floors", "lock_connectivity_sensitivity"):
        receipt_numbers(result[key], "seattle.residual." + key)
    for key in ("normalised_residual_objective", "allowed_objective_loss"):
        receipt_numbers(result[key], "seattle.residual." + key)
    record = calllog.make_own_record(ROOT, "tools/residual_exposure.py: saved-plan cell attribution; existing bathtub/river masks and plan_on_fine; existing rehousing solver with binary clearance target and zero tolerance, same designer capacity/heritage/rail rules; separate variants only", sorted(set(sources)), numbers, "tools/residual_exposure.py")
    result["receipt_record"], result["receipts"] = record["id"], receipts
    (FOLDER / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"coast": result["coast"], "variants": result["variants"], "raised": result["raised_floors"]}, indent=2))


if __name__ == "__main__":
    main()
