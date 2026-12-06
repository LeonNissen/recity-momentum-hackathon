"""Turn the logged toolkit exports into the files the data explorer (`twin/`) loads.

Reads `data/calls/*.json` and the downloads under `data/toolkit/`, writes
`twin/public/data/` (git-ignored, rebuilt by `make twin-data`):

    cities.json                      every city: numbers with receipts, layers, coverage
    <city>/buildings.geojson         footprints with height fields and a centre point (2 km sample)
    <city>/buildings_city.geojson    the same for the whole boundary, where it was exported
    <city>/<kind>.geojson            roads, railways, waterways, protected areas, substations,
                                     power lines, power plants inside the boundary
    <city>/scene.jpg                 the Sentinel-2 clip of data/scenes/, on Web Mercator
    <city>/model_<year>.png          what our own model (bonus_model/) sees in its tile or tiles, one colour per class
    <city>/sim/                      the hazard simulations of tools/hazards/: overlays, grid cells, car paths
    <city>/energy_rooftop.png        rooftop solar per 100 m cell from tools/energy.py; energy_substations.geojson beside it
    <city>/style_<style>.geojson     the city under a style of tools/designer.py: new-homes cells and emptied cells
    <city>/model_finds.geojson       the squares the model is sure of inside a hazard zone, chips in <city>/finds/
    <city>/grid/<band>.f32           one raster band, float32, warped to Web Mercator
    <city>/replay/                   the response agent's replay, where one was exported (build_replay_data.py)

Nothing here calls the toolkit. A number that comes straight from a toolkit
answer is written as {"value", "unit", "receipt", "call_id"} so that
`calllog.py check --used twin/public/data/cities.json` can verify it. Numbers
this script computes itself sit under "computed" with the call they derive from.

    uv run python tools/build_twin_data.py                 every city
    uv run python tools/build_twin_data.py --city <id>     one city; the other entries of cities.json stay as they are
"""

from __future__ import annotations

import json
import math
import shutil
import sys
import warnings
from pathlib import Path

import numpy as np
import rasterio
import rasterio.errors
import rasterio.transform
from rasterio.merge import merge
from rasterio.warp import Resampling, calculate_default_transform, reproject, transform_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autocity_registry  # noqa: E402
import build_replay_data  # noqa: E402
import build_twin_tiles  # noqa: E402
import calllog  # noqa: E402
import citybench  # noqa: E402

# The cities with live toolkit numbers, in alphabetical order. The team's city is
# Seattle (docs/decisions.md, 5 December); the others stay for comparison.
# `scene_bbox` is the part of the Sentinel-2 scene the app shows: our choice of a box
# around the built-up city (Hamburg: the box of its rasters; San Francisco: the
# peninsula without the Farallon Islands; Kōchi: without the sea part of the boundary;
# Seattle: the box of its boundary).
CITIES = [
    {"id": "hamburg", "name": "Hamburg", "country": "Germany", "centre": [9.9937, 53.5511],
     "ref": "f9418c9d27a7b753", "scene_bbox": [9.73, 53.39, 10.33, 53.74]},
    {"id": "kochi", "name": "Kōchi", "country": "Japan", "centre": [133.5311, 33.5597],
     "ref": "373614c6f34c6fc9", "scene_bbox": [133.39, 33.42, 133.72, 33.69]},
    {"id": "lisbon", "name": "Lisbon", "country": "Portugal", "centre": [-9.1393, 38.7223],
     "ref": "d9516e3cd18ba3e2", "scene_bbox": [-9.24, 38.68, -9.08, 38.80]},
    {"id": "san_francisco", "name": "San Francisco", "country": "United States",
     "centre": [-122.4194, 37.7749], "ref": "f279439ff5347ad0",
     "scene_bbox": [-122.53, 37.69, -122.34, 37.84]},
    {"id": "seattle", "name": "Seattle", "country": "United States",
     "centre": [-122.3321, 47.6062], "ref": "c5eb1ec14f218590",
     "scene_bbox": [-122.46, 47.48, -122.22, 47.74]},
]
# Cities added from the autocity website (tools/autocity/README.md).
CITIES += [c for c in autocity_registry.twin_entries() if c["id"] not in {k["id"] for k in CITIES}]

# The feature kinds of export_features besides buildings, with the fields the app keeps.
FEATURE_KINDS = {
    "roads": ["class", "name"],
    "railways": ["class", "name", "is_bridge", "is_tunnel"],
    "waterways": ["class", "name", "is_intermittent"],
    "protected_areas": ["class", "name"],
    "substations": ["name", "voltage"],
    "power_lines": ["class", "name", "operator", "voltage_class", "voltage_kv_max"],
    "power_plants": ["name", "primary_fuel", "capacity_mw", "commissioning_year"],
}

# Road classes in four ranks, so the app can draw a motorway wider than a footpath.
ROAD_RANKS = [
    {"motorway", "trunk", "primary"},
    {"secondary", "tertiary"},
    {"residential", "living_street", "unclassified"},
]

HAZARDS = ["flood_river", "flood_coast", "quake_pga", "liquefaction", "landslide", "wildfire", "hot_days"]
OUT = Path("twin/public/data")
SCENE_GAMMA = 0.7  # display only; the clip in data/scenes/ keeps the scene's own values


def ref_owners(records: list[dict]) -> dict[str, str]:
    """Every area ref that belongs to a city: its boundary, and the parts an export was split into.

    An export over the feature limit is refused with `children`, refs that cut the
    area into parts. The refused call is in the log, so the parts are found there.
    """
    owners: dict[str, str] = {}
    for city in CITIES:
        # A built-in city keeps its boundary ref: an Autocity entry for the same place (seattle_us)
        # must not take it, or the built-in city loses its split exports and buildings_city.geojson.
        owners.setdefault(city["ref"], city["id"])
    for record in sorted(records, key=lambda r: r.get("time_utc", "")):  # a parent comes before its parts
        ref = ((record.get("arguments") or {}).get("area") or {}).get("shapes_ref")
        if ref not in owners:
            continue
        for node in calllog.walk(record.get("response")):
            if isinstance(node, dict) and isinstance(node.get("children"), list):
                for child in node["children"]:
                    if isinstance(child, dict) and child.get("shapes_ref"):
                        owners.setdefault(child["shapes_ref"], owners[ref])
    return owners


def city_of(area: dict, owners: dict[str, str] | None = None) -> dict | None:
    """Which candidate city an export's area belongs to."""
    if not isinstance(area, dict):
        return None
    for city in CITIES:
        if area.get("shapes_ref") == city["ref"] or (owners or {}).get(area.get("shapes_ref")) == city["id"]:
            return city
    if area.get("bbox"):
        west, south, east, north = area["bbox"]
        for city in CITIES:
            lon, lat = city["centre"]
            if west <= lon <= east and south <= lat <= north:
                return city
    if area.get("point"):
        lon, lat = area["point"]
        best = min(CITIES, key=lambda c: math.hypot(c["centre"][0] - lon, c["centre"][1] - lat))
        if math.hypot(best["centre"][0] - lon, best["centre"][1] - lat) < 0.5:
            return best
    return None


def area_kind(area: dict) -> str:
    if area.get("shapes_ref"):
        return "boundary"
    if area.get("bbox"):
        return "box"
    return f"circle of {area.get('buffer_km')} km"


def band_file(name: str) -> str:
    return name.replace(":", "__").replace("/", "_") + ".f32"


def band_stats(values: np.ndarray) -> dict:
    """Statistics of one band on the grid as exported (before warping)."""
    valid = values[np.isfinite(values)]
    if valid.size == 0:
        return {"cells": int(values.size), "valid_cells": 0, "valid_share": 0.0}
    lo, hi = float(valid.min()), float(valid.max())
    counts, _ = np.histogram(valid, bins=24, range=(lo, hi if hi > lo else lo + 1))
    return {
        "cells": int(values.size),
        "valid_cells": int(valid.size),
        "valid_share": round(valid.size / values.size, 4),
        "nonzero_share": round(float(np.count_nonzero(valid)) / valid.size, 4),
        "min": lo,
        "max": hi,
        "mean": float(valid.mean()),
        "p02": float(np.percentile(valid, 2)),
        "p98": float(np.percentile(valid, 98)),
        "sum": float(valid.sum(dtype=np.float64)),
        "histogram": [int(n) for n in counts],
    }


def warp_to_mercator(src) -> tuple[np.ndarray, list[float]]:
    """All bands on a Web Mercator grid (what the map draws) and its lon/lat bounds."""
    transform, width, height = calculate_default_transform(
        src.crs, "EPSG:3857", src.width, src.height, *src.bounds
    )
    out = np.full((src.count, height, width), np.nan, dtype=np.float32)
    reproject(
        source=src.read(),
        destination=out,
        src_transform=src.transform,
        src_crs=src.crs,
        src_nodata=np.nan,
        dst_transform=transform,
        dst_crs="EPSG:3857",
        dst_nodata=np.nan,
        resampling=Resampling.nearest,
    )
    left, top = transform.c, transform.f
    right, bottom = left + width * transform.a, top + height * transform.e
    west, south, east, north = transform_bounds("EPSG:3857", "EPSG:4326", left, bottom, right, top)
    return out, [west, south, east, north]


def build_grid(root: Path, record: dict, city: dict, out_dir: Path) -> list[dict]:
    """Write every band of one export_grid download; return the band descriptions."""
    path = root / record["files"][0]["path"]
    payload = (calllog.find_envelope(record["response"]) or {}).get("payload") or {}
    units = {band["layer"]: band for band in payload.get("bands", [])}
    area = record["arguments"]["area"]
    bands = []
    with rasterio.open(path) as src:
        raw = src.read()
        warped, bounds = warp_to_mercator(src)
        names = [name or f"band_{i + 1}" for i, name in enumerate(src.descriptions)]
        people = raw[names.index("population")] if "population" in names else None
        for index, name in enumerate(names):
            layer = name.split(":")[0]
            info = units.get(name) or units.get(layer) or {}
            band = {
                "name": name,
                "layer": layer,
                "part": name.split(":", 1)[1] if ":" in name else None,
                "unit": info.get("unit"),
                "aggregation": info.get("aggregation"),
                "file": f"{city['id']}/grid/{band_file(name)}",
                "width": int(warped.shape[2]),
                "height": int(warped.shape[1]),
                "bounds": bounds,
                "cell_m": payload.get("cell_m"),
                "area": area_kind(area),
                "call_id": record["call_id"],
                "record": record["id"],
                "stats": band_stats(raw[index]),
            }
            if name.endswith(":in_zone") and people is not None:
                both = np.isfinite(people) & np.isfinite(raw[index])
                band["residents_in_zone_recount"] = float((people[both] * raw[index][both]).sum(dtype=np.float64))
            (out_dir / band_file(name)).write_bytes(warped[index].astype("<f4").tobytes())
            bands.append(band)
    return bands


def ring_centre(ring: list) -> list[float]:
    xs = [point[0] for point in ring]
    ys = [point[1] for point in ring]
    return [round((min(xs) + max(xs)) / 2, 6), round((min(ys) + max(ys)) / 2, 6)]


def round_coords(node):
    if isinstance(node, (int, float)):
        return round(node, 6)
    return [round_coords(item) for item in node]


def read_parts(root: Path, records: list[dict]) -> tuple[list[dict], list[dict]]:
    """The features of one or several exports that together cover an area, each feature once."""
    features, parts, seen = [], [], set()
    for record in records:
        data = json.loads((root / record["files"][0]["path"]).read_text())
        parts.append({"call_id": record["call_id"], "record": record["id"],
                      "source_file": record["files"][0]["path"], "count": len(data["features"])})
        for feature in data["features"]:
            key = (feature.get("properties") or {}).get("id")
            if key is not None:
                if key in seen:
                    continue
                seen.add(key)
            features.append(feature)
    return features, parts


def cell_grid(values: list[float]) -> tuple[float, float]:
    """Origin and step of a regular grid from the cell edges on one axis (edges are rounded to 6 places)."""
    unique = sorted(set(values))
    if len(unique) < 2:
        return unique[0], 0.0009
    gaps = sorted(b - a for a, b in zip(unique, unique[1:]))
    rough = gaps[0]
    span = unique[-1] - unique[0]
    return unique[0], span / max(1, round(span / rough))


def style_cells(root: Path, city: dict) -> dict[str, dict]:
    """Per city style (#i56) the 100 m cells it changes: (column, row) -> 1 emptied, 2 new homes (#i97)."""
    out = {}
    for path in sorted((root / "data/styles").glob(f"{city['id']}-*.geojson")):
        cells = []
        for feature in json.loads(path.read_text())["features"]:
            ring = feature["geometry"]["coordinates"][0]
            kind = 2 if feature["properties"]["kind"] == "new homes" else 1
            cells.append((min(point[0] for point in ring), min(point[1] for point in ring), kind))
        if not cells:
            continue
        (x0, dx), (y0, dy) = cell_grid([cell[0] for cell in cells]), cell_grid([cell[1] for cell in cells])
        index = {(round((west - x0) / dx), round((south - y0) / dy)): kind for west, south, kind in cells}
        if len(index) != len(cells):
            raise SystemExit(f"{path}: the cells are not on one regular grid")
        out[path.stem.split("-", 1)[1]] = {"grid": (x0, dx, y0, dy), "cells": index}
    return out


def cell_kind(style: dict, lon: float, lat: float) -> int | None:
    """What a style does with the cell a point is in: 1 emptied, 2 new homes, None untouched."""
    x0, dx, y0, dy = style["grid"]
    return style["cells"].get((math.floor((lon - x0) / dx + 1e-6), math.floor((lat - y0) / dy + 1e-6)))


def build_buildings(root: Path, records: list[dict], city: dict, out_file: Path, name: str,
                    styles: dict[str, dict] | None = None) -> dict:
    """Slim copy of a buildings export (one call, or the parts of a split one) and its height coverage."""
    source, parts = read_parts(root, records)
    record = records[-1]
    features, with_height, with_floors, with_either = [], 0, 0, 0
    sources: dict[str, int] = {}
    replaced = {style_id: {1: 0, 2: 0} for style_id in styles or {}}
    for feature in source:
        geometry = feature.get("geometry") or {}
        if geometry.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        props = {k: v for k, v in (feature.get("properties") or {}).items() if v is not None and k != "id"}
        has_height = isinstance(props.get("height_m"), (int, float))
        has_floors = isinstance(props.get("num_floors"), (int, float))
        with_height += has_height
        with_floors += has_floors
        with_either += has_height or has_floors
        if props.get("height_source"):
            sources[props["height_source"]] = sources.get(props["height_source"], 0) + 1
        outer = geometry["coordinates"][0] if geometry["type"] == "Polygon" else geometry["coordinates"][0][0]
        props["c"] = ring_centre(outer)
        # s_<style>: the style replaces this building's cell (1 emptied, 2 new homes); the plan view hides it.
        for style_id, style in (styles or {}).items():
            kind = cell_kind(style, *props["c"])
            if kind:
                props[f"s_{style_id}"] = kind
                replaced[style_id][kind] += 1
        features.append({
            "type": "Feature",
            "properties": props,
            "geometry": {"type": geometry["type"], "coordinates": round_coords(geometry["coordinates"])},
        })
    out_file.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")))
    return {
        "file": f"{city['id']}/{name}",
        "bytes": out_file.stat().st_size,
        "area": area_kind(record["arguments"]["area"]),
        "centre": record["arguments"]["area"].get("point"),
        "call_id": record["call_id"],
        "record": record["id"],
        "source_file": record["files"][0]["path"],
        "parts": parts,
        "count": len(features),
        "with_height_m": with_height,
        "with_num_floors": with_floors,
        "with_height_or_floors": with_either,
        "height_sources": sources,
        "replaced_by_style": {style_id: {"on_emptied_cells": n[1], "on_new_homes_cells": n[2]}
                              for style_id, n in replaced.items()},
    }


def current_tiles(city_dir: Path, buildings_city: dict) -> dict | None:
    """The side file of a PMTiles bake, if the archive is there and was made from this GeoJSON."""
    side = city_dir / "buildings_city.tiles.json"
    if not side.is_file():
        return None
    info = json.loads(side.read_text())
    archive = city_dir / Path(info["file"]).name
    if not archive.is_file() or archive.stat().st_size != info["bytes"]:
        return None
    if info["count"] != buildings_city["count"] or info["source_bytes"] != buildings_city["bytes"]:
        return None
    return info


def buildings_tiles(city_dir: Path, buildings_city: dict | None) -> dict | None:
    """The PMTiles bake of the whole-city buildings (tools/build_twin_tiles.py).

    A bake made from an older GeoJSON (another building count or file size) is never
    listed, so the app cannot draw tiles that differ from the file its numbers come from.
    Where tippecanoe is installed a missing or stale bake is made here; elsewhere the
    city has no tiles and the app keeps the GeoJSON.
    """
    if not buildings_city:
        return None
    info = current_tiles(city_dir, buildings_city)
    if info is None and build_twin_tiles.available():
        build_twin_tiles.build(city_dir)
        info = current_tiles(city_dir, buildings_city)
    return info


def road_rank(road_class: str | None) -> int:
    for rank, classes in enumerate(ROAD_RANKS):
        if road_class in classes:
            return rank
    return len(ROAD_RANKS)


def line_km(geometry: dict) -> float:
    """Length of a LineString or MultiLineString on the ground, in km (haversine)."""
    lines = geometry["coordinates"] if geometry["type"] == "MultiLineString" else [geometry["coordinates"]]
    total = 0.0
    for line in lines:
        for (lon1, lat1, *_), (lon2, lat2, *_) in zip(line, line[1:]):
            p1, p2 = math.radians(lat1), math.radians(lat2)
            a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
            total += 2 * 6371.0088 * math.asin(math.sqrt(a))
    return total


def round5(node):
    """Coordinates to 5 decimals, about 1 m: enough for a line on a city map."""
    if isinstance(node, (int, float)):
        return round(node, 5)
    return [round5(item) for item in node]


def feature_group(kind: str, props: dict) -> str:
    """The class a feature is counted under in the app's summary."""
    if kind == "power_lines":
        return props.get("voltage_class") or "unknown"
    if kind == "power_plants":
        return props.get("primary_fuel") or "unknown"
    if kind == "substations":
        return "with a voltage" if props.get("voltage") else "no voltage given"
    return props.get("class") or "unknown"


def build_features(root: Path, records: list[dict], city: dict, kind: str, out_file: Path) -> dict:
    """Slim copy of one feature kind inside the boundary, and what our count of it says."""
    source, parts = read_parts(root, records)
    keep = FEATURE_KINDS[kind]
    features = []
    groups: dict[str, dict] = {}
    km_total, with_name, mw_total = 0.0, 0, 0.0
    for feature in source:
        geometry = feature.get("geometry") or {}
        if not geometry.get("coordinates"):
            continue
        raw = feature.get("properties") or {}
        props = {key: raw[key] for key in keep if raw.get(key) not in (None, False)}
        if kind == "roads":
            props["r"] = road_rank(raw.get("class"))
        group = groups.setdefault(feature_group(kind, raw), {"count": 0, "km": 0.0})
        group["count"] += 1
        if geometry["type"] in ("LineString", "MultiLineString"):
            km = line_km(geometry)
            group["km"] += km
            km_total += km
        with_name += bool(raw.get("name"))
        if isinstance(raw.get("capacity_mw"), (int, float)):
            mw_total += raw["capacity_mw"]
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": geometry["type"], "coordinates": round5(geometry["coordinates"])}})
    out_file.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                   separators=(",", ":"), ensure_ascii=False))
    lines = km_total > 0
    summary = {
        "file": f"{city['id']}/{kind}.geojson",
        "bytes": out_file.stat().st_size,
        "area": "boundary",
        "call_id": parts[-1]["call_id"],
        "parts": parts,
        "count": len(features),
        "with_name": with_name,
        "groups": [
            {"name": name, "count": group["count"], **({"km": round(group["km"], 1)} if lines else {})}
            for name, group in sorted(groups.items(), key=lambda item: -item[1]["count"])
        ],
    }
    if lines:
        summary["km"] = round(km_total, 1)
    if kind == "power_lines":
        summary["with_voltage"] = sum(1 for f in features if "voltage_kv_max" in f["properties"])
    if kind == "power_plants":
        summary["capacity_mw"] = round(mw_total, 1)
    return summary


def build_scene(root: Path, city: dict, out_file: Path) -> dict | None:
    """The committed Sentinel-2 clip of a city as a JPEG on Web Mercator, with its bounds."""
    side = root / "data/scenes" / f"{city['id']}.json"
    clip = side.with_suffix(".tif")
    if not side.is_file() or not clip.is_file():
        return None
    info = json.loads(side.read_text())
    with rasterio.open(clip) as src:
        transform, width, height = calculate_default_transform(src.crs, "EPSG:3857", src.width, src.height, *src.bounds)
        out = np.zeros((3, height, width), dtype=np.uint8)
        reproject(source=src.read(), destination=out, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=transform, dst_crs="EPSG:3857", resampling=Resampling.bilinear)
    # The true-colour product is dark on a screen: lift the mid-tones for display only.
    out = (255 * (out / 255.0) ** SCENE_GAMMA).astype(np.uint8)
    left, top = transform.c, transform.f
    right, bottom = left + width * transform.a, top + height * transform.e
    with warnings.catch_warnings():  # a JPEG carries no georeference; the bounds go to cities.json
        warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(out_file, "w", driver="JPEG", width=width, height=height, count=3, dtype="uint8",
                           quality=85) as dst:
            dst.write(out)
    out_file.with_name(out_file.name + ".aux.xml").unlink(missing_ok=True)
    return {
        "file": f"{city['id']}/{out_file.name}",
        "bytes": out_file.stat().st_size,
        "bounds": list(transform_bounds("EPSG:3857", "EPSG:4326", left, bottom, right, top)),
        "width": width,
        "height": height,
        "date": info["date"],
        "href": info["href"],
        "pixel_m": info["pixel_m"],
        "display_gamma": SCENE_GAMMA,
        "call_id": info["call_id"],
        "record": info["record"],
    }


# The classes of our own land model (bonus_model/), in the order of its prediction files.
MODEL_CLASSES = [
    {"name": "green", "color": [70, 190, 100]},
    {"name": "built", "color": [235, 90, 80]},
    {"name": "bare", "color": [225, 190, 120]},
    {"name": "water", "color": [60, 140, 235]},
]


def class_picture(classes: np.ndarray) -> np.ndarray:
    """Class codes to an RGBA picture; a cell without image (255) stays transparent."""
    picture = np.zeros((4, *classes.shape), dtype=np.uint8)
    for code, spec in enumerate(MODEL_CLASSES):
        hit = classes == code
        for channel, value in enumerate(spec["color"]):
            picture[channel][hit] = value
        picture[3][hit] = 255
    return picture


def model_backtest(root: Path) -> dict | None:
    """The pooled result of the model's own backtest: every held-out tile and year together."""
    path = root / "bonus_model/results/metrics.json"
    if not path.is_file():
        return None
    runs = [(run.get("unet") or {}) for fold in json.loads(path.read_text()).get("folds", {}).values()
            for year, run in fold.items() if isinstance(run, dict)]
    runs = [run for run in runs if run.get("cells")]
    cells = sum(run["cells"] for run in runs)
    if not cells:
        return None
    return {
        "accuracy": round(sum(run["accuracy"] * run["cells"] for run in runs) / cells, 3),
        "cells": cells,
        "tiles": len(runs),
        "source": "bonus_model/results/metrics.json",
    }


def write_class_picture(classes: np.ndarray, src_transform, src_crs, bounds, out_file: Path) -> list[float]:
    """Class codes warped to Web Mercator and written as a PNG; returns its bounds in degrees."""
    height_in, width_in = classes.shape
    transform, width, height = calculate_default_transform(src_crs, "EPSG:3857", width_in, height_in, *bounds)
    warped = np.full((height, width), 255, dtype=np.uint8)
    reproject(source=classes, destination=warped, src_transform=src_transform, src_crs=src_crs,
              dst_transform=transform, dst_crs="EPSG:3857", resampling=Resampling.nearest,
              src_nodata=255, dst_nodata=255)
    left, top = transform.c, transform.f
    right, bottom = left + width * transform.a, top + height * transform.e
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(out_file, "w", driver="PNG", width=width, height=height, count=4, dtype="uint8") as dst:
            dst.write(class_picture(warped))
    out_file.with_name(out_file.name + ".aux.xml").unlink(missing_ok=True)
    return list(transform_bounds("EPSG:3857", "EPSG:4326", left, bottom, right, top))


def class_shares(classes: np.ndarray) -> tuple[int, dict]:
    seen = classes[classes != 255]
    return int(seen.size), {spec["name"]: round(float((seen == code).mean()), 4) if seen.size else 0.0
                            for code, spec in enumerate(MODEL_CLASSES)}


MODEL_DEFAULT_YEAR = "2021"  # the 2025 Seattle scene calls 39% of the water green (model card)


def build_sims(root: Path, city: dict, city_dir: Path) -> dict | None:
    """The hazard simulations of `tools/hazards/` for the map (#i94): `data/hazards/<city>/`.

    Copies the overlays, the grid cells and the car paths into `<city>/sim/` and lists
    what each run shows. Every number here is copied from the run's own JSON, which
    names its receipt record; nothing is computed in this step.
    """
    folder = root / "data/hazards" / city["id"]
    agent = root / "response_agent/results" / city["id"]
    siting_file = root / "data/siting" / f"{city['id']}.json"
    if not folder.is_dir() and not any(path.is_file() for path in (agent / "landslide_replay.json", agent / "quake.json", siting_file)):
        return None
    out = city_dir / "sim"
    out.mkdir(exist_ok=True)
    web = f"{city['id']}/sim/"

    def read(name: str) -> dict | None:
        path = folder / name
        return json.loads(path.read_text()) if path.is_file() else None

    def copy(relative: str) -> str | None:
        source = folder / relative
        if not source.is_file():
            return None
        shutil.copyfile(source, out / source.name)
        return web + source.name

    def head(run: dict) -> dict:
        return {"kind": run.get("kind"), "use": run.get("use"), "receipt_record": run.get("receipt_record"),
                "source": f"data/hazards/{city['id']}/"}

    sims: dict = {}
    for name in ("wildfire_spread", "earthquake_loss"):
        run = read(f"{name}.json")
        if run:
            frames = []
            for frame in run["frames"]:
                exported = dict(frame, file=copy(frame["overlay"]))
                if not exported["file"]:
                    raise FileNotFoundError(folder / frame["overlay"])
                if frame.get("overlay_plan"):
                    exported["file_plan"] = copy(frame["overlay_plan"])
                    if not exported["file_plan"]:
                        raise FileNotFoundError(folder / frame["overlay_plan"])
                frames.append(exported)
            sims[name] = {**head(run), **run, "frames": frames,
                          "source": f"data/hazards/{city['id']}/{name}.json"}
    river = read("river_flood.json")
    if river:
        sims["river"] = {**head(river), "bounds": river["bounds"], "steps": [
            {"key": step["key"], "label": f"1 in {step['return_period_years']} years", "file": copy(step["overlay"]),
             "residents_in_water": step["residents_in_water"], "wet_km2": step["wet_km2"],
             "buildings_in_water": step.get("buildings_in_water"), "max_depth_m": step["max_depth_m"]}
            for step in river["steps"]], "source": f"data/hazards/{city['id']}/river_flood.json"}
    wave = read("flood_wave.json")
    if wave:
        keys = ("minute", "wet_km2", "max_depth_m", "residents_in_water_today", "residents_in_water_plan", "buildings_in_water_today",
                "buildings_in_water_plan", "wet_km2_on_plan_park_or_wetland", "share_of_wet_ground_on_plan_park_or_wetland")
        sims["wave"] = {**head(wave), "label": wave["label"], "bounds": wave["bounds"], "return_period_years": wave["return_period_years"],
                        "frames": [{"file": copy(frame["overlay"]), **{key: frame.get(key) for key in keys}} for frame in wave["frames"]],
                        "source": f"data/hazards/{city['id']}/flood_wave.json"}
    # Dynamic hydraulic models carry separate today/retention-plan water fields.
    # Prefix copied image names: the two manifests may use identical frame basenames.
    for simulation_id in ("physical_river", "physical_coast"):
        hydraulic = read(f"{simulation_id}.json")
        if not hydraulic:
            continue
        frames = []
        for index, frame in enumerate(hydraulic["frames"]):
            if not frame.get("overlay") or not frame.get("overlay_plan"):
                raise ValueError(f"{simulation_id} frame {index}: today and plan overlays are required")
            exported = {key: value for key, value in frame.items() if key not in ("overlay", "overlay_plan")}
            for key, side in (("overlay", "today"), ("overlay_plan", "plan")):
                relative = frame.get(key)
                if not relative:
                    continue
                source = folder / relative
                if not source.is_file():
                    raise FileNotFoundError(f"{simulation_id} frame {index}: {relative}")
                name = f"{simulation_id}_{side}_{index:03d}{source.suffix}"
                shutil.copyfile(source, out / name)
                exported["file_plan" if side == "plan" else "file"] = web + name
            frames.append(exported)
        sims[simulation_id] = {**head(hydraulic),
            **{key: hydraulic.get(key) for key in ("label", "bounds", "return_period_years", "model", "grid", "inputs", "retention", "sensitivity", "bathtub_comparison", "assumptions", "check", "warning", "calibration", "peak", "summary")},
            "frames": frames, "source": f"data/hazards/{city['id']}/{simulation_id}.json"}
    runout = read("landslide_runout.json")
    if runout:
        keys = ("second", "max_depth_m", "max_velocity_m_s", "residents_reached_today", "residents_reached_plan",
                "buildings_reached_today", "buildings_reached_plan", "max_pressure_at_today_buildings_kpa")
        if not runout.get("frames"):
            raise ValueError(f"{folder}/landslide_runout.json declares no runout frames")
        frames = []
        for frame in runout["frames"]:
            file = copy(frame["overlay"])
            if file is None:
                raise FileNotFoundError(f"Runout overlay is missing: {folder / frame['overlay']}")
            frames.append({"file": file, **{key: frame.get(key) for key in keys}})
        sims["runout"] = {
            **head(runout), "label": runout["label"], "bounds": runout["bounds"],
            "display_variant": runout.get("display_variant"),
            "assumptions": runout.get("assumptions", []), "check": runout.get("check", {}),
            "frames": frames,
            "source": f"data/hazards/{city['id']}/landslide_runout.json",
        }
    coast = read("coast_flood.json")
    if coast:
        sims["coast"] = {**head(coast), "bounds": coast["bounds"], "steps": [
            {"key": f"{step['level_m']:.2f}", "label": f"{step['level_m']:.2f} m", "file": copy(step["overlay"]),
             "is": step["is"], "wet_km2": step["wet_km2"], "residents_in_water_model": step["residents_in_water_model"]}
            for step in coast["steps"]], "source": f"data/hazards/{city['id']}/coast_flood.json"}
    burst = read("cloudburst.json")
    if burst:
        sims["cloudburst"] = {**head(burst), "bounds": burst["box"], "file": copy(burst["overlay"]),
                              "rain_mm": burst["rain"]["mm"], "rain_hours": burst["rain"]["hours"],
                              "simulated_hours": burst["simulated_hours"], "note": burst.get("overlay_note"),
                              "source": f"data/hazards/{city['id']}/cloudburst.json"}
    design = read("grid_design.json")
    if design and (folder / design.get("cells_file", "")).is_file():
        side = lambda block: {key: block[key] for key in  # noqa: E731
                              ("dark_index", "critical_only_index", "residents_dark", "residents_on_critical_supply_only")}
        sims["grid"] = {**head(design), "cells_file": copy(design["cells_file"]),
                        "microgrids": design["design"]["microgrids"], "rule": design["design"]["rule"],
                        "cut_hours": design["design"]["cut_hours"], "load_carried": design["design"]["load_carried"],
                        "cases": [{"case": case["case"], "off": case["off"], "today": side(case["today"]),
                                   "design": side(case["design"])} for case in design["cases"]],
                        "source": f"data/hazards/{city['id']}/grid_design.json"}
    evacuation = read("evacuation.json")
    if evacuation:
        runs = []
        for run in evacuation["runs"]:
            file = copy(f"evacuation_trips_{run['shelters']}.json")
            if file:
                runs.append({"shelters": run["shelters"], "file": file, "cars": run["cars"],
                             "minutes_50": run["minutes_until_50_percent_arrived"],
                             "minutes_95": run["minutes_until_95_percent_arrived"],
                             "last_arrival_minutes": run["last_arrival_minutes"], "shelter_sites": run["shelter_sites"]})
        if runs:
            sims["evacuation"] = {**head(evacuation), "bounds": evacuation["box"], "runs": runs,
                                  "residents_in_zone_in_box": evacuation["demand"]["residents_in_zone_in_box"],
                                  "residents_per_car": evacuation["demand"]["residents_per_car"],
                                  "source": f"data/hazards/{city['id']}/evacuation.json"}
    # The response agent's landslide guardian (#i80, shown by #i100): one rain event day by day.
    guardian = root / "response_agent/results" / city["id"]
    if (guardian / "landslide_replay.json").is_file() and (guardian / "slopes.geojson").is_file():
        replay = json.loads((guardian / "landslide_replay.json").read_text())
        shutil.copyfile(guardian / "slopes.geojson", out / "guardian_slopes.geojson")
        sims["guardian"] = {
            "kind": "own model (response_agent/landslide.py): a rain rule on measured rain, slopes from the toolkit's landslide class",
            "use": "Replay of a past rain event, not a forecast: the orders are what the rule proposes, a person would sign each one.",
            "receipt_record": None,
            "event": replay["event"],
            "slopes_file": web + "guardian_slopes.geojson",
            "days": [{key: day[key] for key in ("date", "rain_mm", "p3_mm", "p15_mm", "margin_mm", "tier",
                                                "landslides_recorded", "orders")} for day in replay["days"]],
            "source": f"response_agent/results/{city['id']}/landslide_replay.json",
        }
    # The seconds of a quake, the inspection queue and the barge docks (#i81, shown by #i101).
    if (agent / "quake.json").is_file():
        quake = json.loads((agent / "quake.json").read_text())
        steps = [{"label": f"{row['title'].split(' (')[0]}, {case} case", "title": row["title"], "case": case, "report": row["report"],
                  **{key: row[case][key] for key in ("warning_s", "usable_s", "finished", "not_finished", "train_speed_at_shaking_kmh")}}
                 for row in quake["seconds"].values() for case in ("typical", "best")]
        sims["quake"] = {
            "kind": "own model (response_agent/quake.py): warning seconds from a USGS report, action times are our assumptions",
            "use": "Scenarios, not a live feed: what an automated action can finish before the shaking, and the days after.",
            "receipt_record": None,
            "steps": steps,
            "docks": [{key: site[key] for key in ("id", "lon", "lat", "residents_within_reach", "residents_added", "flood_coast_share")}
                      for site in quake["docks"]["sites"]],
            "residents_in_zone": {"plan": quake["liquefaction"]["residents_in_zone_plan"], "today": quake["liquefaction"]["residents_in_zone_today"]},
            "triage": {side: {key: quake[name][key] for key in ("cells", "buildings", "buildings_per_day", "days_to_inspect_all")}
                       for side, name in (("plan", "triage"), ("today", "triage_today"))},
            "report": quake["report"],
            "source": f"response_agent/results/{city['id']}/quake.json",
        }
    # Shelters and rail stops of tools/siting.py (#i17, #i102, shown by #i101).
    if siting_file.is_file():
        siting = json.loads(siting_file.read_text())
        def point(site: dict, kind: str) -> dict:
            return {"kind": kind, **{key: site.get(key) for key in (
                "id", "lon", "lat", "residents_within_reach", "residents_added", "residents_nearest_plan", "placed_for")}}

        (out / "siting_points.json").write_text(json.dumps(
            {"points": [point(site, "shelter") for site in siting["shelters"]["sites"]]
                       + [point(site, "stop") for site in siting["stops"]["sites"]]}, separators=(",", ":")))
        shelters, stops = siting["shelters"], siting["stops"]
        sims["siting"] = {
            "kind": "own model (tools/siting.py): greedy coverage on the plan's residents, straight-line reach",
            "use": "Where shelters and rail stops would stand for the plan; sites are 100 m cells, not buildings.",
            "receipt_record": None,
            "points_file": web + "siting_points.json",
            "style": siting.get("style_title") or siting.get("style"),
            "residents": siting["residents"],
            "reach_m": {"shelter": siting["settings"]["shelter_reach_m"], "stop": siting["settings"]["stop_reach_m"]},
            "shelters": {"sites": len(shelters["sites"]), **{key: shelters.get(key) for key in (
                "sites_for_zone_residents", "residents_covered_plan", "residents_covered_today", "zone_residents",
                "zone_residents_covered", "largest_load_plan")}},
            "stops": {"sites": len(stops["sites"]), **{key: stops.get(key) for key in (
                "residents_within_reach_plan", "residents_within_reach_today")}},
            "source": f"data/siting/{city['id']}.json",
        }
    return sims or None


ROOF_COLOR = [255, 205, 60]  # rooftop solar on the map


def roof_picture(kwp: np.ndarray, top: float) -> np.ndarray:
    """kWp per cell as an RGBA picture: one yellow, more opaque where a cell carries more."""
    picture = np.zeros((4, *kwp.shape), dtype=np.uint8)
    hit = np.isfinite(kwp) & (kwp > 0)
    for channel, value in enumerate(ROOF_COLOR):
        picture[channel][hit] = value
    picture[3][hit] = np.clip(40 + 215 * kwp[hit] / top, 40, 255).astype(np.uint8) if top > 0 else 0
    return picture


def build_energy(root: Path, city: dict, city_dir: Path, index: dict | None = None) -> dict | None:
    """The energy sizing of `tools/energy.py` for the map (#i46): `data/energy/<city>.json`.

    Rooftop solar per 100 m cell (built surface x usable roof share x kWp per m2, the
    rule of energy.py, checked here against its total), the substations with a flag
    for a flood-zone cell (same rule as energy.py), and the solar fields if any.
    Our model on toolkit grids; its numbers are logged as `<city>.energy.*`.
    """
    source = root / "data/energy" / f"{city['id']}.json"
    bench = next((entry for entry in citybench.CITIES if entry["key"] == city["id"]), None)
    if not source.is_file() or bench is None:
        return None
    sized = json.loads(source.read_text())
    detail = sized.get("detail", {})
    constants = detail.get("constants", {})
    index = index or citybench.files_by_call_id(root)
    bands, area_ha, _, sources, _ = citybench.load_city(bench, root, index)
    with rasterio.open(root / sources[0]) as src:
        transform, crs, bounds = src.transform, src.crs, src.bounds
    inside = ~np.isnan(bands["population"])
    kwp = (np.where(inside, np.nan_to_num(bands["built_surface"]), 0.0)
           * constants["roof_usable_share"]["value"] * constants["pv_kwp_per_m2"]["value"])
    total_mwp = float(kwp.sum() / 1000)
    logged = (sized.get("numbers", {}).get("rooftop_mwp") or {}).get("value")
    if logged is None or abs(total_mwp - logged) > 0.06:
        raise SystemExit(f"{city['id']}: rooftop solar per cell sums to {total_mwp:.1f} MWp, data/energy says {logged}; "
                         "rerun tools/energy.py --write --log")
    top = float(np.percentile(kwp[kwp > 0], 99)) if (kwp > 0).any() else 0.0
    dst_transform, width, height = calculate_default_transform(crs, "EPSG:3857", kwp.shape[1], kwp.shape[0], *bounds)
    warped = np.zeros((height, width), dtype=np.float32)
    reproject(source=kwp.astype(np.float32), destination=warped, src_transform=transform, src_crs=crs,
              dst_transform=dst_transform, dst_crs="EPSG:3857", resampling=Resampling.nearest)
    left, upper = dst_transform.c, dst_transform.f
    right, bottom = left + width * dst_transform.a, upper + height * dst_transform.e
    out_file = city_dir / "energy_rooftop.png"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(out_file, "w", driver="PNG", width=width, height=height, count=4, dtype="uint8") as dst:
            dst.write(roof_picture(warped, top))
    out_file.with_name(out_file.name + ".aux.xml").unlink(missing_ok=True)
    energy = {
        "source": f"data/energy/{city['id']}.json",
        "rooftop": {"file": f"{city['id']}/{out_file.name}",
                    "bounds": list(transform_bounds("EPSG:3857", "EPSG:4326", left, bottom, right, upper)),
                    "color": ROOF_COLOR, "kwp_at_full_colour": round(top, 1), "cells": int((kwp > 0).sum())},
        "cut_hours": (sized.get("settings") or {}).get("cut_hours"),
    }
    record = index.get(((detail.get("inputs") or {}).get("substations") or {}).get("call_id"))
    if record:
        features = json.loads((root / record["files"][0]["path"]).read_text())["features"]
        points = []
        for feature in features:
            coords = np.array(list(_flat(feature.get("geometry", {}).get("coordinates", []))), dtype=float).reshape(-1, 2)
            if not len(coords):
                continue
            lon, lat = float(coords[:, 0].mean()), float(coords[:, 1].mean())
            col, row = int((lon - transform.c) / transform.a), int((lat - transform.f) / transform.e)
            share = 0.0
            if 0 <= row < area_ha.shape[0] and 0 <= col < area_ha.shape[1]:
                share = max(float(np.nan_to_num(bands[citybench.ZONE_BANDS[hazard]][row, col]))
                            for hazard in ("flood_river", "flood_coast"))
            props = {key: value for key, value in (feature.get("properties") or {}).items() if value not in (None, "")}
            props.update({"flood_zone_share": round(share, 3), "on_a_flood_zone_cell": bool(share > citybench.TOUCHED)})
            points.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]}, "properties": props})
        flooded = sum(point["properties"]["on_a_flood_zone_cell"] for point in points)
        expected = (detail["inputs"]["substations"]).get("on_a_flood_zone_cell")
        if flooded != expected:
            raise SystemExit(f"{city['id']}: {flooded} substations on a flood-zone cell here, data/energy says {expected}")
        (city_dir / "energy_substations.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": points}, separators=(",", ":")))
        energy["substations"] = {"file": f"{city['id']}/energy_substations.geojson", "count": len(points),
                                 "on_a_flood_zone_cell": flooded, "call_id": record["call_id"]}
    fields = root / "data/energy" / f"{city['id']}-fields.geojson"
    if fields.is_file():
        data = json.loads(fields.read_text())
        if data.get("features"):
            (city_dir / "energy_fields.geojson").write_text(json.dumps(data, separators=(",", ":")))
            energy["fields"] = {"file": f"{city['id']}/energy_fields.geojson", "count": len(data["features"])}
    return energy


def _flat(coords):
    if coords and isinstance(coords[0], (int, float)):
        yield coords[:2]
    else:
        for part in coords:
            yield from _flat(part)


def build_building_uses(root: Path, city: dict, city_dir: Path) -> dict | None:
    """Copy local data inputs: assignments are planning rules, not observed use."""
    source = root / "data/building-uses" / f"{city['id']}-compact_sponge.json"
    if not source.exists():
        return None
    summary = json.loads(source.read_text())
    ledger = root / summary["ledger"]
    if calllog.sha256_of(ledger) != summary["ledger_sha256"]:
        raise ValueError("Building-use ledger differs from its planning-rule summary")
    shutil.copyfile(source, city_dir / "building-uses.json")
    shutil.copyfile(ledger, city_dir / "building-uses.csv")
    return {"planning_only": True, "kind": "proposed use rules; original uses/occupancy unmeasured; no exposure credit",
            "style": summary["style"], "summary": f"{city['id']}/building-uses.json",
            "ledger": f"{city['id']}/building-uses.csv",
            "receipt_prefix": f"{city['id']}.building_uses.{summary['style']}"}


def build_styles(root: Path, city: dict, city_dir: Path) -> list[dict]:
    """The city under each style of `tools/designer.py` (#i56): `data/styles/<city>-<style>.geojson`.

    One 100 m cell per feature: new homes with `height_m`, emptied cells with what they
    become. Our own model on toolkit data, so nothing here is a toolkit number; the
    counts are of the file and the summary rows are copied from `data/styles/<city>.json`.
    """
    folder = root / "data/styles"
    summary_file = folder / f"{city['id']}.json"
    if not summary_file.is_file():
        return []
    summary = json.loads(summary_file.read_text())
    designs = {entry.get("design"): entry for entry in summary.get("designs", [])}
    styles = []
    for style_id, spec in summary.get("styles", {}).items():
        source = folder / f"{city['id']}-{style_id}.geojson"
        if not source.is_file():
            continue
        data = json.loads(source.read_text())
        kinds: dict[str, int] = {}
        for feature in data["features"]:
            kind = feature["properties"].get("kind")
            kinds[kind] = kinds.get(kind, 0) + 1
        homes = [feature["properties"] for feature in data["features"] if feature["properties"].get("kind") == "new homes"]
        (city_dir / f"style_{style_id}.geojson").write_text(json.dumps(data, separators=(",", ":")))
        design = designs.get(style_id) or {}
        styles.append({
            "id": style_id,
            "title": spec.get("title", style_id),
            "idea": spec.get("idea"),
            "file": f"{city['id']}/style_{style_id}.geojson",
            "cells": kinds,
            "max_floors": max((home.get("floors") or 0 for home in homes), default=0),
            "residents_in_new_homes": round(sum(home.get("residents") or 0 for home in homes)),
            "moved": design.get("moved"),
            "mean_move_km": design.get("mean_move_km"),
            "hazards": {name: {"residents_today": row.get("residents_today"), "residents": row.get("residents")}
                        for name, row in (design.get("hazards") or {}).items()},
            "source": f"data/styles/{city['id']}.json",
        })
    return styles


def build_model_mosaic(root: Path, city: dict, city_dir: Path) -> dict | None:
    """The model's run over a whole city: `bonus_model/results/<city>/` (#i73, today Seattle).

    All tiles of a year become one picture; the finds (squares the model is sure of
    inside a hazard zone) and their chips are copied beside it. Accuracy is the pooled
    agreement with the toolkit's land_cover over all tiles, from that folder's metrics.json.
    """
    folder = root / "bonus_model/results" / city["id"]
    files = sorted((folder / "pred").glob(f"{city['id']}_*.tif"))
    if not files:
        return None
    metrics = json.loads((folder / "metrics.json").read_text())
    pooled = metrics.get("pooled", {})
    by_year: dict[str, list[Path]] = {}
    for path in files:
        by_year.setdefault(path.stem.rsplit("_", 1)[1], []).append(path)
    years, box = [], None
    for year, paths in sorted(by_year.items()):
        sources = [rasterio.open(path) for path in paths]
        try:
            mosaic, transform = merge(sources, indexes=[1], nodata=255)
            crs = sources[0].crs
        finally:
            for src in sources:
                src.close()
        classes = mosaic[0]
        bounds = rasterio.transform.array_bounds(*classes.shape, transform)
        box = list(bounds)
        out_file = city_dir / f"model_{year}.png"
        cells, shares = class_shares(classes)
        run = pooled.get(year, {})
        years.append({
            "year": year,
            "file": f"{city['id']}/{out_file.name}",
            "bounds": write_class_picture(classes, transform, crs, bounds, out_file),
            "scene_date": run.get("scene_date"),
            "scene_call_id": run.get("scene_call_id"),
            "cells": cells,
            "shares": shares,
            "accuracy": run.get("accuracy"),
            "precision": {name: round(value, 3) for name, value in (run.get("precision") or {}).items()},
        })
    model = {"classes": MODEL_CLASSES, "bbox": box, "years": years, "tiles": len(files) // max(1, len(by_year)),
             "source": f"bonus_model/results/{city['id']}/metrics.json"}
    if any(entry["year"] == MODEL_DEFAULT_YEAR for entry in years):
        model["default_year"] = MODEL_DEFAULT_YEAR
    finds = folder / "finds.geojson"
    if finds.is_file():
        data = json.loads(finds.read_text())
        chips = city_dir / "finds"
        chips.mkdir(exist_ok=True)
        for feature in data["features"]:
            chip = feature["properties"].get("chip")
            if chip and (folder / chip).is_file():
                shutil.copyfile(folder / chip, chips / Path(chip).name)
                feature["properties"]["chip"] = f"{city['id']}/finds/{Path(chip).name}"
        (city_dir / "model_finds.geojson").write_text(json.dumps(data, separators=(",", ":")))
        counts: dict[str, int] = {}
        for feature in data["features"]:
            counts[feature["properties"]["class"]] = counts.get(feature["properties"]["class"], 0) + 1
        model["finds"] = {"file": f"{city['id']}/model_finds.geojson", "count": len(data["features"]),
                          "by_class": counts, "source": f"bonus_model/results/{city['id']}/finds.geojson"}
    return model


def build_model(root: Path, city: dict, city_dir: Path) -> dict | None:
    """The predictions of our own model for this city's tile, one picture per scene year.

    Not toolkit data: the model is ours (#i19). The scenes it reads come from
    `find_scenes`, so each year carries that receipt; accuracy is from the
    model's own backtest in bonus_model/results/metrics.json. A city with its own
    run over several tiles (`results/<city>/`) is shown from that run instead.
    """
    whole = build_model_mosaic(root, city, city_dir)
    if whole:
        return whole
    folder = root / "bonus_model"
    files = sorted((folder / "results/pred").glob(f"{city['id']}_*.tif"))
    if not files:
        return None
    manifest_file = folder / "data/manifest.json"  # scene dates only; the picture is drawn without them
    manifest = json.loads(manifest_file.read_text()).get(city["id"], {}) if manifest_file.exists() else {}
    folds = json.loads((folder / "results/metrics.json").read_text()).get("folds", {}).get(city["id"], {})
    years = []
    for path in files:
        year = path.stem.rsplit("_", 1)[1]
        with rasterio.open(path) as src:
            classes = src.read(1)
            out_file = city_dir / f"model_{year}.png"
            bounds = write_class_picture(classes, src.transform, src.crs, src.bounds, out_file)
        cells, shares = class_shares(classes)
        scene = (manifest.get("scenes") or {}).get(year, {})
        years.append({
            "year": year,
            "file": f"{city['id']}/{out_file.name}",
            "bounds": bounds,
            "scene_date": scene.get("date"),
            "scene_call_id": scene.get("call_id"),
            "cells": cells,
            "shares": shares,
            "accuracy": ((folds.get(year) or {}).get("unet") or {}).get("accuracy"),
        })
    return {"classes": MODEL_CLASSES, "bbox": manifest.get("bbox"), "years": years}


def receipt_numbers(records: list[dict], city_id: str) -> dict:
    """Every logged number of this city, in the shape `calllog check --used` verifies."""
    out = {}
    for key, entry in calllog.number_index(records).items():
        if key.startswith(city_id + "."):
            out[key[len(city_id) + 1:]] = {
                "value": entry["value"],
                "unit": entry.get("unit"),
                "receipt": key,
                "call_id": entry["call_id"],
            }
    return out


def hazard_notes(records: list[dict], ref: str) -> tuple[dict, dict]:
    """What check_city says in words about each hazard: modelled or not, and why."""
    for record in reversed(records):
        if record.get("tool") == "check_city" and record.get("status") == "finished" \
                and (record.get("arguments") or {}).get("boundary_ref") == ref:
            payload = (calllog.find_envelope(record["response"]) or {}).get("payload") or {}
            notes = {
                hazard["layer"]: {
                    "modelled": hazard.get("modelled"),
                    "reason": hazard.get("reason"),
                    "meets_threshold": hazard.get("meets_threshold"),
                    "comparison": hazard.get("comparison"),
                }
                for hazard in payload.get("hazards", [])
            }
            return notes, {"call_id": record["call_id"], "coastal": payload.get("coastal")}
    return {}, {}


def grid_extent_km2(record: dict) -> float:
    """Ground covered by an export_grid raster (its bounding box); 0 for anything else."""
    if record.get("tool") != "export_grid":
        return 0.0
    payload = (calllog.find_envelope(record.get("response")) or {}).get("payload") or {}
    cell_km = (payload.get("cell_m") or 0) / 1000
    return round((payload.get("width") or 0) * (payload.get("height") or 0) * cell_km * cell_km, 1)


def twin_grid_order(record: dict) -> tuple[bool, float]:
    """Sort key of the twin's records: boxes and circles first, grids over a boundary ref last."""
    area = (record.get("arguments") or {}).get("area") or {}
    return (record.get("tool") == "export_grid" and bool(area.get("shapes_ref")), grid_extent_km2(record))


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Turn the logged toolkit exports into the twin's files.")
    parser.add_argument("--city", help="rebuild only this city (an Autocity run: tools/autocity/cli.py finalize)")
    args = parser.parse_args(argv)
    only = args.city
    if only and only not in {c["id"] for c in CITIES}:
        raise SystemExit(f"unknown city {only!r}; known: {', '.join(c['id'] for c in CITIES)}")
    root = calllog.repo_root(Path.cwd())
    records = sorted(calllog.load_records(root), key=lambda r: r.get("time_utc", ""))
    out_root = root / OUT
    owners = ref_owners(records)
    logged = calllog.number_index(records)
    cities = []
    for city in CITIES:
        if only and city["id"] != only:
            continue
        city_dir = out_root / city["id"]
        (city_dir / "grid").mkdir(parents=True, exist_ok=True)
        bands: dict[str, dict] = {}
        sample = None  # the newest buildings export around a point
        by_ref: dict[str, dict[str, dict]] = {}  # kind -> area ref -> newest export of that area
        # Oldest first, so a newer export replaces an older one; among grids the one
        # covering more ground comes last, so a fine box never hides the whole city.
        # A grid over the city's own boundary beats any box: the terrain of the
        # surroundings (#i74, up to 16,380 km2 at 200 m) is for the 3D model, not the twin.
        for record in sorted(records, key=twin_grid_order):
            if record.get("status") != "finished" or not record.get("files"):
                continue
            if any("error" in item for item in record["files"]):
                continue
            area = (record.get("arguments") or {}).get("area")
            if city_of(area, owners) is not city:
                continue
            if record["tool"] == "export_grid":
                for band in build_grid(root, record, city, city_dir / "grid"):
                    bands[band["name"]] = band
            elif record["tool"] == "export_features":
                kind = record["arguments"].get("kind")
                if area.get("shapes_ref"):
                    by_ref.setdefault(kind, {})[area["shapes_ref"]] = record
                elif kind == "buildings":
                    sample = record
        changed = style_cells(root, city)
        buildings = build_buildings(root, [sample], city, city_dir / "buildings.geojson", "buildings.geojson", changed) \
            if sample else None
        buildings_city = None
        if by_ref.get("buildings"):
            buildings_city = build_buildings(root, list(by_ref["buildings"].values()), city,
                                             city_dir / "buildings_city.geojson", "buildings_city.geojson", changed)
        tiles = buildings_tiles(city_dir, buildings_city)
        features = {
            kind: build_features(root, list(by_ref[kind].values()), city, kind, city_dir / f"{kind}.geojson")
            for kind in FEATURE_KINDS if by_ref.get(kind)
        }
        scene = build_scene(root, city, city_dir / "scene.jpg")
        model = build_model(root, city, city_dir)
        styles = build_styles(root, city, city_dir)
        energy = build_energy(root, city, city_dir)
        sims = build_sims(root, city, city_dir)
        replay = build_replay_data.build(root, city, city_dir, logged)
        notes, check = hazard_notes(records, city["ref"])
        cities.append({
            **city,
            "numbers": receipt_numbers(records, city["id"]),
            "hazard_notes": notes,
            "check_city": check,
            "bands": list(bands.values()),
            "buildings": buildings,
            "buildings_city": buildings_city,
            "buildings_tiles": tiles,
            "features": features,
            "scene": scene,
            "model": model,
            "styles": styles,
            "building_uses": build_building_uses(root, city, city_dir),
            "energy": energy,
            "sims": sims,
            "replay": replay,
        })
        print(f"{city['id']}: {len(bands)} raster bands, "
              f"{buildings['count'] if buildings else 0} buildings in the sample, "
              f"{buildings_city['count'] if buildings_city else 0} in the whole city"
              f"{' (tiles)' if tiles else ''}, "
              + ", ".join(f"{f['count']} {kind}" for kind, f in features.items())
              + f", scene {scene['date'] if scene else 'none'}, replay {'yes' if replay else 'none'}, "
              f"{len(cities[-1]['numbers'])} numbers with receipt")
    index = out_root / "cities.json"
    if only and index.is_file():
        # One city rebuilt: it replaces its own entry, every other entry is kept as the last full build wrote it.
        kept = json.loads(index.read_text())["cities"]
        built = cities[0]
        cities = [built if c["id"] == only else c for c in kept]
        if all(c["id"] != only for c in kept):
            cities.append(built)
    index.write_text(
        json.dumps({"hazards": HAZARDS, "feature_kinds": list(FEATURE_KINDS),
                    "model_backtest": model_backtest(root), "cities": cities},
                   indent=1, ensure_ascii=False) + "\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
