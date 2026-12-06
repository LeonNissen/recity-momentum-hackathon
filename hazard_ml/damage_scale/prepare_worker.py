"""Prepare one immutable xBD shard directly on Modal, with baseline exclusions."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile

import numpy as np
from PIL import Image
import pyarrow.parquet as pq
from scipy.ndimage import find_objects, label

from source import download_shard

CLASSES = ["no-damage", "minor-damage", "major-damage", "destroyed"]


def build_shard(item, baseline, output):
    output = Path(output)
    slug = Path(item["path"]).stem
    report_path, archive = output / f"{slug}.json", output / f"{slug}.tar.gz"
    if report_path.exists() and archive.exists():
        result = json.loads(report_path.read_text())
        if result["source"]["declared_lfs_sha256"] != item["declared_lfs_sha256"]:
            raise ValueError("Existing preparation has another source")
        return result
    excluded_ids = {r["id"] for r in baseline["tiles"]}
    excluded_sources = {r["source_hashes"][phase] for r in baseline["tiles"] for phase in ("t1_image", "t2_image")}
    excluded_crops = {value for r in baseline["samples"] for value in r["image_sha256"].values()}
    samples, tiles, skipped = [], [], Counter()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="damage-source-") as directory:
        root = Path(directory)
        path = download_shard(item, root / "raw")
        transfer_audit = (
            json.loads(path.with_suffix(".transfer.json").read_text())
            if path.with_suffix(".transfer.json").exists()
            else []
        )
        parquet = pq.ParquetFile(path)
        for group_index in range(parquet.num_row_groups):
            for row_index, row in enumerate(parquet.read_row_group(group_index).to_pylist()):
                tile_id = Path(row["image_name"]).name
                if tile_id in excluded_ids:
                    skipped["baseline_tile"] += 1
                    continue
                event = tile_id.rsplit("_", 1)[0]
                split = (
                    "test"
                    if event in ("palu-tsunami", "mexico-earthquake")
                    else "val"
                    if event == "hurricane-harvey"
                    else "train"
                )
                encoded = {key: row[key]["bytes"] for key in ("t1_image", "t2_image", "t1_mask", "t2_mask")}
                hashes = {key: hashlib.sha256(value).hexdigest() for key, value in encoded.items()}
                if any(hashes[phase] in excluded_sources for phase in ("t1_image", "t2_image")):
                    skipped["baseline_source_image"] += 1
                    continue
                pre, post = [Image.open(io.BytesIO(encoded[key])).convert("RGB") for key in ("t1_image", "t2_image")]
                mask = np.asarray(Image.open(io.BytesIO(encoded["t2_mask"])))
                if mask.ndim != 2 or set(np.unique(mask)) - {0, 1, 2, 3, 4, 255}:
                    raise ValueError("Unexpected original mask encoding")
                if pre.size != post.size or mask.shape != (post.height, post.width):
                    raise ValueError("Source pair/mask dimensions differ")
                candidates = []
                for damage_class in (1, 2, 3, 4):
                    components, _ = label(mask == damage_class)
                    for region_id, bounds in enumerate(find_objects(components), start=1):
                        if bounds is None:
                            continue
                        ys, xs = bounds
                        area = int(np.count_nonzero(components[bounds] == region_id))
                        w, h = xs.stop - xs.start, ys.stop - ys.start
                        if area < 16 or min(w, h) < 3 or max(w, h) / min(w, h) > 10:
                            skipped["small_or_thin"] += 1
                            continue
                        region_id = f"{tile_id}:{damage_class}:{region_id}"
                        rank = hashlib.sha256(region_id.encode()).hexdigest()
                        candidates.append((rank, region_id, damage_class, area, (xs.start, ys.start, xs.stop, ys.stop)))
                tiles.append(
                    {
                        "id": tile_id,
                        "event": event,
                        "split": split,
                        "source_shard": item["path"],
                        "row_group": group_index,
                        "row_in_group": row_index,
                        "source_hashes": hashes,
                        "mask_counts": {str(i): int(np.count_nonzero(mask == i)) for i in np.unique(mask)},
                    }
                )
                for rank, region_id, damage_class, area, bounds in sorted(candidates)[:24]:
                    x0, y0, x1, y1 = bounds
                    side = max(32, int(max(x1 - x0, y1 - y0) * 1.5))
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    box = (
                        max(0, int(cx - side / 2)),
                        max(0, int(cy - side / 2)),
                        min(post.width, int(cx + side / 2)),
                        min(post.height, int(cy + side / 2)),
                    )
                    names, image_hashes = {}, {}
                    for phase, image in (("pre", pre), ("post", post)):
                        relative = f"images/{split}/{rank[:20]}_{phase}.jpg"
                        destination = root / relative
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        image.crop(box).resize((224, 224), Image.Resampling.BICUBIC).save(destination, quality=95)
                        names[phase] = relative
                        image_hashes[phase] = hashlib.sha256(destination.read_bytes()).hexdigest()
                    if set(image_hashes.values()) & excluded_crops:
                        skipped["baseline_exact_crop"] += 1
                        continue
                    samples.append(
                        {
                            "id": region_id,
                            "tile": tile_id,
                            "event": event,
                            "split": split,
                            "class": damage_class - 1,
                            "source_class": damage_class,
                            "component_area_pixels": area,
                            "component_box": list(bounds),
                            "crop_box": list(box),
                            "images": names,
                            "image_sha256": image_hashes,
                        }
                    )
            print(f"{slug} group{group_index}: {len(samples)} regions", flush=True)
        with tarfile.open(archive, "w:gz", compresslevel=3) as target:
            for name in sorted({value for row in samples for value in row["images"].values()}):
                target.add(root / name, arcname=name, recursive=False)
    result = {
        "source": item,
        "source_transfer_audit": transfer_audit,
        "samples": samples,
        "tiles": tiles,
        "skipped": dict(skipped),
        "archive": str(archive.name),
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "archive_bytes": archive.stat().st_size,
    }
    report_path.write_text(json.dumps(result, indent=1) + "\n")
    return result


def assemble(reports, baseline, output):
    output = Path(output)
    if (output / "manifest.json").exists():
        raise ValueError("Refusing to replace frozen scale manifest")
    samples = [r for report in reports for r in report["samples"]]
    tiles = [r for report in reports for r in report["tiles"]]
    if len({r["id"] for r in tiles}) != len(tiles) or len({r["id"] for r in samples}) != len(samples):
        raise ValueError("Repeated source tiles or regions")
    baseline_ids = {r["id"] for r in baseline["tiles"]}
    baseline_sources = {r["source_hashes"][phase] for r in baseline["tiles"] for phase in ("t1_image", "t2_image")}
    baseline_crops = {value for r in baseline["samples"] for value in r["image_sha256"].values()}
    if {r["id"] for r in tiles} & baseline_ids:
        raise ValueError("Baseline tile reused")
    sources, crops, event_splits = set(), {}, {}
    for tile in tiles:
        for phase in ("t1_image", "t2_image"):
            digest = tile["source_hashes"][phase]
            if digest in baseline_sources or digest in sources:
                raise ValueError("Baseline or repeated source image reused")
            sources.add(digest)
    for row in samples:
        if row["event"] in event_splits and event_splits[row["event"]] != row["split"]:
            raise ValueError("Event crosses splits")
        event_splits[row["event"]] = row["split"]
        for digest in row["image_sha256"].values():
            if digest in baseline_crops or (digest in crops and crops[digest] != row["split"]):
                raise ValueError("Baseline/cross-split exact crop reused")
            crops[digest] = row["split"]
    counts = {
        split: {name: sum(r["split"] == split and r["class"] == i for r in samples) for i, name in enumerate(CLASSES)}
        for split in ("train", "val", "test")
    }
    if any(n == 0 for values in counts.values() for n in values.values()):
        raise ValueError(f"Missing class support: {counts}")
    manifest = {
        "dataset": "xBD unused source-tile expansion via pinned public mirror",
        "classes": CLASSES,
        "counts": counts,
        "samples": sorted(samples, key=lambda r: r["id"]),
        "tiles": sorted(tiles, key=lambda r: r["id"]),
        "source_shards": [report["source"] for report in reports],
        "shard_archives": [
            {k: report[k] for k in ("archive", "archive_sha256", "archive_bytes")} for report in reports
        ],
        "baseline_exclusion": {
            "tiles": len(baseline_ids),
            "source_images": len(baseline_sources),
            "source_manifest_sha256": "5da5862218a9fb8ec4ea46748e87c1e002c6cd5862577c00afc36bfc383bf850",
        },
        "license": "CC-BY-NC-SA-4.0",
        "revision": "cda47e44377258222166dac63a85068e8bdca446",
        "source_transfer_bytes": sum(report["source"]["size"] for report in reports),
        "audit": {
            "baseline_tile_overlap": 0,
            "baseline_source_image_overlap": 0,
            "baseline_crop_overlap": 0,
            "cross_split_crop_overlap": 0,
            "event_disjoint_training": True,
        },
        "rule": "All14 unused train parquets, first3 baseline shards excluded entirely; Harvey=validation,Palu+Mexico=final,other events=train; unchanged source-mask-region geometry andclass-agnosticSHA24per tile,224pxJPEG95.",
        "limits": "Fresh source tiles from already studied Palu/Mexico events, not wholly new events for this research programme. GT-mask components may merge touching buildings. No Seattle performance or image-only localisation claim. Coordinate buffers unavailable in mirror.",
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return manifest
