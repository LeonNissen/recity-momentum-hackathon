"""Clip the Sentinel-2 scene of each candidate city out of the scene `find_scenes` named.

`find_scenes` answers with a link to a whole 110 km true-colour scene (a public,
cloud-optimised GeoTIFF that does not expire). This script reads only the window
over the city, thinned so the longer side stays under 4,096 pixels, and writes

    data/scenes/<city>.tif     8-bit RGB, the scene's own UTM grid, JPEG inside
    data/scenes/<city>.json    which logged call it comes from, date, link, window

Both are committed, so `make twin-data` needs no network. The newest finished
`find_scenes` record per city wins; a city whose clip already comes from that
record is skipped.

    uv run python tools/fetch_scenes.py [--force]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_twin_data as build  # noqa: E402
import calllog  # noqa: E402

MAX_SIDE = 4096  # the longer side of a clip, in pixels: a safe texture size for a browser
OUT = Path("data/scenes")


def scene_records(records: list[dict]) -> dict[str, dict]:
    """The newest finished find_scenes record per city id."""
    found = {}
    for record in sorted(records, key=lambda r: r.get("time_utc", "")):
        if record.get("tool") != "find_scenes" or record.get("status") != "finished":
            continue
        point = (record.get("arguments") or {}).get("point")
        city = build.city_of({"point": point}) if point else None
        if city:
            found[city["id"]] = record
    return found


def scene_of(record: dict) -> dict:
    return ((calllog.find_envelope(record["response"]) or {}).get("payload") or {}).get("scene") or {}


def thinning(width: float, height: float, max_side: int = MAX_SIDE) -> int:
    """By how much a window is thinned so its longer side fits: 1, 2, 4, 8 (the scene's overviews)."""
    step = 1
    while max(width, height) / step > max_side:
        step *= 2
    return step


def clip(href: str, bbox: list[float], dest: Path) -> dict:
    """Read the window over `bbox` (lon/lat) from the scene and save it. Returns what was read."""
    with rasterio.open(href) as src:
        left, bottom, right, top = transform_bounds("EPSG:4326", src.crs, *bbox)
        left, bottom = max(left, src.bounds.left), max(bottom, src.bounds.bottom)
        right, top = min(right, src.bounds.right), min(top, src.bounds.top)
        window = from_bounds(left, bottom, right, top, src.transform).round_offsets().round_lengths()
        step = thinning(window.width, window.height)
        height, width = int(window.height // step), int(window.width // step)
        data = src.read([1, 2, 3], window=window, out_shape=(3, height, width), resampling=Resampling.average)
        transform = src.window_transform(window) * Affine.scale(window.width / width, window.height / height)
        profile = {
            "driver": "GTiff", "width": width, "height": height, "count": 3, "dtype": "uint8",
            "crs": src.crs, "transform": transform, "compress": "JPEG", "jpeg_quality": 88,
            "photometric": "YCBCR", "tiled": True,
        }
        dest.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(dest, "w", **profile) as out:
            out.write(data)
        return {
            "crs": str(src.crs),
            "pixel_m": abs(src.transform.a) * step,
            "width": width,
            "height": height,
            "empty_share": round(float((data.max(axis=0) == 0).mean()), 4),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="fetch again even when the clip is current")
    args = parser.parse_args(argv)
    root = calllog.repo_root(Path.cwd())
    records = scene_records(calllog.load_records(root))
    for city in build.CITIES:
        record = records.get(city["id"])
        if not record:
            print(f"{city['id']}: no find_scenes call logged")
            continue
        side = root / OUT / f"{city['id']}.json"
        if side.is_file() and not args.force and json.loads(side.read_text()).get("record") == record["id"]:
            print(f"{city['id']}: clip is current")
            continue
        scene = scene_of(record)
        read = clip(scene["href"], city["scene_bbox"], root / OUT / f"{city['id']}.tif")
        side.write_text(json.dumps({
            "record": record["id"],
            "call_id": record["call_id"],
            "date": scene["date"],
            "href": scene["href"],
            "bbox": city["scene_bbox"],
            **read,
        }, indent=1) + "\n")
        print(f"{city['id']}: scene of {scene['date']}, {read['width']} x {read['height']} px "
              f"at {read['pixel_m']:.0f} m, {read['empty_share']:.1%} without image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
