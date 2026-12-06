"""Exposure counter (#i15): residents and buildings in each worst-case zone, today against a design.

One row per hazard of the brief, heat included: residents, buildings (footprints of export_features)
and built m2 (the toolkit's built_surface layer) inside the zone, for today's city and for a design.
Works for every city in citybench.CITIES; the city is a parameter, nothing here prefers one.

The zones are the `in_zone` shares of the logged 100 m grids, the same files tools/citybench.py reads.
Today's residents and built m2 are checked against check_city and must agree within TOLERANCE.

A design is one of
  --design-grid plan.tif     residents per 100 m cell after the design, on the city's grid
                             (the output of tools/rehousing.py)
  --design design.geojson    every building of the city after the design, same schema as the toolkit's
                             buildings plus `residents` (and optionally `built_m2`) per feature
                             (--write-buildings writes today's city in this schema, as a start)

Run:  uv run python tools/exposure.py --city san_francisco
      uv run python tools/exposure.py --city kochi --design-grid data/rehousing/kochi-plan.tif
      uv run python tools/exposure.py --city kochi --design my-design.geojson --name my-design
      add --write for data/exposure/, --log for receipts of our own numbers
Method, rules and results: docs/research/exposure-counter.md
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citybench  # noqa: E402

# Rows of the table. "scored": a move inside the city can lower it. Heat is city-wide where it occurs
# and quake shaking is compared through liquefaction (check_city: "via liquefaction"); both are shown.
HAZARDS = [
    ("flood_river", "flood_river:in_zone", "River flood, 1 in 500 years", True),
    ("flood_coast", "flood_coast", "Storm tide 1 in 1000 years plus sea level 2100", True),
    ("liquefaction", "liquefaction:in_zone", "Quake: liquefaction", True),
    ("landslide", "landslide:in_zone", "Landslide", True),
    ("wildfire", "wildfire:in_zone", "Wildfire", True),
    ("hot_days", "hot_days:in_zone", "Heat 2041 to 2060, high emissions", False),
    ("quake_pga", "quake_pga:in_zone", "Quake: shaking (compared via liquefaction)", False),
]
TOLERANCE = 0.001  # our count of today's city may differ from check_city by 0.1% of the row, or 1 resident / 1 m2
FLOOR_HEIGHT_M = 3.0  # assumption: one storey per 3 m of building height, to weight residents by floor area

# call_ids of the logged whole-city export_features(kind=buildings) calls. A city without an entry
# gets residents and built m2 only, until its footprints are exported (5 toolkit calls at most).
BUILDINGS = {
    "kochi": ["8f6e091e364e419c"],
    # over 150,000 buildings: the toolkit cut the boundary into four parts, one of them empty (53900cf4a288346b)
    "san_francisco": ["f8c505d4981b17bd", "c0b6148264f030ad", "ac878ca246c4084a"],
    "lisbon": ["bbc9d38530bb3598"],
    # 300,581 buildings in the four child areas of the boundary (#i58)
    "seattle": ["9a3189f8c2b1a511", "f7f7bae6c1351f45", "c8da7baf8f53693d", "2b08578da35d5e94"],
    "hamburg": ["097f83514193d212", "bfb3f4bbe0369567", "d459b2e6d114ce88", "2476c1dc610c4357"],
}


# --- buildings -----------------------------------------------------------------------


def ring_area_m2(ring: list) -> float:
    """Area of a lon/lat ring in m2 (shoelace on a local flat projection; fine for a building)."""
    pts = np.asarray(ring, dtype="float64")[:, :2]
    middle = pts[:-1].mean(axis=0)  # centred first: the shoelace sum loses digits on raw degrees
    x = (pts[:, 0] - middle[0]) * 111_320.0 * np.cos(np.radians(middle[1]))
    y = (pts[:, 1] - middle[1]) * 111_132.0
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2.0)


def footprint(geometry: dict) -> tuple[float, float, float] | None:
    """(lon, lat, area m2) of a Polygon or MultiPolygon: the point is the mean corner of the largest part."""
    if not geometry or geometry.get("type") not in ("Polygon", "MultiPolygon"):
        return None
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    total, largest, point = 0.0, -1.0, None
    for rings in polygons:
        if not rings or len(rings[0]) < 4:
            continue
        area = ring_area_m2(rings[0]) - sum(ring_area_m2(hole) for hole in rings[1:] if len(hole) >= 4)
        total += max(area, 0.0)
        if area > largest:
            outer = np.asarray(rings[0][:-1], dtype="float64")[:, :2]
            largest, point = area, outer.mean(axis=0)
    return None if point is None else (float(point[0]), float(point[1]), total)


def floors(properties: dict) -> float:
    if properties.get("num_floors"):
        return max(1.0, float(properties["num_floors"]))
    if properties.get("height_m"):
        return max(1.0, round(float(properties["height_m"]) / FLOOR_HEIGHT_M))
    return 1.0  # no height in the data: counted as one storey


def read_buildings(paths: list[Path]) -> dict[str, np.ndarray | list]:
    """Footprints of one or more building files as flat arrays. A building in two files counts once."""
    lon, lat, area, floor_count, residents, built, real, features, seen = [], [], [], [], [], [], [], [], set()
    for path in paths:
        for feature in json.loads(path.read_text())["features"]:
            key = feature.get("id") or (feature.get("properties") or {}).get("id")
            if key is not None and key in seen:
                continue
            seen.add(key)
            shape = footprint(feature.get("geometry"))
            if shape is None:
                continue
            props = feature.get("properties") or {}
            lon.append(shape[0])
            lat.append(shape[1])
            area.append(shape[2])
            floor_count.append(floors(props))
            residents.append(float(props["residents"]) if props.get("residents") is not None else np.nan)
            built.append(float(props["built_m2"]) if props.get("built_m2") is not None else np.nan)
            real.append(0.0 if props.get("placeholder") else 1.0)  # a placeholder carries residents, it is no building
            features.append(feature)
    return {"lon": np.array(lon), "lat": np.array(lat), "area_m2": np.array(area), "floors": np.array(floor_count),
            "residents": np.array(residents), "built_m2": np.array(built), "is_building": np.array(real), "features": features}


def cell_index(lon: np.ndarray, lat: np.ndarray, transform, shape: tuple[int, int]) -> np.ndarray:
    """Flat index of the grid cell under each point, -1 outside the grid."""
    col = np.floor((lon - transform.c) / transform.a).astype(int)
    row = np.floor((transform.f - lat) / -transform.e).astype(int)
    ok = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
    return np.where(ok, row * shape[1] + col, -1)


def per_cell(index: np.ndarray, weights: np.ndarray, size: int) -> np.ndarray:
    ok = index >= 0
    return np.bincount(index[ok], weights=weights[ok], minlength=size).astype("float64")


def apportion(population: np.ndarray, index: np.ndarray, floor_area: np.ndarray) -> tuple[np.ndarray, float]:
    """Residents per building: each cell's residents split over the buildings standing on it, by floor
    area. Returns them and the residents of cells that hold no footprint (they stay on the grid)."""
    people = np.nan_to_num(population.ravel())
    weight_cell = per_cell(index, floor_area, people.size)
    ok = index >= 0
    safe = np.where(ok, index, 0)
    share = np.where(ok & (weight_cell[safe] > 0), floor_area / np.where(weight_cell[safe] > 0, weight_cell[safe], 1.0), 0.0)
    return share * people[safe], float(people[weight_cell == 0].sum())


# --- the count, on plain arrays --------------------------------------------------------


def tally(bands: dict[str, np.ndarray], inside: np.ndarray, people: np.ndarray, built: np.ndarray | None,
          buildings: np.ndarray | None, footprint_m2: np.ndarray | None) -> dict:
    """Per hazard: the sum over cells of (what stands on the cell) times (the cell's share in the zone).
    All arrays have the grid's shape; `inside` marks the cells of the city. None means "not counted"."""
    def masked(values):
        return None if values is None else np.where(inside, np.nan_to_num(values), 0.0)

    layers = {"residents": masked(people), "built_m2": masked(built), "buildings": masked(buildings),
              "footprint_m2": masked(footprint_m2)}
    out = {"total": {name: (None if v is None else float(v.sum())) for name, v in layers.items()}, "hazards": {}}
    shares = []
    for key, band, _, scored in HAZARDS:
        if band not in bands:
            continue
        known = inside & ~np.isnan(bands[band])
        zone = np.where(known, bands[band], 0.0)
        row = {name: (None if v is None else float((v * zone).sum())) for name, v in layers.items()}
        row["not_modelled"] = {name: (None if v is None else float(v[inside & ~known].sum())) for name, v in layers.items()}
        out["hazards"][key] = row
        if scored:
            shares.append(zone)
    # A resident or building in two zones counts once here; inside a cell zones are taken to overlap fully.
    largest = np.maximum.reduce(shares) if shares else np.zeros(inside.shape)
    out["any_zone_low"] = {name: (None if v is None else float((v * largest).sum())) for name, v in layers.items()}
    return out


def design_from_grid(today: np.ndarray, plan: np.ndarray, built: np.ndarray, buildings: np.ndarray | None,
                     footprint_m2: np.ndarray | None, per_new_building: float | None) -> dict[str, np.ndarray | None]:
    """What stands on each cell after a plan that only says where residents live. Rules (assumptions):
    a cell that loses residents loses the same share of its buildings and built m2; new residents bring
    the city's average built m2 per resident and one new building per `per_new_building` residents."""
    people, after = np.nan_to_num(today), np.nan_to_num(plan)
    kept = np.where(people > 0, np.minimum(1.0, after / np.where(people > 0, people, 1.0)), 1.0)
    added = np.maximum(0.0, after - people)
    total = people.sum()
    built_now = np.nan_to_num(built)
    result = {"people": np.where(np.isnan(today), np.nan, after),
              "built": built_now * kept + (built_now.sum() / total if total else 0.0) * added,
              "buildings": None, "footprint_m2": None}
    if buildings is not None and per_new_building:
        new = added / per_new_building
        result["buildings"] = buildings * kept + new
        mean_footprint = footprint_m2.sum() / buildings.sum() if buildings.sum() else 0.0
        result["footprint_m2"] = footprint_m2 * kept + new * mean_footprint
    return result


def compare(today: dict, after: dict | None) -> list[dict]:
    """One line per hazard with today, after and the verdict of the brief's test: fewer than today."""
    lines = []
    for key, _, label, scored in HAZARDS:
        if key not in today["hazards"]:
            continue
        line = {"hazard": key, "label": label, "scored": scored}
        for name in ("residents", "buildings", "built_m2", "footprint_m2"):
            line[f"{name}_today"] = today["hazards"][key][name]
            line[f"{name}_after"] = after["hazards"][key][name] if after else None
        line["residents_not_modelled"] = today["hazards"][key]["not_modelled"]["residents"]
        line["verdict"] = verdict(line) if after else None
        lines.append(line)
    return lines


def verdict(line: dict) -> str:
    """'down' only when residents and buildings both fall; a row that is 0 today cannot fall."""
    moves = []
    for name in ("residents", "buildings"):
        before, now = line[f"{name}_today"], line[f"{name}_after"]
        if before is None or now is None:
            continue
        slack = max(0.5, 1e-6 * before)
        moves.append("up" if now > before + slack else "down" if now < before - slack else "same")
    if not moves:
        return "not counted"
    if "up" in moves:
        return "up"
    if all(m == "down" for m in moves):
        return "down"
    if line["residents_today"] is not None and line["residents_today"] < 0.5 and "down" not in moves:
        return "empty today"
    return "unchanged" if all(m == "same" for m in moves) else "partly down"


def check_against(today: dict, reference: dict, pieced: bool = False) -> list[dict]:
    """Our count of today's city against check_city, hazard by hazard. A difference over the tolerance is
    `explained` only for the two causes found in #i10 (docs/research/city-safe-ground.md, "Method")."""
    rows = []
    for key, _, _, _ in HAZARDS:
        theirs = reference["hazards"].get(key)
        if key not in today["hazards"] or not theirs or theirs.get("residents_in_zone") is None:
            continue
        for name, field, floor in (("residents", "residents_in_zone", 1.0), ("built_m2", "built_m2_in_zone", 1.0)):
            ours, ref = today["hazards"][key][name], theirs[field]
            diff = ours - ref
            within = abs(diff) <= max(floor, TOLERANCE * abs(ref))
            explained = None
            if not within and (theirs.get("unmodelled_resident_share") or 0) > 0.001:
                explained = (f"hazard not modelled for {theirs['unmodelled_resident_share']:.0%} of residents: the grid band is "
                             "the share of a cell's known points in the zone, check_city counts unknown points as outside")
            elif not within and pieced:
                explained = "the city is cut out of a box grid with one population grid per piece of the boundary; edge cells differ"
            rows.append({"hazard": key, "what": name, "ours": ours, "check_city": ref, "difference": diff,
                         "relative": (diff / ref if ref else None), "within": within, "explained": explained})
    return rows


# --- one city ----------------------------------------------------------------------------


def load(city_key: str, root: Path, building_paths: list[Path] | None = None) -> dict:
    city = next((c for c in citybench.CITIES if c["key"] == city_key), None)
    if city is None:
        raise SystemExit(f"unknown city '{city_key}'; known: {', '.join(c['key'] for c in citybench.CITIES)}")
    index = citybench.files_by_call_id(root)
    bands, _, _, sources, _ = citybench.load_city(city, root, index)
    with rasterio.open(root / sources[0]) as src:
        transform, profile = src.transform, src.profile
    building_ids = [] if building_paths else BUILDINGS.get(city_key, [])
    if building_paths is None:
        building_paths = [root / index[call_id]["files"][0]["path"] for call_id in building_ids]
    return {"city": city, "bands": bands, "inside": ~np.isnan(bands["population"]), "transform": transform,
            "profile": profile, "shape": bands["population"].shape, "sources": sources,
            "building_paths": building_paths, "building_call_ids": building_ids,
            "reference": citybench.check_city_reference(index[city["check_city"]])}


def cells_of_buildings(data: dict, b: dict) -> dict:
    """Bin footprints to the grid: buildings and footprint m2 per cell, residents apportioned to each."""
    shape, inside = data["shape"], data["inside"]
    index = cell_index(b["lon"], b["lat"], data["transform"], shape)
    index = np.where((index >= 0) & inside.ravel()[np.where(index >= 0, index, 0)], index, -1)  # only inside the boundary
    size = inside.size
    residents, without_footprint = apportion(data["bands"]["population"], index, b["area_m2"] * b["floors"])
    return {"index": index, "residents": residents, "residents_on_cells_without_footprint": without_footprint,
            "count": per_cell(index, np.ones(index.size), size).reshape(shape),
            "footprint_m2": per_cell(index, b["area_m2"], size).reshape(shape),
            "inside_boundary": int((index >= 0).sum()), "in_file": int(index.size)}


def run(data: dict, design_grid: Path | None = None, design_geojson: Path | None = None,
        band: str = "population_plan", per_new_building: float | None = None) -> dict:
    bands, inside = data["bands"], data["inside"]
    population, built = bands["population"], bands["built_surface"]
    cells = None
    if data["building_paths"]:
        cells = cells_of_buildings(data, read_buildings(data["building_paths"]))
    count_now = cells["count"] if cells else None
    foot_now = cells["footprint_m2"] if cells else None
    today = tally(bands, inside, population, built, count_now, foot_now)
    result = {"today": today, "check": check_against(today, data["reference"], bool(data["city"].get("pieces"))),
              "buildings": None, "design": None}
    if cells:
        housed = cells["residents"] > 0
        result["buildings"] = {
            "in_file": cells["in_file"], "inside_boundary": cells["inside_boundary"],
            "with_residents": int(housed.sum()),
            "residents_on_cells_without_footprint": cells["residents_on_cells_without_footprint"],
            "mean_residents_per_building_with_residents": float(cells["residents"][housed].mean()) if housed.any() else None,
        }

    after, step, extra = None, None, {}
    if design_grid:
        with rasterio.open(design_grid) as src:
            if src.shape != data["shape"] or not src.transform.almost_equals(data["transform"], precision=1e-9):
                raise SystemExit(f"{design_grid}: not on the city's 100 m grid")
            names = list(src.descriptions)
            plan = src.read(names.index(band) + 1 if band in names else 1, masked=True).astype("float64").filled(np.nan)
        if cells and per_new_building is None:
            per_new_building = result["buildings"]["mean_residents_per_building_with_residents"]
        d = design_from_grid(population, plan, built, count_now, foot_now, per_new_building)
        after = tally(bands, inside, d["people"], d["built"], d["buildings"], d["footprint_m2"])
        extra = {"kind": "grid", "file": str(design_grid), "band": band, "residents_per_new_building": per_new_building,
                 "moved": float(np.maximum(0.0, np.nan_to_num(population) - np.nan_to_num(plan))[inside].sum())}
        step = (f"tools/exposure.py on {design_grid.name}: residents per cell after the design times the zone's share; "
                "a cell that loses residents loses the same share of its buildings and built m2; new residents bring "
                "the city's average built m2 per resident and one building per "
                f"{per_new_building:.1f} residents" if per_new_building else "no building rule")
    elif design_geojson:
        d = read_buildings([design_geojson])
        if np.isnan(d["residents"]).any():
            raise SystemExit(f"{design_geojson}: every feature needs a `residents` property")
        index = cell_index(d["lon"], d["lat"], data["transform"], data["shape"])
        on_city = (index >= 0) & inside.ravel()[np.where(index >= 0, index, 0)]
        size, shape = inside.size, data["shape"]
        placed = np.where(on_city, index, -1)
        built_m2 = np.where(np.isnan(d["built_m2"]), d["area_m2"] * d["floors"], d["built_m2"])
        after = tally(bands, inside, per_cell(placed, d["residents"], size).reshape(shape), None,
                      per_cell(placed, d["is_building"], size).reshape(shape),
                      per_cell(placed, d["area_m2"] * d["is_building"], size).reshape(shape))
        extra = {"kind": "geojson", "file": str(design_geojson), "features": int(index.size),
                 "placeholders": int((d["is_building"] == 0).sum()),
                 "features_outside_boundary": int((~on_city).sum()),
                 "residents_outside_boundary": float(d["residents"][~on_city].sum()),
                 "floor_area_m2": float(built_m2[on_city].sum())}
        step = (f"tools/exposure.py on {design_geojson.name}: each feature's residents and the feature itself, times "
                "the zone's share of the 100 m cell under the footprint")
    if after:
        lines = compare(today, after)
        total_now, total_after = today["total"]["residents"], after["total"]["residents"]
        result["design"] = {**extra, "source_step": step, "after": after, "lines": lines,
                            "everyone_stays": {"residents_today": total_now, "residents_after": total_after,
                                               "difference": total_after - total_now,
                                               "holds": abs(total_after - total_now) <= max(1.0, 1e-6 * total_now)},
                            # A row that went up breaks the brief's test only where a move inside the city can lower
                            # it. The starred rows hold the whole city or none of it (check_city: quake_pga is
                            # `city_wide`, compared "via liquefaction"; hot_days "no, city-wide"); they are listed apart.
                            "rows_up": [line["hazard"] for line in lines if line["verdict"] == "up" and line["scored"]],
                            "city_wide_rows_up": [line["hazard"] for line in lines if line["verdict"] == "up" and not line["scored"]]}
    else:
        result["lines"] = compare(today, None)
    return result


def write_buildings(data: dict, path: Path) -> int:
    """Today's city in the design schema: the toolkit's buildings plus residents and built_m2 per feature.
    Residents of a cell without any footprint are kept on a small square in its middle, marked
    `placeholder: true`: it carries residents and is not counted as a building."""
    b = read_buildings(data["building_paths"])
    cells = cells_of_buildings(data, b)
    features = []
    for feature, index, residents, area, storeys in zip(b["features"], cells["index"], cells["residents"], b["area_m2"], b["floors"]):
        if index < 0:
            continue
        props = dict(feature.get("properties") or {}, residents=round(float(residents), 3), built_m2=round(float(area * storeys), 1))
        features.append({"type": "Feature", "id": feature.get("id"), "geometry": feature["geometry"], "properties": props})
    people, t = np.nan_to_num(data["bands"]["population"]), data["transform"]
    for row, col in zip(*np.nonzero(data["inside"] & (people > 0) & (cells["count"] == 0))):
        x, y, d = t.c + (col + 0.5) * t.a, t.f + (row + 0.5) * t.e, abs(t.a) / 20
        ring = [[x - d, y - d], [x + d, y - d], [x + d, y + d], [x - d, y + d], [x - d, y - d]]
        features.append({"type": "Feature", "id": f"cell-{row}-{col}", "geometry": {"type": "Polygon", "coordinates": [ring]},
                         "properties": {"placeholder": True, "residents": round(float(people[row, col]), 3), "built_m2": 0.0}})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")))
    return len(features)


# --- output --------------------------------------------------------------------------------


def n(value: float | None, digits: int = 0) -> str:
    return "not counted" if value is None else f"{value:,.{digits}f}"


def change(before: float | None, after: float | None) -> str:
    if before is None or after is None:
        return ""
    if before < 0.5:
        return " (0 today)" if after < 0.5 else " (new)"
    percent = round(100 * (after - before) / before)
    return f" ({percent:+d}%)" if percent else " (0%)"


def markdown(name: str, result: dict, reference: dict) -> str:
    design = result["design"]
    lines = design["lines"] if design else result["lines"]
    head = ["Hazard", "Residents today"] + (["Residents after"] if design else []) + ["Buildings today"] \
        + (["Buildings after"] if design else []) + ["Built km² today"] + (["Built km² after"] if design else []) \
        + (["Verdict"] if design else []) + ["Residents not modelled"]
    out = [f"**{name}**, residents {n(result['today']['total']['residents'])}, check_city `{reference['call_id']}`\n",
           "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for line in lines:
        km2 = None if line["built_m2_today"] is None else line["built_m2_today"] / 1e6
        km2_after = None if line["built_m2_after"] is None else line["built_m2_after"] / 1e6
        off = [r for r in result["check"] if r["hazard"] == line["hazard"] and r["what"] == "residents" and not r["within"]]
        row = [line["label"] + ("" if line["scored"] else " *"),
               n(line["residents_today"]) + (f" (check_city: {n(off[0]['check_city'])})" if off else "")]
        if design:
            row.append(n(line["residents_after"]) + change(line["residents_today"], line["residents_after"]))
        row.append(n(line["buildings_today"]))
        if design:
            row.append(n(line["buildings_after"]) + change(line["buildings_today"], line["buildings_after"]))
        row.append(n(km2, 2))
        if design:
            row += [n(km2_after, 2) + change(line["built_m2_today"], line["built_m2_after"]), line["verdict"]]
        row.append(n(line["residents_not_modelled"]))
        out.append("| " + " | ".join(row) + " |")
    union = result["today"]["any_zone_low"]
    extra = f"Any of the five zones, at least: {n(union['residents'])} residents, {n(union['buildings'])} buildings today"
    if design:
        after = design["after"]["any_zone_low"]
        extra += f"; after {n(after['residents'])}{change(union['residents'], after['residents'])} residents, " \
                 f"{n(after['buildings'])}{change(union['buildings'], after['buildings'])} buildings"
    out += ["", "\\* not a row a move inside the city can lower: heat is city-wide where it occurs, shaking is compared via liquefaction", "", extra]
    return "\n".join(out)


def check_text(result: dict) -> str:
    inside = [r for r in result["check"] if r["within"]]
    worst = max((abs(r["relative"]) for r in inside if r["relative"] is not None), default=0.0)
    known = [r for r in result["check"] if not r["within"] and r["explained"]]
    text = (f"check against check_city: {len(inside)} of {len(result['check'])} numbers within {TOLERANCE:.1%} "
            f"(largest relative difference among them {worst:.1e}), {len(known)} differ for a known reason, "
            f"{len(result['check']) - len(inside) - len(known)} unexplained")
    for r in result["check"]:
        if not r["within"]:
            text += (f"\n  {'known' if r['explained'] else 'UNEXPLAINED'}: {r['hazard']} {r['what']}: ours {r['ours']:,.1f}, "
                     f"check_city {r['check_city']:,.1f}" + (f" ({r['explained']})" if r["explained"] else ""))
    return text


CSV_FIELDS = ["city", "design", "hazard", "scored", "residents_today", "residents_after", "buildings_today",
              "buildings_after", "built_m2_today", "built_m2_after", "verdict", "residents_not_modelled",
              "check_city_residents_today", "check_city_built_m2_today", "call_id_today", "buildings_call_ids",
              "source_step_after"]


def csv_rows(city_key: str, name: str | None, result: dict, data: dict) -> list[dict]:
    design = result["design"]
    reference = data["reference"]
    rows = []
    for line in (design["lines"] if design else result["lines"]):
        theirs = reference["hazards"].get(line["hazard"], {})

        def r(value, digits=1):
            return "" if value is None else round(value, digits)

        rows.append({
            "city": city_key, "design": name or "", "hazard": line["hazard"], "scored": "yes" if line["scored"] else "no",
            "residents_today": r(line["residents_today"]), "residents_after": r(line["residents_after"]),
            "buildings_today": r(line["buildings_today"]), "buildings_after": r(line["buildings_after"]),
            "built_m2_today": r(line["built_m2_today"]), "built_m2_after": r(line["built_m2_after"]),
            "verdict": line["verdict"] or "", "residents_not_modelled": r(line["residents_not_modelled"]),
            "check_city_residents_today": r(theirs.get("residents_in_zone")),
            "check_city_built_m2_today": r(theirs.get("built_m2_in_zone")),
            "call_id_today": reference["call_id"], "buildings_call_ids": " ".join(data["building_call_ids"]),
            "source_step_after": design["source_step"] if design else "",
        })
    return rows


def own_numbers(city_key: str, name: str | None, result: dict) -> list[tuple[str, str, str]]:
    numbers = []
    design = result["design"]
    for line in (design["lines"] if design else result["lines"]):
        base = f"{city_key}.exposure.{line['hazard']}"
        if line["buildings_today"] is not None:
            numbers.append((f"{base}.buildings_today", json.dumps(round(line["buildings_today"], 1)), "buildings"))
        if design:
            after = f"{city_key}.exposure.{name}.{line['hazard']}"
            for what, unit in (("residents", "residents"), ("buildings", "buildings"), ("built_m2", "m2")):
                if line[f"{what}_after"] is not None:
                    numbers.append((f"{after}.{what}_after", json.dumps(round(line[f"{what}_after"], 1)), unit))
    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--city", required=True, help="a key of citybench.CITIES, or 'all' for today's table of every city")
    parser.add_argument("--buildings", action="append", type=Path, help="building GeoJSON instead of the logged one (repeatable)")
    parser.add_argument("--design-grid", type=Path, help="GeoTIFF on the city's grid with residents per cell after the design")
    parser.add_argument("--band", default="population_plan", help="band of --design-grid that holds the residents")
    parser.add_argument("--design", type=Path, help="GeoJSON of every building after the design, with `residents` per feature")
    parser.add_argument("--name", help="name of the design in file names and receipts (default: the file's stem)")
    parser.add_argument("--residents-per-new-building", type=float,
                        help="for --design-grid; default: today's mean residents per building that houses anyone")
    parser.add_argument("--write-buildings", type=Path, help="write today's buildings with residents and built_m2 per feature")
    parser.add_argument("--write", action="store_true", help="write data/exposure/<city>[--<design>].json and .csv")
    parser.add_argument("--log", action="store_true", help="log our own numbers (buildings, every 'after') with source and step")
    args = parser.parse_args(argv)
    if args.design and args.design_grid:
        parser.error("give --design or --design-grid, not both")
    root = citybench.repo_root()
    keys = [c["key"] for c in citybench.CITIES] if args.city == "all" else [args.city]
    if len(keys) > 1 and (args.design or args.design_grid or args.buildings or args.write_buildings):
        parser.error("a design or a building file belongs to one city")
    design_file = args.design or args.design_grid
    name = (args.name or design_file.stem) if design_file else None
    status = 0
    for key in keys:
        data = load(key, root, args.buildings)
        result = run(data, args.design_grid, args.design, args.band, args.residents_per_new_building)
        print(markdown(data["city"]["name"] + (f", design {name}" if name else ""), result, data["reference"]))
        print()
        print(check_text(result))
        info = result["buildings"]
        if info:
            print(f"buildings: {info['inside_boundary']:,} of {info['in_file']:,} footprints inside the boundary, "
                  f"{info['with_residents']:,} house residents; {info['residents_on_cells_without_footprint']:,.0f} residents "
                  "live on cells without a footprint (counted from the grid)")
        else:
            print("buildings: no whole-city footprints logged for this city (see BUILDINGS in tools/exposure.py)")
        if result["design"]:
            stays = result["design"]["everyone_stays"]
            print(f"everyone stays: {stays['residents_after']:,.1f} residents after, {stays['residents_today']:,.1f} today, "
                  f"{'holds' if stays['holds'] else 'BROKEN'}; rows up: {', '.join(result['design']['rows_up']) or 'none'}"
                  + (f"; city-wide rows up, not counted: {', '.join(result['design']['city_wide_rows_up'])}"
                     if result["design"]["city_wide_rows_up"] else ""))
            if not stays["holds"] or result["design"]["rows_up"]:
                status = 1
        if any(not r["within"] and not r["explained"] for r in result["check"]):
            status = 1
        print()
        if args.write_buildings:
            print(f"wrote {write_buildings(data, args.write_buildings):,} buildings to {args.write_buildings}")
        if args.write:
            out = root / "data" / "exposure"
            out.mkdir(parents=True, exist_ok=True)
            stem = key + (f"--{name}" if name else "")
            summary = {"city": key, "design": name, "check_city_call_id": data["reference"]["call_id"],
                       "settings": {"tolerance": TOLERANCE, "floor_height_m": FLOOR_HEIGHT_M},
                       "sources": data["sources"] + [str(p.relative_to(root)) if p.is_relative_to(root) else str(p) for p in data["building_paths"]],
                       "buildings_call_ids": data["building_call_ids"], **result}
            (out / f"{stem}.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
            with (out / f"{stem}.csv").open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
                writer.writeheader()
                writer.writerows(csv_rows(key, name, result, data))
            print(f"wrote data/exposure/{stem}.json and .csv")
        if args.log:
            import calllog

            numbers = own_numbers(key, name, result)
            if numbers:
                step = ("tools/exposure.py: footprints of export_features binned to the 100 m grid by the mean corner of "
                        "their largest part, each counted times the zone's in_zone share of its cell")
                if result["design"]:
                    step += "; after: " + result["design"]["source_step"]
                sources = data["sources"] + [str(p.relative_to(root)) for p in data["building_paths"] if p.is_relative_to(root)]
                if design_file and design_file.resolve().is_relative_to(root):
                    sources.append(str(design_file.resolve().relative_to(root)))
                calllog.make_own_record(root, step=step, sources=sources, numbers=numbers, writer="tools/exposure.py")
                print(f"logged {len(numbers)} numbers under {key}.exposure.*")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
