"""Verify a producer-pinned city export against current main without rebuilding it."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODEL_CODE_PATHS = [
    "tools/model3d", "twin/future/harbour", "twin/future/cascade", "twin/future/pacific-sky.jpg",
    "twin/package.json", "twin/package-lock.json", "data/model3d",
]


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--producer-receipt", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    current = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=ROOT, text=True).strip()
    receipt = json.loads(args.producer_receipt.read_text())
    producer = subprocess.check_output([
        "git", "rev-parse", receipt["producer_model_commit"]
    ], cwd=ROOT, text=True).strip()
    with args.model.open("rb") as handle:
        magic, version, length = struct.unpack("<III", handle.read(12))
        assert magic == 0x46546C67 and version == 2 and length == args.model.stat().st_size
        size, kind = struct.unpack("<II", handle.read(8))
        assert kind == 0x4E4F534A
        plan = json.loads(handle.read(size))["extras"]
    model_sha = sha(args.model)
    declared = receipt["files"][args.model.name]
    if model_sha != declared["sha256"] or plan["modelId"] != declared["modelId"]:
        raise ValueError("GLB differs from the producer's pinned current-model receipt")
    changed = subprocess.check_output([
        "git", "diff", "--name-only", f"{producer}..{current}", "--",
        *MODEL_CODE_PATHS, *plan["sha256"],
    ], cwd=ROOT, text=True).splitlines()
    if changed:
        raise ValueError(f"Export producer differs from current model source/inputs: {changed}")
    stale = [path for path, expected in plan["sha256"].items() if sha(ROOT / path) != expected]
    if stale:
        raise ValueError(f"Export input hashes differ from current checkout: {stale}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "model": str(args.model.resolve()), "model_sha256": model_sha,
        "producer_receipt": str(args.producer_receipt.resolve()),
        "producer_receipt_sha256": sha(args.producer_receipt),
        "model_commit": producer, "required_model_commit": producer,
        "current_origin_main": current, "source_and_input_differences": changed,
        "model_source_scope": MODEL_CODE_PATHS,
        "verified_input_count": len(plan["sha256"]), "model_id": plan.get("modelId"),
        "plan_id": plan["planId"], "inputs_sha256": plan["sha256"],
        "origin_utm": plan["originUTM"], "crs": plan["crs"],
        "meaning": "Producer revision retained; complete model source and declared inputs verified equal to fetched main",
    }
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
