"""Conservative, local-inertial river and closed-lock storm-tide scenarios (#i139).

These own hydraulic scenarios explain the toolkit worst cases; they never replace
the toolkit's scored maps. Elevation is a surface model, not surveyed bathymetry.
Run with uv run python tools/hazards/physical_flood.py --city seattle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from rasterio.warp import Resampling
from scipy import ndimage

import hazcommon as common
import sponge
from coast_flood import bathtub, sea_mask
from flood_wave import park_cells
from shallow_water import simulate

WET_M = .05
FACTOR = 5
RIVER_BOX = [-122.385, 47.4803, -122.2238, 47.610]
LOCK = [-122.3982, 47.664, -122.3963, 47.668]
MODEL = "own model: conservative 2-D local-inertial shallow water, no momentum advection"
SOURCES = {
    "local_inertial": "https://landlab.readthedocs.io/en/latest/user_guide/overland_flow_user_guide.html",
    "gpu_evaluation": "https://anuga.readthedocs.io/en/latest/parallel/use_gpu_offloading.html",
    "locks": "https://www.nws.usace.army.mil/Media/News-Releases/Article/3538221/corps-of-engineers-modernizing-small-lock-machinery-controls/",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frame_png(path, depth):
    """Same overlay palette as flood_wave; bound interpolated floating RGB."""
    import matplotlib.pyplot as plt

    level = np.clip(depth / 4., 0., 1.)[..., None]
    rgba = np.concatenate([np.array([.62, .90, 1.])*(1-level)+np.array([.10, .42, 1.])*level,
                           np.where(depth[..., None] > 0, .62+.30*level, 0.)], axis=2)
    plt.imsave(path, np.clip(rgba, 0., 1.))


def crop(grid, bounds):
    west, south, east, north = bounds
    inv = ~grid.transform
    c0, r0 = (int(round(v)) for v in inv * (west, north))
    c1, r1 = (int(round(v)) for v in inv * (east, south))
    r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1, grid.shape[0]), min(c1, grid.shape[1])
    window = (slice(r0, r1), slice(c0, c1))
    transform = grid.transform * grid.transform.translation(c0, r0)
    return common.Grid({n: a[window] for n, a in grid.bands.items()}, transform, grid.sources)


def coarsen(fine, factor=FACTOR):
    rows, cols = (int(np.ceil(n / factor)) for n in fine.shape)
    transform = fine.transform * fine.transform.scale(factor, factor)
    target = common.Grid({"x": np.zeros((rows, cols))}, transform, fine.sources)
    return common.Grid({n: fine.onto(target, n, Resampling.average) for n in fine.bands}, transform, fine.sources)


def aggregate_people(fine_people, factor=FACTOR):
    """Exact block sums, including partial edge blocks (no global redistribution)."""
    rows, cols = (int(np.ceil(n / factor)) for n in fine_people.shape)
    padded = np.zeros((rows*factor, cols*factor))
    padded[:fine_people.shape[0], :fine_people.shape[1]] = np.nan_to_num(fine_people)
    return padded.reshape(rows, factor, cols, factor).sum(axis=(1, 3))


def coords(grid):
    rows, cols = np.indices(grid.shape)
    lon, lat = grid.transform * (cols + .5, rows + .5)
    return lon, lat


def region(grid, bounds):
    lon, lat = coords(grid)
    west, south, east, north = bounds
    return (lon >= west) & (lon <= east) & (lat >= south) & (lat <= north)


def cell_metres(grid):
    lat = (grid.bounds[1] + grid.bounds[3]) / 2
    return abs(grid.transform.a) * 111320 * np.cos(np.radians(lat)), abs(grid.transform.e) * 110570


def retention(city, plan, fine, grid):
    """Reuse #i119 dimensions on the current shown plan, no invented infiltration."""
    coarse, ledger = sponge.prepare(city, plan)
    parts = {name: np.nan_to_num(coarse.onto(grid, name)) for name in ("street", "court", "basin")}
    parks = park_cells(city, plan)
    restored = np.nan_to_num(common.Grid({"x": parks.astype(float)}, plan.transform, []).onto(grid, "x")) >= .5
    style = common.ROOT / f"data/styles/{city['key']}-{city['plan_style']}.geojson"
    wetland_coarse = np.zeros(plan.shape)
    for feature in json.loads(style.read_text())["features"]:
        p = feature["properties"]
        if p["kind"] != "wetland" or p["residents"] > .1:
            continue
        xy = np.asarray(feature["geometry"]["coordinates"][0][:4])
        c, r = ~plan.transform * xy.mean(axis=0)
        r, c = int(r), int(c)
        if 0 <= r < plan.shape[0] and 0 <= c < plan.shape[1]:
            wetland_coarse[r, c] = .15  # 0.30 m ponding over half the restored cell
    wetland = np.nan_to_num(common.Grid({"x": wetland_coarse}, plan.transform, []).onto(grid, "x"))
    # Wetland ponding and excavated footprint basins occupy the same footprint;
    # credit the larger capacity, not both.
    capacity = parts["street"] + parts["court"] + np.maximum(parts["basin"], wetland)
    roughness = np.where(restored, .10, .04)
    return capacity, roughness, {
        "source": "tools/hazards/sponge.py (#i119)", "dimensions": sponge.ASSUMPTIONS,
        "wetland_effective_storage_m": .15,
        "wetland_assumption": "0.30 m ponding over 50% of a restored wetland cell; max with basin, no double count",
        "roughness_today_n": .04, "restored_roughness_n": .10,
        "infiltration_mm_h": 0, "initial_storage": "empty; unavailable-capacity sensitivity below",
        "inlet": "instant local capture, no transfer from distant streets, storage does not drain during event",
        "style_sha256": ledger["shown_plan_sha256"],
    }


def prepare(city, hazard, factor=FACTOR):
    fine_all = common.read_mosaic(city["grids_20m"])
    inside_all = common.inside_boundary(fine_all, city)
    people_all = np.where(inside_all, fine_all.zero("population"), 0.)
    plan = common.read_plan(city)
    if plan is None:
        raise ValueError("A shown plan is required; no hard-coded residents")
    people_plan_all = common.plan_on_fine(plan, fine_all, people_all)
    fine_all.bands["people_today"] = people_all
    fine_all.bands["people_plan"] = people_plan_all
    fine_all.bands["inside"] = inside_all.astype(float)
    fine = crop(fine_all, RIVER_BOX) if hazard == "river" else fine_all
    grid = coarsen(fine, factor)
    dx, dy = cell_metres(grid)
    z = grid["elevation"].copy()
    closed = ~np.isfinite(z)
    z[closed] = 1000.
    permanent = grid.zero("water_occurrence") >= 75
    capacity, roughness, storage_note = retention(city, plan, fine, grid)
    capacity[permanent | closed] = 0.
    people = {side: aggregate_people(fine.zero(f"people_{side}"), factor) for side in ("today", "plan")}
    b = common.building_points(city)
    inv = ~grid.transform
    bc, br = inv * (b["lon"], b["lat"])
    br, bc = np.floor(br).astype(int), np.floor(bc).astype(int)
    valid = (br >= 0) & (br < grid.shape[0]) & (bc >= 0) & (bc < grid.shape[1])
    kept = common.buildings_kept(plan, b["lon"], b["lat"])
    return {"city": city, "grid": grid, "fine": fine, "z": z, "closed": closed,
            "permanent": permanent, "capacity": capacity, "roughness_plan": roughness,
            "storage_note": storage_note, "dx": dx, "dy": dy, "people": people,
            "building_r": br[valid], "building_c": bc[valid], "kept": kept[valid], "plan": plan}


def ramp(t, hours=3):
    u = np.clip(t / (hours * 3600), 0., 1.)
    return float(.5 - .5 * np.cos(np.pi * u))


def river_setup(p):
    grid, z = p["grid"], p["z"]
    lon, lat = coords(grid)
    # The city export stops before the upstream Green River. Inject its assumed
    # hydrograph at the southernmost mapped Duwamish channel section available.
    water = grid.zero("water_occurrence") >= 20
    channel = water & (lat < 47.53) & (lon > -122.32) & (lon < -122.25)
    if not channel.any():
        raise ValueError("No southern Green/Duwamish inlet in exported terrain")
    last = np.nonzero(channel)[0].max()
    inlet = channel & (np.indices(grid.shape)[0] >= last - 2)
    outlet = water & (lat > grid.bounds[3] - .003) & (lon < -122.32)
    if not outlet.any():
        raise ValueError("No northern estuary outlet in exported terrain")
    return {"source_weights": inlet.astype(float), "stage_mask": outlet, "stage": 0.,
            "closed": p["closed"], "initial_depth": np.zeros_like(z)}, {
                "inlet_cells": int(inlet.sum()), "outlet_cells": int(outlet.sum()),
                "inlet_bounds": [float(lon[inlet].min()), float(lat[inlet].min()), float(lon[inlet].max()), float(lat[inlet].max())],
                "upstream_limit": "Green River is outside the city export; its assumed hydrograph enters at the southernmost mapped Duwamish water section",
                "outlet_stage_m": 0., "initial_condition": "dry surface including unresolved channel",
                "hydrograph": "half-cosine rise for 3 hours, then held through 12 hours; no recession modelled",
                "bathymetry": "none invented: unmodified averaged GLO-30 surface elevation",
            }


def coast_setup(p, locks_closed=True):
    grid, z = p["grid"], p["z"]
    water = grid.zero("water_occurrence") >= 50
    wall = region(grid, LOCK) if locks_closed else np.zeros(grid.shape, bool)
    closed = p["closed"] | wall
    # Seed only Puget Sound west of the locks; propagate through permanent water
    # with four-neighbour edges, exactly the connectivity used by the solver.
    ocean = ndimage.binary_propagation(water & region(grid, [-123, 47.48, -122.41, 47.74]), mask=water & ~closed)
    lon, lat = coords(grid)
    # Reservoir lies offshore, not on the whole ocean mask: stage forcing must
    # enter and be routed through water before reaching the urban shore.
    stage_mask = ocean & ((lon < -122.44) | (lat > 47.731) | (lat < 47.483))
    if not stage_mask.any():
        raise ValueError("No offshore boundary reservoir")
    top = float(common.check_city(p["city"])["coastal"]["level_m"])
    base = float(common.check_city(p["city"])["coastal"]["sea_level_m"])
    # Ocean is initially equilibrated at SLR baseline; lakes stay hydraulically
    # disconnected and excluded from this ocean-only storm experiment.
    initial = np.where(ocean, np.maximum(0., base - z), 0.)
    return {"closed": closed, "stage_mask": stage_mask, "stage": lambda t: base + (top-base) * ramp(t, 6),
            "initial_depth": initial}, {
                "locks_closed": locks_closed, "closed_lock_box": LOCK, "closed_cells": int(wall.sum()),
                "offshore_stage_cells": int(stage_mask.sum()), "ocean_cells": int(ocean.sum()),
                "sea_level_2100_m": base, "peak_stage_m": top,
                "stage_hydrograph": "assumed 6-hour half-cosine rise then 6-hour hold, not a measured tide",
                "initial_condition": "future SLR ocean baseline on sea-connected permanent water; no lake forcing",
                "datum": "GLO-30 EGM2008 surface and toolkit stage used as supplied; local tidal datum unresolved",
            }


def run(p, setup, minutes, *, q=0., planned=False, capacity_scale=1., roughness_scale=1., cfl=.5):
    capacity = p["capacity"].copy() * capacity_scale if planned else np.zeros_like(p["z"])
    capacity[setup["closed"] | setup["stage_mask"]] = 0.
    return simulate(p["z"], p["dx"], p["dy"], minutes,
                    discharge=(lambda t: q * ramp(t)) if "source_weights" in setup else None,
                    roughness=(p["roughness_plan"] if planned else .04) * roughness_scale,
                    capacity=capacity,
                    wet_threshold_m=WET_M, cfl=cfl, max_dt=20., **setup)


def mismatch(p, depth):
    """Compare to RP500 on this grid; source map and own prediction stay separate."""
    g = p["grid"]
    target = np.where(~p["permanent"] & (g.zero("inside") >= .5), g.zero("flood_river"), 0.)
    valid = ~p["permanent"] & (g.zero("inside") >= .5)
    predicted = np.where(valid, depth, 0.)
    a, b = (predicted >= WET_M) & valid, (target > 0) & valid
    union = a | b
    diff = predicted - target
    return {"extent_iou": common.iou(a, b),
            "depth_rmse_m_on_union": float(np.sqrt(np.mean(diff[union]**2))) if union.any() else 0.,
            "depth_bias_m_on_union": float(diff[union].mean()) if union.any() else 0.,
            "target_volume_m3": float(target.sum() * p["dx"] * p["dy"]),
            "model_volume_on_land_m3": float(predicted.sum() * p["dx"] * p["dy"]),
            "target_wet_cells": int(b.sum()), "model_wet_cells": int(a.sum()),
            "false_wet_cells": int((a & ~b).sum()), "missed_wet_cells": int((b & ~a).sum())}, diff, target


def calibrate(p, setup, minutes, folder):
    """Only inlet amplitude varies; never force the solution to the target map."""
    history = []
    best, best_run = None, None
    for q in (500., 1500., 3000., 6000., 12000.):
        solved = run(p, setup, minutes, q=q)
        check, _, _ = mismatch(p, solved["depth_m"][-1])
        # A declared combined objective discourages choosing a good area with
        # wildly wrong depths, or a correct volume in the wrong places.
        objective = 1 - check["extent_iou"] + check["depth_rmse_m_on_union"] / 5
        row = {"peak_discharge_m3_s": q, "objective": objective, **check}
        history.append(row)
        print("calibration", json.dumps(row), flush=True)
        if best is None or objective < best["objective"]:
            best, best_run = row, solved
    centre = best["peak_discharge_m3_s"]
    for q in (centre*.75, centre*1.25):
        solved = run(p, setup, minutes, q=q)
        check, _, _ = mismatch(p, solved["depth_m"][-1])
        objective = 1 - check["extent_iou"] + check["depth_rmse_m_on_union"] / 5
        row = {"peak_discharge_m3_s": q, "objective": objective, **check}
        history.append(row)
        print("calibration", json.dumps(row), flush=True)
        if objective < best["objective"]:
            best, best_run = row, solved
    calibration = {"parameter": "single inlet hydrograph amplitude (assumption, not observed discharge)",
                   "objective": "1 - extent IoU + depth RMSE / 5 m, on valid non-permanent city land",
                   "acceptance": {"minimum_iou": .5, "maximum_depth_rmse_m": 3.},
                   "search": history, "selected": best,
                   "within_declared_tolerance": best["extent_iou"] >= .5 and best["depth_rmse_m_on_union"] <= 3.,
                   "note": "A numerical balance is not field validation. If fit fails, the own scenario is explicitly uncalibrated; scored map remains toolkit RP500."}
    (folder / "physical_river_calibration.json").write_text(json.dumps(calibration, indent=1)+"\n")
    return best["peak_discharge_m3_s"], best_run, calibration


def exposure(p, depth, side):
    wet = (depth >= WET_M) & ~p["permanent"] & (p["grid"].zero("inside") >= .5)
    hit = wet[p["building_r"], p["building_c"]]
    return {"residents": float(p["people"][side][wet].sum()),
            "buildings": float(p["kept"][hit].sum()) if side == "plan" else int(hit.sum()),
            "wet_km2": float(wet.sum() * p["dx"] * p["dy"] / 1e6)}


def balance_check(solved):
    rows = solved["balance"]
    max_error = float(max(abs(r["residual_m3"]) for r in rows))
    scale = float(max(max(abs(r["initial_m3"])+abs(r["inflow_m3"])+abs(r["boundary_m3"]) for r in rows), 1.))
    return {"max_abs_residual_m3": max_error, "max_relative_residual": max_error/scale,
            "tolerance_relative": 1e-7, "passed": max_error/scale <= 1e-7,
            "equation": "initial + hydrograph inflow + signed stage-reservoir exchange = surface + stored"}


def warning(frames, side):
    key = f"residents_in_water_{side}"
    peak = max(range(len(frames)), key=lambda i: frames[i][key])
    first = next((f["minute"] for f in frames if f[key] > 0), None)
    area_key = "wet_km2" if side == "today" else "wet_km2_plan"
    depth_key = "max_depth_m" if side == "today" else "max_depth_m_plan"
    first_water = next((f["minute"] for f in frames if f[area_key] > 0), None)
    peak_area = max(range(len(frames)), key=lambda i: frames[i][area_key])
    peak_depth = max(range(len(frames)), key=lambda i: frames[i][depth_key])
    return {"first_residents_in_water_minute": first, "peak_frame": peak,
            "peak_minute": frames[peak]["minute"], "peak_residents": frames[peak][key],
            "first_to_peak_minutes": None if first is None else frames[peak]["minute"] - first,
            "first_land_water_minute": first_water,
            "peak_wet_area_minute": frames[peak_area]["minute"],
            "peak_land_depth_minute": frames[peak_depth]["minute"],
            "first_water_to_peak_area_minutes": None if first_water is None else frames[peak_area]["minute"] - first_water,
            "first_water_to_peak_depth_minutes": None if first_water is None else frames[peak_depth]["minute"] - first_water,
            "timing_resolution_minutes": 10,
            "forecast_horizon_minutes": 360,
            "forecast_context": "hazard_ml/extreme_water 6-hour forecast; this assumed event clock is NOT its prediction or a warning guarantee"}


def save(p, hazard, minutes, today, planned, calibration, boundary, sensitivity, elapsed):
    city, grid = p["city"], p["grid"]
    folder = common.out_dir(city)
    stem = f"physical_{hazard}"
    images = folder / stem
    images.mkdir(exist_ok=True)
    frames = []
    for i, minute in enumerate(minutes):
        row = {"minute": float(minute)}
        for side, solved in (("today", today), ("plan", planned)):
            depth = solved["depth_m"][i]
            display = np.where(~p["permanent"] & (depth >= WET_M), depth, 0.)
            filename = f"{stem}/{side}_{i:03d}.png"
            frame_png(folder / filename, display)
            row["overlay" if side == "today" else "overlay_plan"] = filename
            hit = exposure(p, depth, side)
            row[f"residents_in_water_{side}"] = round(hit["residents"], 3)
            row[f"buildings_in_water_{side}"] = round(hit["buildings"], 3)
            row["wet_km2" if side == "today" else "wet_km2_plan"] = round(hit["wet_km2"], 4)
            row["max_depth_m" if side == "today" else "max_depth_m_plan"] = float(depth[~p["permanent"]].max())
        frames.append(row)
    arrays = {"elevation_m": p["z"].astype("float32"), "bounds": np.array(grid.bounds),
              "minutes": np.asarray(minutes, dtype="float32"), "permanent_water": p["permanent"],
              "storage_capacity_m": p["capacity"].astype("float32")}
    for side, solved in (("today", today), ("plan", planned)):
        suffix = "" if side == "today" else "_plan"
        depth = solved["depth_m"].astype("float32")
        arrays[f"depth_m{suffix}"] = depth
        arrays[f"depth_cm{suffix}"] = np.round(np.clip(depth*100, 0, 65535)).astype("uint16")
        arrays[f"surface_m{suffix}"] = np.where(depth >= WET_M, depth+p["z"][None], np.nan).astype("float32")
        for key in ("arrival_min", "velocity_x_m_s", "velocity_y_m_s", "storage_m"):
            arrays[f"{key}{suffix}"] = solved[key].astype("float32")
    checks = {"mass_balance_today": balance_check(today), "mass_balance_plan": balance_check(planned)}
    if hazard == "river":
        fit, diff, target = mismatch(p, today["depth_m"][-1])
        arrays["toolkit_rp500_depth_m"] = target.astype("float32")
        arrays["mismatch_m"] = diff.astype("float32")
        checks["toolkit_rp500_fit"] = fit
        # Diverging map: red=extra depth, cyan=missed/underpredicted; transparent
        # where both dry. This is a diagnostic, never a replacement scored layer.
        import matplotlib.pyplot as plt
        rgba = plt.get_cmap("RdBu_r")(.5+np.clip(diff, -5, 5)/10)
        rgba[..., 3] = np.where((today["depth_m"][-1] >= WET_M) | (target > 0), .85, 0.)
        plt.imsave(images / "mismatch.png", rgba)
    else:
        valid = ~p["permanent"] & (grid.zero("inside") >= .5)
        reference = (grid.zero("flood_coast") >= .5) & valid
        predicted = (today["depth_m"][-1] >= WET_M) & valid
        checks["toolkit_coastal_zone_extent_iou"] = common.iou(predicted, reference)
        checks["coastal_reference_note"] = "Toolkit attenuates inland; this own stage-routed model does not impose its coastal mask"
    np.savez_compressed(folder / f"{stem}.npz", **arrays)
    plan_path = common.ROOT / city["plan"]
    style_path = common.ROOT / f"data/styles/{city['key']}-{city['plan_style']}.geojson"
    warning_today, warning_plan = warning(frames, "today"), warning(frames, "plan")
    result = {
        "city": city["key"], "hazard": "flood_river" if hazard == "river" else "flood_coast",
        "label": "Physical RP500 river scenario (own model, fit reported)" if hazard == "river" else "Physical storm tide with closed Ballard Locks (own model)",
        "kind": MODEL, "source": f"data/hazards/{city['key']}/{stem}.json",
        "return_period_years": 500 if hazard == "river" else 1000,
        "bounds": grid.bounds, "grid": {"rows": grid.shape[0], "cols": grid.shape[1], "crs": "EPSG:4326", "row_0": "north",
                                            "dx_m": p["dx"], "dy_m": p["dy"], "export_factor": FACTOR,
                                            "elevation_source_grain_m": 30, "river_source_grain_m": 90},
        "model": {"equations": "dh/dt + dqx/dx + dqy/dy = source - storage capture; dq/dt = -g h_face grad(z+h) - g n² |q| q/h_face^(7/3)",
                  "solver": "tools/hazards/shallow_water.py", "positivity": "shared face outflow limiter, no discarded water",
                  "boundaries": "all outer faces impermeable; only designated stage cells exchange water with a reservoir, fully ledgered",
                  "omitted": ["momentum advection", "waves", "levees and culverts below grid", "groundwater", "surveyed bathymetry", "lake control operations", "real hydrograph calibration"],
                  "sources": SOURCES},
        "inputs": {"files": grid.sources, "grids_20m": city["grids_20m"], "check_city": city["check_city"],
                   "boundary_grid_100m": city.get("grid_100m_hazards"), "retention_slope_grid_100m": city.get("grid_100m_land"),
                   "building_exports": city.get("buildings", []),
                   "plan": city["plan"], "plan_sha256": sha(plan_path), "style_sha256": sha(style_path),
                   "plan_residents_total": float(np.nansum(p["plan"]["population_plan"])), "boundary": boundary},
        "assumptions": ["Own scenario clock and hydrograph, not a forecast", "GLO-30 surface elevation averaged to computational grid; roofs/trees unresolved, no measured river bed",
                        "Outer computational faces are closed; designated interior stage cells approximate the open estuary/offshore boundary, so domain truncation can affect flow",
                        "Manning n=.04 today, .10 on restored parks/wetlands; storage from #i119 plus explicit wetland ponding assumption",
                        "Storage initially empty, local capture unlimited by inlets, no infiltration; sensitivity removes storage and varies roughness",
                        "Own wet rule: at least 5 cm on non-permanent land; scored toolkit zones keep their own rule",
                        "Buildings after plan are weighted surviving current footprints, not a count of unplaced new buildings",
                        "North/south angular-grid dimensions approximated in metres at domain centre; no vertically surveyed or field-validated flood prediction"],
        "retention": {**p["storage_note"], "installed_in_domain_m3": float(p["capacity"].sum()*p["dx"]*p["dy"])},
        "frames": frames, "timestep": "10 minutes between output frames, adaptive hydraulic substeps",
        "depth_stack": {"file": f"{stem}.npz", "arrays": {k: str(v.dtype)+" "+str(v.shape) for k, v in arrays.items()},
                        "surface": "surface_m and surface_m_plan are EGM2008 metres, NaN dry; depth_m plus elevation_m; row 0 north, EPSG:4326 bounds",
                        "velocity_axes": "x east, y toward increasing row (south), m/s"},
        "check": checks, "calibration": calibration, "sensitivity": sensitivity,
        "warning": {"today": warning_today, "plan": warning_plan},
        "summary": {"peak_frame_today": warning_today["peak_frame"], "peak_frame_plan": warning_plan["peak_frame"],
                    "worst_case_frame_today": len(frames)-1, "worst_case_frame_plan": len(frames)-1,
                    "worst_case_definition": "end of 12-hour maximum-forcing scenario (also river calibration endpoint); resident peaks separately reported",
                    "peak_today": frames[warning_today["peak_frame"]], "peak_plan": frames[warning_plan["peak_frame"]],
                    "final": frames[-1], "wall_seconds": elapsed},
        "balance": {"today": today["balance"], "plan": planned["balance"]},
        "diagnostics": {"today": today["diagnostics"], "plan": planned["diagnostics"]},
        "use": "Own explanatory hydraulic scenario. Scored worst-case exposure remains toolkit RP500 / coastal zone; no safety claim",
    }
    if hazard == "coast":
        result["bathtub_comparison"] = coastal_comparison(p, today, planned)
    path = common.write_result(city, stem, result)
    validate_manifest(path)
    print("wrote", common.rel(path), json.dumps(result["summary"]), flush=True)
    return result


def coastal_comparison(p, today, planned):
    g, fine = p["grid"], p["fine"]
    top = float(common.check_city(p["city"])["coastal"]["level_m"])
    permanent = fine.zero("water_occurrence") >= 75
    sea = sea_mask(fine["elevation"], permanent)
    baseline = bathtub(fine["elevation"], sea, top)
    closed_z = fine["elevation"].copy()
    closed_z[region(fine, LOCK)] = 1000
    locked = bathtub(closed_z, sea_mask(closed_z, permanent), top)
    removed = (baseline > 0) & ~(locked > 0) & ~permanent & (fine.zero("inside") >= .5)
    locked_coarse = np.nan_to_num(common.Grid({"x": locked}, fine.transform, []).onto(g, "x", Resampling.average))
    permanent_coarse = p["permanent"]
    # Define the questioned freshwater shoreline by the connectivity change,
    # including southern Lake Washington, rather than a guessed latitude box.
    lake_fraction = np.nan_to_num(common.Grid({"x": removed.astype(float)}, fine.transform, []).onto(g, "x", Resampling.average))
    fine_counts = {}
    for side in ("today", "plan"):
        people = fine.zero(f"people_{side}")
        fine_counts[side] = {"legacy_bathtub_residents": float(people[(baseline>0)&~permanent].sum()),
                             "closed_lock_bathtub_residents": float(people[(locked>0)&~permanent].sum()),
                             "removed_by_lock_cut_residents": float(people[removed].sum())}
    return {"level_m": top, "fine_20m_connectivity_diagnostic": fine_counts,
            "historical_934": "933.6 residents belongs to earlier plan (#i123); the current plan is read at runtime, never forced to 934",
            "static_closed_lock_vs_dynamic_final_extent_iou": common.iou((locked_coarse>=WET_M)&~permanent_coarse, (today["depth_m"][-1]>=WET_M)&~permanent_coarse),
            "lake_shore_definition": "uncut bathtub wet minus closed-lock bathtub wet on fine non-permanent city land",
            "dynamic_lake_shore_residents_today": float((p["people"]["today"] * lake_fraction * ((today["depth_m"][-1]>=WET_M)&~permanent_coarse)).sum()),
            "dynamic_lake_shore_residents_plan": float((p["people"]["plan"] * lake_fraction * ((planned["depth_m"][-1]>=WET_M)&~permanent_coarse)).sum()),
            "note": "Fine static connectivity diagnoses the canal error independently of coarse hydraulic differences; no claim lake shores are hazard-free"}


def validate_manifest(path):
    """Fail incomplete, nonfinite, geometrically incompatible film/twin output."""
    path = Path(path)
    data = json.loads(path.read_text())
    for key in ("label", "kind", "assumptions", "check", "bounds", "frames", "depth_stack"):
        if not data.get(key):
            raise ValueError(f"missing {key}")
    if len(data["bounds"]) != 4 or not np.isfinite(data["bounds"]).all():
        raise ValueError("invalid EPSG:4326 bounds")
    west, south, east, north = data["bounds"]
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("reversed or invalid EPSG:4326 bounds")
    with np.load(path.parent / data["depth_stack"]["file"]) as arrays:
        shape = (len(data["frames"]), data["grid"]["rows"], data["grid"]["cols"])
        required = {"minutes", "bounds", "elevation_m"}
        required.update(name+suffix for name in ("depth_m", "surface_m", "velocity_x_m_s", "velocity_y_m_s", "storage_m", "arrival_min") for suffix in ("", "_plan"))
        missing = required - set(arrays.files)
        if missing:
            raise ValueError("missing state arrays: " + ", ".join(sorted(missing)))
        clock = np.array([f["minute"] for f in data["frames"]])
        if not np.isfinite(clock).all() or clock[0] != 0 or (np.diff(clock) <= 0).any() or not np.array_equal(arrays["minutes"], clock):
            raise ValueError("minute clock mismatch")
        elevation = arrays["elevation_m"]
        if elevation.shape != shape[1:] or not np.isfinite(elevation).all():
            raise ValueError("invalid elevation")
        for suffix in ("", "_plan"):
            for name in ("depth_m", "surface_m", "velocity_x_m_s", "velocity_y_m_s", "storage_m"):
                key = name + suffix
                a = arrays[key]
                if a.shape != shape:
                    raise ValueError(f"bad {key} shape")
                if name != "surface_m" and not np.isfinite(a).all():
                    raise ValueError(f"nonfinite {key}")
                if name in ("depth_m", "storage_m") and (a < 0).any():
                    raise ValueError("negative water")
            depth, surface = arrays["depth_m"+suffix], arrays["surface_m"+suffix]
            wet = depth >= WET_M
            expected = depth + elevation[None]
            if not np.isfinite(surface[wet]).all() or not np.allclose(surface[wet], expected[wet], atol=1e-4, rtol=1e-6) or not np.isnan(surface[~wet]).all():
                raise ValueError("water-surface height mismatch")
            arrival = arrays["arrival_min"+suffix]
            if arrival.shape != shape[1:] or np.isinf(arrival).any() or (arrival[np.isfinite(arrival)] < 0).any():
                raise ValueError("invalid arrival")
        if not np.array_equal(arrays["bounds"], data["bounds"]):
            raise ValueError("bounds mismatch")
    from matplotlib.image import imread

    for frame in data["frames"]:
        for key in ("overlay", "overlay_plan"):
            png = path.parent / frame[key]
            if not png.is_file():
                raise ValueError("missing frame PNG")
            try:
                pixels = imread(png)
            except Exception as exc:
                raise ValueError("invalid frame PNG") from exc
            if pixels.shape != (*shape[1:], 4):
                raise ValueError("frame PNG dimensions or alpha mismatch")
    if not all(data["check"][f"mass_balance_{s}"]["passed"] for s in ("today", "plan")):
        raise ValueError("water balance exceeded tolerance")
    return data


def write_research(city):
    """Refresh only our results block; preserve other hazards' research sections."""
    folder = common.out_dir(city)
    cases = {name: validate_manifest(folder / f"physical_{name}.json") for name in ("river", "coast")}
    rows = ["### Measured own-model results (#i139)", "",
            "These are scenario counts, not the scored toolkit zone counts. Both models use a 5 cm wet threshold and existing building centres; plan buildings are weighted surviving footprints, excluding unplaced new buildings", "",
            "| Scenario | Peak residents today / plan | Buildings at final frame today / plan | First resident water → resident peak today / plan | Max relative mass residual today / plan |",
            "|---|---:|---:|---|---|"]
    for name, data in cases.items():
        f = data["frames"][-1]
        w = data["warning"]
        def interval(side):
            return "no residents wet" if w[side]["first_to_peak_minutes"] is None else f"{w[side]['first_to_peak_minutes']:g} min"
        rows.append(f"| {'Duwamish RP500 fit' if name=='river' else 'Closed-lock storm tide'} | {w['today']['peak_residents']:,.3f} / {w['plan']['peak_residents']:,.3f} | {f['buildings_in_water_today']:,.3f} / {f['buildings_in_water_plan']:,.3f} | {interval('today')} / {interval('plan')} | {data['check']['mass_balance_today']['max_relative_residual']:.2e} / {data['check']['mass_balance_plan']['max_relative_residual']:.2e} |")
    river, coast = cases["river"], cases["coast"]
    fit = river["calibration"]["selected"]
    comparison = coast["bathtub_comparison"]
    rows += ["", f"**River calibration:** {fit['peak_discharge_m3_s']:,.0f} m³/s is a numerical fitting amplitude, not an observed RP500 flow. Extent IoU **{fit['extent_iou']:.3f}**, depth RMSE **{fit['depth_rmse_m_on_union']:.3f} m** on the wet union, depth bias **{fit['depth_bias_m_on_union']:.3f} m**. Declared coarse tolerance is IoU ≥0.5 and RMSE ≤3 m: **{'met' if river['calibration']['within_declared_tolerance'] else 'NOT MET; scenario uncalibrated'}**. Target volume {fit['target_volume_m3']/1e6:.3f} million m³ versus model land volume {fit['model_volume_on_land_m3']/1e6:.3f} million m³. There are {fit['missed_wet_cells']:,} missed wet cells and {fit['false_wet_cells']:,} false wet cells. The reference is not imposed on the solve; [signed mismatch map](../../data/hazards/seattle/physical_river/mismatch.png) and the calibration search remain available", "",
             "**Coastal lock diagnostic**, on the original fine grid at +3.517 m:", "",
             "| City | Original bathtub residents | Closed-lock bathtub residents | Removed lake-shore residents | Dynamic storm-tide residents on those lake shores |", "|---|---:|---:|---:|---:|"]
    for side in ("today", "plan"):
        values = comparison["fine_20m_connectivity_diagnostic"][side]
        rows.append(f"| {side.title()} | {values['legacy_bathtub_residents']:,.3f} | {values['closed_lock_bathtub_residents']:,.3f} | {values['removed_by_lock_cut_residents']:,.3f} | {comparison[f'dynamic_lake_shore_residents_{side}']:,.3f} |")
    rows += ["", "The historical **933.6 plan residents** belong to the earlier plan in #i123; current values above are freshly computed. Closing the canal addresses that bathtub connection error. Any remaining coastal model exposure can occur on the Sound/estuary shore and from coarse mixed cells; this does not establish lake or coastal safety", "",
             f"Dynamic/static closed-lock extent IoU is **{comparison['static_closed_lock_vs_dynamic_final_extent_iou']:.3f}**; dynamic/toolkit coastal-zone IoU is **{coast['check'].get('toolkit_coastal_zone_extent_iou', float('nan')):.3f}**. These differences include aggregation, finite routing time, the toolkit's inland attenuation and unresolved terrain/defences", "",
             "| Scenario | Initially-empty plan storage captured at final (m³) | Plan residents with unavailable storage | Today residents at +25% roughness | First land water → peak area today / plan |", "|---|---:|---:|---:|---|"]
    for name, data in cases.items():
        sensitivities = data["sensitivity"]
        w = data["warning"]
        rows.append(f"| {name.title()} | {data['balance']['plan'][-1]['stored_m3']:,.1f} | {sensitivities[0]['final']['residents']:,.3f} | {sensitivities[1]['final']['residents']:,.3f} | {w['today']['first_water_to_peak_area_minutes']} / {w['plan']['first_water_to_peak_area_minutes']} min |")
    rows += ["", "The ten-minute output clock follows assumed forcing. Coast starts at the 0.976 m future sea-level baseline, so its first land water can already exist at minute zero. First-water/peak intervals are descriptive model results; the **six-hour extreme-water forecast is not coupled to these events** and supplies no guaranteed warning here", "",
             f"Runtime plan SHA-256: `{river['inputs']['plan_sha256']}`; style `{river['inputs']['style_sha256']}`. Configured plan population: **{river['inputs']['plan_residents_total']:,.6f}**. Both manifests must have the same hashes before use. Today population follows the boundary-masked fine toolkit export; the plan follows the existing normalized `plan_on_fine` convention. Coarse cells sum their fine residents exactly; source-grid sampling differences are not silently relabelled as scoring changes", "",
             "Detailed data, governing equations, boundaries, all assumptions, frame exposure, warning clocks, storage/roughness sensitivities and volume ledgers: [river JSON](../../data/hazards/seattle/physical_river.json), [coast JSON](../../data/hazards/seattle/physical_coast.json), [run and film-array contract](../../tools/hazards/README.md#physical-river-and-storm-tide-i139). No Modal run; spend **$0**", ""]
    if river["inputs"]["plan_sha256"] != coast["inputs"]["plan_sha256"] or river["inputs"]["style_sha256"] != coast["inputs"]["style_sha256"]:
        raise ValueError("physical scenarios have different plans; rerun before writing evidence")
    path = common.ROOT / "docs/research/seattle-simulations.md"
    start, end = "<!-- physical-flood-results:start -->", "<!-- physical-flood-results:end -->"
    text = path.read_text()
    block = start+"\n"+"\n".join(rows)+end
    if start in text:
        before, tail = text.split(start, 1)
        _, after = tail.split(end, 1)
        text = before+block+after
    else:
        text += "\n\n## 10. Conservative physical water scenarios (#i139)\n\n"+block+"\n"
    path.write_text(text)


def log_result(city, result, hazard):
    """Own-model receipts, distinct from the scored toolkit exposure records."""
    prefix = f"{city['key']}.sim.physical_{hazard}"
    numbers = {}
    for side in ("today", "plan"):
        peak = result["summary"][f"peak_{side}"]
        for name in ("residents", "buildings"):
            numbers[f"{prefix}.{side}.{name}_at_resident_peak"] = (peak[f"{name}_in_water_{side}"], name)
        interval = result["warning"][side]["first_to_peak_minutes"]
        # Empty exposed cohorts have an undefined warning interval, not zero.
        # Log null too, so the prior plan's numeric interval is retired.
        numbers[f"{prefix}.{side}.first_resident_water_to_peak"] = (interval, "minutes")
        numbers[f"{prefix}.{side}.max_relative_mass_residual"] = (result["check"][f"mass_balance_{side}"]["max_relative_residual"], "share")
    if hazard == "river":
        selected = result["calibration"]["selected"]
        numbers[f"{prefix}.rp500_extent_iou"] = (selected["extent_iou"], "share")
        numbers[f"{prefix}.rp500_depth_rmse"] = (selected["depth_rmse_m_on_union"], "m")
    input_calls = [city["grid_100m_hazards"], city["grid_100m_land"], *city["buildings"]]
    sources = [*result["inputs"]["files"], *(common.rel(common.file_of(c)) for c in input_calls),
               city["plan"], f"data/styles/{city['key']}-{city['plan_style']}.geojson",
               f"data/hazards/{city['key']}/physical_{hazard}.npz", "tools/hazards/cities.json", "tools/hazards/physical_flood.py",
               "tools/hazards/shallow_water.py", "tools/hazards/sponge.py", "tools/hazards/hazcommon.py",
               "tools/hazards/coast_flood.py", "tools/hazards/flood_wave.py"]
    result["receipt_record"] = common.log_own("tools/hazards/physical_flood.py: own local-inertial scenario; per-city peak exposure and independent water-volume ledger; numerical calibration does not replace toolkit scored map", sources, numbers)
    common.write_result(city, f"physical_{hazard}", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--hazard", choices=("river", "coast", "both"), default="both")
    parser.add_argument("--hours", type=float, default=12.)
    parser.add_argument("--q", type=float, help="rerun selected inlet amplitude without recalibrating")
    parser.add_argument("--write-docs", action="store_true", help="refresh own measured research block after both manifests exist")
    parser.add_argument("--log", action="store_true", help="write own-model receipts for headline results")
    args = parser.parse_args()
    city = common.city_config(args.city)
    minutes = np.arange(0, args.hours*60+1, 10.)
    folder = common.out_dir(city)
    for hazard in (("river", "coast") if args.hazard == "both" else (args.hazard,)):
        start = time.monotonic()
        p = prepare(city, hazard)
        print("prepared", hazard, p["grid"].shape, "dx/dy", p["dx"], p["dy"], flush=True)
        setup, boundary = river_setup(p) if hazard == "river" else coast_setup(p)
        calibration = None
        if hazard == "river" and args.q is None:
            q, today, calibration = calibrate(p, setup, minutes, folder)
        else:
            q = args.q or 0.
            today = run(p, setup, minutes, q=q)
            if hazard == "river":
                cpath = folder / "physical_river_calibration.json"
                if not cpath.is_file():
                    raise ValueError("--q replays an existing calibration; run without --q first")
                calibration = json.loads(cpath.read_text())
                if calibration["selected"]["peak_discharge_m3_s"] != q:
                    raise ValueError("--q must match the selected calibration amplitude; run without --q to recalibrate")
        planned = run(p, setup, minutes, q=q, planned=True)
        sensitivity = []
        for label, options in (("plan_no_available_storage_capacity", {"planned": True, "capacity_scale": 0.}),
                               ("today_roughness_plus_25_percent", {"roughness_scale": 1.25})):
            other = run(p, setup, minutes, q=q, **options)
            side = "plan" if options.get("planned") else "today"
            sensitivity.append({"case": label, "final": exposure(p, other["depth_m"][-1], side),
                                "mass_balance": balance_check(other),
                                "max_final_depth_difference_m": float(np.abs(other["depth_m"][-1]-(planned if side=="plan" else today)["depth_m"][-1]).max())})
        result = save(p, hazard, minutes, today, planned, calibration, boundary, sensitivity, time.monotonic()-start)
        if args.log:
            log_result(city, result, hazard)
    if args.write_docs:
        write_research(city)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
