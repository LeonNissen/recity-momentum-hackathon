"""A river flood arriving in one valley, frame by frame, ending on the toolkit's own depth map (#i111).

What is data: the last frame. It IS the toolkit's river flood depth for the return period (JRC, 90 m source,
exported at 20 m), cut to the box, with the toolkit's wet rule (depth over 0, not permanent water). Elevation,
permanent water, population and buildings are the toolkit's too.

What is ours: everything before the last frame. The toolkit gives no hydrograph, no discharge and no river bed,
so the arrival is an illustration, not a hydraulic simulation:

  1. Arrival time of the front at each cell: the shortest path from the upstream end of the valley through the
     cells that end up wet, fast along the channel (permanent water) and slow over ground. Both speeds are assumed.
  2. After the front arrives, the water surface rises over RISE_HOURS along a smooth curve to its final height:
     depth(t) = final depth - DRAWDOWN_M x (1 - rise), never below 0. Low ground beside the channel is wet first,
     the shallow fringe last. Rise time and drawdown are assumed.

No water volume is conserved and no flow is solved. The frames answer "where does the water show up first and
what does it meet", for the film and the twin; the timing must not be read as a forecast.

Per frame: wet area, residents and buildings in water today and after the plan (the plan raster named in
cities.json), and how much of the wet ground lies on cells the plan turns into park or wetland.

Outputs, data/hazards/<city>/:
  flood_wave.json        the one file both consumers read: box, grid, labels, assumptions, one entry per frame
                         (minute, overlay PNG, numbers) and the name of the depth stack
  wave/wave_NNN.png      transparent depth overlay per frame, EPSG:4326, corners = `bounds` (for the twin)
  flood_wave.npz         depth_cm[frame, row, col] uint16, elevation_m[row, col], arrival_min[row, col], minutes[frame],
                         bounds [west, south, east, north]; row 0 is the north edge (for Blender: surface = elevation + depth)

Run:  uv run python tools/hazards/flood_wave.py --city seattle [--log]
"""

from __future__ import annotations

import argparse
import heapq
import json

import numpy as np

import hazcommon as common
from river_flood import wet_depth

RETURN_PERIODS = {"rp10": ("flood_river_rp10", 10), "rp100": ("flood_river_rp100", 100), "rp500": ("flood_river", 500)}
CHANNEL_M_S = 1.5       # assumption: speed of the front along the channel
GROUND_M_S = 0.15       # assumption: speed of the front over ground
RISE_HOURS = 3.0        # assumption: time from the front's arrival to the final depth at a cell
DRAWDOWN_M = 4.0        # assumption: how far below its final height the surface stands when the front arrives
FRAME_MINUTES = 10
LATE_SHARE = 0.03       # assumption: the last cells to be reached are not waited for
HOLD_FRAMES = 3         # the final map held at the end
PICTURE_MAX_M = 4.0
PARK_KINDS = ("park", "wetland")
LABEL = ("Our own model, an illustration of the arrival: the final extent and depth are the toolkit's river flood map, "
         "the timing is assumed")


def arrival_seconds(passable: np.ndarray, channel: np.ndarray, seeds: np.ndarray, cell_m: tuple[float, float]) -> np.ndarray:
    """Shortest travel time from the seed cells through passable cells (8 neighbours): CHANNEL_M_S on channel cells,
    GROUND_M_S on the others. Unreached cells are inf."""
    rows, cols = passable.shape
    slow = np.where(channel, 1.0 / CHANNEL_M_S, 1.0 / GROUND_M_S)
    time = np.full(passable.shape, np.inf)
    heap = [(0.0, int(r), int(c)) for r, c in zip(*np.nonzero(seeds & passable))]
    for _, r, c in heap:
        time[r, c] = 0.0
    dy, dx = cell_m
    steps = [(dr, dc, float(np.hypot(dr * dy, dc * dx))) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
    while heap:
        t, r, c = heapq.heappop(heap)
        if t > time[r, c]:
            continue
        for dr, dc, metres in steps:
            rr, cc = r + dr, c + dc
            if 0 <= rr < rows and 0 <= cc < cols and passable[rr, cc]:
                arrive = t + metres * (slow[r, c] + slow[rr, cc]) / 2
                if arrive < time[rr, cc]:
                    time[rr, cc] = arrive
                    heapq.heappush(heap, (arrive, rr, cc))
    return time


def fill_unreached(time: np.ndarray, wet: np.ndarray, cell_m: tuple[float, float]) -> np.ndarray:
    """Wet cells the path does not reach (patches of the toolkit's map with no wet link to the channel) take the
    time of the nearest reached cell plus the straight way over ground."""
    from scipy import ndimage

    reached = np.isfinite(time)
    if reached.all() or not reached.any():
        return time
    distance, (near_r, near_c) = ndimage.distance_transform_edt(~reached, sampling=cell_m, return_indices=True)
    return np.where(reached, time, np.where(wet, time[near_r, near_c] + distance / GROUND_M_S, np.inf))


def rise(u: np.ndarray) -> np.ndarray:
    """Smooth step from 0 to 1 over u in [0, 1]."""
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def depth_at(final: np.ndarray, arrival_s: np.ndarray, second: float) -> np.ndarray:
    """Depth at a time: nothing before the front, then the surface rises to its final height."""
    with np.errstate(invalid="ignore"):
        u = (second - arrival_s) / (RISE_HOURS * 3600.0)
    grown = final - DRAWDOWN_M * (1.0 - rise(np.nan_to_num(u, nan=-1.0, posinf=-1.0, neginf=-1.0)))
    return np.where((u > 0) & (final > 0), np.clip(grown, 0.0, final), 0.0)


def frame_png(path, depth: np.ndarray) -> None:
    """Transparent picture of one frame, bright enough for the twin's dark map: pale cyan where shallow, strong blue where deep."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    level = np.clip(np.nan_to_num(depth) / PICTURE_MAX_M, 0.0, 1.0)[..., None]
    rgba = np.concatenate([np.array([0.62, 0.90, 1.0]) * (1 - level) + np.array([0.10, 0.42, 1.0]) * level,
                           np.where(depth[..., None] > 0, 0.62 + 0.30 * level, 0.0)], axis=2)
    plt.imsave(path, rgba)


def park_cells(city: dict, plan: common.Grid) -> np.ndarray | None:
    """Per 100 m cell of the plan grid: the shown style turns it into park or wetland (data/styles/<city>-<style>.geojson)."""
    path = common.ROOT / "data" / "styles" / f"{city['key']}-{city.get('plan_style')}.geojson"
    if not city.get("plan_style") or not path.is_file():
        return None
    mask = np.zeros(plan.shape, bool)
    inv = ~plan.transform
    for feature in json.loads(path.read_text())["features"]:
        if feature["properties"]["kind"] in PARK_KINDS:
            ring = np.asarray(feature["geometry"]["coordinates"][0][:4], dtype="float64")
            col, row = inv * (ring[:, 0].mean(), ring[:, 1].mean())
            if 0 <= int(row) < plan.shape[0] and 0 <= int(col) < plan.shape[1]:
                mask[int(row), int(col)] = True
    return mask


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--city", required=True)
    parser.add_argument("--return-period", default="rp100", choices=list(RETURN_PERIODS))
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    city = common.city_config(args.city)
    if "wave_box" not in city:
        raise SystemExit(f"tools/hazards/cities.json: {args.city} has no wave_box [west, south, east, north]")
    band, years = RETURN_PERIODS[args.return_period]
    grid = common.read_mosaic(city["grids_20m"])
    inside = common.inside_boundary(grid, city)
    west, south, east, north = city["wave_box"]
    inv = ~grid.transform
    c0, r0 = (int(round(v)) for v in inv * (west, north))
    c1, r1 = (int(round(v)) for v in inv * (east, south))
    r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1, grid.shape[0]), min(c1, grid.shape[1])
    window = (slice(r0, r1), slice(c0, c1))
    transform = grid.transform * grid.transform.translation(c0, r0)
    box = common.Grid({name: values[window] for name, values in grid.bands.items()}, transform, grid.sources)
    bounds = box.bounds
    inside_box = inside[window]
    permanent = box.zero("water_occurrence") >= common.PERMANENT_WATER_PERCENT
    final = np.where(inside_box, wet_depth(box[band], permanent), 0.0)
    wet = final > 0
    lat = (bounds[1] + bounds[3]) / 2
    cell_m = (abs(transform.e) * 110_570.0, abs(transform.a) * 111_320.0 * float(np.cos(np.radians(lat))))

    # The front travels through every cell the toolkit maps as wet (inside the boundary or not) and the channel.
    passable = (np.nan_to_num(box[band]) > 0) | permanent
    rows_with = np.nonzero(passable.any(axis=1))[0]
    seeds = np.zeros_like(passable)
    upstream_rows = max(1, int(round(200.0 / cell_m[0])))
    seeds[rows_with[-1] - upstream_rows + 1:rows_with[-1] + 1] = True  # the southern, upstream end of the box
    arrival = fill_unreached(arrival_seconds(passable, permanent, seeds, cell_m), wet, cell_m)
    arrival = np.where(wet, arrival, np.inf)
    # The clock starts one frame before the first water shows; the slowest LATE_SHARE of the cells (far patches
    # reached only over ground) arrive together with the cell before them, so the film does not wait for them.
    arrival = np.where(wet, np.minimum(arrival, float(np.quantile(arrival[wet], 1.0 - LATE_SHARE))), np.inf)
    dry_frames = 0
    while not (depth_at(final, arrival, (dry_frames + 1) * FRAME_MINUTES * 60.0) > 0).any():
        dry_frames += 1
    arrival = arrival - dry_frames * FRAME_MINUTES * 60.0
    last_arrival = float(arrival[wet].max())
    end_s = last_arrival + RISE_HOURS * 3600.0
    count = int(np.ceil(end_s / (FRAME_MINUTES * 60.0))) + 1
    minutes = [i * FRAME_MINUTES for i in range(count)] + [(count - 1 + k) * FRAME_MINUTES for k in range(1, HOLD_FRAMES + 1)]

    people = np.where(inside_box, box.zero("population"), 0.0)
    km2 = np.where(inside_box, box.cell_km2(), 0.0)
    plan = common.read_plan(city)
    after = parks = kept = None
    if plan is not None:
        after_city = common.plan_on_fine(plan, grid, np.where(inside, grid.zero("population"), 0.0))
        after = after_city[window]
        cells = park_cells(city, plan)
        if cells is not None:
            parks = np.nan_to_num(common.Grid({"x": cells.astype("float64")}, plan.transform, []).onto(box, "x")) >= 0.5
    b = common.building_points(city)
    in_box = (b["lon"] >= bounds[0]) & (b["lon"] <= bounds[2]) & (b["lat"] >= bounds[1]) & (b["lat"] <= bounds[3])
    b_lon, b_lat = b["lon"][in_box], b["lat"][in_box]
    kept = common.buildings_kept(plan, b_lon, b_lat)

    folder = common.out_dir(city)
    frames_dir = folder / "wave"
    frames_dir.mkdir(exist_ok=True)
    for stale in frames_dir.glob("wave_*.png"):
        stale.unlink()
    stack = np.zeros((len(minutes), *final.shape), dtype="uint16")
    frames = []
    for index, minute in enumerate(minutes):
        depth = final if minute * 60.0 >= end_s else depth_at(final, arrival, minute * 60.0)
        stack[index] = np.round(depth * 100.0).astype("uint16")
        water = depth > 0
        name = f"wave_{index:03d}.png"
        frame_png(frames_dir / name, depth)
        hit = np.nan_to_num(common.Grid({"x": depth}, transform, []).sample("x", b_lon, b_lat)) > 0
        frame = {"minute": minute, "overlay": f"wave/{name}", "wet_km2": round(float(km2[water].sum()), 2),
                 "max_depth_m": round(float(depth.max()), 2),
                 "residents_in_water_today": round(float(people[water].sum())),
                 "buildings_in_water_today": int(hit.sum())}
        if after is not None:
            frame["residents_in_water_plan"] = round(float(after[water].sum()))
            frame["buildings_in_water_plan"] = None if kept is None else round(float(kept[hit].sum()))
        if parks is not None:
            frame["wet_km2_on_plan_park_or_wetland"] = round(float(km2[water & parks].sum()), 2)
            frame["share_of_wet_ground_on_plan_park_or_wetland"] = (
                round(float(km2[water & parks].sum() / km2[water].sum()), 3) if km2[water].sum() > 0 else None)
        frames.append(frame)

    np.savez_compressed(folder / "flood_wave.npz", depth_cm=stack, elevation_m=box["elevation"].astype("float32"),
                        arrival_min=np.where(np.isfinite(arrival), arrival / 60.0, np.nan).astype("float32"),
                        minutes=np.array(minutes, dtype="int32"), bounds=np.array(bounds, dtype="float64"))
    toolkit_final = np.where(inside_box, wet_depth(box[band], permanent), 0.0)
    last = frames[-1]
    result = {
        "city": city["key"], "hazard": "flood_river", "label": LABEL,
        "kind": "own model (assumed arrival and rise of the water), ending on the toolkit's river depth map",
        "return_period_years": years, "toolkit_layer": band,
        "inputs": {"export_grid_20m": city["grids_20m"], "boundary_grid_100m": city["grid_100m_hazards"],
                   "buildings": city["buildings"], "files": grid.sources, "plan": city.get("plan"), "plan_style": city.get("plan_style")},
        "box": city["wave_box"], "bounds": bounds,
        "grid": {"rows": int(final.shape[0]), "cols": int(final.shape[1]), "crs": "EPSG:4326", "cell_m": 20,
                 "row_0": "north edge", "source_grain_m": 90},
        "timestep": f"{FRAME_MINUTES} minutes between frames; the last {HOLD_FRAMES} frames hold the final map",
        "depth_stack": {"file": "flood_wave.npz", "arrays": {
            "depth_cm": "uint16 [frame, row, col], water depth in centimetres",
            "elevation_m": "float32 [row, col], toolkit elevation (Copernicus GLO-30 surface model: roofs and trees included)",
            "arrival_min": "float32 [row, col], minute the front reaches the cell, NaN where it never gets wet",
            "minutes": "int32 [frame]", "bounds": "[west, south, east, north] of the outer cell edges"},
            "surface": "water surface height = elevation_m + depth_cm / 100 where depth_cm > 0"},
        "frames": frames,
        "summary": {
            "frames": len(frames), "minutes_to_final_map": minutes[count - 1], "front_reaches_last_cell_minute": round(last_arrival / 60.0),
            "final": {k: v for k, v in last.items() if k not in ("minute", "overlay")},
            "first_residents_in_water_minute": next((f["minute"] for f in frames if f["residents_in_water_today"] > 0), None),
        },
        "check": {
            "last_frame_equals_toolkit_map_in_box": bool(np.array_equal(stack[-1], np.round(toolkit_final * 100.0).astype("uint16"))),
            "largest_difference_cm": int(np.abs(stack[-1].astype("int32") - np.round(toolkit_final * 100.0).astype("int32")).max()),
            "depth_never_falls_between_frames": bool((np.diff(stack.astype("int32"), axis=0) >= 0).all()),
            "note": "Checked: the last frame is the toolkit's map and the water only rises. Not checked, because there is "
                    "nothing to check it against: when the water arrives.",
        },
        "assumptions": [
            f"The front enters at the southern (upstream) end of the box and travels at {CHANNEL_M_S} m/s along permanent water and {GROUND_M_S} m/s over ground.",
            f"At a cell the surface starts {DRAWDOWN_M} m under its final height when the front arrives and reaches it {RISE_HOURS:g} hours later.",
            f"The clock starts {FRAME_MINUTES} minutes before the first water shows; the last {LATE_SHARE:.0%} of the cells to be reached arrive with the cell before them.",
            "No volume is conserved, no flow is solved, no tide, no rain, no defences. Wet patches of the toolkit's map with no wet link to the channel fill as if reached over ground.",
            "After the plan: the same water over the plan's residents (spread from 100 m to 20 m cells) and over today's buildings that still stand; the ground and the water are not changed by the plan's parks and wetlands.",
        ],
        "use": "Shows the water arriving and what it meets, today against the new city. The numbers of the last frame are sums "
               "over the toolkit's own map in the box; the numbers of every earlier frame are model output. The scored count stays check_city's.",
    }
    if args.log:
        key = f"{city['key']}.sim.wave.{args.return_period}"
        numbers = {f"{key}.frames": (len(frames), "frames"), f"{key}.minutes_to_final_map": (minutes[count - 1], "minutes"),
                   f"{key}.final.wet_km2": (last["wet_km2"], "km2"),
                   f"{key}.final.residents_in_water": (last["residents_in_water_today"], "residents"),
                   f"{key}.final.buildings_in_water": (last["buildings_in_water_today"], "buildings")}
        if after is not None:
            numbers[f"{key}.final.plan.residents_in_water"] = (last["residents_in_water_plan"], "residents")
            numbers[f"{key}.final.plan.buildings_in_water"] = (last["buildings_in_water_plan"], "buildings")
        if parks is not None:
            numbers[f"{key}.final.share_of_wet_ground_on_plan_park_or_wetland"] = (last["share_of_wet_ground_on_plan_park_or_wetland"], "share")
        style_file = f"data/styles/{city['key']}-{city.get('plan_style')}.geojson"
        result["receipt_record"] = common.log_own(
            "tools/hazards/flood_wave.py: last frame = the toolkit's river depth band in the box (depth over 0, water occurrence "
            "under 75%, inside the boundary); population band, building centres, the plan raster and the style's park and wetland "
            "cells summed under it; frames before it by an assumed arrival and rise",
            grid.sources + (plan.sources if plan else []) + ([style_file] if parks is not None else []), numbers)
    path = common.write_result(city, "flood_wave", result)
    for f in frames[:: max(1, len(frames) // 12)] + [frames[-1]]:
        print(f"{f['minute']:5} min  {f['wet_km2']:6.2f} km2  today {f['residents_in_water_today']:6,}  plan {f.get('residents_in_water_plan')}  "
              f"buildings {f['buildings_in_water_today']:5,} / {f.get('buildings_in_water_plan')}  parks {f.get('share_of_wet_ground_on_plan_park_or_wetland')}")
    print("summary", json.dumps(result["summary"]))
    print("check", json.dumps(result["check"]))
    print("wrote", common.rel(path), f"{len(frames)} frames,", round((folder / 'flood_wave.npz').stat().st_size / 1e6, 2), "MB stack")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
