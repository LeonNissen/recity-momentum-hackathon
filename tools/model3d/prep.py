"""Turn the logged toolkit exports of a city into plain arrays a Blender script can build a scene from.

Reads the building, road, railway and waterway exports and the 100 m grids under
`data/toolkit/`, projects everything to metres (UTM, origin at the grid centre) and writes

    runs/model3d/<city>/input/terrain.npz     25 m height grid, water level, land cover, flood depths
                                              (run fetch_imagery.py and then prep.py again for a 3 m shoreline)
    runs/model3d/<city>/input/buildings.npz   footprint rings, base and roof height, measured or assumed
    runs/model3d/<city>/input/roads.npz       road and rail ribbons as ready quads
    runs/model3d/<city>/input/trees.npz       one point per tree: position, height, kind
    runs/model3d/<city>/input/meta.json       counts, sources, the rules for everything assumed

What is data and what is assumed is written into meta.json and repeated in docs/model3d.md.

    uv run python tools/model3d/prep.py [--city seattle] [--bbox W S E N] [--out DIR]
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import time
from pathlib import Path

import numpy as np
import rasterio
from rasterio import features
from rasterio.warp import transform as warp_transform
from scipy import ndimage

CITIES = {
    "seattle": {
        "epsg": 32610,
        "glob": "data/toolkit/20261206T02[45]*",  # the whole-city exports of 6 December 02:48 to 02:50 UTC (#i58)
        "hazard_grid": "data/toolkit/20261206T021012Z-export_grid-2dc372/grid_100m_53b88e35.tif",
        # #i74: the city at 20 m (a surface model: roofs and canopy are in it) and the land around it at 200 m
        "fine_elevation": ["data/toolkit/20261206T030532Z-export_grid-1d87be/grid_20m_079aef35.tif",
                           "data/toolkit/20261206T030535Z-export_grid-48ce96/grid_20m_92418aff.tif"],
        "surroundings": "data/toolkit/20261206T030845Z-export_grid-f56445/grid_200m_9aef08b6.tif",
    },
}

UP = 4  # terrain is the 100 m grid upsampled by this factor: 25 m
MASK_UP = 20  # tree placement mask: 5 m
TILE_M = 2000.0  # buildings are grouped into tiles of this size, one Blender object each
CROWN_M2 = 90.0  # ground one tree crown covers; assumption, sets the tree count from the tree-cover share
NIR_WATER_BELOW = 45  # near-infrared value (0 to 255) under which a photo pixel counts as water; set by eye
FLOOR_M = 3.2  # storey height used when only a floor count is known; assumption
AREA_BINS = [0, 60, 150, 300, 1000, 1e12]  # footprint classes for the assumed height of unmeasured buildings

# ribbon width in metres per road class; assumption (the export has a class, not a width)
ROAD_WIDTH = {
    "motorway": 13.0, "trunk": 12.0, "primary": 12.0, "secondary": 10.0, "tertiary": 9.0,
    "residential": 7.0, "unclassified": 7.0, "living_street": 6.0, "service": 4.0, "unknown": 4.0,
    "pedestrian": 4.0, "cycleway": 2.5, "footway": 2.0, "path": 1.8, "steps": 2.0, "track": 3.0,
}
ROAD_GROUP = {  # 0 major (lane markings), 1 minor, 2 paths
    "motorway": 0, "trunk": 0, "primary": 0, "secondary": 0,
    "tertiary": 1, "residential": 1, "unclassified": 1, "living_street": 1, "service": 1, "unknown": 1,
    "pedestrian": 2, "cycleway": 2, "footway": 2, "path": 2, "steps": 2, "track": 2,
}
RAIL_WIDTH = 3.0


def find(pattern: str | list[str], name: str) -> list[str]:
    """Files named like `name` in the city's export folders: a glob pattern (Seattle) or a list of folders."""
    patterns = [pattern] if isinstance(pattern, str) else pattern
    return sorted({path for p in patterns for path in glob.glob(f"{p}/{name}")})


def city_config(city: str) -> dict:
    """The build settings of a city: Seattle's are written above; a city from the autocity page
    (tools/autocity/README.md) gets its folders from the logged calls of its boundary and a UTM zone from its centre."""
    if city in CITIES:
        return CITIES[city]
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import autocity_registry
    import calllog

    entry = next((c for c in autocity_registry.cities() if c["key"] == city), None)
    if entry is None:
        raise SystemExit(f"unknown city {city}: not in prep.CITIES nor in data/autocity/")
    records = sorted(calllog.load_records(Path(".").resolve()), key=lambda r: r.get("time_utc", ""))
    refs = {entry["ref"]}
    for record in records:  # an export refused as too large names the parts to export instead
        if ((record.get("arguments") or {}).get("area") or {}).get("shapes_ref") in refs:
            for node in calllog.walk(record.get("response")):
                if isinstance(node, dict) and isinstance(node.get("children"), list):
                    refs |= {c["shapes_ref"] for c in node["children"] if isinstance(c, dict) and c.get("shapes_ref")}
    folders = []
    for record in records:
        args = record.get("arguments") or {}
        if record.get("status") != "finished" or (args.get("area") or {}).get("shapes_ref") not in refs:
            continue
        if record.get("tool") == "export_grid" and args.get("cell_m") != 100:
            continue
        if record.get("tool") in ("export_grid", "export_features") and record.get("files"):
            folders += [str(Path(f["path"]).parent) for f in record["files"] if "error" not in f]
    by_call = {r.get("call_id"): r for r in records}
    hazard = [f["path"] for f in by_call[entry["grids"][0]]["files"] if f["path"].endswith(".tif")][0]
    lon, lat = entry["centre"]
    zone = int((lon + 180) // 6) + 1
    cfg = {"epsg": (32600 if lat >= 0 else 32700) + zone, "glob": sorted(set(folders)), "hazard_grid": hazard,
           "fill_outside": True}
    # The 3D context of tools/autocity/cli.py context_grids: 20 m strips over the city box, a 200 m box around it.
    w, s, e, n = entry["bbox"]
    tifs = lambda r: [f["path"] for f in r["files"] if f["path"].endswith(".tif") and "error" not in f]  # noqa: E731
    boxed = [r for r in records if r.get("tool") == "export_grid" and r.get("status") == "finished" and r.get("files")
             and ((r.get("arguments") or {}).get("area") or {}).get("bbox")]
    fine = [p for r in boxed if r["arguments"]["cell_m"] == 20 and w - 0.01 <= r["arguments"]["area"]["bbox"][0]
            and r["arguments"]["area"]["bbox"][2] <= e + 0.01 and s - 0.01 <= r["arguments"]["area"]["bbox"][1]
            and r["arguments"]["area"]["bbox"][3] <= n + 0.01 for p in tifs(r)]
    around = [p for r in boxed if r["arguments"]["cell_m"] == 200 for p in tifs(r)
              if (b := r["arguments"]["area"]["bbox"])[0] <= w and b[1] <= s and b[2] >= e and b[3] >= n]
    if fine:
        cfg["fine_elevation"] = fine
    if around:
        cfg["surroundings"] = around[-1]
    return cfg


class Grid:
    """A raster in lon/lat with bilinear sampling."""

    def __init__(self, array: np.ndarray, west: float, north: float, res: float):
        self.a, self.west, self.north, self.res = array, west, north, res

    def sample(self, lon: np.ndarray, lat: np.ndarray, order: int = 1) -> np.ndarray:
        c = (lon - self.west) / self.res - 0.5
        r = (self.north - lat) / self.res - 0.5
        return ndimage.map_coordinates(self.a, [r, c], order=order, mode="nearest")

    def lonlat(self) -> tuple[np.ndarray, np.ndarray]:
        h, w = self.a.shape
        lon = self.west + (np.arange(w) + 0.5) * self.res
        lat = self.north - (np.arange(h) + 0.5) * self.res
        return np.meshgrid(lon, lat)


def read_bands(path: str) -> tuple[dict[str, np.ndarray], rasterio.Affine]:
    with rasterio.open(path) as r:
        return {name: r.read(i + 1).astype(np.float32) for i, name in enumerate(r.descriptions)}, r.transform


def fill_nearest(a: np.ndarray, bad: np.ndarray) -> np.ndarray:
    if not bad.any():
        return a
    idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
    return a[tuple(idx)]


class Projector:
    def __init__(self, epsg: int, lon0: float, lat0: float):
        self.crs = f"EPSG:{epsg}"
        x, y = warp_transform("EPSG:4326", self.crs, [lon0], [lat0])
        self.x0, self.y0 = x[0], y[0]

    def __call__(self, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
        shape = np.shape(lon)
        x, y = warp_transform("EPSG:4326", self.crs, np.ravel(lon).tolist(), np.ravel(lat).tolist())
        out = np.stack([np.asarray(x) - self.x0, np.asarray(y) - self.y0], axis=-1)
        return out.reshape(*shape, 2).astype(np.float64)


    def inverse(self, xy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        lon, lat = warp_transform(self.crs, "EPSG:4326", (xy[:, 0] + self.x0).tolist(), (xy[:, 1] + self.y0).tolist())
        return np.asarray(lon), np.asarray(lat)


# --- terrain -----------------------------------------------------------------------------------


def photo_water(input_dir: Path, gxy: np.ndarray, toolkit_water: np.ndarray) -> tuple[np.ndarray | None, dict]:
    """Where the aerial photo's near-infrared band is black there is water: a 3 m shoreline instead of a 100 m one.

    The toolkit's water share says where water is; the photo only moves the edge. Dark patches further than
    300 m from toolkit water (shadows of towers, dark roofs) and patches under 4 ha are ignored.
    """
    path, record = input_dir / "imagery_nir.jpg", input_dir / "imagery.json"
    if not (path.exists() and record.exists()):
        return None, {"shoreline": "toolkit water share, 100 m"}
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    layer = json.loads(record.read_text())["layers"]["nir"]
    x0, y0, x1, y1 = layer["extent_model_m"]
    mpp = layer["metres_per_pixel"]
    dark = (np.asarray(Image.open(path).convert("L")) < NIR_WATER_BELOW).astype(np.float32)
    dark = ndimage.uniform_filter(dark, size=round(25 / mpp))
    col = np.clip(((gxy[..., 0] - x0) / mpp).astype(int), 0, dark.shape[1] - 1)
    row = np.clip(((y1 - gxy[..., 1]) / mpp).astype(int), 0, dark.shape[0] - 1)
    inside = (gxy[..., 0] >= x0) & (gxy[..., 0] <= x1) & (gxy[..., 1] >= y0) & (gxy[..., 1] <= y1)
    near = ndimage.binary_dilation(toolkit_water, iterations=12)
    cand = (dark[row, col] > 0.5) & near & inside
    labels, count = ndimage.label(cand)
    sizes = ndimage.sum(cand, labels, np.arange(1, count + 1))
    cand = np.isin(labels, np.nonzero(sizes >= 64)[0] + 1)
    water = cand | (toolkit_water & ~inside) | ndimage.binary_erosion(toolkit_water, iterations=10)
    return water, {"shoreline": "toolkit water share (100 m) with the edge moved to the aerial photo's near-infrared band (3 m)",
                   "nir_water_below": NIR_WATER_BELOW, "cells_changed_to_water": int((water & ~toolkit_water).sum()),
                   "cells_changed_to_land": int((~water & toolkit_water).sum())}


def terrain_heights(land_hi, water, built):
    """Keep lake levels local to the shoreline, even when a reservoir overlooks a valley."""
    # water level per connected water body: sea (touching the west edge) is 0, any other body takes the
    # low end of the land heights along its shore. Assumption: the grid has no water surface heights.
    labels, _ = ndimage.label(water)
    lvl = np.zeros(water.shape, np.float32)
    shore = ndimage.binary_dilation(water, iterations=2) & ~water
    west_bodies = set(np.unique(labels[:, 0])) - {0}
    for i, box in enumerate(ndimage.find_objects(labels), start=1):
        if i in west_bodies or box is None:
            continue
        grown = tuple(slice(max(s.start - 3, 0), s.stop + 3) for s in box)
        body = labels[grown] == i
        ring = ndimage.binary_dilation(body, iterations=2) & shore[grown]
        if ring.any():
            lvl[grown][body] = max(0.0, float(np.percentile(land_hi[grown][ring], 10)) - 0.5)
    # A water triangle needs the level at all its corners, including diagonal
    # neighbours on the bank. Extending that floor across the entire nearest-lake
    # region would raise dry valleys and cut cliffs at the watershed boundary.
    bank = ndimage.binary_dilation(water, structure=np.ones((3, 3), bool))
    nearest = fill_nearest(lvl, ~water) if water.any() else lvl
    floor = np.where(bank, nearest, 0.0)  # sea plane under the city
    depth = np.clip(1.5 + ndimage.distance_transform_edt(water) * 0.6, 0, 30)
    z = ndimage.gaussian_filter(np.where(water, floor - depth, np.maximum(land_hi, floor + 0.6)), 0.6)
    # Smoothing the illustrative bed must not flood dry samples or building pads.
    z = np.where(water, z, np.maximum(z, floor + 0.6))
    z = np.where(built, np.maximum(z, floor + 1.2), z).astype(np.float32)

    # Consumers interpolate this field for shoreline clipping and 4 m bridge
    # clearance. Outside the bank keep it buried, even on low inland streets.
    lvl = np.where(bank, nearest, np.minimum(nearest, z - 5.0)).astype(np.float32)
    wet = ndimage.binary_dilation(z < lvl - 0.05, iterations=1)
    return z, lvl, wet


def build_terrain(cfg: dict, building_geoms: list[dict], input_dir: Path) -> dict:
    grids = {}
    for path in find(cfg["glob"], "grid_100m_*.tif"):
        bands, transform = read_bands(path)
        grids.update(bands)
    hazard, _ = read_bands(cfg["hazard_grid"])
    h, w = grids["elevation"].shape
    res = transform.a
    west, north = transform.c, transform.f
    project = Projector(cfg["epsg"], west + w * res / 2, north - h * res / 2)

    elev = grids["elevation"]
    water_cover = grids["land_cover:water"]
    if cfg.get("fill_outside") and cfg.get("surroundings") and Path(cfg["surroundings"]).exists():
        # The 100 m grids are cut to the city boundary; outside it they hold no value. Seattle's box is mostly water
        # there, so it is drawn as water. A city of the autocity page takes ground and water from the 200 m grid.
        sb, st = read_bands(cfg["surroundings"])
        clon, clat = np.meshgrid(west + (np.arange(w) + 0.5) * res, north - (np.arange(h) + 0.5) * res)
        coarse = lambda a: Grid(fill_nearest(np.nan_to_num(a, nan=0.0), np.isnan(a)), st.c, st.f, st.a).sample(clon, clat)  # noqa: E731
        outside = np.isnan(elev)
        elev = np.where(outside, coarse(sb["elevation"]), elev)
        water_cover = np.where(np.isnan(water_cover), coarse(sb["land_cover:water"]), water_cover)
        for name in ("land_cover:built-up", "land_cover:tree cover", "land_cover:grassland", "land_cover:bare"):
            grids[name] = np.where(np.isnan(grids[name]), coarse(sb[name]), grids[name])
        shore_fill = int(outside.sum())
    water_frac = np.nan_to_num(water_cover, nan=1.0)
    water100 = np.isnan(elev) | (water_frac > 0.5)
    land_elev = fill_nearest(np.where(np.isnan(elev), 0, elev), np.isnan(elev))

    hi = Grid(np.zeros((h * UP, w * UP), np.float32), west, north, res / UP)
    glon, glat = hi.lonlat()
    gxy = project(glon, glat).astype(np.float32)
    water = ndimage.zoom(water100.astype(np.uint8), UP, order=0).astype(bool)
    refined, shore_note = photo_water(input_dir, gxy, water)
    if refined is not None:
        water = refined

    land_hi = ndimage.gaussian_filter(ndimage.zoom(land_elev, UP, order=3, mode="nearest"), 0.8)
    fine_cells = 0
    for path in cfg.get("fine_elevation", []):
        if not Path(path).exists():
            continue
        with rasterio.open(path) as r:
            a, t = r.read(1).astype(np.float32), r.transform
        # the 20 m grid is a surface model: an opening over 100 m takes roofs and tree tops off, the hills stay
        a = fill_nearest(np.nan_to_num(a, nan=0.0), np.isnan(a))
        a = ndimage.gaussian_filter(ndimage.grey_opening(a, size=(5, 7)), 1.2)
        fine = Grid(a, t.c, t.f, t.a)
        inside = (glon >= t.c) & (glon <= t.c + a.shape[1] * t.a) & (glat <= t.f) & (glat >= t.f - a.shape[0] * t.a)
        land_hi = np.where(inside, fine.sample(glon, glat), land_hi)
        fine_cells += int(inside.sum())
    shore_note["terrain_cells_from_20m_grid"] = fine_cells
    if cfg.get("fill_outside") and "shore_fill" in locals():
        shore_note["cells_outside_boundary_from_200m_grid"] = shore_fill
    # ground under every building is land, whatever the water mask says
    hi_transform = rasterio.Affine(res / UP, 0, west, 0, -res / UP, north)
    built = features.rasterize(building_geoms, out_shape=water.shape, transform=hi_transform, all_touched=True, dtype="uint8")
    hi.a, lvl, wet = terrain_heights(land_hi, water, built.astype(bool))

    def up(a: np.ndarray, order: int = 1) -> np.ndarray:
        return np.clip(ndimage.zoom(np.nan_to_num(a, nan=0.0), UP, order=order, mode="nearest"), 0, None).astype(np.float32)

    out = {
        "z": hi.a, "water_level": lvl.astype(np.float32), "wet": wet,
        "lc_built": up(grids["land_cover:built-up"]), "lc_tree": up(grids["land_cover:tree cover"]),
        "lc_grass": up(grids["land_cover:grassland"]), "lc_bare": up(grids["land_cover:bare"]),
        "flood_river_rp100": up(grids["flood_river_rp100"]), "flood_river_rp10": up(grids["flood_river_rp10"]),
        "flood_coast": up(hazard["flood_coast"], 0), "liquefaction": up(hazard["liquefaction:in_zone"], 0),
        "landslide": up(hazard["landslide:in_zone"], 0),
    }
    out["xy"] = gxy
    if cfg.get("surroundings") and Path(cfg["surroundings"]).exists():
        bands, t = read_bands(cfg["surroundings"])
        sh, sw = bands["elevation"].shape
        slon, slat = np.meshgrid(t.c + (np.arange(sw) + 0.5) * t.a, t.f - (np.arange(sh) + 0.5) * t.a)
        sxy = project(slon, slat).astype(np.float32)
        sz = np.nan_to_num(bands["elevation"], nan=0.0)
        swater = np.nan_to_num(bands["land_cover:water"], nan=0.0) > 0.5
        margin = 300.0
        in_city = ((sxy[..., 0] > gxy[..., 0].min() + margin) & (sxy[..., 0] < gxy[..., 0].max() - margin)
                   & (sxy[..., 1] > gxy[..., 1].min() + margin) & (sxy[..., 1] < gxy[..., 1].max() - margin))
        sz = np.where(swater | in_city, -8.0, np.maximum(sz, 0.5)).astype(np.float32)
        out.update(sur_xy=sxy, sur_z=sz, sur_tree=np.nan_to_num(bands["land_cover:tree cover"]), sur_built=np.nan_to_num(bands["land_cover:built-up"]),
                   sur_grass=np.nan_to_num(bands["land_cover:grassland"]) + np.nan_to_num(bands["land_cover:cropland"]),
                   sur_snow=np.nan_to_num(bands["land_cover:snow and ice"]), sur_bare=np.nan_to_num(bands["land_cover:bare"]))
        shore_note["surroundings"] = {"cell_m": 200, "shape": [sh, sw], "highest_m": round(float(bands["elevation"].max()), 1)}
    return {"hi": hi, "arrays": out, "grids": grids, "water100": water100, "project": project, "shore_note": shore_note,
            "west": west, "north": north, "res": res, "shape100": (h, w)}


# --- buildings ---------------------------------------------------------------------------------


def load_buildings(cfg: dict, bbox) -> dict:
    lon, lat, counts, height, floors, geoms, seen = [], [], [], [], [], [], set()
    for path in find(cfg["glob"], "buildings_*.geojson"):
        for ft in json.load(open(path))["features"]:
            if ft["id"] in seen:
                continue
            seen.add(ft["id"])
            g = ft["geometry"]
            polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            p = ft["properties"]
            for poly in polys:
                ring = np.asarray(poly[0], dtype=np.float64)[:, :2]
                if len(ring) > 1 and (ring[0] == ring[-1]).all():
                    ring = ring[:-1]
                keep = np.ones(len(ring), bool)
                keep[1:] = (np.abs(np.diff(ring, axis=0)) > 1e-9).any(axis=1)
                ring = ring[keep]
                if len(ring) < 3:
                    continue
                if bbox and not (bbox[0] <= ring[0, 0] <= bbox[2] and bbox[1] <= ring[0, 1] <= bbox[3]):
                    continue
                lon.append(ring[:, 0])
                lat.append(ring[:, 1])
                counts.append(len(ring))
                height.append(p.get("height_m") or np.nan)
                floors.append(p.get("num_floors") or np.nan)
                geoms.append({"type": "Polygon", "coordinates": [poly[0]]})
    return {"lon": np.concatenate(lon), "lat": np.concatenate(lat), "counts": np.asarray(counts),
            "height": np.asarray(height, np.float32), "floors": np.asarray(floors, np.float32), "geoms": geoms,
            "features": len(seen)}


def finish_buildings(b: dict, project: Projector, hi: Grid) -> tuple[dict, dict]:
    counts = b["counts"]
    start = np.concatenate([[0], np.cumsum(counts)])
    n = start[-1]
    xy = project(b["lon"], b["lat"])
    zv = hi.sample(b["lon"], b["lat"])
    rid = np.repeat(np.arange(len(counts)), counts)
    nxt = np.arange(n) + 1
    nxt[start[1:] - 1] = start[:-1]
    cross = xy[:, 0] * xy[nxt, 1] - xy[nxt, 0] * xy[:, 1]
    area = 0.5 * np.add.reduceat(cross, start[:-1])
    centroid = np.stack([np.add.reduceat(xy[:, 0], start[:-1]), np.add.reduceat(xy[:, 1], start[:-1])], 1) / counts[:, None]

    # every ring counter-clockwise, so walls face out and roofs face up
    idx = np.arange(n)
    for i in np.nonzero(area < 0)[0]:
        idx[start[i]:start[i + 1]] = np.arange(start[i + 1] - 1, start[i] - 1, -1)
    xy, zv = xy[idx], zv[idx]
    area = np.abs(area)

    # height: measured, else floors x storey height, else the median measured height of the same footprint class
    measured = ~np.isnan(b["height"])
    source = np.where(measured, 0, np.where(~np.isnan(b["floors"]), 1, 2)).astype(np.uint8)
    height = np.where(measured, b["height"], b["floors"] * FLOOR_M)
    bins = np.digitize(area, AREA_BINS[1:-1])
    rule = {}
    for k in range(len(AREA_BINS) - 1):
        m = measured & (bins == k)
        med = float(np.median(b["height"][m])) if m.any() else 6.0
        rule[f"{AREA_BINS[k]:g}-{AREA_BINS[k + 1]:g} m2"] = {"assumed_height_m": round(med, 2), "measured_in_class": int(m.sum()),
                                                            "assumed_in_class": int(((source == 2) & (bins == k)).sum())}
        height = np.where((source == 2) & (bins == k), med, height)
    height = np.maximum(height, 2.2).astype(np.float32)

    base = np.minimum.reduceat(zv, start[:-1]) - 0.4
    top = np.maximum(base + 0.4 + height, np.maximum.reduceat(zv, start[:-1]) + 2.2)

    # sort by tile, so a tile is one contiguous slice
    x0, y0 = xy[:, 0].min(), xy[:, 1].min()
    tx = np.floor((centroid[:, 0] - x0) / TILE_M).astype(np.int64)
    ty = np.floor((centroid[:, 1] - y0) / TILE_M).astype(np.int64)
    tile = ty * 1000 + tx
    order = np.argsort(tile, kind="stable")
    new_counts = counts[order]
    new_start = np.concatenate([[0], np.cumsum(new_counts)])
    gather = np.repeat(start[:-1][order] - new_start[:-1], new_counts) + np.arange(n)
    del rid
    out = {
        "xy": xy[gather].astype(np.float32), "start": new_start.astype(np.int64),
        "base": base[order].astype(np.float32), "top": top[order].astype(np.float32),
        "height": height[order], "source": source[order], "area": area[order].astype(np.float32),
        "tile": tile[order],
    }
    stats = {
        "footprints": int(len(counts)), "ring_vertices": int(n),
        "height_measured": int(measured.sum()), "height_from_floors": int((source == 1).sum()),
        "height_assumed": int((source == 2).sum()),
        "share_measured": round(float(measured.mean()), 4),
        "tallest_measured_m": round(float(np.nanmax(b["height"])), 1),
        "assumed_height_rule": rule,
    }
    return out, stats


# --- roads -------------------------------------------------------------------------------------


def densify(line: np.ndarray, step_deg: float) -> np.ndarray:
    seg = np.linalg.norm(np.diff(line, axis=0), axis=1)
    if len(line) < 2 or seg.max(initial=0) <= step_deg:
        return line
    parts = [line[:1]]
    for a, b, s in zip(line[:-1], line[1:], seg):
        k = max(1, int(math.ceil(s / step_deg)))
        parts.append(a + (b - a) * (np.arange(1, k + 1) / k)[:, None])
    return np.concatenate(parts)


def ribbons(lines: list[np.ndarray], widths: np.ndarray, lift: np.ndarray, project: Projector, terrain: dict) -> dict:
    """Each polyline becomes a strip of quads lying on the ground (or on a deck over water)."""
    hi: Grid = terrain["hi"]
    level = Grid(terrain["arrays"]["water_level"], hi.west, hi.north, hi.res)
    lonlat = np.concatenate(lines)
    counts = np.asarray([len(line) for line in lines])
    start = np.concatenate([[0], np.cumsum(counts)])
    n = start[-1]
    p = project(lonlat[:, 0], lonlat[:, 1])
    lid = np.repeat(np.arange(len(lines)), counts)
    prev = np.maximum(np.arange(n) - 1, start[:-1][lid])
    nxt = np.minimum(np.arange(n) + 1, start[1:][lid] - 1)
    tangent = p[nxt] - p[prev]
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-6)
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], 1)
    half = (widths[lid] / 2)[:, None]
    left, right = p + normal * half, p - normal * half
    seg = np.linalg.norm(p - p[prev], axis=1)
    along = np.cumsum(seg) - np.repeat(np.cumsum(seg)[start[:-1]], counts)

    # height: the ground at the centre line (a road is level across), on a deck where the line is over water
    zc = hi.sample(lonlat[:, 0], lonlat[:, 1])
    lv = level.sample(lonlat[:, 0], lonlat[:, 1])
    zc = np.maximum(zc, lv + 4.0) + lift[lid]
    verts = np.concatenate([np.column_stack([left, zc]), np.column_stack([right, zc])]).astype(np.float32)
    i = np.nonzero(np.arange(n) != start[1:][lid] - 1)[0]
    quads = np.column_stack([i + n, i + 1 + n, i + 1, i]).astype(np.int32)  # right, right next, left next, left
    uv = np.stack([
        np.column_stack([np.ones(len(i)), along[i]]), np.column_stack([np.ones(len(i)), along[i + 1]]),
        np.column_stack([np.zeros(len(i)), along[i + 1]]), np.column_stack([np.zeros(len(i)), along[i]]),
    ], 1).astype(np.float32)
    return {"verts": verts, "quads": quads, "uv": uv, "width": widths[lid][i].astype(np.float32), "line": lid[i]}


def load_lines(paths: list[str], bbox, step_deg: float, *, tunnels=None) -> tuple[list[np.ndarray], list[str], list[dict]]:
    lines, classes, geoms = [], [], []
    for path in paths:
        with open(path) as source:
            features = json.load(source)["features"]
        for ft in features:
            g = ft["geometry"]
            parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []
            for part in parts:
                line = np.asarray(part, dtype=np.float64)[:, :2]
                if len(line) < 2:
                    continue
                if bbox and not (bbox[0] <= line[0, 0] <= bbox[2] and bbox[1] <= line[0, 1] <= bbox[3]):
                    continue
                if tunnels is not None:
                    tunnels.append(ft["properties"].get("is_tunnel") is True)
                lines.append(densify(line, step_deg))
                classes.append(ft["properties"].get("class") or "unknown")
                geoms.append({"type": "LineString", "coordinates": part})
    return lines, classes, geoms


# --- trees -------------------------------------------------------------------------------------


def place_trees(terrain: dict, blocked_geoms: list[dict], project: Projector, bbox, seed: int = 7) -> tuple[dict, dict]:
    rng = np.random.default_rng(seed)
    g = terrain["grids"]
    h, w = terrain["shape100"]
    res, west, north = terrain["res"], terrain["west"], terrain["north"]
    cover = np.nan_to_num(g["land_cover:tree cover"], nan=0.0)
    cover[terrain["water100"]] = 0
    cell_m2 = (res * 111_320 * math.cos(math.radians(north - h * res / 2))) * (res * 110_574)
    lam = cover * cell_m2 / CROWN_M2
    n = rng.poisson(lam)
    rows, cols = np.nonzero(n)
    reps = n[rows, cols]
    r = np.repeat(rows, reps) + rng.random(reps.sum())
    c = np.repeat(cols, reps) + rng.random(reps.sum())
    lon, lat = west + c * res, north - r * res
    if bbox:
        keep = (lon >= bbox[0]) & (lon <= bbox[2]) & (lat >= bbox[1]) & (lat <= bbox[3])
        lon, lat, r, c = lon[keep], lat[keep], r[keep], c[keep]
    drawn = len(lon)

    mask_res = res / MASK_UP
    mask_transform = rasterio.Affine(mask_res, 0, west, 0, -mask_res, north)
    blocked = features.rasterize(blocked_geoms, out_shape=(h * MASK_UP, w * MASK_UP), transform=mask_transform,
                                 all_touched=True, dtype="uint8")
    mr = np.clip(((north - lat) / mask_res).astype(int), 0, h * MASK_UP - 1)
    mc = np.clip(((lon - west) / mask_res).astype(int), 0, w * MASK_UP - 1)
    hi: Grid = terrain["hi"]
    z = hi.sample(lon, lat)
    level = Grid(terrain["arrays"]["water_level"], hi.west, hi.north, hi.res).sample(lon, lat)
    keep = (blocked[mr, mc] == 0) & (z > level + 0.3)
    lon, lat, z, r, c = lon[keep], lat[keep], z[keep], r[keep], c[keep]

    th = g["tree_height"]
    known = ~np.isnan(th)
    median = float(np.nanmedian(th))
    cell_h = np.where(known, th, median)[r.astype(int), c.astype(int)]
    height = np.clip(cell_h * rng.uniform(0.7, 1.15, len(lon)), 4, 55).astype(np.float32)
    conifer = rng.random(len(lon)) < np.clip(0.25 + (cell_h - 12) / 40, 0.2, 0.8)  # invented: taller stands lean conifer
    xy = project(lon, lat)
    trees = {
        "xyz": np.column_stack([xy, z - 0.2]).astype(np.float32), "height": height,
        "kind": np.where(conifer, rng.integers(0, 2, len(lon)), rng.integers(2, 4, len(lon))).astype(np.int32),
        "rot": rng.uniform(0, 6.283, len(lon)).astype(np.float32),
        "width": rng.uniform(0.8, 1.25, len(lon)).astype(np.float32),
    }
    stats = {"drawn_from_tree_cover": int(drawn), "placed": int(len(lon)),
             "rejected_on_buildings_roads_water": int(drawn - len(lon)),
             "cells_with_measured_tree_height": int(known.sum()), "median_tree_height_m": round(median, 1)}
    return trees, stats


# --- the redesign ------------------------------------------------------------------------------

PARK_TREES_PER_CELL = 28  # trees drawn per 100 m park cell; assumption for the picture
WETLAND_TREES_PER_CELL = 6
BLOCK_BARS = [  # a courtyard block inside a 100 m cell: bars as (centre x, centre y, length x, length y) in metres
    (0, 33, 78, 14), (0, -33, 78, 14), (-32, 0, 14, 40), (32, 0, 14, 40),
]


def redesign(style_path: Path, terrain: dict, buildings: dict, project: Projector, seed: int = 11) -> tuple[dict, dict]:
    """A style of tools/designer.py (100 m cells: new homes, park, wetland) as model geometry.

    Drawing rules, all ours: buildings standing in a plan cell are taken out; a new-homes cell gets a courtyard
    block of bars at the cell's `height_m`; park and wetland cells get trees. The plan decides where and how
    high, never the shape.
    """
    rng = np.random.default_rng(seed)
    h, w = terrain["shape100"]
    res, west, north = terrain["res"], terrain["west"], terrain["north"]
    kind = np.zeros((h, w), np.uint8)  # 1 new homes, 2 park, 3 wetland
    height = np.zeros((h, w), np.float32)
    code = {"new homes": 1, "park": 2, "wetland": 3}
    residents = 0.0
    for ft in json.load(open(style_path))["features"]:
        ring = np.asarray(ft["geometry"]["coordinates"][0])
        col = int((ring[:4, 0].mean() - west) / res)
        row = int((north - ring[:4, 1].mean()) / res)
        if 0 <= row < h and 0 <= col < w:
            k = code[ft["properties"]["kind"]]
            kind[row, col] = k
            if k == 1:
                height[row, col] = ft["properties"]["height_m"]
                residents += ft["properties"]["residents"]

    start = buildings["start"]
    centroid = np.add.reduceat(buildings["xy"].astype(np.float64), start[:-1], axis=0) / np.diff(start)[:, None]
    lon, lat = project.inverse(centroid)
    col = np.clip(((lon - west) / res).astype(int), 0, w - 1)
    row = np.clip(((north - lat) / res).astype(int), 0, h - 1)
    removed = kind[row, col] > 0

    hi: Grid = terrain["hi"]
    level = Grid(terrain["arrays"]["water_level"], hi.west, hi.north, hi.res)
    rows, cols = np.nonzero(kind == 1)
    clon, clat = west + (cols + 0.5) * res, north - (rows + 0.5) * res
    centre = project(clon, clat)
    cz, clv = hi.sample(clon, clat), level.sample(clon, clat)
    xy, base, top, hgt, tile = [], [], [], [], []
    x0, y0 = buildings["xy"][:, 0].min(), buildings["xy"][:, 1].min()
    for i in range(len(rows)):
        if cz[i] < clv[i] + 0.3:
            continue
        turn = rng.integers(0, 2)
        skip = rng.integers(0, 6)  # most blocks are open on one side
        for j, (bx, by, lx, ly) in enumerate(BLOCK_BARS):
            if j == skip:
                continue
            if turn:
                bx, by, lx, ly = by, bx, ly, lx
            x, y = centre[i, 0] + bx, centre[i, 1] + by
            xy.append([[x - lx / 2, y - ly / 2], [x + lx / 2, y - ly / 2], [x + lx / 2, y + ly / 2], [x - lx / 2, y + ly / 2]])
            # bars of one block differ by up to two storeys, never higher than the plan
            hgt.append(max(height[rows[i], cols[i]] - 3.0 * rng.integers(0, 3), 3.0))
            base.append(cz[i] - 1.5)
            top.append(cz[i] + hgt[-1])
            tile.append(int((y - y0) // TILE_M) * 1000 + int((x - x0) // TILE_M))
    order = np.argsort(np.asarray(tile), kind="stable")
    nxy = np.asarray(xy, np.float32)[order].reshape(-1, 2)

    def cell_trees(code_value: int, per_cell: int):
        r, c = np.nonzero(kind == code_value)
        r = np.repeat(r, per_cell) + rng.random(len(r) * per_cell)
        c = np.repeat(c, per_cell) + rng.random(len(c) * per_cell)
        tlon, tlat = west + c * res, north - r * res
        z = hi.sample(tlon, tlat)
        keep = z > level.sample(tlon, tlat) + 0.3
        return np.column_stack([project(tlon[keep], tlat[keep]), z[keep] - 0.2])

    park, wet = cell_trees(2, PARK_TREES_PER_CELL), cell_trees(3, WETLAND_TREES_PER_CELL)
    txyz = np.concatenate([park, wet]).astype(np.float32)
    n = len(txyz)
    out = {
        "building_removed": removed,
        "plan": ndimage.zoom(kind, UP, order=0),
        "nb_xy": nxy, "nb_start": np.arange(0, len(nxy) + 1, 4, dtype=np.int64),
        "nb_base": np.asarray(base, np.float32)[order], "nb_top": np.asarray(top, np.float32)[order],
        "nb_height": np.asarray(hgt, np.float32)[order], "nb_source": np.full(len(order), 3, np.uint8), "nb_tile": np.asarray(tile)[order],
        "tree_xyz": txyz, "tree_height": rng.uniform(7, 19, n).astype(np.float32), "tree_kind": rng.integers(0, 4, n).astype(np.int32),
        "tree_rot": rng.uniform(0, 6.283, n).astype(np.float32), "tree_width": rng.uniform(0.8, 1.25, n).astype(np.float32),
    }
    stats = {"style_file": str(style_path), "cells_new_homes": int((kind == 1).sum()), "cells_park": int((kind == 2).sum()),
             "cells_wetland": int((kind == 3).sum()), "residents_in_new_homes": round(residents),
             "buildings_removed": int(removed.sum()), "new_bars": int(len(order)), "trees_added": int(n),
             "rules": "ours: buildings in plan cells removed; each new-homes cell one courtyard block at the plan's height_m "
                      f"(bars up to two storeys lower); {PARK_TREES_PER_CELL} trees per park cell, {WETLAND_TREES_PER_CELL} per wetland cell"}
    return out, stats


def flood_wave(path: Path, hi: Grid) -> dict | None:
    """The flood arrival of #i111 (tools/hazards/flood_wave.py, our own model) on the terrain grid.

    Nearest 20 m cell per grid node, cut to the window of the grid the wave file covers. Depth in centimetres per frame.
    """
    if not path.exists():
        return None
    wave = np.load(path)
    west, south, east, north = (float(v) for v in wave["bounds"])
    depth = wave["depth_cm"]
    frames, rows, cols = depth.shape
    lon, lat = hi.lonlat()
    col = np.floor((lon - west) / (east - west) * cols).astype(np.int64)
    row = np.floor((north - lat) / (north - south) * rows).astype(np.int64)
    inside = (col >= 0) & (col < cols) & (row >= 0) & (row < rows)
    rr, cc = np.nonzero(inside)
    r0, r1, c0, c1 = int(rr.min()), int(rr.max()) + 1, int(cc.min()), int(cc.max()) + 1
    win = (slice(r0, r1), slice(c0, c1))
    out = depth[:, np.clip(row[win], 0, rows - 1), np.clip(col[win], 0, cols - 1)]
    out[:, ~inside[win]] = 0
    return {"depth_cm": out.astype(np.uint16), "inside": inside[win], "window": np.array([r0, r1, c0, c1], np.int64),
            "minutes": np.asarray(wave["minutes"], np.float32)}


# --- main --------------------------------------------------------------------------------------


def run(city: str, bbox, out: Path, style: str = "compact_sponge") -> dict:
    t0 = time.time()
    cfg = city_config(city)
    out.mkdir(parents=True, exist_ok=True)

    b = load_buildings(cfg, bbox)
    print(f"buildings read: {len(b['counts'])} rings, {time.time() - t0:.0f} s")
    terrain = build_terrain(cfg, b["geoms"], out)
    h, w = terrain["shape100"]
    lon0 = terrain["west"] + w * terrain["res"] / 2
    lat0 = terrain["north"] - h * terrain["res"] / 2
    project = terrain["project"]

    hi: Grid = terrain["hi"]
    np.savez_compressed(out / "terrain.npz", **terrain["arrays"])
    print(f"terrain: {hi.a.shape}, {time.time() - t0:.0f} s")
    wave = flood_wave(Path(f"data/hazards/{city}/flood_wave.npz"), hi)
    if wave:
        np.savez_compressed(out / "flood_wave.npz", **wave)
        print(f"flood wave: {wave['depth_cm'].shape}, {time.time() - t0:.0f} s")

    buildings, bstats = finish_buildings(b, project, hi)
    np.savez_compressed(out / "buildings.npz", **buildings)
    print(f"buildings: {bstats['footprints']}, {time.time() - t0:.0f} s")

    step = 25.0 / 111_000
    lines, classes, road_geoms = load_lines(find(cfg["glob"], "roads_*.geojson"), bbox, step)
    widths = np.asarray([ROAD_WIDTH.get(c, 4.0) for c in classes], np.float32)
    group = np.asarray([ROAD_GROUP.get(c, 1) for c in classes], np.int32)
    lift = 0.12 + (2 - group) * 0.05
    road = ribbons(lines, widths, lift.astype(np.float32), project, terrain)
    tunnels = []
    rail_lines, _, _ = load_lines(find(cfg["glob"], "railways_*.geojson"), bbox, step, tunnels=tunnels)
    rail = ribbons(rail_lines, np.full(len(rail_lines), RAIL_WIDTH, np.float32),
                   np.full(len(rail_lines), 0.3, np.float32), project, terrain) if rail_lines else None
    payload = {"road_verts": road["verts"], "road_quads": road["quads"], "road_uv": road["uv"],
               "road_group": group[road["line"]], "road_width": road["width"]}
    if rail:
        payload["rail_tunnel"] = np.asarray(tunnels)[rail["line"]]
        payload.update(rail_verts=rail["verts"], rail_quads=rail["quads"], rail_uv=rail["uv"])
    np.savez_compressed(out / "roads.npz", **payload)
    print(f"roads: {len(lines)} lines, {len(road['quads'])} quads, {time.time() - t0:.0f} s")

    drivable = [g for g, c in zip(road_geoms, classes) if ROAD_GROUP.get(c, 1) < 2]
    trees, tstats = place_trees(terrain, b["geoms"] + drivable, project, bbox)
    np.savez_compressed(out / "trees.npz", **trees)
    print(f"trees: {tstats['placed']}, {time.time() - t0:.0f} s")

    rstats = None
    style_path = Path(f"data/styles/{city}-{style}.geojson")
    if style_path.exists():
        plan, rstats = redesign(style_path, terrain, buildings, project)
        np.savez_compressed(out / "redesign.npz", **plan)
        print(f"redesign: {rstats['new_bars']} bars, {rstats['buildings_removed']} buildings removed, {time.time() - t0:.0f} s")

    class_counts: dict[str, int] = {}
    for c in classes:
        class_counts[c] = class_counts.get(c, 0) + 1
    meta = {
        "city": city, "bbox": bbox,
        "crs": f"EPSG:{cfg['epsg']} shifted so that the origin is the grid centre",
        "origin_lonlat": [lon0, lat0], "origin_utm": [project.x0, project.y0],
        "sources": {
            "buildings": [str(Path(p).relative_to(".")) for p in find(cfg["glob"], "buildings_*.geojson")],
            "roads": [str(Path(p).relative_to(".")) for p in find(cfg["glob"], "roads_*.geojson")],
            "railways": [str(Path(p).relative_to(".")) for p in find(cfg["glob"], "railways_*.geojson")],
            "grids": [str(Path(p).relative_to(".")) for p in find(cfg["glob"], "grid_100m_*.tif")] + [cfg["hazard_grid"]]
                     + [p for p in cfg.get("fine_elevation", []) + [cfg.get("surroundings", "")] if p and Path(p).exists()],
        },
        "terrain": {"cell_m": 100 / UP, "source_cell_m": 100, "shape": list(hi.a.shape),
                    "water_cells_100m": int(terrain["water100"].sum()), **terrain["shore_note"],
                    "note": "100 m toolkit elevation, upsampled and smoothed; the bed under water is invented"},
        "buildings": bstats,
        "roads": {"lines": len(lines), "quads": int(len(road["quads"])), "by_class": class_counts,
                  "width_rule_m": ROAD_WIDTH, "note": "widths are assumed per class; decks over water are assumed 4 m above it"},
        "railways": {"lines": len(rail_lines)},
        "trees": {**tstats, "crown_m2": CROWN_M2,
                  "note": "count from the tree-cover share per 100 m cell, height from the tree-height band; "
                          "single positions and species are invented"},
        "redesign": rstats,
        "seconds": round(time.time() - t0, 1),
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--city", default="seattle", help="seattle, or a city of data/autocity/")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("W", "S", "E", "N"), help="only buildings, roads and trees inside")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--style", default="compact_sponge", help="which plan of data/styles/<city>-<style>.geojson the redesign shows")
    args = ap.parse_args()
    out = args.out or Path("runs/model3d") / args.city / "input"
    meta = run(args.city, args.bbox, out, args.style)
    print(json.dumps({k: meta[k] for k in ("redesign", "seconds")}, indent=1)[:1500])
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
