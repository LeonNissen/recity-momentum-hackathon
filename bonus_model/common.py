"""Shared definitions: the tiles, the classes, where files live, and the call-log lookup."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CALLS = REPO / "data" / "calls"
SCENES = HERE / "data" / "scenes"
MANIFEST = HERE / "data" / "manifest.json"
RESULTS = HERE / "results"
PRED = RESULTS / "pred"

# One tile of about 8 x 10 km per city: [west, south, east, north]. Chosen for variety of
# climate and building style and for a hazard zone inside the tile, not as a city choice.
CITIES = {
    "lisbon": [-9.2, 38.69, -9.112, 38.778],
    "hamburg": [9.93, 53.5, 10.018, 53.588],
    "san_francisco": [-122.45, 37.73, -122.362, 37.818],
    "new_orleans": [-90.12, 29.92, -90.032, 30.008],
    "kochi": [133.5, 33.52, 133.588, 33.608],
    "jakarta": [106.78, -6.17, 106.868, -6.082],
    "wellington": [174.74, -41.33, 174.828, -41.242],
    "cape_town": [18.4, -33.98, 18.488, -33.892],
}
# The chosen city (#i2), whole boundary box in a 3 x 3 grid of tiles (#i31). Kept apart from CITIES:
# the model was never trained on it, the 8 folds and their numbers stay as they are.
SEATTLE_TILES = {
    f"seattle_r{r}c{c}": [round(-122.461 + 0.079 * c, 3), round(47.48 + 0.085 * r, 3),
                          round(-122.461 + 0.079 * (c + 1), 3), round(47.48 + 0.085 * (r + 1), 3)]
    for r in range(3) for c in range(3)
}
SEATTLE_POINT = [-122.33, 47.61]  # the find_scenes point; one scene covers all 9 tiles
YEARS = ["2018", "2021", "2025"]
LABEL_YEAR = "2021"  # ESA WorldCover 2021 is the label

# find_scenes calls that are logged but not used, with the reason.
SKIPPED_SCENE_CALLS = {
    "fe54214760c5c633": "Hamburg, least-cloudy scene of all 2021 is 20 December (low sun); replaced by the May-September call",
}

CLASSES = ["green", "built", "bare", "water"]
GREEN, BUILT, BARE, WATER = range(4)
IGNORE = 255
# WorldCover class band (as named by export_grid) -> our class
WORLDCOVER_TO_CLASS = {
    "tree cover": GREEN, "shrubland": GREEN, "grassland": GREEN, "cropland": GREEN,
    "wetland": GREEN, "mangroves": GREEN, "moss and lichen": GREEN,
    "built-up": BUILT, "bare": BARE, "snow and ice": BARE, "water": WATER,
}
HAZARD_LAYERS = ["flood_river", "flood_coast", "landslide", "liquefaction", "quake_pga",
                 "wildfire", "built_surface", "population"]


def records() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(CALLS.glob("*.json"))]


def grid_record(all_records: list[dict], bbox: list[float], layers: list[str]) -> dict:
    """The finished export_grid call for this exact box and layer list."""
    for rec in all_records:
        args = rec.get("arguments", {})
        if (rec.get("tool") == "export_grid" and rec.get("status") == "finished"
                and args.get("area", {}).get("bbox") == bbox and args.get("layers") == layers
                and rec.get("files") and "error" not in rec["files"][0]):
            return rec
    raise LookupError(f"no logged export_grid for {bbox} {layers}")


def scene_records(all_records: list[dict], bbox: list[float]) -> dict[str, dict]:
    """Per year, the find_scenes call whose point lies in the box."""
    west, south, east, north = bbox
    found = {}
    for rec in all_records:
        if rec.get("tool") != "find_scenes" or rec.get("status") != "finished":
            continue
        if rec["call_id"] in SKIPPED_SCENE_CALLS:
            continue
        lon, lat = rec["arguments"]["point"]
        if west <= lon <= east and south <= lat <= north:
            found[rec["arguments"]["start"][:4]] = rec
    return found


def read_labels(path: Path) -> tuple[np.ndarray, dict]:
    """WorldCover share bands -> one class per 10 m cell (255 where the export is empty)."""
    with rasterio.open(path) as src:
        shares = src.read().astype("float32")
        names = [d.split(":", 1)[1] for d in band_names(src)]
        profile = {"transform": src.transform, "crs": src.crs, "height": src.height, "width": src.width}
    shares = np.nan_to_num(shares, nan=0.0)
    ours = np.zeros((len(CLASSES), *shares.shape[1:]), "float32")
    for band, name in zip(shares, names):
        ours[WORLDCOVER_TO_CLASS[name]] += band
    label = ours.argmax(0).astype("uint8")
    label[ours.sum(0) < 0.5] = IGNORE
    return label, profile


def band_names(src) -> list[str]:
    names = list(src.descriptions)
    if not all(names):
        raise ValueError(f"{src.name}: bands carry no names")
    return names


def scene_path(city: str, year: str) -> Path:
    return SCENES / f"{city}_{year}.tif"


def read_scene(city: str, year: str) -> np.ndarray:
    """RGB uint8, shape (3, H, W). Cells outside the scene are 0 in all bands."""
    with rasterio.open(scene_path(city, year)) as src:
        return src.read()
