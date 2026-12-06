"""Frozen #i42 transfer test. Run with --fetch to recreate the two public input clips."""

import argparse
import hashlib
import json

import numpy as np
import rasterio
import torch

from build_dataset import clip_scene
from common import BARE, BUILT, CLASSES, GREEN, HERE, IGNORE, RESULTS, WATER
from train import UNet, predict_unet, score, standardise

BOX = (-122.72, 45.48, -122.632, 45.568)
SEARCH = ("https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-c1-l2a"
          "&bbox=-122.72,45.48,-122.632,45.568&datetime=2021-05-01T00:00:00Z/2021-09-30T23:59:59Z&limit=500")
ITEM = "S2A_T10TER_20210621T190713_L2A"
SCENE = f"https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a/10/T/ER/2021/6/{ITEM}/TCI.tif"
MAP = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N45W123_Map.tif"
WEIGHTS = RESULTS / "model_all.pt"
FROZEN = "0dc1f42a7358f931e6ee75c57c2ecaf1d87e30aeaa1217058112de9f0381df2c"
RGB = HERE / "data/portland/rgb.tif"
LABEL = HERE / "data/portland/worldcover.tif"
CODES = {10: GREEN, 20: GREEN, 30: GREEN, 40: GREEN, 50: BUILT, 60: BARE, 70: BARE,
         80: WATER, 90: GREEN, 95: GREEN, 100: GREEN}


def fetch():
    LABEL.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(MAP) as src:
        window = src.window(*BOX).round_offsets().round_lengths()
        profile = dict(width=int(window.width), height=int(window.height),
                       crs=src.crs, transform=src.window_transform(window))
        with rasterio.open(LABEL, "w", driver="GTiff", count=1, dtype="uint8", compress="deflate", **profile) as dst:
            dst.write(src.read(1, window=window), 1)
    clip_scene(SCENE, profile, RGB)


def evaluate():
    if hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() != FROZEN:
        raise ValueError("Checkpoint differs from the frozen protocol")
    with rasterio.open(RGB) as image, rasterio.open(LABEL) as reference:
        if (image.crs, image.transform, image.shape) != (reference.crs, reference.transform, reference.shape):
            raise ValueError("Image and reference grids differ")
        rgb, codes = image.read(), reference.read(1)
    labels = np.full(codes.shape, IGNORE, dtype="uint8")
    for code, category in CODES.items():
        labels[codes == code] = category
    model = UNet()
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    with torch.no_grad():
        prediction = predict_unet(model, standardise(rgb), "cpu").argmax(0)
    metrics = score(prediction, labels, rgb.sum(0) > 0)
    return {"protocol_commit": "ad61f180", "bbox": BOX, "search": SEARCH, "item": ITEM,
            "scene": SCENE, "reference": MAP, "model_sha256": FROZEN,
            "pixel_sha256": {"rgb": hashlib.sha256(rgb.tobytes()).hexdigest(),
                             "worldcover": hashlib.sha256(codes.tobytes()).hexdigest()},
            "shape": codes.shape, "classes": CLASSES, "excluded": codes.size - metrics["cells"],
            "metrics": metrics}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    if parser.parse_args().fetch:
        fetch()
    result = evaluate()
    (RESULTS / "portland.json").write_text(json.dumps(result, indent=1) + "\n")
    print(result["metrics"])
