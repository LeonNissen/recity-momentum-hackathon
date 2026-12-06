"""Shared by the hazard simulations (#i26): find a city's toolkit files by call_id, read them, write results.

Every simulation reads only files that a logged toolkit call downloaded (data/calls/, data/toolkit/),
named per city in tools/hazards/cities.json by call_id. Results go to data/hazards/<city>/<name>.json,
pictures to data/hazards/<city>/img/. Headline numbers of our own models are logged with
calllog.make_own_record, so each has a source file and a step ([EVID-1]).
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import calllog  # noqa: E402

WRITER = "tools/hazards"
PERMANENT_WATER_PERCENT = 75  # the toolkit's own rule (list_layers, flood_river: rule_source)


def city_config(key: str) -> dict:
    cities = json.loads((Path(__file__).with_name("cities.json")).read_text())
    if key not in cities:
        raise SystemExit(f"unknown city {key!r}; known: {', '.join(cities)}")
    return {"key": key, **cities[key]}


@lru_cache(maxsize=1)
def _records() -> dict[str, dict]:
    index: dict[str, dict] = {}
    for record in calllog.load_records(ROOT):
        if record.get("status") == "finished" and record.get("call_id"):
            if record.get("files") or record["call_id"] not in index:
                index[record["call_id"]] = record
    return index


def record_of(call_id: str) -> dict:
    try:
        return _records()[call_id]
    except KeyError:
        raise SystemExit(f"no finished call {call_id} in data/calls/") from None


def file_of(call_id: str) -> Path:
    """The one file a logged export call saved."""
    files = record_of(call_id).get("files") or []
    if len(files) != 1:
        raise SystemExit(f"call {call_id}: expected one saved file, found {len(files)}")
    return ROOT / files[0]["path"]


def rel(path: Path) -> str:
    return str(Path(path).resolve().relative_to(ROOT))


class Grid:
    """Bands of one toolkit GeoTIFF by name, nodata as NaN, EPSG:4326."""

    def __init__(self, bands: dict[str, np.ndarray], transform, sources: list[str]):
        self.bands, self.transform, self.sources = bands, transform, sources
        self.shape = next(iter(bands.values())).shape

    def __getitem__(self, name: str) -> np.ndarray:
        return self.bands[name]

    def zero(self, name: str) -> np.ndarray:
        return np.nan_to_num(self.bands[name])

    @property
    def bounds(self) -> list[float]:
        """[west, south, east, north]."""
        rows, cols = self.shape
        west, north = self.transform * (0, 0)
        east, south = self.transform * (cols, rows)
        return [west, south, east, north]

    def cell_km2(self) -> np.ndarray:
        """Area of each cell in km2 (cells are square in degrees, so narrower in metres to the north)."""
        rows, cols = self.shape
        lat = self.transform.f + (np.arange(rows) + 0.5) * self.transform.e
        deg = abs(self.transform.e)
        km = 111.32 * deg
        return np.repeat((km * km * np.cos(np.radians(lat)))[:, None], cols, axis=1)

    def sample(self, name: str, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
        """Band value at points; NaN outside the grid."""
        inv = ~self.transform
        col, row = inv * (np.asarray(lon), np.asarray(lat))
        col, row = np.floor(col).astype(int), np.floor(row).astype(int)
        ok = (row >= 0) & (row < self.shape[0]) & (col >= 0) & (col < self.shape[1])
        out = np.full(len(col), np.nan)
        out[ok] = self.bands[name][row[ok], col[ok]]
        return out

    def onto(self, other: "Grid", name: str, how: Resampling = Resampling.nearest) -> np.ndarray:
        """This grid's band resampled onto another grid's cells."""
        dst = np.full(other.shape, np.nan, dtype="float64")
        reproject(self.bands[name].astype("float64"), dst, src_transform=self.transform, src_crs="EPSG:4326",
                  dst_transform=other.transform, dst_crs="EPSG:4326", resampling=how,
                  src_nodata=np.nan, dst_nodata=np.nan)
        return dst


def read_grid(call_id: str) -> Grid:
    path = file_of(call_id)
    with rasterio.open(path) as src:
        bands = {name: src.read(i + 1).astype("float64") for i, name in enumerate(src.descriptions)}
        return Grid(bands, src.transform, [rel(path)])


def read_mosaic(call_ids: list[str]) -> Grid:
    """Several export_grid tiles with the same bands, joined into one grid."""
    paths = [file_of(c) for c in call_ids]
    sources = [rasterio.open(p) for p in paths]
    try:
        names = list(sources[0].descriptions)
        data, transform = merge(sources, nodata=np.nan)
    finally:
        for src in sources:
            src.close()
    return Grid({name: data[i].astype("float64") for i, name in enumerate(names)}, transform, [rel(p) for p in paths])


def inside_boundary(fine: Grid, city: dict) -> np.ndarray:
    """Fine cells inside the city: the 100 m grid by boundary ref is empty (NaN) outside the boundary."""
    coarse = read_grid(city["grid_100m_hazards"])
    return np.isfinite(coarse.onto(fine, "flood_coast"))


def read_plan(city: dict) -> Grid | None:
    """The re-housing plan of tools/rehousing.py on the 100 m grid: population_today, population_plan. None without a plan."""
    if not city.get("plan") or not (ROOT / city["plan"]).is_file():
        return None
    with rasterio.open(ROOT / city["plan"]) as src:
        bands = {name: src.read(i + 1).astype("float64") for i, name in enumerate(src.descriptions)}
        return Grid(bands, src.transform, [city["plan"]])


def plan_on_fine(plan: Grid, fine: Grid, fine_people: np.ndarray) -> np.ndarray:
    """Residents after the plan on a finer grid. Where people live today the fine pattern is scaled by the cell's
    plan/today ratio; in a 100 m cell that is empty today the newcomers are spread evenly. Assumption of ours."""
    today, after = plan.onto(fine, "population_today"), plan.onto(fine, "population_plan")
    today, after = np.nan_to_num(today), np.nan_to_num(after)
    per_coarse = (abs(plan.transform.e) / abs(fine.transform.e)) ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        scaled = np.where(today > 0, fine_people * after / today, after / per_coarse)
    after_fine = np.where(fine_people > 0, scaled, np.where(today > 0, 0.0, scaled))
    total = float(np.nansum(plan["population_plan"]))
    return after_fine * (total / after_fine.sum()) if after_fine.sum() > 0 else after_fine  # the two grids do not nest exactly


def buildings_kept(plan: Grid | None, lon: np.ndarray, lat: np.ndarray) -> np.ndarray | None:
    """Per building of today, the share of it that stands after the plan (band `buildings_kept` of
    tools/hazards/shown_plan.py: the share of its cell's residents that stay, 1 on cells without residents and in
    historic districts). None when the plan file has no such band. New buildings are not placed inside their cell,
    so they are in no building count of a simulation; the residents who move into them are counted."""
    if plan is None or "buildings_kept" not in plan.bands:
        return None
    kept = plan.sample("buildings_kept", lon, lat)
    return np.where(np.isfinite(kept), kept, 1.0)


def check_city(city: dict) -> dict:
    return record_of(city["check_city"])["response"]["payload"]


def zone_residents(city: dict, layer: str) -> float:
    """check_city's residents in a hazard zone: the number judges re-run."""
    for hazard in check_city(city)["hazards"]:
        if hazard["layer"] == layer:
            return float(hazard["residents_in_zone"])
    raise SystemExit(f"check_city has no hazard {layer}")


def load_features(call_id: str) -> list[dict]:
    return json.loads(file_of(call_id).read_text())["features"]


def building_points(city: dict) -> dict[str, np.ndarray]:
    """Centre of each building's outer ring, its footprint, height and id, for all building exports of the city."""
    lon, lat, height, ids, area = [], [], [], [], []
    for call_id in city["buildings"]:
        for feature in load_features(call_id):
            geometry = feature["geometry"]
            ring = geometry["coordinates"][0] if geometry["type"] == "Polygon" else geometry["coordinates"][0][0]
            xy = np.asarray(ring, dtype="float64")
            lon.append(xy[:, 0].mean())
            lat.append(xy[:, 1].mean())
            height.append(feature["properties"].get("height_m") or np.nan)
            ids.append(feature["id"])
            area.append(ring_area_m2(xy))
    return {"lon": np.array(lon), "lat": np.array(lat), "height_m": np.array(height, dtype="float64"), "id": np.array(ids),
            "footprint_m2": np.array(area)}


def ring_area_m2(xy: np.ndarray) -> float:
    """Area of a lon/lat ring in m2 (shoelace on flat local metres)."""
    x = (xy[:, 0] - xy[0, 0]) * 111_320.0 * np.cos(np.radians(xy[:, 1].mean()))
    y = (xy[:, 1] - xy[0, 1]) * 110_570.0
    return float(abs(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1])) / 2)


def iou(a: np.ndarray, b: np.ndarray) -> float:
    """Overlap of two masks: intersection over union."""
    return round(float((a & b).sum() / max((a | b).sum(), 1)), 3)


def out_dir(city: dict) -> Path:
    folder = ROOT / "data" / "hazards" / city["key"]
    (folder / "img").mkdir(parents=True, exist_ok=True)
    return folder


def write_result(city: dict, name: str, result: dict) -> Path:
    path = out_dir(city) / f"{name}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    return path


def log_own(step: str, sources: list[str], numbers: dict[str, tuple[float, str]]) -> str:
    """Log numbers of our own model with their source files and the step; returns the record id."""
    record = calllog.make_own_record(
        ROOT, step, sorted(set(sources)), [(key, json.dumps(value), unit) for key, (value, unit) in numbers.items()], WRITER
    )
    return record["id"]


def receipt(key: str, value: float, unit: str) -> dict:
    """A number in the shape `calllog check --used` verifies."""
    return {"value": value, "unit": unit, "receipt": key}


def depth_picture(path: Path, elevation: np.ndarray, depth: np.ndarray, bounds: list[float], title: str,
                  vmax: float, outline: np.ndarray | None = None) -> None:
    """Hillshade with water depth on top; optional outline of a zone (the toolkit's) for comparison."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource

    shade = LightSource(azdeg=315, altdeg=45).hillshade(np.nan_to_num(elevation), vert_exag=3, dx=20, dy=20)
    west, south, east, north = bounds
    aspect = 1 / np.cos(np.radians((south + north) / 2))
    height_in = 8.0
    fig, ax = plt.subplots(figsize=(height_in * (east - west) / (north - south) / aspect + 1.2, height_in))
    extent = [west, east, south, north]
    ax.imshow(shade, cmap="gray", extent=extent, vmin=0, vmax=1, aspect=aspect)
    shown = ax.imshow(np.ma.masked_where(~(depth > 0), depth), cmap="Blues", extent=extent, vmin=0, vmax=vmax,
                      alpha=0.85, aspect=aspect)
    if outline is not None:
        lon = np.linspace(west, east, outline.shape[1])
        lat = np.linspace(north, south, outline.shape[0])
        ax.contour(lon, lat, outline.astype(float), levels=[0.5], colors="#e74c3c", linewidths=0.6)
    fig.colorbar(shown, ax=ax, shrink=0.6, label="water depth, m")
    ax.set_title(title, fontsize=9)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def overlay_png(path: Path, depth: np.ndarray, vmax: float) -> None:
    """Transparent PNG of water depth for the twin: EPSG:4326, corners in the result's `bounds`."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    level = np.clip(np.nan_to_num(depth) / vmax, 0, 1)
    rgba = plt.get_cmap("Blues")(0.35 + 0.65 * level)
    rgba[..., 3] = np.where(depth > 0, 0.45 + 0.4 * level, 0.0)
    plt.imsave(path, rgba)
