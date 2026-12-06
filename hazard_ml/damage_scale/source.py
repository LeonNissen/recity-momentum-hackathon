"""Bounded original-byte xBD mirror ingestion; no JPEG-transcoded label previews."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

DATASET = "EVER-Z/torchange_xView2"
REVISION = "cda47e44377258222166dac63a85068e8bdca446"
BASE = f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/"


def fetch(url, byte_range=None):
    headers = {"User-Agent": "momentum-resilient-city-research/1"}
    if byte_range:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=120) as response:
                if byte_range and response.status != 206:
                    raise ValueError("Server ignored bounded Range request")
                return response.read()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


class RangeFile(io.RawIOBase):
    def __init__(self, url, size):
        self.url, self.size, self.position = url, size, 0
        self.transferred = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset + (self.position if whence == 1 else self.size if whence == 2 else 0)
        return self.position

    def read(self, size=-1):
        if size < 0:
            size = self.size - self.position
        size = min(size, self.size - self.position)
        if size <= 0:
            return b""
        value = fetch(self.url, (self.position, self.position + size - 1))
        self.transferred += len(value)
        self.position += len(value)
        return value


def inspect_shard(item):
    import pyarrow.parquet as pq

    source = RangeFile(BASE + item["path"], item["size"])
    parquet = pq.ParquetFile(source, pre_buffer=False)
    groups = []
    for i in range(parquet.num_row_groups):
        names = parquet.read_row_group(i, columns=["image_name"], use_threads=False).to_pydict()["image_name"]
        groups.append({"index": i, "names": names})
    return {
        "path": item["path"],
        "size": item["size"],
        "declared_lfs_sha256": item["lfs"]["oid"],
        "row_groups": groups,
        "inventory_transfer_bytes": source.transferred,
    }


def inventory(output):
    if output.exists():
        raise ValueError("Refusing to replace inventory")
    tree = json.loads(fetch(f"https://huggingface.co/api/datasets/{DATASET}/tree/{REVISION}?recursive=true&limit=1000"))
    shards = [item for item in tree if item["path"].endswith(".parquet") and "/train-" in item["path"]]
    with ThreadPoolExecutor(max_workers=6) as pool:
        result = sorted(pool.map(inspect_shard, shards), key=lambda r: r["path"])
    counts = Counter(
        Path(name).name.rsplit("_", 1)[0] for row in result for group in row["row_groups"] for name in group["names"]
    )
    report = {
        "dataset": DATASET,
        "revision": REVISION,
        "source_license": "CC-BY-NC-SA-4.0",
        "license_source": "https://xview2.org/js/dataset.b0ef5224.js",
        "shards": result,
        "event_counts": dict(sorted(counts.items())),
        "transferred_bytes": sum(row["inventory_transfer_bytes"] for row in result),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"events": report["event_counts"], "transferred_bytes": report["transferred_bytes"]}))


def download_shard(item, root):
    root.mkdir(parents=True, exist_ok=True)
    target = root / Path(item["path"]).name
    if not target.exists():
        temporary = target.with_suffix(".partial")
        digest = hashlib.sha256()
        attempts = []
        with temporary.open("wb") as handle:
            for attempt in range(4):
                offset = handle.tell()
                headers = {"User-Agent": "momentum-resilient-city-research/1"}
                if offset:
                    headers["Range"] = f"bytes={offset}-{item['size'] - 1}"
                request = Request(BASE + item["path"], headers=headers)
                with urlopen(request, timeout=180) as response:
                    response_details = {
                        "attempt": attempt + 1,
                        "start_offset": offset,
                        "status": response.status,
                        "content_length": response.headers.get("Content-Length"),
                        "content_range": response.headers.get("Content-Range"),
                    }
                    if offset:
                        bounds = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
                        if (
                            response.status != 206
                            or not bounds
                            or int(bounds[1]) != offset
                            or int(bounds[3]) != item["size"]
                        ):
                            raise ValueError(f"Server did not honour exact bounded resume: {response_details}")
                    elif response.status != 200:
                        raise ValueError(f"Initial request did not return full-body HTTP200: {response_details}")
                    for chunk in iter(lambda: response.read(8 * 1024 * 1024), b""):
                        handle.write(chunk)
                        digest.update(chunk)
                        if handle.tell() > item["size"]:
                            raise ValueError("Source transfer exceeds declared shard size")
                response_details["bytes_after_request"] = handle.tell()
                attempts.append(response_details)
                if handle.tell() == item["size"]:
                    break
                print(
                    f"Resuming truncated body {item['path']} at {handle.tell()}/{item['size']}; {response_details}",
                    flush=True,
                )
        if temporary.stat().st_size != item["size"] or digest.hexdigest() != item["declared_lfs_sha256"]:
            raise ValueError(
                f"Source shard integrity failure {item['path']}: {response_details}; actual_bytes={temporary.stat().st_size},expected_bytes={item['size']},actual_sha={digest.hexdigest()},expected_sha={item['declared_lfs_sha256']}"
            )
        temporary.rename(target)
        target.with_suffix(".transfer.json").write_text(json.dumps(attempts, indent=2) + "\n")
    if hashlib.sha256(target.read_bytes()).hexdigest() != item["declared_lfs_sha256"]:
        raise ValueError("Cached source shard hash mismatch")
    print(f"Verified {target.name}: {target.stat().st_size} bytes", flush=True)
    return target


def prepare(inventory_path, output):
    import numpy as np
    from PIL import Image
    import pyarrow.parquet as pq
    from scipy.ndimage import find_objects, label

    if (output / "manifest.json").exists():
        raise ValueError("Refusing to replace a frozen manifest")
    listing = json.loads(inventory_path.read_text())
    shards = listing["shards"][:3]  # Predeclared, source-order subset, not label/prediction driven.
    with ThreadPoolExecutor(max_workers=3) as pool:
        local = list(pool.map(lambda row: download_shard(row, output / "raw"), shards))
    samples, tile_records, skipped = [], [], Counter()
    all_source_hashes = set()
    for item, path in zip(shards, local):
        parquet = pq.ParquetFile(path)
        for group_index in range(parquet.num_row_groups):
            rows = parquet.read_row_group(group_index).to_pylist()
            for row_index, row in enumerate(rows):
                tile_id = Path(row["image_name"]).name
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
                if hashes["t1_image"] in all_source_hashes or hashes["t2_image"] in all_source_hashes:
                    raise ValueError("Repeated source imagery; cannot establish independent sites")
                all_source_hashes.update((hashes["t1_image"], hashes["t2_image"]))
                pre, post = [Image.open(io.BytesIO(encoded[key])).convert("RGB") for key in ("t1_image", "t2_image")]
                mask = np.asarray(Image.open(io.BytesIO(encoded["t2_mask"])))
                if mask.ndim != 2 or set(np.unique(mask)) - {0, 1, 2, 3, 4, 255}:
                    raise ValueError(f"Unexpected original damage-mask encoding in {tile_id}: {np.unique(mask)}")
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
                            skipped["small_or_thin_component"] += 1
                            continue
                        region = f"{tile_id}:{damage_class}:{region_id}"
                        rank = hashlib.sha256(region.encode()).hexdigest()
                        candidates.append((rank, region, damage_class, area, (xs.start, ys.start, xs.stop, ys.stop)))
                tile_records.append(
                    {
                        "id": tile_id,
                        "event": event,
                        "split": split,
                        "source_shard": item["path"],
                        "row_group": group_index,
                        "row_in_group": row_index,
                        "source_hashes": hashes,
                        "mask_counts": {str(i): int(np.count_nonzero(mask == i)) for i in np.unique(mask)},
                        "eligible_components": len(candidates),
                    }
                )
                for rank, region, damage_class, area, bounds in sorted(candidates)[:24]:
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
                        destination = output / relative
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        image.crop(box).resize((160, 160), Image.Resampling.BICUBIC).save(destination, quality=95)
                        names[phase] = relative
                        image_hashes[phase] = hashlib.sha256(destination.read_bytes()).hexdigest()
                    samples.append(
                        {
                            "id": region,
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
            print(f"Prepared {path.name} group {group_index}: {len(samples)} paired regions", flush=True)
    classes = ["no-damage", "minor-damage", "major-damage", "destroyed"]
    counts = {
        split: {name: sum(s["split"] == split and s["class"] == i for s in samples) for i, name in enumerate(classes)}
        for split in ("train", "val", "test")
    }
    if any(value == 0 for row in counts.values() for value in row.values()):
        raise ValueError(f"Predeclared experiment has missing class support: {counts}")
    image_splits = {}
    for sample in samples:
        for digest in sample["image_sha256"].values():
            if digest in image_splits and image_splits[digest] != sample["split"]:
                raise ValueError("Identical crop crosses splits")
            image_splits[digest] = sample["split"]
    result = {
        "dataset": "xBD/xView2 original-mask subset via public parquet mirror",
        "mirror": DATASET,
        "revision": REVISION,
        "license": "CC-BY-NC-SA-4.0",
        "upstream_code": "DIUx-xView/xView2_baseline",
        "upstream_code_revision": "821d9f8b9201ee7952aef13b073c9fd38ce11d4b",
        "upstream_code_license": "BSD-3-Clause",
        "classes": classes,
        "counts": counts,
        "source_shards": shards,
        "source_transfer_bytes": sum(item["size"] for item in shards),
        "samples": samples,
        "tiles": tile_records,
        "rule": "First three train parquet shards; PaluTsunami+MexicoEarthquake=test, Harvey=val, all other events=train. Original source masks 1..4; 0 background and255 unclassified excluded. 4-connected damage-mask regions area>=16px,minside>=3,maxaspect<=10; lowest24 SHA256 region IDs/tile regardless of class; square1.5xcontext,min32px,160x160JPEG95.",
        "pre_training_protocol_update": "Initial Palu-only test data audit found no minor-damage references (338/0/22/122). Before any training or quality results, MexicoEarthquake was added to the final test and removed entirely from training, to cover all four classes. No prediction was used for dataset selection.",
        "limits": "Source mask components may merge touching same-class buildings; not original instance polygons, not image-only localisation, no Seattle labels. Different events guarantee event-disjointness, not geographic buffers within the training pool.",
        "skipped": dict(skipped),
        "audit": {
            "cross_split_exact_crop_hashes": 0,
            "duplicate_source_images": 0,
            "events_disjoint": True,
            "original_parquet_lfs_sha256_verified": True,
        },
    }
    (output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {
                "counts": counts,
                "tiles": len(tile_records),
                "sha256": hashlib.sha256((output / "manifest.json").read_bytes()).hexdigest(),
            }
        )
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--prepare", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.inventory, args.prepare)
    else:
        inventory(args.inventory)


if __name__ == "__main__":
    main()
