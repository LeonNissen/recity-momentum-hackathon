"""Clip each logged Sentinel-2 scene to its tile, on the label grid.

Input is only what the call log holds: the `find_scenes` answers (scene link, date) and the
`export_grid` label files. The scene is read straight from its public link, reprojected to
the 10 m label grid (bilinear) and saved as an 8-bit RGB GeoTIFF. `data/manifest.json`
ties every clip to the `call_id` it came from.

    uv run --project bonus_model python bonus_model/build_dataset.py
"""

from __future__ import annotations

import hashlib
import json

import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

from common import (CITIES, HAZARD_LAYERS, MANIFEST, REPO, YEARS, grid_record,
                    read_labels, records, scene_path, scene_records)


def clip_scene(href: str, profile: dict, dest) -> None:
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        with rasterio.open(href) as src:
            with WarpedVRT(src, crs=profile["crs"], transform=profile["transform"],
                           width=profile["width"], height=profile["height"],
                           resampling=Resampling.bilinear) as vrt:
                rgb = vrt.read([1, 2, 3])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dest, "w", driver="GTiff", dtype="uint8", count=3, compress="deflate",
                       predictor=2, **profile) as out:
        out.write(rgb)


def main() -> None:
    all_records = records()
    manifest = {}
    for city, bbox in CITIES.items():
        label_rec = grid_record(all_records, bbox, ["land_cover"])
        hazard_rec = grid_record(all_records, bbox, HAZARD_LAYERS)
        label, profile = read_labels(REPO / label_rec["files"][0]["path"])
        scenes = scene_records(all_records, bbox)
        missing = [y for y in YEARS if y not in scenes]
        if missing:
            raise SystemExit(f"{city}: no logged find_scenes call for {missing}")
        entry = {
            "bbox": bbox,
            "cells": [profile["height"], profile["width"]],
            "labels": {"call_id": label_rec["call_id"], "file": label_rec["files"][0]["path"]},
            "hazards": {"call_id": hazard_rec["call_id"], "file": hazard_rec["files"][0]["path"]},
            "scenes": {},
        }
        for year in YEARS:
            rec = scenes[year]
            scene = rec["response"]["payload"]["scene"]
            dest = scene_path(city, year)
            if not dest.exists():
                clip_scene(scene["href"], profile, dest)
            entry["scenes"][year] = {
                "call_id": rec["call_id"], "date": scene["date"], "href": scene["href"],
                "file": str(dest.relative_to(REPO)),
                "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
            }
            print(city, year, scene["date"], dest.stat().st_size // 1024, "KB", flush=True)
        manifest[city] = entry
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n")


if __name__ == "__main__":
    main()
