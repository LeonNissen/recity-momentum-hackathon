"""Expand fMoW data while preserving development splits and reserving a fresh holdout.

Default is inventory-only: no image downloads. --execute creates a new dataset, copying
old training/validation crops and excluding every previous-test identity and checksum.
"""

from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

from prepare import CLASSES, Downloader, LICENSE_URL, PREFIX, ROOT, prepare_location, rank, sha


def forbidden_test(samples: list[dict]) -> dict:
    previous = [sample for sample in samples if sample["split"] == "test"]
    return {"ids": sorted(sample["id"] for sample in previous),
            "annotation_ids": sorted({sample["target_annotation_id"] for sample in previous
                                      if sample.get("target_annotation_id") is not None}),
            "source_sha256": sorted({sample["source_sha256"] for sample in previous}),
            "image_sha256": sorted({sample["image_sha256"] for sample in previous})}


def is_forbidden(sample: dict, forbidden: dict) -> bool:
    return (sample["id"] in forbidden["ids"]
            or sample.get("target_annotation_id") in forbidden["annotation_ids"]
            or sample["source_sha256"] in forbidden["source_sha256"]
            or sample["image_sha256"] in forbidden["image_sha256"])


def audit(samples: list[dict], original: list[dict], forbidden: dict) -> dict:
    old_development = {sample["id"]: sample["split"] for sample in original if sample["split"] in ("train", "val")}
    new_splits = {sample["id"]: sample["split"] for sample in samples}
    if any(new_splits.get(key) != split for key, split in old_development.items()):
        raise ValueError("An original training/validation membership changed")
    if any(is_forbidden(sample, forbidden) for sample in samples):
        raise ValueError("Previous test data leaked into expanded data")
    if any(sample["source_split"] != ("val" if sample["split"] == "test" else "train") for sample in samples):
        raise ValueError("Expanded splits must preserve official source partitions")
    for field in ("id", "source_sha256", "image_sha256"):
        values = [sample[field] for sample in samples]
        if len(values) != len(set(values)):
            raise ValueError(f"Duplicate expanded identity: {field}")
    annotation_splits = {}
    for sample in samples:
        target = sample.get("target_annotation_id")
        if target is None:
            raise ValueError(f"Missing target annotation identifier: {sample['id']}")
        previous = annotation_splits.setdefault(target, sample["split"])
        if previous != sample["split"]:
            raise ValueError(f"Annotation shared across expanded splits: {target}")
    return {"preserved_development_samples": len(old_development), "excluded_previous_test_samples": len(forbidden["ids"]),
            "previous_test_overlap": 0, "cross_split_annotation_overlap": 0,
            "unique_source_images": len(samples), "unique_crops": len(samples),
            "counts": dict(Counter(sample["split"] for sample in samples))}


def inventory(download: Downloader, original: list[dict]) -> dict:
    previous_test = {sample["id"] for sample in original if sample["split"] == "test"}
    locations = {}
    for category in CLASSES:
        locations[category] = {}
        for source in ("train", "val"):
            prefixes = sorted(download.listing(PREFIX + f"{source}/{category}/", directories=True), key=rank)
            locations[category][source] = prefixes
        fresh_test = [prefix for prefix in locations[category]["val"]
                      if prefix.removeprefix(PREFIX).rstrip("/") not in previous_test]
        locations[category]["fresh_test"] = fresh_test
        print(f"{category}: {len(locations[category]['train'])} official train locations, "
              f"{len(locations[category]['val'])} official validation, {len(fresh_test)} fresh test candidates", flush=True)
    return locations


def copy_record(source: Path, destination: Path, sample: dict) -> dict:
    for field, checksum in (("image", "image_sha256"), ("metadata", "source_metadata_sha256")):
        path = source / sample[field]
        if sha(path.read_bytes()) != sample[checksum]:
            raise ValueError(f"Existing source checksum differs: {path}")
        target = destination / sample[field]
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and sha(target.read_bytes()) != sample[checksum]:
            raise ValueError(f"Refusing to replace conflicting cache: {target}")
        shutil.copy2(path, target)
    record_file = destination / "records" / f"{sample['id']}.json"
    record_file.parent.mkdir(parents=True, exist_ok=True)
    record_file.write_text(json.dumps(sample, indent=2) + "\n")
    return dict(sample)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "bonus_model/landuse/data")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/landuse-expanded")
    parser.add_argument("--train", type=int, default=250)
    parser.add_argument("--val", type=int, default=50)
    parser.add_argument("--test", type=int, default=50)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--max-bytes", type=int, default=1_500_000_000)
    parser.add_argument("--execute", action="store_true", help="Fetch crops after inventory; default lists locations only")
    parser.add_argument("--allow-short-lake", action="store_true",
                        help="Retain all usable fresh lake sites if fewer than requested; never borrow another split")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    old_manifest_bytes = (source / "manifest.json").read_bytes()
    old = json.loads(old_manifest_bytes)
    if old["classes"] != CLASSES:
        raise ValueError("Source taxonomy changed")
    if (output / "manifest.json").exists():
        raise SystemExit("Expanded manifest exists; use it frozen or choose a new output")
    download = Downloader(args.max_bytes)
    available = inventory(download, old["samples"])
    summary = {category: {"official_train": len(info["train"]), "official_val": len(info["val"]),
                          "fresh_test_candidates": len(info["fresh_test"])} for category, info in available.items()}
    minimum_fresh = min(item["fresh_test_candidates"] for item in summary.values())
    print(json.dumps({"inventory": summary, "minimum_fresh_candidates": minimum_fresh,
                      "requested_test_per_leaf": args.test, "inventory_transfer_bytes": download.bytes}), flush=True)
    inventory_file = output.with_name(output.name + "-inventory.json")
    inventory_file.parent.mkdir(parents=True, exist_ok=True)
    inventory_file.write_text(json.dumps({"counts": summary, "locations": available}, indent=2) + "\n")
    shortage = [category for category, info in summary.items() if info["fresh_test_candidates"] < args.test]
    if shortage and not (args.allow_short_lake and shortage == ["lake_or_pond"]):
        raise SystemExit(f"Fewer than {args.test} fresh test candidates: common raw maximum is {minimum_fresh}; report before retrying")
    if any(len(info["train"]) < args.train + args.val for info in available.values()):
        raise SystemExit("Insufficient source training sites for requested expansion")
    if not args.execute:
        return
    output.mkdir(parents=True, exist_ok=True)
    license_path = source / old["license_file"]
    if old.get("license_sha256") and sha(license_path.read_bytes()) != old["license_sha256"]:
        raise ValueError("Existing license checksum mismatch")
    shutil.copy2(license_path, output / "LICENSE-fMoW.txt")
    forbidden = forbidden_test(old["samples"])
    samples = [copy_record(source, output, sample) for sample in old["samples"] if sample["split"] in ("train", "val")]
    skipped = []
    shortfalls = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for category in CLASSES:
            for source_split, desired, candidate_kind in (("train", args.train + args.val, "train"),
                                                        ("val", args.test, "fresh_test")):
                if args.allow_short_lake and category == "lake_or_pond" and source_split == "val":
                    desired = min(desired, len(available[category]["fresh_test"]))
                current = [sample for sample in samples if sample["category"] == category and sample["source_split"] == source_split]
                existing_ids = {sample["id"] for sample in samples}
                candidates = [prefix for prefix in available[category][candidate_kind]
                              if prefix.removeprefix(PREFIX).rstrip("/") not in existing_ids]
                accepted = []
                for offset in range(0, len(candidates), args.workers):
                    batch = candidates[offset:offset + min(args.workers, desired - len(current) - len(accepted))]
                    futures = [(prefix, pool.submit(prepare_location, download, output, prefix, category)) for prefix in batch]
                    for prefix, future in futures:
                        try:
                            record = future.result()
                            if is_forbidden(record, forbidden):
                                raise ValueError("Matches previous test identity, annotation or checksum")
                            fields = ("id", "source_sha256", "image_sha256", "target_annotation_id")
                            if any(record[field] is not None and any(record[field] == sample[field] for sample in [*samples, *accepted])
                                   for field in fields):
                                raise ValueError("Duplicate accepted identity, annotation or checksum")
                            accepted.append(record)
                        except RuntimeError:
                            raise
                        except Exception as error:
                            skipped.append({"prefix": prefix, "reason": str(error)})
                    print(f"{category} {source_split}: {len(current) + len(accepted)}/{desired}, "
                          f"new HTTP payload {download.bytes:,} bytes", flush=True)
                    if len(current) + len(accepted) >= desired:
                        break
                if len(current) + len(accepted) < desired:
                    if not (args.allow_short_lake and category == "lake_or_pond"):
                        raise RuntimeError(f"Not enough usable unique locations for {category} {source_split}")
                    shortfalls.append({"category": category, "source_split": source_split, "requested": desired,
                                       "actual": len(current) + len(accepted)})
                current_train = sum(sample["split"] == "train" for sample in current)
                for index, sample in enumerate(accepted):
                    split = "test" if source_split == "val" else "train" if current_train + index < args.train else "val"
                    samples.append({**sample, "split": split})
    result_audit = audit(samples, old["samples"], forbidden)
    manifest = {"dataset": "fMoW-rgb expanded development and fresh location holdout", "classes": CLASSES,
                "samples": samples, "created_utc": datetime.now(timezone.utc).isoformat(),
                "parent_manifest_sha256": sha(old_manifest_bytes), "source": old["source"],
                "license_url": LICENSE_URL, "license_file": "LICENSE-fMoW.txt",
                "license_sha256": sha((output / "LICENSE-fMoW.txt").read_bytes()),
                "downloaded_bytes": download.bytes, "inventory": summary, "forbidden_previous_test": forbidden,
                "split_rule": "Original train/validation memberships retained; new source-train locations extend these sets. Official validation locations excluding all previous test identities form a fresh holdout. One date per location. No verified geographic buffer.",
                "counts": result_audit["counts"], "audit": result_audit, "skipped": skipped}
    manifest["counts_by_leaf"] = {category: dict(Counter(sample["split"] for sample in samples if sample["category"] == category))
                                  for category in CLASSES}
    manifest["shortfalls"] = shortfalls
    manifest["fresh_lake_rule"] = "All usable remaining official-validation lake sites, with explicit support; no old-test reuse or training-site substitution" if args.allow_short_lake else None
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"samples": len(samples), "manifest": str(output / "manifest.json"),
                      "manifest_sha256": sha((output / "manifest.json").read_bytes()),
                      "downloaded_bytes": download.bytes, "audit": result_audit, "skipped_candidates": len(skipped)}), flush=True)


if __name__ == "__main__":
    main()
