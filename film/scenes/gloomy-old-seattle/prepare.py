"""Select Shared + Today before reusing the film's original-triangle cropper."""

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "film"))
from crop_city import crop  # noqa: E402


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def select(source, output, phases):
    """Keep exact binary payload, changing only which scene nodes are reachable."""
    with source.open("rb") as stream:
        magic, version, total = struct.unpack("<III", stream.read(12))
        assert magic == 0x46546C67 and version == 2
        assert total == source.stat().st_size, f"Incomplete export: {source}"
        length, kind = struct.unpack("<II", stream.read(8))
        assert kind == 0x4E4F534A
        doc = json.loads(stream.read(length))
        roots = [i for i, n in enumerate(doc["nodes"]) if n.get("extras", {}).get("phase") in phases]
        keep = set()

        def visit(index):
            keep.add(index)
            for child in doc["nodes"][index].get("children", []):
                visit(child)

        for root in roots:
            visit(root)
        assert keep, f"Missing phases {phases} in {source}"
        mesh_ids = sorted({doc["nodes"][i]["mesh"] for i in keep if "mesh" in doc["nodes"][i]})
        mesh_map = {old: new for new, old in enumerate(mesh_ids)}
        node_map = {old: new for new, old in enumerate(sorted(keep))}
        nodes = []
        for index in sorted(keep):
            node = doc["nodes"][index]
            if "children" in node:
                node["children"] = [node_map[c] for c in node["children"]]
            if "mesh" in node:
                node["mesh"] = mesh_map[node["mesh"]]
            nodes.append(node)
        doc["nodes"] = nodes
        doc["meshes"] = [doc["meshes"][i] for i in mesh_ids]
        doc["scenes"] = [{"nodes": [node_map[i] for i in roots]}]
        doc["scene"] = 0
        raw = json.dumps(doc, separators=(",", ":")).encode()
        raw += b" " * (-len(raw) % 4)
        remaining = source.stat().st_size - stream.tell()
        with output.open("wb") as target:
            target.write(struct.pack("<III", magic, version, 20 + len(raw) + remaining))
            target.write(struct.pack("<II", len(raw), kind))
            target.write(raw)
            shutil.copyfileobj(stream, target, 1024 * 1024)
    return {
        "path": str(source.resolve()), "sha256": digest(source), "phases": sorted(phases),
        "model_id": doc["extras"]["modelId"], "plan_id": doc["extras"]["planId"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--radius", type=float, default=6000)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    sources = []
    for name, phases in [("seattle-2080.glb", {"shared"}), ("seattle-today-delta.glb", {"today"})]:
        selected = args.out / (name + ".selected.glb")
        sources.append(select(args.model / name, selected, phases))
        assert all(s["model_id"] == sources[0]["model_id"] for s in sources), "Shared/Today export mismatch"
        crop(selected, args.out / name, (500, 300), args.radius)
        selected.unlink()
    report = {"sources": sources, "geometry": "Exact current exporter Shared + Today triangles, attributes, materials and trees; no Proposed or Ring City layer"}
    (args.out / "sources.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
