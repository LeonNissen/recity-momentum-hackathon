"""Build the regional colour texture using Seattle’s Copernicus acquisition and a second pass for gaps."""

import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[2]
# Cover the surrounding terrain and Rainier in UTM 10N. The 40 m output
# is intentionally coarser than the source RGB and finer than the terrain.
BOUNDS = (499920, 5171840, 614720, 5317440)
STEP = 40
SEARCH = (
    "https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a"
    "&bbox=-123.01,46.68,-121.48,48.03&datetime=2025-06-08T00:00:00Z/2025-06-08T23:59:59Z&limit=50"
)


def read(item):
    west, south, east, north = BOUNDS
    url = item["assets"]["visual"]["href"]
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_MULTIRANGE="SERIAL"):
        with rasterio.open(url) as src:
            if src.crs.to_epsg() != 32610:
                raise ValueError("Expected Sentinel UTM zone 10N")
            x0 = max(0, int(np.ceil((src.bounds.left - west) / STEP)))
            y0 = max(0, int(np.ceil((north - src.bounds.top) / STEP)))
            x1 = min((east - west) // STEP, int((src.bounds.right - west) // STEP))
            y1 = min((north - south) // STEP, int((north - src.bounds.bottom) // STEP))
            if x1 <= x0 or y1 <= y0:
                return None
            window = from_bounds(
                west + x0 * STEP, north - y1 * STEP, west + x1 * STEP, north - y0 * STEP, src.transform
            )
            tile = src.read([1, 2, 3], window=window, out_shape=(3, y1 - y0, x1 - x0), resampling=Resampling.bilinear)
            print(item["id"], tile.shape, flush=True)
            return url, x0, y0, tile.transpose(1, 2, 0)


def build():
    items = []
    # Fill the eastern edge of the swath from June 30, then overlay June 8.
    for day in ("2025-06-30", "2025-06-08"):
        with urllib.request.urlopen(SEARCH.replace("2025-06-08", day), timeout=60) as response:
            items.extend(sorted(json.load(response)["features"], key=lambda f: f["id"]))
    west, south, east, north = BOUNDS
    image = np.zeros(((north - south) // STEP, (east - west) // STEP, 3), dtype=np.uint8)
    sources = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(read, items):
            if result is None:
                continue
            url, x, y, tile = result
            dest = image[y : y + len(tile), x : x + tile.shape[1]]
            valid = tile.any(axis=2)
            dest[valid] = tile[valid]
            sources.append(url)
    missing = float((~image.any(axis=2)).mean())
    if missing > 0.001:
        raise ValueError(f"Incomplete satellite mosaic ({missing:.2%} empty)")
    out = ROOT / "data/model3d"
    Image.fromarray(image).save(out / "seattle-region.jpg", quality=90)
    meta = dict(
        credit="Contains modified Copernicus Sentinel data (2025)",
        date="2025-06-08",
        gapFillDate="2025-06-30",
        product="Sentinel-2 L2A true colour",
        crs="EPSG:32610",
        bounds=BOUNDS,
        pixelMetres=STEP,
        emptyShare=missing,
        sources=sources,
    )
    (out / "seattle-region.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    build()
