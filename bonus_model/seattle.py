"""The bonus model on the chosen city: Seattle, whole boundary box, 9 tiles (#i31).

The model is `results/model_all.pt`, trained on the 8 other cities; it never saw Seattle.
Three steps, each reads what the one before wrote:

    uv run --project bonus_model python bonus_model/seattle.py build     # clip the 3 scenes to the 9 label grids
    uv run --project bonus_model python bonus_model/seattle.py predict   # classify, score against WorldCover
    uv run --project bonus_model python bonus_model/seattle.py finds     # the finds inside hazard zones

Writes data/scenes/seattle_*.tif, data/manifest_seattle.json and results/seattle/ (pred/, metrics.json,
zone_area.json, finds.json, finds.geojson, finds.md, finds/*.jpg).

The rule for a find (#i49: judges draw 10 at random from everything reported, so only sure finds go in)
uses no WorldCover labels for selection. The first filters require
a 160 m block where at least MIN_SHARE of the cells are one class (built or green) in the 2025 scene and
inside a toolkit hazard zone, with mean confidence of at least MIN_CONF, and where the 2018 and 2021
scenes give the same class on at least MIN_SHARE of the block. Of the passing blocks up to MAX_FINDS are shortlisted: the most
confident of each (class, hazard) pair in turn, kept MIN_GAP blocks apart (the first run listed the most
confident overall and gave 99 parks and 1 built block, so the pick, not the pass rule, was changed).
One rule was added after the first 100 chips were checked by eye (94 clear, 5 marinas called built, 1 tidal
flat called green): no water, as the model sees it in any of the three scenes, in the block or within
WATER_RING blocks of it. Only candidates passing the city, footprint and canopy screen are reported. WorldCover is used only afterwards, to count how often it agrees.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys

import numpy as np
import rasterio
import torch

from build_dataset import clip_scene
from common import (BUILT, CLASSES, GREEN, HAZARD_LAYERS, HERE, IGNORE, REPO, RESULTS, SEATTLE_POINT,
                    SEATTLE_TILES, WATER, YEARS, grid_record, read_labels, read_scene, records, scene_path)
from finds import BLOCK, HAZARDS, blocks, chip, hazard_bands
from train import UNet, ghsl_check, predict_unet, score

MANIFEST = HERE / "data" / "manifest_seattle.json"
OUT = RESULTS / "seattle"
FIND_YEAR = "2025"
MIN_SHARE, MIN_CONF, MIN_GAP, MAX_FINDS, WATER_RING = 0.9, 0.9, 2, 100, 2


def build() -> None:
    all_records = records()
    scenes = {}
    for rec in all_records:
        if (rec.get("tool") == "find_scenes" and rec.get("status") == "finished"
                and rec["arguments"]["point"] == SEATTLE_POINT):
            scenes[rec["arguments"]["start"][:4]] = rec
    missing = [y for y in YEARS if y not in scenes]
    if missing:
        raise SystemExit(f"no logged find_scenes call at {SEATTLE_POINT} for {missing}")
    manifest = {}
    for tile, bbox in SEATTLE_TILES.items():
        label_rec = grid_record(all_records, bbox, ["land_cover"])
        hazard_rec = grid_record(all_records, bbox, HAZARD_LAYERS)
        _, profile = read_labels(REPO / label_rec["files"][0]["path"])
        entry = {"bbox": bbox, "cells": [profile["height"], profile["width"]],
                 "labels": {"call_id": label_rec["call_id"], "file": label_rec["files"][0]["path"]},
                 "hazards": {"call_id": hazard_rec["call_id"], "file": hazard_rec["files"][0]["path"]},
                 "scenes": {}}
        for year in YEARS:
            scene = scenes[year]["response"]["payload"]["scene"]
            dest = scene_path(tile, year)
            if not dest.exists():
                clip_scene(scene["href"], profile, dest)
            entry["scenes"][year] = {"call_id": scenes[year]["call_id"], "date": scene["date"], "href": scene["href"],
                                     "file": str(dest.relative_to(REPO)),
                                     "sha256": hashlib.sha256(dest.read_bytes()).hexdigest()}
            print(tile, year, scene["date"], dest.stat().st_size // 1024, "KB", flush=True)
        manifest[tile] = entry
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n")


def city_standardise(scenes: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Zero mean, unit spread per channel over all cells of the city in this scene.

    Training standardised each 8 x 10 km tile on its own. Here one mean and spread serve all 9 tiles of a
    year: a tile that is almost all water (Puget Sound, Lake Washington) has no usable statistics of its own.
    """
    valid = {t: rgb.sum(0) > 0 for t, rgb in scenes.items()}
    out = {t: np.zeros(rgb.shape, "float32") for t, rgb in scenes.items()}
    for c in range(3):
        values = np.concatenate([scenes[t][c][valid[t]].astype("float32") for t in scenes])
        mean, std = values.mean(), values.std() + 1e-6
        for t in scenes:
            out[t][c] = np.where(valid[t], (scenes[t][c] - mean) / std, 0)
    return out


def predict() -> None:
    manifest = json.loads(MANIFEST.read_text())
    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    model = UNet().to(device)
    model.load_state_dict(torch.load(RESULTS / "model_all.pt", map_location=device))
    (OUT / "pred").mkdir(parents=True, exist_ok=True)
    weights = hashlib.sha256((RESULTS / "model_all.pt").read_bytes()).hexdigest()
    metrics = {"setup": {"model": "results/model_all.pt, trained on the 8 tiles of CITIES, never on Seattle",
                         "model_sha256": weights, "device": device,
                         "standardise": "per scene year over all 9 tiles together",
                         "label": "ESA WorldCover 2021 through export_grid land_cover"},
               "tiles": {}, "pooled": {}}
    n = len(CLASSES)
    for year in YEARS:
        rgb = {t: read_scene(t, year) for t in SEATTLE_TILES}
        x = city_standardise(rgb)
        pooled = np.zeros((n, n), "int64")
        for tile in SEATTLE_TILES:
            entry = manifest[tile]
            label, profile = read_labels(REPO / entry["labels"]["file"])
            valid = rgb[tile].sum(0) > 0
            with torch.no_grad():
                probs = predict_unet(model, x[tile], device)
            cls = probs.argmax(0).astype("uint8")
            cls[~valid] = IGNORE
            raster = np.stack([cls, (probs.max(0) * 255).astype("uint8") & 0xF8,
                               (probs[BUILT] * 255).astype("uint8") & 0xF8])
            with rasterio.open(OUT / "pred" / f"{tile}_{year}.tif", "w", driver="GTiff", dtype="uint8", count=3,
                               compress="deflate", nodata=None, **profile) as dst:
                dst.write(raster)
                dst.descriptions = ("class (0 green, 1 built, 2 bare, 3 water, 255 no image)",
                                    "confidence of that class x 255", "probability built x 255")
            s = score(probs.argmax(0), label, valid)
            s["ghsl_built_surface_2025"] = ghsl_check(probs[BUILT], REPO / entry["hazards"]["file"], valid)
            metrics["tiles"].setdefault(tile, {})[year] = s
            pooled += np.array(s["confusion_rows_label_cols_pred"])
            print(f"{tile} {year}: acc {s['accuracy']:.3f} built F1 {s['built_f1']:.3f} "
                  f"cells {s['cells']} GHSL r {s['ghsl_built_surface_2025']['pearson_r']:.3f}", flush=True)
        tp, fp, fn = np.diag(pooled), pooled.sum(0) - np.diag(pooled), pooled.sum(1) - np.diag(pooled)
        metrics["pooled"][year] = {
            "scene_date": manifest[tile]["scenes"][year]["date"], "scene_call_id": manifest[tile]["scenes"][year]["call_id"],
            "cells": int(pooled.sum()), "accuracy": float(tp.sum() / pooled.sum()),
            "iou": {c: float(tp[i] / max(tp[i] + fp[i] + fn[i], 1)) for i, c in enumerate(CLASSES)},
            "precision": {c: float(tp[i] / max(tp[i] + fp[i], 1)) for i, c in enumerate(CLASSES)},
            "recall": {c: float(tp[i] / max(tp[i] + fn[i], 1)) for i, c in enumerate(CLASSES)},
            "label_cells": {c: int(pooled[i].sum()) for i, c in enumerate(CLASSES)},
            "confusion_rows_label_cols_pred": pooled.tolist(),
        }
        p = metrics["pooled"][year]
        print(f"SEATTLE {year} ({p['scene_date']}): acc {p['accuracy']:.3f} over {p['cells']} cells; "
              f"IoU {p['iou']}; precision {p['precision']}", flush=True)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=1) + "\n")


def read_pred(tile: str, year: str) -> tuple[np.ndarray, np.ndarray]:
    with rasterio.open(OUT / "pred" / f"{tile}_{year}.tif") as src:
        return src.read(1), src.read(2).astype("float32") / 255


def finds() -> None:
    manifest = json.loads(MANIFEST.read_text())
    (OUT / "finds").mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(REPO / "tools"))
    from experiments import bonus_finds_check
    candidates, zone_area, stage = [], {}, {"blocks_in_a_zone": 0, "pass_2025": 0, "pass_all_years": 0}
    keep = {}
    for tile in SEATTLE_TILES:
        entry = manifest[tile]
        label, profile = read_labels(REPO / entry["labels"]["file"])
        cls, conf = read_pred(tile, FIND_YEAR)
        earlier = [read_pred(tile, y)[0] for y in YEARS if y != FIND_YEAR]
        hazard = hazard_bands(REPO / entry["hazards"]["file"], profile)
        transform = profile["transform"]
        lat_mid = transform.f + transform.e * profile["height"] / 2
        cell_m2 = (abs(transform.e) * 111_320) * (transform.a * 111_320 * math.cos(math.radians(lat_mid)))
        keep[tile] = (cls, profile)
        seen = cls != IGNORE
        zones = {}
        for name, (zone_band, value_band, _) in HAZARDS.items():
            zone = hazard[zone_band] > 0.5
            if name.startswith("flood"):
                # the coastal band counts open water as in the zone; water in any of the three scenes is left out
                # (the 2025 scene alone will not do: the model calls much of its water green)
                zone &= (cls != WATER) & ~np.any([e == WATER for e in earlier], axis=0)
            if not zone.any():
                continue
            zones[name] = zone
            both = seen & zone & (label != IGNORE)
            area = zone_area.setdefault(name, dict.fromkeys(
                ["zone_km2", "built_km2_model", "built_km2_worldcover", "green_km2_model", "green_km2_worldcover"], 0.0))
            area["zone_km2"] += float(both.sum() * cell_m2 / 1e6)
            for k, word in ((BUILT, "built"), (GREEN, "green")):
                area[f"{word}_km2_model"] += float(((cls == k) & both).sum() * cell_m2 / 1e6)
                area[f"{word}_km2_worldcover"] += float(((label == k) & both).sum() * cell_m2 / 1e6)
        if not zones:
            continue
        any_zone = np.any(list(zones.values()), axis=0)
        # no model water (any of the three scenes) in the block or the WATER_RING blocks around it
        wet = blocks(((cls == WATER) | np.any([e == WATER for e in earlier], axis=0)).astype("float32")) > 0.01
        padded = np.pad(wet, WATER_RING)
        size = 2 * WATER_RING + 1
        near_water = np.lib.stride_tricks.sliding_window_view(padded, (size, size)).any((2, 3))
        stage["blocks_in_a_zone"] += int((blocks(any_zone.astype("float32")) >= MIN_SHARE).sum())
        for k in (BUILT, GREEN):
            hit = (cls == k) & any_zone
            share = blocks(hit.astype("float32"))
            confidence = blocks(np.where(hit, conf, 0)) / np.maximum(share, 1e-6)
            stable = np.minimum.reduce([blocks((e == k).astype("float32")) for e in earlier])
            label_share = blocks((label == k).astype("float32"))
            first = (share >= MIN_SHARE) & (confidence >= MIN_CONF)
            stage["pass_2025"] += int(first.sum())
            second = first & (stable >= MIN_SHARE)
            stage["pass_all_years"] += int(second.sum())
            for row, col in zip(*np.nonzero(second & ~near_water)):
                window = np.s_[row * BLOCK:(row + 1) * BLOCK, col * BLOCK:(col + 1) * BLOCK]
                in_zones = {name: round(float(z[window].mean()), 2) for name, z in zones.items() if z[window].mean() >= 0.5}
                values = {name: round(float(hazard[HAZARDS[name][1]][window].mean()), 2) for name in in_zones}
                lon, lat = transform * ((col + 0.5) * BLOCK, (row + 0.5) * BLOCK)
                west, north = transform * (col * BLOCK, row * BLOCK)
                east, south = transform * ((col + 1) * BLOCK, (row + 1) * BLOCK)
                candidates.append({
                    "tile": tile, "row": int(row), "col": int(col), "class": CLASSES[k],
                    "hazards": in_zones, "hazard_values": values,
                    "share": round(float(share[row, col]), 3), "confidence": round(float(confidence[row, col]), 3),
                    "same_class_2018_2021_share": round(float(stable[row, col]), 3),
                    "area_m2": round(float(share[row, col]) * BLOCK * BLOCK * cell_m2),
                    "lon": round(lon, 5), "lat": round(lat, 5),
                    "box": [round(west, 6), round(south, 6), round(east, 6), round(north, 6)],
                    "worldcover_same_class_share": round(float(label_share[row, col]), 2),
                })
    stage["pass_not_near_water"] = len(candidates)
    wc_all = sum(c["worldcover_same_class_share"] >= 0.5 for c in candidates)

    # the most confident first; ties by stability over the years, then by position, so the order is fixed
    candidates.sort(key=lambda c: (-c["confidence"] * c["share"], -c["same_class_2018_2021_share"], c["tile"], c["row"], c["col"]))
    tile_origin = {t: (int(t[9]), int(t[11])) for t in SEATTLE_TILES}

    def far(a: dict, b: dict) -> bool:
        if a["tile"] != b["tile"]:
            ra, ca = tile_origin[a["tile"]]
            rb, cb = tile_origin[b["tile"]]
            if (ra, ca) != (rb, cb):  # neighbours: compare by distance in degrees instead
                return max(abs(a["lat"] - b["lat"]) / 0.00144, abs(a["lon"] - b["lon"]) / 0.00144) >= MIN_GAP
        return max(abs(a["row"] - b["row"]), abs(a["col"] - b["col"])) >= MIN_GAP

    # as in finds.py: the best block of each (class, hazard) pair in turn, so the list is not parks only
    groups: dict[tuple, list] = {}
    for cand in candidates:
        for name in cand["hazards"]:
            groups.setdefault((cand["class"], name), []).append(cand)
    chosen: list[dict] = []
    while len(chosen) < MAX_FINDS and any(groups.values()):
        for key in sorted(groups):
            while groups[key]:
                cand = groups[key].pop(0)
                if cand not in chosen and all(far(cand, other) for other in chosen):
                    chosen.append(cand)
                    break
            if len(chosen) == MAX_FINDS:
                break
    chosen.sort(key=candidates.index)

    rgb_cache: dict[str, np.ndarray] = {}
    shortlist = []
    for number, cand in enumerate(chosen, 1):
        tile, entry = cand["tile"], manifest[cand["tile"]]
        cls, _ = keep[tile]
        rgb = rgb_cache.setdefault(tile, read_scene(tile, FIND_YEAR))
        zone = np.zeros(cls.shape, bool)
        hz = hazard_bands(REPO / entry["hazards"]["file"], keep[tile][1])
        for name in cand["hazards"]:
            zone |= hz[HAZARDS[name][0]] > 0.5
        name = f"seattle_{number:03d}.jpg"
        chip(rgb, cls, zone, cand["row"], cand["col"]).save(OUT / "finds" / name, quality=88)
        find = {"id": f"seattle-{number:03d}", "city": "seattle", "rank": number,
                **{k: v for k, v in cand.items() if k not in ("row", "col")},
                "chip": f"finds/{name}", "scene_date": entry["scenes"][FIND_YEAR]["date"],
                "scene_call_id": entry["scenes"][FIND_YEAR]["call_id"],
                "hazard_call_id": entry["hazards"]["call_id"], "label_call_id": entry["labels"]["call_id"]}
        shortlist.append(find)

    # Keep the original IDs and chips so every rejection can be traced. Never refill rejected slots.
    checks = bonus_finds_check.screen(shortlist, write=True)
    out = [find for find, row in zip(shortlist, checks, strict=True) if row["verdict"] == "kept"]
    stage["shortlisted"] = len(shortlist)
    features = []
    for find in out:
        w, s, e, n = find["box"]
        features.append({"type": "Feature",
                         "geometry": {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, n], [w, n], [w, s]]]},
                         "properties": {k: v for k, v in find.items() if k != "box"}})
    wc_reported = sum(f["worldcover_same_class_share"] >= 0.5 for f in out)
    summary = {"rule": {"block_m": BLOCK * 10, "min_share": MIN_SHARE, "min_confidence": MIN_CONF, "min_gap_blocks": MIN_GAP,
                        "max_candidates": MAX_FINDS, "publication_exclusions": "data/bonus/seattle-publication-exclusions.json", "screen": "data/bonus/seattle-finds-check.json", "water_ring_blocks": WATER_RING, "classes": ["built", "green"], "find_year": FIND_YEAR,
                        "stable_years": [y for y in YEARS if y != FIND_YEAR]},
               "counts": {**stage, "reported": len(out),
                          "worldcover_agrees_all_passing": wc_all, "worldcover_agrees_reported": wc_reported,
                          "passing_by_class": {c: sum(x["class"] == c for x in candidates) for c in ("built", "green")},
                          "worldcover_agrees_passing_by_class": {
                              c: sum(x["class"] == c and x["worldcover_same_class_share"] >= 0.5 for x in candidates)
                              for c in ("built", "green")},
                          "worldcover_agrees_reported_by_class": {
                              c: sum(x["class"] == c and x["worldcover_same_class_share"] >= 0.5 for x in out)
                              for c in ("built", "green")},
                          "passing_by_hazard": {h: sum(h in x["hazards"] for x in candidates) for h in HAZARDS},
                          "reported_by_class": {c: sum(f["class"] == c for f in out) for c in ("built", "green")},
                          "reported_by_hazard": {h: sum(h in f["hazards"] for f in out) for h in HAZARDS}}}
    (OUT / "finds.json").write_text(json.dumps({"summary": summary, "finds": out}, indent=1) + "\n")
    (OUT / "finds.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}) + "\n")
    (OUT / "zone_area.json").write_text(json.dumps(zone_area, indent=1) + "\n")
    lines = ["# Seattle: finds inside hazard zones", "",
             "Publication choice: exclude seattle-071, -088, -089 and -094 after the AI review found dominant cover uncertain. No replacements. [Policy](../../../data/bonus/seattle-publication-exclusions.json). The original 69-case blind experiment is historical, not the judging pool.", "",
             f"Made by `seattle.py finds` from the Sentinel-2 scene of {out[0]['scene_date'] if out else '?'} "
             f"(`find_scenes` receipt `{out[0]['scene_call_id'] if out else '?'}`), classified by the model trained on 8 other cities. "
             f"Rule: a {BLOCK * 10} m block, at least {MIN_SHARE:.0%} of its cells one class and inside a toolkit hazard zone, "
             f"mean confidence at least {MIN_CONF}, same class in the 2018 and 2021 scenes on at least {MIN_SHARE:.0%} of the block, at most 1% model water across years per block within a {WATER_RING}-block tile neighbourhood. "
             f"{stage['pass_not_near_water']} blocks pass. We shortlisted {len(shortlist)} by class and hazard in turn, at least {MIN_GAP} blocks apart. "
             f"Only the {len(out)} below are reported. IDs retain the shortlist rank. Each overlaps the Seattle grid. "
             f"Built requires a footprint ratio of at least {bonus_finds_check.BUILT_COVER:.0%}. Green requires no footprint centre and mean canopy of at least {bonus_finds_check.GREEN_CANOPY_M:g} m. "
             "[Checks and exclusions](../../../data/bonus/seattle-finds-check.md). "
             f"WorldCover gives the same class for {wc_reported} of the {len(out)} listed and {wc_all} of the {stage['pass_not_near_water']} passing "
             "(agreement of two models, not ground truth).", "",
             "Chip: left the Sentinel-2 image, right the model's classes (green, built red, bare sand, water blue; "
             "pale outside the hazard zone), yellow box the find.", "",
             "| # | Chip | Class | Hazard zones (value) | Lat, lon | Area m² | Confidence | Same class 2018, 2021 | WorldCover same class | Hazard receipt |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for f in out:
        hz = ", ".join(f"{h} ({f['hazard_values'][h]})" for h in f["hazards"])
        lines.append(f"| {f['rank']} | ![{f['id']}]({f['chip']}) | {f['class']} | {hz} | {f['lat']}, {f['lon']} | {f['area_m2']} | "
                     f"{f['confidence']} | {f['same_class_2018_2021_share']} | {f['worldcover_same_class_share']} | `{f['hazard_call_id']}` |")
    lines += ["", "Hazard value per hazard:", ""] + [f"- `{k}`: {v[2]}" for k, v in HAZARDS.items()] + [""]
    (OUT / "finds.md").write_text("\n".join(lines))
    print(json.dumps(summary["counts"], indent=1))
    print(json.dumps(zone_area, indent=1))


if __name__ == "__main__":
    {"build": build, "predict": predict, "finds": finds}[sys.argv[1]]()
