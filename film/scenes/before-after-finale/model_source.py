"""Verify the producer's actual revision, bytes and embedded input hashes before cropping."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path

MODEL_SCOPE = ["tools/model3d", "twin/future", "data/styles", "data/shapes", "data/model3d", "data/flair", "data/siting", "data/heritage"]


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def equivalent(root, producer, required):
    if len(producer) != 40 or len(required) != 40:
        raise ValueError("Actual 40-character producer and required revisions are mandatory")
    changed = subprocess.check_output(["git", "diff", "--name-only", producer, required, "--", *MODEL_SCOPE], cwd=root, text=True)
    if changed.strip():
        raise ValueError("Model source/input changes require a new shared export: " + changed.strip())


def verify(root, folder, required):
    manifest = json.loads((folder / "model-source.json").read_text())
    producer = manifest["producer_model_commit"]
    equivalent(root, producer, required)
    record = manifest["files"]["seattle-2080.glb"]
    path = folder / "seattle-2080.glb"
    if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
        raise ValueError("Model bytes do not match producer receipt")
    with path.open("rb") as handle:
        magic, version, length = struct.unpack("<III", handle.read(12))
        if (magic, version, length) != (0x46546C67, 2, path.stat().st_size):
            raise ValueError("Incomplete or invalid source GLB")
        count, kind = struct.unpack("<II", handle.read(8))
        if kind != 0x4E4F534A:
            raise ValueError("Source GLB has no JSON header")
        meta = json.loads(handle.read(count))["extras"]
    if meta["modelId"] != record["modelId"] or not meta["sha256"]:
        raise ValueError("Model metadata does not match producer receipt")
    for relative, expected in meta["sha256"].items():
        if digest(root / relative) != expected:
            raise ValueError("Stale embedded model input: " + relative)
    return {"canonical_source": str(path), "sha256": record["sha256"], "modelId": record["modelId"],
            "producer_model_commit": producer, "verified_against_origin_main": required,
            "model_scope_equal": MODEL_SCOPE, "embedded_inputs_verified": meta["sha256"], "producer_manifest": manifest}
