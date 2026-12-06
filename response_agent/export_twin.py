"""Export the replay of a city for the twin: what the time slider needs besides timeline.json (#i38).

    uv run python export_twin.py san_francisco

Reads results/<city>/timeline.json (written by run.py) and rebuilds the impact tables and the
standing plan of the same city, then writes results/<city>/twin/:

    replay.json        the timeline plus every asset of the plan with its place, and the grid's frame
    flood_level.png    per cell the lowest water level at which it floods (impact.py), one byte:
                       0..80 = level in steps of 0.1 m, 250 = dry up to 8 m, 251 = permanent water,
                       255 = no data. On a Web Mercator grid, which is what the map draws
    roads.geojson      the road segments of the plan's road groups, each with the level of its group

Nothing here decides anything: the orders, their hours and their outcomes are copied from
timeline.json. The script refuses to write when the plan it rebuilds does not match the
timeline (another grid, another worst-case level), so the map never shows another plan than
the one that was replayed.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds

import impact
import plan

HERE = Path(__file__).resolve().parent
DRY, WATER, NO_DATA = 250, 251, 255


def encode_levels(level: np.ndarray) -> np.ndarray:
    """Flood level per cell as one byte (see the module text)."""
    out = np.full(level.shape, NO_DATA, dtype="uint8")
    known = np.isfinite(level)
    wet = known & (level >= 0) & (level < impact.NEVER)
    out[wet] = np.round(level[wet] * 10).astype("uint8")
    out[known & (level >= impact.NEVER)] = DRY
    out[known & (level < 0)] = WATER
    return out


def to_mercator(codes: np.ndarray, transform) -> tuple[np.ndarray, list[float]]:
    """The byte grid on Web Mercator (nearest cell, nothing averaged) and its lon/lat bounds."""
    height, width = codes.shape
    left, top = transform.c, transform.f
    right, bottom = left + width * transform.a, top + height * transform.e
    dst_transform, dst_w, dst_h = calculate_default_transform("EPSG:4326", "EPSG:3857", width, height, left, bottom, right, top)
    out = np.full((dst_h, dst_w), NO_DATA, dtype="uint8")
    reproject(
        source=codes, destination=out, src_transform=transform, src_crs="EPSG:4326", src_nodata=NO_DATA,
        dst_transform=dst_transform, dst_crs="EPSG:3857", dst_nodata=NO_DATA, resampling=Resampling.nearest,
    )  # fmt: skip
    x0, y1 = dst_transform.c, dst_transform.f
    x1, y0 = x0 + dst_w * dst_transform.a, y1 + dst_h * dst_transform.e
    return out, [round(v, 6) for v in transform_bounds("EPSG:3857", "EPSG:4326", x0, y0, x1, y1)]


def road_features(roads: list[dict], top_m: float) -> list[dict]:
    """The segments of the plan's road groups (plan.py groups them by the 0.1 m step at which water reaches them)."""
    out = []
    for road in roads:
        if 0 <= road["floods_at_m"] <= top_m:
            out.append(
                {
                    "type": "Feature",
                    "properties": {"g": round(road["floods_at_m"], 1), "name": road["name"], "class": road["class"]},
                    "geometry": {"type": "LineString", "coordinates": [[round(float(x), 5), round(float(y), 5)] for x, y in road["xy"]]},
                }
            )
    return out


def build(city_id: str) -> dict:
    out_dir = HERE / "results" / city_id
    timeline = json.loads((out_dir / "timeline.json").read_text())
    worst = timeline["scenario"]["worst_case_level_m"]
    hit = impact.build(city_id)
    if hit["receipts"] != timeline["sources"]["toolkit, with receipts"]["call_ids"]:
        raise SystemExit(f"{city_id}: the toolkit exports found now are not the ones timeline.json was replayed on; run run.py again")
    standing = plan.build(hit, worst)
    counted = {kind: sum(a.kind == kind for a in standing["assets"]) for kind in ("zone", "substation", "roads")}
    if counted != timeline["plan"]["assets"]:
        raise SystemExit(f"{city_id}: the plan rebuilt here {counted} is not the plan of timeline.json {timeline['plan']['assets']}")

    acted = {a["target"]: a for a in timeline["actions"] if a["kind"] != "all_clear"}
    start_level = max(row["level_m"] for row in timeline["series"][: timeline["scenario"]["spin_up_hours"] + 1])
    assets = []
    for asset in standing["assets"]:
        act = acted.get(asset.name)
        if act and abs(act["floods_at_m"] - asset.floods_at_m) > 1e-6:
            raise SystemExit(f"{city_id}: {asset.name} floods at {asset.floods_at_m} here and at {act['floods_at_m']} in timeline.json")
        assets.append(
            {
                "name": asset.name, "kind": asset.kind, "floods_at_m": round(float(asset.floods_at_m), 2),
                "needs_lead_h": round(float(asset.lead_h), 2), "facts": asset.facts,
                # Left out of the scoring by run.py: under water in the first hours of the scenario already.
                "wet_at_start": bool(asset.floods_at_m <= start_level),
            }
        )  # fmt: skip

    codes, bounds = to_mercator(encode_levels(hit["flood_level"]), hit["transform"])
    twin_dir = out_dir / "twin"
    twin_dir.mkdir(exist_ok=True)
    Image.fromarray(codes, mode="L").save(twin_dir / "flood_level.png", optimize=True)
    roads = road_features(hit["roads"], worst + plan.ASSUMPTIONS["zone_band_m"])
    (twin_dir / "roads.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": roads}, separators=(",", ":"), ensure_ascii=False) + "\n")
    replay = {
        **timeline,
        "assets": assets,
        "grid": {
            "file": "flood_level.png", "width": int(codes.shape[1]), "height": int(codes.shape[0]), "bounds": bounds,
            "cell_m": hit["cell_m"], "level_step_m": 0.1, "codes": {"dry": DRY, "permanent_water": WATER, "no_data": NO_DATA},
            "what": "lowest water level at which a cell floods: our bathtub model on the toolkit's elevation and permanent water",
        },
        "roads": {"file": "roads.geojson", "segments": len(roads)},
        "residents_in_grid": hit["residents_in_grid"],
    }  # fmt: skip
    (twin_dir / "replay.json").write_text(json.dumps(replay, indent=1, ensure_ascii=False) + "\n")
    return replay


if __name__ == "__main__":
    for name in sys.argv[1:]:
        done = build(name)
        size = {p.name: p.stat().st_size for p in sorted((HERE / "results" / name / "twin").iterdir())}
        print(name, "grid", done["grid"]["width"], "x", done["grid"]["height"], "assets", len(done["assets"]), "road segments", done["roads"]["segments"], size)
