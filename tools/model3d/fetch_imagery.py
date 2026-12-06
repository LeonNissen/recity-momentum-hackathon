"""Fetch aerial photos for the ground and the roofs of the model.

Source: USDA NAIP orthoimagery (public domain), flight year 2023, 0.6 m, read as cloud-optimised GeoTIFFs
from the Microsoft Planetary Computer (open catalogue, no account, no key):
https://planetarycomputer.microsoft.com/dataset/naip
Each tile is read straight into the model's UTM grid, so a pixel maps to model metres.

Writes, next to the arrays of `prep.py` (git-ignored, tens of MB):

    imagery_city.jpg     the whole model area, 3 m per pixel
    imagery_centre.jpg   8 km x 8 km around downtown, 0.75 m per pixel
    imagery_nir.jpg      the near-infrared band, 3 m: water is black in it, `prep.py` traces the shore with it
    imagery.json         extents in model metres, the tiles used and their flight dates

    uv run python tools/model3d/fetch_imagery.py [--input runs/model3d/seattle/input]
    uv run python tools/model3d/prep.py          # again, so the shoreline follows the photo

This is not toolkit data: it is a photo used as a look. No number shown anywhere is read from it.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds

CATALOGUE = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/naip"  # one read token for the whole collection
Image.MAX_IMAGE_PIXELS = None


def get_json(url: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data=data, headers={"User-Agent": "model3d-fetch/1.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def tiles(bbox_lonlat: list[float], year: str) -> list[dict]:
    found = get_json(CATALOGUE, {"collections": ["naip"], "bbox": bbox_lonlat, "datetime": f"{year}-01-01/{year}-12-31", "limit": 200})
    return [{"id": f["id"], "date": f["properties"]["datetime"][:10], "href": f["assets"]["image"]["href"]} for f in found["features"]]


def mosaic(items: list[dict], extent, metres_per_pixel: float, origin, epsg: int, bands: list[int], token: str):
    """extent is x0, y0, x1, y1 in model metres; the result is height x width x bands, 8 bit."""
    x0, y0, x1, y1 = extent
    width, height = round((x1 - x0) / metres_per_pixel), round((y1 - y0) / metres_per_pixel)
    transform = rasterio.Affine(metres_per_pixel, 0, origin[0] + x0, 0, -metres_per_pixel, origin[1] + y1)
    out = np.zeros((height, width, len(bands)), np.uint8)
    box = (origin[0] + x0, origin[1] + y0, origin[0] + x1, origin[1] + y1)

    def read(item):
        href = f"{item['href']}?{token}"
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
            with rasterio.open(href) as src:
                left, b, r, t = transform_bounds(src.crs, f"EPSG:{epsg}", *src.bounds)
                if r <= box[0] or left >= box[2] or t <= box[1] or b >= box[3]:
                    return None
                with WarpedVRT(src, crs=f"EPSG:{epsg}", transform=transform, width=width, height=height, resampling=Resampling.bilinear) as vrt:
                    c0, c1 = max(0, int((left - box[0]) / metres_per_pixel)), min(width, int((r - box[0]) / metres_per_pixel) + 1)
                    r0, r1 = max(0, int((box[3] - t) / metres_per_pixel)), min(height, int((box[3] - b) / metres_per_pixel) + 1)
                    window = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
                    return item["id"], r0, c0, vrt.read(bands, window=window)

    used = []
    with ThreadPoolExecutor(6) as pool:
        for result in pool.map(read, items):
            if result is None:
                continue
            name, r0, c0, data = result
            data = np.moveaxis(data, 0, -1)
            target = out[r0:r0 + data.shape[0], c0:c0 + data.shape[1]]
            filled = data.max(axis=-1, keepdims=True) > 0
            np.copyto(target, data, where=filled)
            used.append(name)
            print(f"  {name} {data.shape[1]}x{data.shape[0]}")
    return out, used


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", type=Path, default=Path("runs/model3d/seattle/input"))
    ap.add_argument("--centre", nargs=2, type=float, default=[700.0, 300.0], help="centre of the sharp tile, model metres")
    ap.add_argument("--centre-size", type=float, default=8000.0)
    ap.add_argument("--year", default="2023")
    ap.add_argument("--layers", default="city,centre,nir")
    args = ap.parse_args()
    meta = json.loads((args.input / "meta.json").read_text())
    origin = tuple(meta["origin_utm"])
    epsg = int(meta["crs"].split()[0].split(":")[1])
    xy = np.load(args.input / "terrain.npz")["xy"]
    city = (float(xy[..., 0].min()), float(xy[..., 1].min()), float(xy[..., 0].max()), float(xy[..., 1].max()))
    half = args.centre_size / 2
    centre = (args.centre[0] - half, args.centre[1] - half, args.centre[0] + half, args.centre[1] + half)
    lonlat = list(transform_bounds(f"EPSG:{epsg}", "EPSG:4326", origin[0] + city[0], origin[1] + city[1], origin[0] + city[2], origin[1] + city[3]))
    items = tiles(lonlat, args.year)
    print(f"{len(items)} tiles of {args.year}")
    token = get_json(TOKEN)["token"]
    record = args.input / "imagery.json"
    layers = json.loads(record.read_text())["layers"] if record.exists() else {}
    for name, extent, mpp, bands in (("city", city, 3.0, [1, 2, 3]), ("centre", centre, 0.75, [1, 2, 3]), ("nir", city, 3.0, [4])):
        if name not in args.layers.split(","):
            continue
        t0 = time.time()
        print(name, [round(v) for v in extent], mpp)
        data, used = mosaic(items, extent, mpp, origin, epsg, bands, token)
        path = args.input / f"imagery_{name}.jpg"
        Image.fromarray(data[..., 0] if len(bands) == 1 else data).save(path, quality=90, subsampling=0)
        layers[name] = {"file": path.name, "extent_model_m": list(extent), "metres_per_pixel": mpp, "pixels": [data.shape[1], data.shape[0]],
                        "bytes": path.stat().st_size, "tiles": len(used), "empty_share": round(float((data.max(axis=-1) == 0).mean()), 4),
                        "seconds": round(time.time() - t0, 1)}
    record.write_text(json.dumps({
        "source": "USDA NAIP orthoimagery (public domain), read from the Microsoft Planetary Computer open catalogue",
        "catalogue": "https://planetarycomputer.microsoft.com/dataset/naip", "native_resolution_m": 0.6,
        "flight_dates": sorted({item["date"] for item in items}), "tiles_found": [item["id"] for item in items],
        "fetched": time.strftime("%Y-%m-%d"), "use": "a photo for the look of ground and roofs and for the shoreline, not a data source",
        "layers": layers,
    }, indent=1))
    print(json.dumps(layers, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
