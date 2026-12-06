"""Freeze a complete eight-trial larger-model comparison before final evaluation."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from spec import CONFIGS, OLD_BASELINES


def choose(reports, manifest_sha, validation_ids):
    if len(reports) != 8 or {(r["setup"]["config"], r["setup"]["seed"]) for r in reports} != {
        (config, seed) for config in CONFIGS for seed in (0, 1)
    }:
        raise ValueError("All eight predeclared trials must complete")
    for report in reports:
        setup, examples = report["setup"], report["validation_examples"]
        if (
            setup["smoke"] is not False
            or setup["fresh_test_evaluated"] is not False
            or setup["test_images_opened"] != 0
        ):
            raise ValueError("Smoke/test exposure prevents selection")
        if setup["dataset_manifest_sha256"] != manifest_sha or "test_metrics" in report:
            raise ValueError("Dataset mismatch or final test exposure")
        if (
            len(examples) != len(validation_ids)
            or report["validation_metrics"]["samples"] != len(validation_ids)
            or {row["id"] for row in examples} != set(validation_ids)
            or any(row["split"] != "val" for row in examples)
        ):
            raise ValueError("Every complete validation observation must be evaluated once")
    return sorted(
        reports,
        key=lambda r: (
            -r["validation_metrics"]["macro_f1"],
            -r["validation_metrics"]["accuracy"],
            r["setup"]["config"],
            r["setup"]["seed"],
        ),
    )[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("trials", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Frozen selection already exists")
    paths = sorted(args.trials.rglob("validation.json"))
    reports = [json.loads(path.read_text()) for path in paths]
    manifest = json.loads(args.manifest.read_text())
    digest = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    protocol = json.loads(args.protocol.read_text())
    protocol_sha = hashlib.sha256(args.protocol.read_bytes()).hexdigest()
    if not protocol.get("frozen") or protocol["dataset_manifest_sha256"] != digest or protocol["configs"] != CONFIGS:
        raise ValueError("Selection requires matching frozen protocol")
    if any(report["setup"].get("protocol_sha256") != protocol_sha for report in reports):
        raise ValueError("Trial used another experiment protocol")
    chosen = choose(reports, digest, {row["id"] for row in manifest["samples"] if row["split"] == "val"})
    selection = {
        "frozen": True,
        "frozen_utc": datetime.now(timezone.utc).isoformat(),
        "selected_trial": f"{chosen['setup']['config']}-seed{chosen['setup']['seed']}",
        "model": chosen["setup"]["model"],
        "method": chosen["setup"]["method"],
        "config": chosen["setup"]["config"],
        "seed": chosen["setup"]["seed"],
        "dataset_manifest_sha256": digest,
        "protocol_sha256": protocol_sha,
        "checkpoint_sha256": chosen["checkpoint_sha256"],
        "old_baselines": OLD_BASELINES,
        "selection_rule": "max validation macro F1; ties accuracy, config, seed",
        "validation_metrics": chosen["validation_metrics"],
        "trial_report_sha256": {
            str(path.relative_to(args.trials)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(selection, indent=2) + "\n")
    print(json.dumps(selection, indent=2))


if __name__ == "__main__":
    main()
