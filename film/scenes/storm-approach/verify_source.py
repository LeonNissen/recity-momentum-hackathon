"""Reject an older-plan GLB and verify its embedded inputs at its real producer."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify(source, producer, required_plan):
    producer = git("rev-parse", producer).decode().strip()
    required_plan = git("rev-parse", required_plan).decode().strip()
    subprocess.run(["git", "merge-base", "--is-ancestor", required_plan, producer], cwd=ROOT, check=True)
    with source.open("rb") as handle:
        magic, version, declared_size = struct.unpack("<III", handle.read(12))
        assert magic == 0x46546C67 and version == 2
        assert declared_size == source.stat().st_size, "Incomplete GLB"
        size, kind = struct.unpack("<II", handle.read(8))
        assert kind == 0x4E4F534A
        doc = json.loads(handle.read(size))
    metadata = doc["extras"]
    assert metadata["modelId"] and metadata["planId"]
    inputs = {}
    for name, expected in metadata["sha256"].items():
        path = Path(name)
        assert not path.is_absolute() and ".." not in path.parts
        assert name.startswith(("data/", "response_agent/results/"))
        actual = hashlib.sha256(git("show", f"{producer}:{name}")).hexdigest()
        assert actual == expected, f"Embedded input differs from producer: {name}"
        inputs[name] = actual
    assert inputs, "No embedded input provenance"
    with source.open("rb") as handle:
        source_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    changed = git("diff", "--name-only", producer, "origin/main", "--", "tools/model3d", "data/styles",
                  "data/model3d", "data/rehousing", "data/shapes").decode().splitlines()
    return {"producer_model_commit": producer, "required_plan_commit": required_plan,
            "required_plan_is_ancestor": True, "source": str(source), "bytes": source.stat().st_size,
            "sha256": source_hash, "modelId": metadata["modelId"], "planId": metadata["planId"],
            "verified_embedded_inputs": inputs, "model_scope_changes_after_producer": changed,
            "origin_main_at_verification": git("rev-parse", "origin/main").decode().strip()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--producer", required=True)
    p.add_argument("--required-plan", default="7f1a51f7")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    result = verify(args.source, args.producer, args.required_plan)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Verified {len(result['verified_embedded_inputs'])} embedded inputs; source {result['sha256']}")
    if result["model_scope_changes_after_producer"]:
        print("Later model/input changes need review:", result["model_scope_changes_after_producer"])


if __name__ == "__main__":
    main()
