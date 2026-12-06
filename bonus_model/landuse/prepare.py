"""Download a bounded, location-disjoint fMoW RGB experiment from the official public S3 mirror.

Uses one annotated RGB crop per location. Official train locations supply train/validation;
official validation locations are held out as this experiment's test set. Geographic buffering
is not verified because the challenge metadata may omit coordinates.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HOST = "https://spacenet-dataset.s3.amazonaws.com/"
PREFIX = "Hosted-Datasets/fmow/fmow-rgb/"
LICENSE_URL = "https://raw.githubusercontent.com/fMoW/dataset/master/LICENSE"
CLASSES = ["office_building", "construction_site", "park", "single-unit_residential",
           "multi-unit_residential", "crop_field", "lake_or_pond", "surface_mine", "factory_or_powerplant",
           "barn", "hospital", "educational_institution"]
MAX_SOURCE_BYTES = 10_000_000
NS = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rank(value: str) -> str:
    return sha(("fmow-landuse-v1:" + value).encode())


class Downloader:
    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self.bytes = 0
        self.in_flight = 0
        self.lock = threading.Lock()

    def get(self, url: str, limit: int = MAX_SOURCE_BYTES) -> bytes:
        request = urllib.request.Request(url, headers={"User-Agent": "MomenTUM-landuse-research/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            declared = int(response.headers.get("Content-Length", 0))
            if declared > limit:
                raise ValueError(f"Object exceeds per-file cap: {url}")
            reservation = declared or limit + 1
            with self.lock:
                if self.bytes + self.in_flight + reservation > self.max_bytes:
                    raise RuntimeError("Total download budget exhausted")
                self.in_flight += reservation
            payload = b""
            try:
                payload = response.read(limit + 1)
            finally:
                with self.lock:
                    self.in_flight -= reservation
                    self.bytes += len(payload)
        if len(payload) > limit:
            raise ValueError(f"Object exceeded per-file cap: {url}")
        return payload

    def listing(self, prefix: str, directories: bool = False):
        token = None
        while True:
            args = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
            if directories:
                args["delimiter"] = "/"
            if token:
                args["continuation-token"] = token
            document = ET.fromstring(self.get(HOST + "?" + urllib.parse.urlencode(args)))
            if directories:
                yield from (x.text for x in document.findall("s:CommonPrefixes/s:Prefix", NS))
            else:
                yield from ((x.findtext("s:Key", namespaces=NS), int(x.findtext("s:Size", namespaces=NS)))
                            for x in document.findall("s:Contents", NS))
            token = document.findtext("s:NextContinuationToken", namespaces=NS)
            if not token:
                break


def target_box(metadata: dict, category: str) -> list:
    boxes = [x["box"] for x in metadata.get("bounding_boxes", [])
             if x.get("category") == category and str(x.get("visible", "False")).lower() == "true"]
    if not boxes:
        raise ValueError("No visible target annotation")
    return max(boxes, key=lambda box: box[2] * box[3])


def crop_box(metadata: dict, category: str, width: int, height: int) -> tuple[int, int, int, int]:
    x, y, w, h = target_box(metadata, category)
    if w <= 0 or h <= 0:
        raise ValueError("Non-positive annotation box")
    side = max(w, h) * 1.2
    cx, cy = x + w / 2, y + h / 2
    box = (max(0, round(cx - side / 2)), max(0, round(cy - side / 2)),
           min(width, round(cx + side / 2)), min(height, round(cy + side / 2)))
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError("Annotation does not intersect the image")
    return box


def add_target_annotation(record: dict, output: Path) -> dict:
    metadata = json.loads((output / record["metadata"]).read_text())
    x, y, width, height = target_box(metadata, record["category"])
    annotation = next(box for box in metadata["bounding_boxes"]
                      if box.get("category") == record["category"] and box.get("box") == [x, y, width, height]
                      and str(box.get("visible", "False")).lower() == "true")
    record["target_annotation_id"] = annotation.get("ID")
    left, top, right, bottom = record["crop_box"]
    record["target_box"] = [x, y, width, height]
    record["target_box_in_crop"] = [(x - left) / (right - left), (y - top) / (bottom - top),
                                    width / (right - left), height / (bottom - top)]
    return record


def annotate_existing(output: Path) -> None:
    for file in (output / "records").rglob("*.json"):
        record = add_target_annotation(json.loads(file.read_text()), output)
        file.write_text(json.dumps(record, indent=2) + "\n")
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        manifest["samples"] = [add_target_annotation(record, output) for record in manifest["samples"]]
        manifest["license_sha256"] = sha((output / manifest["license_file"]).read_bytes())
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print("Target annotations added from saved metadata", flush=True)


def prepare_location(download: Downloader, output: Path, source_prefix: str, category: str):
    location = source_prefix.rstrip("/").rsplit("/", 1)[-1]
    source_split = source_prefix[len(PREFIX):].split("/", 1)[0]
    relative = f"{source_split}/{category}/{location}"
    cache = output / "records" / f"{relative}.json"
    if cache.exists():
        record = json.loads(cache.read_text())
        if sha((output / record["image"]).read_bytes()) != record["image_sha256"]:
            raise ValueError(f"Corrupt cached crop: {cache}")
        return record
    failures = []
    for key, size in download.listing(source_prefix):
        if not key.endswith("_rgb.jpg") or key.endswith("_msrgb.jpg") or size > MAX_SOURCE_BYTES:
            continue
        metadata_key = key.removesuffix(".jpg") + ".json"
        try:
            metadata_bytes = download.get(HOST + metadata_key, 100_000)
            metadata = json.loads(metadata_bytes)
            if metadata.get("cloud_cover", 100) > 20:
                raise ValueError("Cloud cover exceeds 20 percent")
            # Validate annotations before obtaining the larger image.
            crop_box(metadata, category, metadata["img_width"], metadata["img_height"])
            source = download.get(HOST + key)
            with Image.open(BytesIO(source)) as image:
                if image.width != metadata["img_width"] or image.height != metadata["img_height"]:
                    raise ValueError("Image dimensions disagree with annotation")
                box = crop_box(metadata, category, image.width, image.height)
                cropped = image.convert("RGB").crop(box).resize((224, 224), Image.Resampling.LANCZOS)
                stream = BytesIO()
                cropped.save(stream, format="JPEG", quality=95)
                image_bytes = stream.getvalue()
            image_path = f"images/{relative}.jpg"
            metadata_path = f"metadata/{relative}.json"
            for destination, content in ((output / image_path, image_bytes), (output / metadata_path, metadata_bytes)):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(content)
            record = {"id": relative, "location_id": location, "category": category,
                      "source_split": source_split, "image": image_path, "metadata": metadata_path,
                      "source_image_url": HOST + key, "source_metadata_url": HOST + metadata_key,
                      "source_sha256": sha(source), "source_metadata_sha256": sha(metadata_bytes),
                      "image_sha256": sha(image_bytes), "source_bytes": len(source), "crop_box": list(box),
                      "source_dimensions": [metadata["img_width"], metadata["img_height"]],
                      "country_code": metadata.get("country_code"), "timestamp": metadata.get("timestamp"),
                      "gsd_m": metadata.get("gsd"), "cloud_cover": metadata.get("cloud_cover"),
                      "modification": "Largest visible target box, square 1.2x context clipped to bounds, RGB 224x224 LANCZOS, JPEG quality 95"}
            record = add_target_annotation(record, output)
            for coordinate_key in ("coordinates", "geometry", "geojson", "polygon"):
                if coordinate_key in metadata:
                    record[coordinate_key] = metadata[coordinate_key]
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(record, indent=2) + "\n")
            return record
        except RuntimeError:
            raise
        except Exception as error:
            failures.append(str(error))
    raise ValueError(f"No usable RGB target in {source_prefix}: {failures[:2]}")


def assign_splits(records: list[dict], train: int, val: int, test: int) -> list[dict]:
    assigned = []
    for category in CLASSES:
        pool = sorted((r for r in records if r["category"] == category and r["source_split"] == "train"),
                      key=lambda record: rank(record["id"]))
        tests = sorted((r for r in records if r["category"] == category and r["source_split"] == "val"),
                       key=lambda record: rank(record["id"]))
        if len(pool) < train + val or len(tests) < test:
            raise ValueError(f"Insufficient locations: {category} train={len(pool)}, held-out={len(tests)}")
        for index, record in enumerate(pool[:train + val]):
            assigned.append({**record, "split": "train" if index < train else "val"})
        assigned.extend({**record, "split": "test"} for record in tests[:test])
    ids = [r["id"] for r in assigned]
    hashes = [r["source_sha256"] for r in assigned]
    if len(ids) != len(set(ids)) or len(hashes) != len(set(hashes)):
        raise ValueError("Duplicate source location or exact image in the selected dataset")
    annotation_splits = {}
    for record in assigned:
        annotation_id = record.get("target_annotation_id")
        if annotation_id is None:
            continue
        previous = annotation_splits.setdefault(annotation_id, record["split"])
        if previous != record["split"]:
            raise ValueError(f"Target annotation occurs in multiple splits: {annotation_id}")
    return assigned


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "runs/landuse-data")
    parser.add_argument("--train", type=int, default=100)
    parser.add_argument("--val", type=int, default=25)
    parser.add_argument("--test", type=int, default=25)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--max-bytes", type=int, default=500_000_000)
    parser.add_argument("--annotate-existing", action="store_true", help="Add source target boxes from saved metadata, no network")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.annotate_existing:
        annotate_existing(output)
        return
    if (output / "manifest.json").exists():
        raise SystemExit("Manifest already exists: choose a fresh output or use the frozen dataset")
    output.mkdir(parents=True, exist_ok=True)
    download = Downloader(args.max_bytes)
    (output / "LICENSE-fMoW.txt").write_bytes(download.get(LICENSE_URL, 100_000))
    records, skipped = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for category in CLASSES:
            for source_split, target in (("train", args.train + args.val), ("val", args.test)):
                locations = sorted(download.listing(PREFIX + f"{source_split}/{category}/", directories=True), key=rank)
                selected = []
                # Bound concurrent work and stop after the required successful location count.
                for offset in range(0, len(locations), args.workers):
                    batch = locations[offset:offset + min(args.workers, target - len(selected))]
                    futures = [(p, pool.submit(prepare_location, download, output, p, category)) for p in batch]
                    for prefix, future in futures:
                        try:
                            selected.append(future.result())
                        except RuntimeError:
                            raise
                        except Exception as error:
                            skipped.append({"prefix": prefix, "reason": str(error)})
                    print(f"{category} {source_split}: {len(selected)}/{target}, downloaded {download.bytes:,} bytes", flush=True)
                    if len(selected) >= target:
                        break
                records.extend(selected)
    samples = assign_splits(records, args.train, args.val, args.test)
    manifest = {"dataset": "fMoW-rgb bounded location experiment", "classes": CLASSES, "samples": samples,
                "created_utc": datetime.now(timezone.utc).isoformat(), "downloaded_bytes": download.bytes,
                "source": "https://github.com/fMoW/dataset", "license_url": LICENSE_URL,
                "license_file": "LICENSE-fMoW.txt", "license_sha256": sha((output / "LICENSE-fMoW.txt").read_bytes()),
                "split_rule": "Official train locations hash-ranked into train/validation; official validation locations form test. One date per location. No verified geographic buffer.",
                "counts": dict(Counter(r["split"] for r in samples)), "skipped": skipped}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"samples": len(samples), "counts": manifest["counts"], "downloaded_bytes": download.bytes,
                      "skipped": len(skipped), "manifest": str(output / "manifest.json")}))


if __name__ == "__main__":
    main()
