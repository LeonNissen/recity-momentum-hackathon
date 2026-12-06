"""Image chips of where the held-out model is most wrong, for the model card.

For each listed tile: the 1.28 km window with the most wrong cells. Left the Sentinel-2
image, middle the WorldCover label, right the prediction. Writes results/failures/*.jpg
and results/failures.json.

    uv run --project bonus_model python bonus_model/failure_chips.py
"""

from __future__ import annotations

import json

import numpy as np
import rasterio
from PIL import Image
from scipy.ndimage import uniform_filter

from common import IGNORE, MANIFEST, PRED, REPO, RESULTS, read_labels, read_scene
from finds import PALETTE

WINDOW = 128
CASES = [("kochi", "2021"), ("wellington", "2025"), ("hamburg", "2025"), ("new_orleans", "2021")]


def colours(classes: np.ndarray) -> np.ndarray:
    out = PALETTE[np.minimum(classes, 3)]
    out[classes == IGNORE] = 0
    return out


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())
    (RESULTS / "failures").mkdir(parents=True, exist_ok=True)
    report = []
    for city, year in CASES:
        label, profile = read_labels(REPO / manifest[city]["labels"]["file"])
        with rasterio.open(PRED / f"{city}_{year}.tif") as src:
            pred = src.read(1)
        rgb = read_scene(city, year)
        wrong = ((pred != label) & (pred != IGNORE) & (label != IGNORE)).astype("float32")
        density = uniform_filter(wrong, WINDOW, mode="constant")
        half = WINDOW // 2
        density[:half], density[-half:], density[:, :half], density[:, -half:] = 0, 0, 0, 0
        row, col = np.unravel_index(density.argmax(), density.shape)
        r0, c0 = row - half, col - half
        window = np.s_[r0:r0 + WINDOW, c0:c0 + WINDOW]
        image = rgb[:, r0:r0 + WINDOW, c0:c0 + WINDOW].transpose(1, 2, 0).astype("float32")
        image = np.clip(image * (110 / max(image.mean(), 1)), 0, 255).astype("uint8")
        gap = np.full((WINDOW, 2, 3), 255, "uint8")
        strip = np.concatenate([image, gap, colours(label[window]), gap, colours(pred[window])], 1)
        name = f"{city}_{year}.jpg"
        Image.fromarray(strip).resize((strip.shape[1] * 2, WINDOW * 2), Image.NEAREST).save(
            RESULTS / "failures" / name, quality=88)
        lon, lat = (float(v) for v in profile["transform"] * (col, row))
        report.append({"city": city, "year": year, "scene_date": manifest[city]["scenes"][year]["date"],
                       "chip": f"failures/{name}", "lat": round(lat, 5), "lon": round(lon, 5),
                       "wrong_share_in_window": round(float(density[row, col]), 3),
                       "wrong_share_in_tile": round(float(wrong.mean()), 3)})
        print(report[-1])
    (RESULTS / "failures.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
