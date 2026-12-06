"""Crop the current-source city and its native raised station into this scene only."""

import argparse
import bisect
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(ROOT / "film"))
from crop_city import crop  # noqa: E402


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify(source_root, receipt_path, ring_info):
    receipt = json.loads(receipt_path.read_text())
    producer = receipt["producer_model_commit"]
    current = git("rev-parse", "origin/main").decode().strip()
    scopes = ("tools/model3d", "twin/future", "data/styles", "data/model3d")
    trees = {}
    for scope in scopes:
        before = git("rev-parse", f"{producer}:{scope}").decode().strip()
        after = git("rev-parse", f"{current}:{scope}").decode().strip()
        if before != after:
            raise ValueError(f"Current model source differs from producer at {scope}; reuse a newer shared export")
        trees[scope] = before
    ids = []
    for name in ("seattle-2080.glb", "seattle-ring-city.glb"):
        path = source_root / name
        with path.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        spec = receipt["files"][name]
        assert digest == spec["sha256"] and path.stat().st_size == spec["bytes"], name
        with path.open("rb") as f:
            magic, version, size = struct.unpack("<III", f.read(12))
            length, _ = struct.unpack("<II", f.read(8))
            document = json.loads(f.read(length))
        assert magic == 0x46546C67 and version == 2 and size == path.stat().st_size
        meta = document["extras"]
        ids.append(meta["modelId"])
        for relative, expected in meta.get("sha256", {}).items():
            assert hashlib.sha256(git("show", f"{current}:{relative}")).hexdigest() == expected, relative
    assert ids[0] == ids[1] == ring_info["modelId"], "Station metadata must match the canonical city"
    return {"producer_model_commit": producer, "verified_against_origin_main": current,
            "verified_model_scope_trees": trees, "producer_receipt": receipt,
            "look_required_model_commit": producer}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, default=PRIMARY / "runs/film/v4-scenes/train-boarding/quality-v1/model")
    p.add_argument("--source", type=Path, required=True, help="Read a completed canonical export without modifying it")
    p.add_argument("--ring-info", type=Path, required=True, help="Producer's matching native station/line JSON")
    p.add_argument("--receipt", type=Path, help="Producer's model-source.json; defaults to the source folder")
    p.add_argument("--station")
    args = p.parse_args()
    source_root = args.source
    args.model.mkdir(parents=True, exist_ok=True)
    info = json.loads(args.ring_info.read_text())
    verified = verify(source_root, args.receipt or source_root / "model-source.json", info)
    candidates = []
    for line in info["lines"]:
        if line["kind"] != "sky":
            continue
        points = line["pts"]
        distances = [0.0]
        for a, b in zip(points, points[1:]):
            distances.append(distances[-1] + sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5)
        for stop, sid in zip(line.get("stops", []), line.get("stationIds", [])):
            if args.station and args.station != sid:
                continue
            margin = min(stop, distances[-1] - stop)
            if margin >= 90:
                i = bisect.bisect_right(distances, stop) - 1
                candidates.append((0 if sid == "T03" else 1, -margin, sid, points[i][:2]))
    if not candidates:
        raise RuntimeError("No intermediate raised platform found in the current Ring City export")
    _, _, sid, centre = min(candidates, key=lambda x: x[:3])
    print(f"Cropping actual station {sid} at {centre}")
    provenance = {
        **verified,
        "scene_script_base_commit": git("rev-parse", "HEAD").decode().strip(),
        "station": sid,
        "canonical_export": str(source_root.resolve()),
    }
    (args.model / "scene-source.json").write_text(json.dumps(provenance, indent=2) + "\n")
    if source_root.resolve() != args.model.resolve():
        (args.model / "seattle-ring-city.json").write_text(json.dumps(info, separators=(",", ":")) + "\n")
    for source, target, radius in [("seattle-2080.glb", "station-city.glb", 2000),
                                   ("seattle-ring-city.glb", "station-rail.glb", 500)]:
        crop(source_root / source, args.model / target, centre, radius)


if __name__ == "__main__":
    main()
