"""Turn the held-out predictions into a ranked list of finds inside hazard zones.

For each city the 2025 scene was classified by the model that never saw that city
(`train.py`). A find is a 160 m block where most cells are one class (built or green)
and lie in a toolkit hazard zone. Each find gets coordinates, the hazard value, the model's
confidence, whether the WorldCover label agrees, and an image chip for checking by eye.

    uv run --project bonus_model python bonus_model/finds.py

Writes results/finds.json, results/finds.md, results/zone_area.json and results/finds/*.jpg.
"""

from __future__ import annotations

import json
import math

import numpy as np
import rasterio
from PIL import Image, ImageDraw
from rasterio.enums import Resampling
from rasterio.warp import reproject

from common import (BUILT, CITIES, CLASSES, GREEN, IGNORE, MANIFEST, PRED, REPO, RESULTS, WATER,
                    band_names, read_labels, read_scene)

YEAR = "2025"
BLOCK = 16          # cells, 160 m
CHIP = 64           # cells, 640 m
FINDS_PER_CITY = 10
MIN_SHARE = {BUILT: 0.6, GREEN: 0.6}   # share of the block that is this class and in the zone
# Bare ground (building sites) is left out: the model does not find it (IoU 0.02 in the backtest).
MIN_GAP = 3         # blocks between two finds of one city
# hazard -> (zone band, value band, what the value is)
HAZARDS = {
    "flood_river": ("flood_river:in_zone", "flood_river", "mean depth in m, 1-in-500-year river flood"),
    "flood_coast": ("flood_coast", "flood_coast", "share of the block below the 2100 storm-tide level"),
    "landslide": ("landslide:in_zone", "landslide:in_zone", "share of the block in class moderate or above (1 km data)"),
    "liquefaction": ("liquefaction:in_zone", "liquefaction:in_zone", "share of the block in class high or very high with 0.1 g shaking (1 km data)"),
    "wildfire": ("wildfire:in_zone", "wildfire:in_zone", "share of the block in a wildland-urban-interface class or burned 2017 to 2024"),
}
PALETTE = np.array([[60, 160, 60], [220, 40, 40], [230, 200, 120], [40, 80, 220]], "uint8")


def hazard_bands(path, profile: dict) -> dict[str, np.ndarray]:
    """The 20 m hazard export on the 10 m label grid (nearest cell, no smoothing)."""
    out = {}
    with rasterio.open(path) as src:
        names = band_names(src)
        for name in {b for zone, value, _ in HAZARDS.values() for b in (zone, value)}:
            dest = np.zeros((profile["height"], profile["width"]), "float32")
            reproject(rasterio.band(src, names.index(name) + 1), dest, dst_transform=profile["transform"],
                      dst_crs=profile["crs"], resampling=Resampling.nearest, dst_nodata=np.nan)
            out[name] = np.nan_to_num(dest, nan=0.0)
    return out


def blocks(a: np.ndarray, how=np.mean) -> np.ndarray:
    rows, cols = a.shape[0] // BLOCK, a.shape[1] // BLOCK
    return how(a[:rows * BLOCK, :cols * BLOCK].reshape(rows, BLOCK, cols, BLOCK), axis=(1, 3))


def chip(rgb: np.ndarray, cls: np.ndarray, zone: np.ndarray, row: int, col: int) -> Image.Image:
    """Left: the Sentinel-2 image. Right: the model's classes, hazard zone hatched darker. Box: the find."""
    h, w = cls.shape
    r0 = int(np.clip(row * BLOCK + BLOCK // 2 - CHIP // 2, 0, h - CHIP))
    c0 = int(np.clip(col * BLOCK + BLOCK // 2 - CHIP // 2, 0, w - CHIP))
    window = np.s_[r0:r0 + CHIP, c0:c0 + CHIP]
    image = rgb[:, r0:r0 + CHIP, c0:c0 + CHIP].transpose(1, 2, 0).astype("float32")
    image = np.clip(image * (110 / max(image.mean(), 1)), 0, 255).astype("uint8")
    classes = PALETTE[np.minimum(cls[window], 3)].astype("float32")
    classes[~zone[window]] = classes[~zone[window]] * 0.35 + 150
    pair = np.concatenate([image, np.full((CHIP, 2, 3), 255, "uint8"), classes.astype("uint8")], 1)
    out = Image.fromarray(pair).resize((pair.shape[1] * 4, CHIP * 4), Image.NEAREST)
    draw = ImageDraw.Draw(out)
    top, left = (row * BLOCK - r0) * 4, (col * BLOCK - c0) * 4
    for offset in (0, (CHIP + 2) * 4):
        draw.rectangle([left + offset, top, left + offset + BLOCK * 4, top + BLOCK * 4], outline=(255, 255, 0), width=2)
    return out


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())
    (RESULTS / "finds").mkdir(parents=True, exist_ok=True)
    finds, zone_area = [], {}
    for city in CITIES:
        entry = manifest[city]
        label, profile = read_labels(REPO / entry["labels"]["file"])
        with rasterio.open(PRED / f"{city}_{YEAR}.tif") as src:
            cls, conf = src.read(1), src.read(2).astype("float32") / 255
        rgb = read_scene(city, YEAR)
        hazard = hazard_bands(REPO / entry["hazards"]["file"], profile)
        transform = profile["transform"]
        lat_mid = transform.f + transform.e * profile["height"] / 2
        cell_m2 = (abs(transform.e) * 111_320) * (transform.a * 111_320 * math.cos(math.radians(lat_mid)))
        seen = cls != IGNORE
        candidates, zone_area[city] = [], {}
        for name, (zone_band, value_band, value_meaning) in HAZARDS.items():
            zone = hazard[zone_band] > 0.5
            if name.startswith("flood"):
                zone &= cls != WATER  # the coastal band counts open sea as in the zone
            if not zone.any():
                continue
            both = seen & zone & (label != IGNORE)
            zone_area[city][name] = {
                "zone_km2": float(both.sum() * cell_m2 / 1e6),
                "built_km2_model": float(((cls == BUILT) & both).sum() * cell_m2 / 1e6),
                "built_km2_worldcover": float(((label == BUILT) & both).sum() * cell_m2 / 1e6),
                "green_km2_model": float(((cls == GREEN) & both).sum() * cell_m2 / 1e6),
                "green_km2_worldcover": float(((label == GREEN) & both).sum() * cell_m2 / 1e6),
            }
            for k in MIN_SHARE:
                hit = (cls == k) & zone
                share = blocks(hit.astype("float32"))
                confidence = blocks(np.where(hit, conf, 0)) / np.maximum(share, 1e-6)
                agree = blocks(((label == k) & hit).astype("float32")) / np.maximum(share, 1e-6)
                value = blocks(hazard[value_band])
                for row, col in zip(*np.nonzero(share >= MIN_SHARE[k])):
                    candidates.append({
                        "score": float(share[row, col] * confidence[row, col]), "class": CLASSES[k], "hazard": name,
                        "row": int(row), "col": int(col), "zone": zone,
                        "area_m2": round(float(share[row, col]) * BLOCK * BLOCK * cell_m2),
                        "confidence": round(float(confidence[row, col]), 3),
                        "hazard_value": round(float(value[row, col]), 2), "hazard_value_is": value_meaning,
                        "worldcover_agrees_share": round(float(agree[row, col]), 2),
                    })
        # best block of each (class, hazard) pair in turn, keeping the finds apart
        candidates.sort(key=lambda c: -c["score"])
        groups: dict[tuple, list] = {}
        for cand in candidates:
            groups.setdefault((cand["class"], cand["hazard"]), []).append(cand)
        chosen: list[dict] = []
        while len(chosen) < FINDS_PER_CITY and any(groups.values()):
            for key in list(groups):
                while groups[key]:
                    cand = groups[key].pop(0)
                    if all(max(abs(cand["row"] - o["row"]), abs(cand["col"] - o["col"])) >= MIN_GAP for o in chosen):
                        chosen.append(cand)
                        break
                if len(chosen) == FINDS_PER_CITY:
                    break
        for number, cand in enumerate(sorted(chosen, key=lambda c: -c["score"]), 1):
            zone = cand.pop("zone")
            row, col = cand.pop("row"), cand.pop("col")
            lon, lat = transform * ((col + 0.5) * BLOCK, (row + 0.5) * BLOCK)
            name = f"{city}_{number:02d}.jpg"
            chip(rgb, cls, zone, row, col).save(RESULTS / "finds" / name, quality=88)
            finds.append({
                "id": f"{city}-{number:02d}", "city": city, "rank": number, **cand,
                "lon": round(lon, 5), "lat": round(lat, 5), "chip": f"finds/{name}",
                "scene_date": entry["scenes"][YEAR]["date"], "scene_call_id": entry["scenes"][YEAR]["call_id"],
                "hazard_call_id": entry["hazards"]["call_id"], "label_call_id": entry["labels"]["call_id"],
            })
        print(city, "finds", len(chosen), "of", len(candidates), "candidate blocks", flush=True)

    (RESULTS / "finds.json").write_text(json.dumps(finds, indent=1) + "\n")
    (RESULTS / "zone_area.json").write_text(json.dumps(zone_area, indent=1) + "\n")
    lines = ["# Finds inside hazard zones", "",
             f"Made by `finds.py` from the {YEAR} scenes. Each city was classified by the model that never saw it. "
             "Chip: left the Sentinel-2 image, right the model's classes (green, built red, bare sand, water blue; "
             "pale outside the hazard zone), yellow box the find (160 m). Receipts are toolkit `call_id`s.", ""]
    for city in CITIES:
        lines += [f"## {city}", "", "| # | Chip | Class | Hazard | Hazard value | Lat, lon | Area m² | Confidence | WorldCover agrees | Scene (receipt) | Hazard receipt |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in (x for x in finds if x["city"] == city):
            lines.append(f"| {f['rank']} | ![{f['id']}]({f['chip']}) | {f['class']} | {f['hazard']} | {f['hazard_value']} | "
                         f"{f['lat']}, {f['lon']} | {f['area_m2']} | {f['confidence']} | {f['worldcover_agrees_share']} | "
                         f"{f['scene_date']} (`{f['scene_call_id']}`) | `{f['hazard_call_id']}` |")
        lines.append("")
    lines += ["Hazard value per hazard:", ""] + [f"- `{k}`: {v[2]}" for k, v in HAZARDS.items()] + [""]
    (RESULTS / "finds.md").write_text("\n".join(lines))
    agree = [f["worldcover_agrees_share"] >= 0.5 for f in finds]
    print(f"{len(finds)} finds, WorldCover agrees on {sum(agree)}")


if __name__ == "__main__":
    main()
