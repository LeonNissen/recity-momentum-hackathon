"""Export aligned saved satellite images, held-out predictions and reference labels for review."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import warnings

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bonus_model"))
from common import CLASSES, IGNORE, read_labels  # noqa: E402

COLORS = [(70, 190, 100), (235, 90, 80), (225, 190, 120), (60, 140, 235)]
NAMES = {"lisbon": "Lisbon", "hamburg": "Hamburg", "san_francisco": "San Francisco",
         "new_orleans": "New Orleans", "kochi": "Kōchi", "jakarta": "Jakarta",
         "wellington": "Wellington", "cape_town": "Cape Town"}


def class_rgba(labels: np.ndarray) -> np.ndarray:
    """Return CHW RGBA, with unsupported/nodata codes transparent."""
    image = np.zeros((4, *labels.shape), dtype="uint8")
    for code, color in enumerate(COLORS):
        hit = labels == code
        for channel, value in enumerate(color):
            image[channel, hit] = value
        image[3, hit] = 255
    return image


def require_alignment(profile: dict, src) -> None:
    """Fail rather than display pixels from different geographic grids side by side."""
    if (src.width != profile["width"] or src.height != profile["height"]
            or src.crs != profile["crs"] or src.transform != profile["transform"]):
        raise ValueError(f"Raster does not match the reference grid: {src.name}")


def write_image(path: Path, array: np.ndarray, driver: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    options = {"quality": 95} if driver == "JPEG" else {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(path, "w", driver=driver, width=array.shape[2], height=array.shape[1],
                           count=array.shape[0], dtype="uint8", **options) as dst:
            dst.write(array)
    path.with_name(path.name + ".aux.xml").unlink(missing_ok=True)


def build(root: Path, output: Path) -> dict:
    model = root / "bonus_model"
    manifest = json.loads((model / "data/manifest.json").read_text())
    metrics = json.loads((model / "results/metrics.json").read_text())
    output.mkdir(parents=True, exist_ok=True)
    data = {"classes": [{"name": name, "color": list(color)} for name, color in zip(CLASSES, COLORS)],
            "cities": [], "failures": [], "finds": []}
    for city, entry in manifest.items():
        labels, profile = read_labels(root / entry["labels"]["file"])
        reference = f"{city}/reference.png"
        write_image(output / reference, class_rgba(labels), "PNG")
        years = []
        for year, scene in sorted(entry["scenes"].items()):
            with rasterio.open(root / scene["file"]) as src:
                require_alignment(profile, src)
                if src.count != 3:
                    raise ValueError(f"Expected three RGB bands: {src.name}")
                rgb = src.read()
            with rasterio.open(model / "results/pred" / f"{city}_{year}.tif") as src:
                require_alignment(profile, src)
                prediction = src.read(1)
            valid = (rgb.sum(0) > 0) & (labels != IGNORE)
            result = metrics["folds"][city][year]["unet"]
            if int(valid.sum()) != result["cells"]:
                raise ValueError(f"Metric mask differs from displayed scene: {city} {year}")
            if not np.array_equal(prediction != IGNORE, rgb.sum(0) > 0):
                raise ValueError(f"Prediction coverage differs from RGB scene: {city} {year}")
            rgb_path = f"{city}/{year}_rgb.jpg"
            pred_path = f"{city}/{year}_prediction.png"
            write_image(output / rgb_path, rgb, "JPEG")
            write_image(output / pred_path, class_rgba(prediction), "PNG")
            years.append({"year": year, "date": scene["date"], "scene_call_id": scene["call_id"],
                          "accuracy": result["accuracy"], "built_f1": result["built_f1"],
                          "cells": result["cells"], "width": profile["width"], "height": profile["height"],
                          "rgb": rgb_path, "prediction": pred_path, "reference": reference})
        data["cities"].append({"id": city, "name": NAMES.get(city, city), "bbox": entry["bbox"], "years": years})
    for kind in ("failures", "finds"):
        source = model / "results" / f"{kind}.json"
        if not source.exists():
            continue
        for original in json.loads(source.read_text()):
            item = dict(original)
            chip = item["chip"]
            target = output / chip
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(model / "results" / chip, target)
            data[kind].append(item)
    (output / "data.json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"Satellite review: {len(data['cities'])} cities, {sum(len(c['years']) for c in data['cities'])} aligned scenes, "
          f"{len(data['finds'])} finds, {len(data['failures'])} failure chips")
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "twin/public/satellite")
    args = parser.parse_args()
    build(ROOT, args.output)


if __name__ == "__main__":
    main()
