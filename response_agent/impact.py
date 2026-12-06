"""From a water level to what it reaches: residents, roads, buildings, substations.

One raster does the work: for every cell of the toolkit's elevation grid, the lowest sea level
at which the cell is under water. A cell floods when it lies below the level and is connected
to permanent water (the toolkit's rule for permanent water: wet in 75% of months or more).
This is the "bathtub" model of docs/research/simulation-experiments.md: no flow, no defences,
no drainage. The level that best reproduces the toolkit's own `flood_coast` zone is reported
as `worst_case_level_m`; that match is our reading, not a toolkit statement.

Every road, building and substation of the toolkit's exports then gets the level at which
water reaches it. The elevation is a surface model (roofs and tree crowns), so a feature takes
the lowest value of the 3 by 3 cells around each of its points, not the cell under it.

What is toolkit data: elevation, population, flood_coast, water_occurrence, the features.
What is ours: the flood level per cell and per feature, and everything counted from it.
"""

import json
import pickle
from pathlib import Path

import numpy as np
import rasterio
from scipy import ndimage

import cities

CACHE = Path(__file__).resolve().parent / "cache"
STEP, TOP = 0.1, 8.0
LEVELS = np.round(np.arange(0.0, TOP + STEP / 2, STEP), 2)
NEVER = np.float32(99.0)


def flood_level_raster(elev: np.ndarray, permanent_water: np.ndarray) -> np.ndarray:
    """Lowest level (m) at which each cell floods; NEVER where it stays dry up to TOP; -1 on permanent water."""
    out = np.full(elev.shape, NEVER, dtype="float32")
    known = np.isfinite(elev)
    for level in LEVELS[::-1]:
        low = ((elev <= level) & known) | permanent_water
        labels, _ = ndimage.label(low, structure=np.ones((3, 3)))
        wet = np.unique(labels[permanent_water])
        out[np.isin(labels, wet[wet > 0])] = level
    out[permanent_water] = -1.0
    return out


def iou(a: np.ndarray, b: np.ndarray) -> float:
    return float((a & b).sum() / max((a | b).sum(), 1))


def ring_area_centroid(ring: list, lat0: float) -> tuple[float, float, float]:
    """Area in m2 and centroid of a lon/lat ring (shoelace on a local metric plane)."""
    pts = np.asarray(ring, dtype="float64")[:, :2]
    x = pts[:, 0] * 111320.0 * np.cos(np.deg2rad(lat0))
    y = pts[:, 1] * 110574.0
    cross = x[:-1] * y[1:] - x[1:] * y[:-1]
    return abs(float(cross.sum())) / 2.0, float(pts[:, 0].mean()), float(pts[:, 1].mean())


def line_km(coords: np.ndarray, lat0: float) -> float:
    dx = np.diff(coords[:, 0]) * 111.32 * np.cos(np.deg2rad(lat0))
    dy = np.diff(coords[:, 1]) * 110.574
    return float(np.hypot(dx, dy).sum())


class Sampler:
    def __init__(self, raster: np.ndarray, transform):
        self.raster, self.inv = raster, ~transform

    def at(self, lon, lat) -> np.ndarray:
        col, row = self.inv * (np.asarray(lon, dtype="float64"), np.asarray(lat, dtype="float64"))
        row, col = np.floor(row).astype(int), np.floor(col).astype(int)
        inside = (row >= 0) & (row < self.raster.shape[0]) & (col >= 0) & (col < self.raster.shape[1])
        out = np.full(row.shape, np.nan, dtype="float32")
        out[inside] = self.raster[row[inside], col[inside]]
        return out


def features(path: Path) -> list[dict]:
    return json.loads(Path(path).read_text())["features"]


def build(city_id: str, refresh: bool = False) -> dict:
    cache = CACHE / f"impact_{city_id}.pkl"
    if cache.exists() and not refresh:
        with open(cache, "rb") as handle:
            return pickle.load(handle)
    ex = cities.exports(city_id)
    with rasterio.open(ex["grid"]["path"]) as src:
        band = {name: src.read(i + 1).astype("float32") for i, name in enumerate(src.descriptions)}
        transform, bounds = src.transform, src.bounds
    lat0 = (bounds.top + bounds.bottom) / 2
    pop = np.nan_to_num(band["population"])  # residents per cell: the raw sum equals check_city (checked for Lisbon)
    water = np.nan_to_num(band["water_occurrence"]) >= 75
    level = flood_level_raster(band["elevation"], water)
    land = ~water
    toolkit_zone = (np.nan_to_num(band["flood_coast"]) >= 0.5) & land
    cell_km2 = abs(transform.a) * 111.32 * np.cos(np.deg2rad(lat0)) * abs(transform.e) * 110.574

    curve = []
    for lv in LEVELS:
        flooded = (level <= lv) & land
        curve.append(
            {
                "level_m": float(lv),
                "residents": round(float(pop[flooded].sum())),
                "km2": round(float(flooded.sum() * cell_km2), 2),
                "iou_with_toolkit_flood_coast": round(iou(flooded, toolkit_zone), 3),
            }
        )
    has_zone = bool(toolkit_zone.any())
    best = max(curve, key=lambda row: row["iou_with_toolkit_flood_coast"]) if has_zone else None

    # Ground beside a feature: lowest flood level of the 3 by 3 cells, ignoring open water.
    ground = ndimage.minimum_filter(np.where(water, NEVER, level), size=3)
    sample = Sampler(ground, transform)

    roads = []
    for item in ex["features"].get("roads", []):
        for feat in features(item["path"]):
            geom = feat["geometry"]
            if geom["type"] != "LineString":
                continue
            xy = np.asarray(geom["coordinates"], dtype="float64")[:, :2]
            reach = sample.at(xy[:, 0], xy[:, 1])
            if np.all(np.isnan(reach)):
                continue
            props = feat["properties"]
            roads.append(
                {
                    "id": props.get("id"), "name": props.get("name"), "class": props.get("class"),
                    "floods_at_m": float(np.nanmin(reach)), "km": line_km(xy, lat0), "xy": xy,
                }
            )  # fmt: skip

    buildings = []
    for item in ex["features"].get("buildings", []):
        for feat in features(item["path"]):
            geom = feat["geometry"]
            ring = geom["coordinates"][0] if geom["type"] == "Polygon" else geom["coordinates"][0][0]
            area, lon, lat = ring_area_centroid(ring, lat0)
            props = feat["properties"]
            buildings.append((lon, lat, area, props.get("num_floors") or 0, props.get("height_m") or 0))
    b = np.asarray(buildings, dtype="float64").reshape(-1, 5)
    b_reach = sample.at(b[:, 0], b[:, 1]) if len(b) else np.array([])
    zone_at = Sampler(np.nan_to_num(band["flood_coast"]), transform)
    river_at = Sampler(np.nan_to_num(band.get("flood_river:in_zone", np.zeros_like(pop))), transform)

    substations = []
    for item in ex["features"].get("substations", []):
        for feat in features(item["path"]):
            geom = feat["geometry"]
            if geom["type"] == "Point":
                lon, lat = geom["coordinates"][:2]
            else:
                ring = geom["coordinates"][0] if geom["type"] == "Polygon" else geom["coordinates"][0][0]
                _, lon, lat = ring_area_centroid(ring, lat0)
            reach = sample.at([lon], [lat])[0]
            if np.isnan(reach):
                continue
            substations.append({"name": feat["properties"].get("name"), "lon": lon, "lat": lat, "floods_at_m": float(reach)})

    result = {
        "city": city_id,
        "receipts": {
            "grid": ex["grid"]["call_id"],
            **{kind: [i["call_id"] for i in items] for kind, items in ex["features"].items()
               if kind in ("roads", "buildings", "substations")},
        },  # fmt: skip
        "grid_file": str(ex["grid"]["path"].relative_to(cities.ROOT)),
        "cell_m": ex["cell_m"],
        "transform": transform,
        "shape": level.shape,
        "lat0": lat0,
        "flood_level": level,
        "population": pop,
        "residents_in_grid": round(float(pop.sum())),
        "curve": curve,
        "worst_case_level_m": best["level_m"] if best else None,
        "worst_case_match_iou": best["iou_with_toolkit_flood_coast"] if best else None,
        "toolkit_zone_residents": round(float((pop * np.nan_to_num(band["flood_coast"]))[land].sum())),
        "roads": roads,
        "buildings": {
            "lon": b[:, 0], "lat": b[:, 1], "area_m2": b[:, 2], "floors": b[:, 3], "height_m": b[:, 4],
            "floods_at_m": b_reach,
            "in_toolkit_flood_zone": (zone_at.at(b[:, 0], b[:, 1]) >= 0.5) | (river_at.at(b[:, 0], b[:, 1]) >= 0.5),
        },  # fmt: skip
        "substations": substations,
    }
    CACHE.mkdir(exist_ok=True)
    with open(cache, "wb") as handle:
        pickle.dump(result, handle)
    return result


if __name__ == "__main__":
    import sys
    import time

    for name in sys.argv[1:]:
        t0 = time.time()
        res = build(name, refresh=True)
        roads_hit = sum(r["floods_at_m"] <= (res["worst_case_level_m"] or 3) for r in res["roads"])
        print(
            name, f"{time.time() - t0:.0f} s", "worst case", res["worst_case_level_m"], "iou", res["worst_case_match_iou"],
            "toolkit zone residents", res["toolkit_zone_residents"], "roads", len(res["roads"]), "reached", roads_hit,
            "buildings", len(res["buildings"]["lon"]), "substations", len(res["substations"]),
        )  # fmt: skip
        print([(c["level_m"], c["residents"], c["iou_with_toolkit_flood_coast"]) for c in res["curve"][::5]])
