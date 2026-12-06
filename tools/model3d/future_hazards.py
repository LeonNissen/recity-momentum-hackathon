"""Hazard severity layers for the Future view (#i124): the water of our hazard runs, in scene metres.

Writes twin/public/data/seattle/seattle-hazards.json and .bin. The Future view turns a 0-10 slider into a
level of one hazard and draws the water at that level; this file holds the water and the numbers.

- Sea level: the bathtub of tools/hazards/coast_flood.py (same sea, same connectivity), at each of its
  computed levels. The surface is flat at the level, so the view draws one plane at the level height
  and masks it with a 20 m texture: per cell the first computed level that floods it and its elevation.
  At a computed level the mask is exactly the model's flooded cells; between two levels a cell flooded
  at the upper one shows once the water passes its elevation (drawn, not computed). The picture is not
  cut to the city boundary and includes lakes the model connects to the sea; the counts are the model's.
- River flood: the toolkit's depth maps for 1 in 10, 100 and 500 years (tools/hazards/river_flood.py),
  sampled at the vertices of the scene's own terrain grid, so the water lies on the ground the GLB shows.
  The river channel keeps its toolkit depth in the picture, the counts leave it out as the run does.

- Earthquake (#i125): the toolkit's liquefaction classes, lit from very high down. The 475-year shaking is
  one value for the whole city (0.28-0.36 g on 5 km cells), so the view's camera shake is illustrative.
- Landslide (#i125): the 15 days of the 1996/97 storm of the landslide guardian replay, its 65 slopes
  and the toolkit's landslide zone. Rain, orders and recorded landslides per day are the replay's.
Every step carries rows [label, value, scenario] for the caption: 'today', 'plan' or None.

Numbers are copied from data/hazards/seattle/{coast_flood,river_flood,ground,compare}.json and
response_agent/results/seattle/{quake,landslide_replay}.json, slopes.geojson with the run's receipt record
and checked against compare.json. Nothing here is counted.

Run:  uv run python tools/model3d/future_hazards.py [--input runs/model3d/seattle-2080/input]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/hazards"))

import coast_flood  # noqa: E402
import hazcommon as common  # noqa: E402
import river_flood  # noqa: E402
from model3d import prep  # noqa: E402

HAZARDS = ROOT / "data/hazards/seattle"
NEVER = 255
SEA = 253  # open sea: always wet once the level is above 0; its G channel is the distance to land
LAKE = 128  # added to the first level of a permanent-water cell (a lake the sea reaches); G is its distance to land
ELEV_FROM, ELEV_STEP = -2.0, 0.025  # the mask's elevation channel: -2 m .. 4.35 m in 2.5 cm steps, 255 = none
DRY_BELOW_M = 1.5  # a dry river vertex sits this far under the ground, hidden by it
PLANE_SEGMENTS = 96
RIVER_NOTCHES = {"rp10": 3, "rp100": 7, "rp500": 10}  # decided with Leon, 6 December (#i124)
AGENT = ROOT / "response_agent/results/seattle"
CLASSES = ("very low", "low", "moderate", "high", "very high")
OVERLAY_STRIDE = 2  # ground overlays use every second terrain vertex: about 50 m
OVERLAY_LIFT_M = 2.0
# Quake notches: very high only, high and up (= the toolkit's liquefaction zone), moderate and up (#i125).
QUAKE_NOTCHES = {"very high": 3, "high": 6, "moderate": 10}


def fmt(value, unit=""):
    return f"{round(value):,}{unit}"


def water_rows(today, plan, buildings_today, buildings_plan):
    return [
        ["Residents in water today", fmt(today), "today"],
        ["Residents in water, new city", fmt(plan), "plan"],
        ["Buildings in water today", fmt(buildings_today), "today"],
        ["Buildings in water, new city", fmt(buildings_plan), "plan"],
    ]


def zone_rows(row_residents, row_buildings, what):
    return [
        [f"Residents in the {what} today", fmt(row_residents["today"]), "today"],
        [f"Residents in the {what}, new city", fmt(row_residents["new_city"]), "plan"],
        [f"Buildings in the {what} today", fmt(row_buildings["today"]), "today"],
        [f"Buildings in the {what}, new city", fmt(row_buildings["new_city"]), "plan"],
    ]


def class_rank(grid100, layer: str) -> np.ndarray:
    """The dominant toolkit class of each 100 m cell, 0 very low .. 4 very high; -1 where there is none."""
    shares = np.stack([grid100.zero(f"{layer}:{name}") for name in CLASSES])
    return np.where(shares.sum(0) > 0, shares.argmax(0), -1).astype(np.float32)


def overlay(grid100, project, terrain: dict, blob: Blob, rank: np.ndarray, lowest: float) -> dict:
    """A thin mesh on every second scene terrain vertex where the class rank reaches `lowest`.

    The rank is sampled at the vertices (nearest 100 m cell) and interpolated over the faces, so the view
    can cut it at any threshold and the edge runs smoothly between cells."""
    xy = terrain["xy"][::OVERLAY_STRIDE, ::OVERLAY_STRIDE]
    z = np.maximum(terrain["z"], terrain["water_level"])[::OVERLAY_STRIDE, ::OVERLAY_STRIDE]
    h, w = z.shape
    lon, lat = project.inverse(xy.reshape(-1, 2).astype(np.float64))
    col, row = (~grid100.transform) * (lon, lat)
    r = np.clip(np.floor(row).astype(int), 0, rank.shape[0] - 1)
    c = np.clip(np.floor(col).astype(int), 0, rank.shape[1] - 1)
    outside = (row < 0) | (col < 0) | (row >= rank.shape[0]) | (col >= rank.shape[1])
    at = np.where(outside, -1, rank[r, c]).reshape(h, w)
    on = at >= lowest
    quad = on[:-1, :-1] | on[1:, :-1] | on[:-1, 1:] | on[1:, 1:]
    qr, qc = np.nonzero(quad)
    corners = np.stack([qr * w + qc, (qr + 1) * w + qc, (qr + 1) * w + qc + 1, qr * w + qc + 1], axis=1)
    used, inverse = np.unique(corners, return_inverse=True)
    faces = inverse.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].astype(np.uint32)
    position = np.column_stack([xy.reshape(-1, 2)[used], z.ravel()[used] + OVERLAY_LIFT_M]).astype(np.float32)
    return dict(position=blob.add(position), index=blob.add(faces.ravel()), rank=blob.add(at.ravel()[used].astype(np.float32)))


class Blob:
    """Sections of one binary file, each 4-byte aligned, described in the JSON."""

    def __init__(self):
        self.parts, self.size = [], 0

    def add(self, array: np.ndarray) -> dict:
        data = np.ascontiguousarray(array).tobytes()
        entry = dict(offset=self.size, length=int(array.size), type=str(array.dtype))
        pad = (-len(data)) % 4
        self.parts.append(data + b"\0" * pad)
        self.size += len(data) + pad
        return entry

    def bytes(self) -> bytes:
        return b"".join(self.parts)


def receipts(compare: dict) -> dict:
    return {row["key"]: row for row in compare["rows"]}


def sea_layer(grid, project, blob: Blob, result: dict, compare: dict) -> dict:
    levels = [step["level_m"] for step in result["steps"]]
    permanent = grid.zero("water_occurrence") >= common.PERMANENT_WATER_PERCENT
    elevation = grid["elevation"]
    sea = coast_flood.sea_mask(elevation, permanent)
    first = np.full(elevation.shape, NEVER, dtype=np.uint8)
    for index, level in enumerate(levels):
        wet = (coast_flood.bathtub(elevation, sea, level) > 0) | sea
        first[wet & (first == NEVER)] = index
    code = np.where(
        np.isfinite(elevation), np.clip(np.round((np.nan_to_num(elevation) - ELEV_FROM) / ELEV_STEP), 0, 254), 255
    ).astype(np.uint8)
    # Open sea fades out with distance from land, so the risen sea meets the flooded shore and
    # blends into the scene's own water offshore instead of ending in the raster's rectangle.
    distance = ndimage.distance_transform_edt(permanent)
    lake = permanent & ~sea & (first != NEVER)
    first[lake] += LAKE
    code[lake] = np.clip(np.round(distance[lake]), 0, 254).astype(np.uint8)
    first[sea] = SEA
    code[sea] = np.clip(np.round(distance[sea]), 0, 254).astype(np.uint8)
    mask = np.stack([first, code], axis=-1)  # rows north to south, as the raster
    # The plane: a coarse grid over the raster bounds in scene metres, its texture coordinates the raster's.
    west, south, east, north = grid.bounds
    u, v = np.meshgrid(np.linspace(0, 1, PLANE_SEGMENTS + 1), np.linspace(0, 1, PLANE_SEGMENTS + 1))
    xy = project(west + u * (east - west), north - v * (north - south))
    by_level = {step["level_m"]: step for step in result["design"]["steps"]}
    rows = receipts(compare)
    steps = []
    for step in result["steps"]:
        design = by_level[step["level_m"]]
        if design["residents_in_water_today"] != step["residents_in_water_model"]:
            raise ValueError(f"coast {step['level_m']} m: design and model counts differ")
        steps.append(
            dict(
                value=step["level_m"],
                label=f"+{step['level_m']:.2f} m still water",
                is_=step["is"],
                today=design["residents_in_water_today"],
                plan=design["residents_in_water_plan"],
                buildingsToday=design["buildings_in_water_today"],
                buildingsPlan=design["buildings_in_water_plan"],
                rows=water_rows(
                    design["residents_in_water_today"],
                    design["residents_in_water_plan"],
                    design["buildings_in_water_today"],
                    design["buildings_in_water_plan"],
                ),
            )
        )
    # Between +3.0 and +3.517 m the bathtub joins Lake Union and Lake Washington to the sea across the
    # Ballard Locks; whether it should is open in #i123 (docs/issue-board.md).
    steps[-1]["caveat"] = (
        "At this level the model joins Lake Union and Lake Washington to the sea across the Ballard Locks; "
        "#i123 checks that connection"
    )
    for key, level in [("coast.rise", levels[2]), ("coast.top", levels[-1])]:
        row, step = rows.get(key + ".residents"), next(s for s in steps if s["value"] == level)
        if row and (row["today"], row["new_city"]) != (step["today"], step["plan"]):
            raise ValueError(f"{key}: compare.json differs from coast_flood.json")
    return dict(
        id="sea",
        label="Sea level and storm tide",
        kind="plane",
        unit="m",
        scale=dict(min=0.0, max=levels[-1], note="0-10 is linear from 0 m to the toolkit's worst case"),
        steps=steps,
        model=result["kind"],
        source="data/hazards/seattle/coast_flood.json",
        receipt=result["receipt_record"],
        assumptions=result["assumptions"],
        mask=dict(
            width=int(mask.shape[1]), height=int(mask.shape[0]), data=blob.add(mask), elevFrom=ELEV_FROM, elevStep=ELEV_STEP
        ),
        plane=dict(segments=PLANE_SEGMENTS, xy=blob.add(xy.astype(np.float32))),
    )


def river_layer(grid, project, terrain: dict, blob: Blob, result: dict, compare: dict) -> dict:
    keys = [key for key, _, _ in river_flood.STEPS]
    bands = {key: band for key, band, _ in river_flood.STEPS}
    z = np.maximum(terrain["z"], terrain["water_level"])
    h, w = z.shape
    lon, lat = project.inverse(terrain["xy"].reshape(-1, 2).astype(np.float64))
    # Depth at every scene vertex, bilinear in the 20 m raster so the edge follows the ground smoothly.
    inv = ~grid.transform
    col, row = inv * (lon, lat)
    depth = {}
    for key in keys:
        raw = np.clip(np.nan_to_num(grid[bands[key]]), 0, None)
        depth[key] = map_coordinates(raw, [row - 0.5, col - 0.5], order=1, mode="constant", cval=0).reshape(h, w)
    wet = depth[keys[-1]] > 0.02
    quad = wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]
    r, c = np.nonzero(quad)
    corners = np.stack([r * w + c, (r + 1) * w + c, (r + 1) * w + c + 1, r * w + c + 1], axis=1)
    used, inverse = np.unique(corners, return_inverse=True)
    faces = inverse.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].astype(np.uint32)
    ground = z.ravel()[used]
    position = np.column_stack([terrain["xy"].reshape(-1, 2)[used], ground]).astype(np.float32)
    levels = []
    for key in keys:
        d = depth[key].ravel()[used]
        surface = np.where(d > 0.02, ground + d, ground - DRY_BELOW_M)
        levels.append(blob.add(np.round(surface - ground + DRY_BELOW_M, 2).astype(np.float32)))
    rows = receipts(compare)
    by_key = {step["key"]: step for step in result["design"]["steps"]}
    steps = []
    for step in result["steps"]:
        design, row = by_key[step["key"]], rows.get(f"river.{step['key']}.residents")
        if design["residents_in_water_today"] != step["residents_in_water"]:
            raise ValueError(f"river {step['key']}: design and run counts differ")
        if row and (row["today"], row["new_city"]) != (design["residents_in_water_today"], design["residents_in_water_plan"]):
            raise ValueError(f"river {step['key']}: compare.json differs from river_flood.json")
        steps.append(
            dict(
                value=RIVER_NOTCHES[step["key"]],
                label=f"1 in {step['return_period_years']} years",
                is_=f"toolkit depth map {step['toolkit_layer']}, deepest {step['max_depth_m']} m",
                today=design["residents_in_water_today"],
                plan=design["residents_in_water_plan"],
                buildingsToday=design["buildings_in_water_today"],
                buildingsPlan=design["buildings_in_water_plan"],
                rows=water_rows(
                    design["residents_in_water_today"],
                    design["residents_in_water_plan"],
                    design["buildings_in_water_today"],
                    design["buildings_in_water_plan"],
                ),
            )
        )
    return dict(
        id="river",
        label="River flood",
        kind="mesh",
        unit="notch",
        scale=dict(min=0, max=10, note="0 dry, 3 the 1-in-10-year map, 7 the 1-in-100, 10 the 1-in-500; drawn blended between"),
        steps=steps,
        model=result["kind"] if "kind" in result else "toolkit depth maps (JRC), no model of ours",
        source="data/hazards/seattle/river_flood.json",
        receipt=result["receipt_record"],
        assumptions=result["assumptions"],
        mesh=dict(
            position=blob.add(position),
            index=blob.add(faces.ravel()),
            dryBelow=DRY_BELOW_M,
            levels=levels,
        ),
    )


def quake_layer(grid100, project, terrain: dict, blob: Blob, compare: dict) -> dict:
    ground = json.loads((HAZARDS / "ground.json").read_text())
    quake = json.loads((AGENT / "quake.json").read_text())
    by_class = {row["class"]: row["residents"] for row in ground["classes"]["liquefaction"]["by_class"]}
    rows = receipts(compare)
    zone_residents, zone_buildings = rows["zone.liquefaction.residents"], rows["zone.liquefaction.buildings"]
    # The toolkit's liquefaction zone is the high and very high classes: check it before calling notch 6 the zone.
    if abs(by_class["high"] + by_class["very high"] - zone_residents["today"]) > 1:
        raise ValueError("liquefaction zone is not the high and very high classes")
    if round(quake["liquefaction"]["residents_in_zone_plan"]) != round(zone_residents["new_city"]):
        raise ValueError("quake.json and compare.json differ on the liquefaction zone in the new city")
    pga = ground["quake"]
    shaking = (
        f"475-year shaking {pga['pga_g_min']}-{pga['pga_g_max']} g on rock across the whole city "
        "(5 km cells: one value, not a street map); the classes say where the ground is prone to liquefy"
    )
    inspect_today, inspect_plan = quake["triage_today"], quake["triage"]
    steps = [
        dict(
            value=QUAKE_NOTCHES["very high"],
            label="Very high liquefaction class",
            is_=shaking,
            rows=[["Residents on very high ground today", fmt(by_class["very high"]), "today"]],
            caveat="Toolkit classes for today's residents; no new-city count per class",
        ),
        dict(
            value=QUAKE_NOTCHES["high"],
            label="High and very high: the liquefaction zone",
            is_=shaking,
            rows=zone_rows(zone_residents, zone_buildings, "zone")
            + [
                ["Days to inspect every building today", fmt(inspect_today["days_to_inspect_all"]), "today"],
                ["Days to inspect every building, new city", fmt(inspect_plan["days_to_inspect_all"]), "plan"],
            ],
        ),
        dict(
            value=QUAKE_NOTCHES["moderate"],
            label="Moderate and up",
            is_=shaking,
            rows=[
                [
                    "Residents on moderate or worse ground today",
                    fmt(by_class["moderate"] + by_class["high"] + by_class["very high"]),
                    "today",
                ]
            ],
            caveat="Sum of three toolkit classes from ground.json; no new-city count per class",
        ),
    ]
    return dict(
        id="quake",
        label="Earthquake",
        kind="ground",
        unit="notch",
        scale=dict(min=0, max=10, note="3 very high liquefaction ground, 6 high and up (the toolkit's zone), 10 moderate and up; the camera shake is illustrative"),
        steps=steps,
        model="toolkit liquefaction classes (1 km susceptibility) and shaking; inspection queue from the response agent's quake run",
        source="data/hazards/seattle/ground.json, response_agent/results/seattle/quake.json, compare.json",
        receipt=compare["receipt_record"],
        assumptions=ground.get("assumptions", []),
        # Notch -> lowest class rank drawn, interpolated: 0 none, 3 very high, 6 high, 10 moderate.
        threshold=[[0, 5.0], [3, 3.5], [6, 2.5], [10, 1.5]],
        colors=["#f2c14e", "#f2c14e", "#f59e3a", "#e8572e", "#c81d3a"],
        shake=True,
        overlay=overlay(grid100, project, terrain, blob, class_rank(grid100, "liquefaction"), 1.5),
    )


def landslide_layer(grid100, project, terrain: dict, blob: Blob, compare: dict) -> dict:
    replay = json.loads((AGENT / "landslide_replay.json").read_text())
    slopes = json.loads((AGENT / "slopes.geojson").read_text())["features"]
    rows = receipts(compare)
    days = replay["days"]
    today = sum(f["properties"]["residents_today"] for f in slopes)
    plan = sum(f["properties"]["residents_plan"] for f in slopes)
    lon = np.array([f["geometry"]["coordinates"][0] for f in slopes])
    lat = np.array([f["geometry"]["coordinates"][1] for f in slopes])
    xy = project(lon, lat)
    z = np.maximum(terrain["z"], terrain["water_level"])
    # Terrain height under each slope: the nearest scene terrain vertex.
    flat = terrain["xy"].reshape(-1, 2)
    nearest = [int(np.argmin(((flat - p) ** 2).sum(1))) for p in xy]
    points = [
        dict(
            id=f["properties"]["id"],
            x=round(float(p[0]), 1),
            y=round(float(p[1]), 1),
            z=round(float(z.ravel()[i]), 1),
            radius=round(float(np.sqrt(f["properties"]["cells"] * 1e4 / np.pi)), 1),
        )
        for f, p, i in zip(slopes, xy, nearest)
    ]
    steps = []
    for index, day in enumerate(days):
        order = day["orders"][0] if day["orders"] else None
        if order and order["residents"] != round(plan):
            raise ValueError(f"{day['date']}: order residents differ from slopes.geojson")
        day_rows = [
            ["Rain that day", f"{day['rain_mm']:.1f} mm", None],
            ["Rain, last 3 days", f"{day['p3_mm']:.0f} mm", None],
            ["Rain, last 15 days", f"{day['p15_mm']:.0f} mm", None],
            ["Landslides recorded that day", fmt(day["landslides_recorded"]), None],
        ]
        if order:
            day_rows += [
                [f"Order to {len(slopes)} slopes", order["order"], None],
                ["Residents on the slopes today", fmt(today), "today"],
                ["Residents on the slopes, new city", fmt(plan), "plan"],
            ]
        steps.append(
            dict(
                value=round(1 + index * 9 / (len(days) - 1), 4),
                label=f"{day['date']}, day {index + 1} of {len(days)}",
                is_=(f"order: {order['order']}. {order['what']}" if order else "no order"),
                tier=day["tier"],
                rain=day["rain_mm"],
                rows=day_rows,
            )
        )
    return dict(
        id="landslide",
        label="Landslide",
        kind="ground",
        unit="notch",
        scale=dict(min=0, max=10, note="1-10 walk the 15 days of the recorded storm of 22 December 1996 to 5 January 1997 (the rain that brought 187 landslides on 1 January)"),
        steps=steps,
        model="our landslide guardian replayed on recorded rain; the rule reads city-wide rain, so every slope gets the same order; toolkit landslide zone",
        source="response_agent/results/seattle/landslide_replay.json, slopes.geojson, compare.json",
        receipt=compare["receipt_record"],
        assumptions=["Slopes, orders and thresholds are our model; rain and landslide counts are recorded for the event"],
        # The zone is fixed: shown at every notch above 0, with its scored rows.
        threshold=[[0, 5.0], [0.5, 2.5], [10, 2.5]],
        colors=["#c9a46b", "#c9a46b", "#b7834a", "#9a5a2e", "#7a3418"],
        context=zone_rows(rows["zone.landslide.residents"], rows["zone.landslide.buildings"], "toolkit landslide zone"),
        tiers={"none": "#78c88c", "advisory": "#fad25a", "watch": "#ff9628", "evacuate": "#e63c3c"},
        slopes=points,
        rainField=True,
        overlay=overlay(grid100, project, terrain, blob, class_rank(grid100, "landslide"), 2.5),
    )


def build(source: Path, out: Path) -> dict:
    meta = json.loads((source / "meta.json").read_text())
    plan = json.loads((out / "seattle-plan.json").read_text())
    if np.max(np.abs(np.subtract(meta["origin_lonlat"], plan["origin"]))) > 1e-9:
        raise ValueError("Terrain input and seattle-plan.json have different origins")
    project = prep.Projector(32610, *meta["origin_lonlat"])
    terrain = dict(np.load(source / "terrain.npz"))
    city = common.city_config("seattle")
    grid = common.read_mosaic(city["grids_20m"])
    grid100 = common.read_grid(city["grid_100m_hazards"])
    compare = json.loads((HAZARDS / "compare.json").read_text())
    blob = Blob()
    layers = [
        sea_layer(grid, project, blob, json.loads((HAZARDS / "coast_flood.json").read_text()), compare),
        river_layer(grid, project, terrain, blob, json.loads((HAZARDS / "river_flood.json").read_text()), compare),
        quake_layer(grid100, project, terrain, blob, compare),
        landslide_layer(grid100, project, terrain, blob, compare),
    ]
    info = dict(
        city="seattle",
        planId=plan["planId"],
        bin="seattle-hazards.bin",
        compare=dict(source="data/hazards/seattle/compare.json", receipt=compare["receipt_record"]),
        note="Water of our hazard runs in scene metres (#i124). Numbers copied from the run files; the view computes none.",
        hazards=layers,
    )
    (out / "seattle-hazards.bin").write_bytes(blob.bytes())
    (out / "seattle-hazards.json").write_text(json.dumps(info, separators=(",", ":"), allow_nan=False))
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--input", type=Path, default=ROOT / "runs/model3d/seattle-2080/input")
    parser.add_argument("--out", type=Path, default=ROOT / "twin/public/data/seattle")
    args = parser.parse_args()
    if not (args.input / "terrain.npz").exists() or not (args.out / "seattle-plan.json").exists():
        print("future_hazards: no Seattle 2080 model yet (run tools/model3d/future.py first); skipped")
        sys.exit(0)
    info = build(args.input, args.out)
    for layer in info["hazards"]:
        print(layer["id"], [(s["label"], [r[1] for r in s["rows"] if r[2]]) for s in layer["steps"]][:4])
    print("wrote", args.out / "seattle-hazards.json", (args.out / "seattle-hazards.bin").stat().st_size, "bytes")
