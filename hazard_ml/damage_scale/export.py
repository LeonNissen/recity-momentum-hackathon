"""Export every frozen-test prediction with real pre/post crops and source attribution."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export_gallery(args.data, args.metrics, args.selection, args.output)


def export_gallery(data, report, selection_path, output):
    args = argparse.Namespace(
        data=Path(data), metrics=Path(report), selection=Path(selection_path), output=Path(output)
    )
    manifest = json.loads((args.data / "manifest.json").read_text())
    metrics = json.loads(args.metrics.read_text())
    selection = json.loads(args.selection.read_text())
    if (
        hashlib.sha256(args.selection.read_bytes()).hexdigest() != metrics["setup"]["selection_sha256"]
        or hashlib.sha256((args.data / "manifest.json").read_bytes()).hexdigest()
        != selection["dataset_manifest_sha256"]
    ):
        raise ValueError("Gallery does not match frozen selection and test manifest")
    expected = {row["id"]: row for row in manifest["samples"] if row["split"] == "test"}
    examples = metrics["selected"]["examples"]
    baseline = {row["id"]: row for row in metrics["post_baseline"]["examples"]}
    old_paired = {row["id"]: row for row in metrics["old_paired_baseline"]["examples"]}
    if (
        len(examples) != len(expected)
        or {row["id"] for row in examples} != set(expected)
        or set(baseline) != set(expected)
        or set(old_paired) != set(expected)
    ):
        raise ValueError("Gallery must retain every final test region exactly once")
    gallery = {
        "classes": manifest["classes"],
        "setup": metrics["setup"],
        "selection": selection,
        "test_metrics": metrics["selected"]["test_metrics"],
        "post_baseline": metrics["post_baseline"]["test_metrics"],
        "old_paired_baseline": metrics["old_paired_baseline"]["test_metrics"],
        "majority": metrics["majority"],
        "examples": [],
        "source": "xBD/xView2 (Gupta et al.,2019), Maxar imagery, via pinned EVER-Z/torchange_xView2 parquet mirror",
        "license": "CC-BY-NC-SA-4.0",
        "license_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
        "modifications": "Original damage-mask connected regions define square crops with1.5xcontext; resized224x224JPEG95. Reference regions, not model-generated building outlines.",
        "geography": "Fresh Palu/Mexico source tiles, notSeattle; earthquake events excluded fromtraining but studied in prior development",
        "limits": manifest["limits"],
    }
    destination = args.output / "images"
    destination.mkdir(parents=True, exist_ok=True)
    for index, row in enumerate(examples):
        value = dict(row)
        value["post_baseline_prediction"] = baseline[row["id"]]["prediction"]
        value["post_baseline_confidence"] = baseline[row["id"]]["confidence"]
        value["old_paired_baseline_prediction"] = old_paired[row["id"]]["prediction"]
        value["old_paired_baseline_confidence"] = old_paired[row["id"]]["confidence"]
        value["images"] = {}
        for phase, relative in row["images"].items():
            source = (args.data / relative).resolve()
            if (
                not source.is_relative_to(args.data.resolve())
                or hashlib.sha256(source.read_bytes()).hexdigest() != row["image_sha256"][phase]
            ):
                raise ValueError("Gallery image differs from verified test observation")
            name = f"region_{index:04d}_{phase}.jpg"
            shutil.copy2(source, destination / name)
            value["images"][phase] = f"images/{name}"
        gallery["examples"].append(value)
    (args.output / "data.json").write_text(json.dumps(gallery, indent=1) + "\n")
    print(f"Exported all {len(examples)} paired final test regions")


if __name__ == "__main__":
    main()
