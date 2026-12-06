"""Extract actual city triangles/materials into a small shot GLB, without changing sources.

CityFile's untransformed glTF nodes use x=east, y=height, z=-north. All retained
vertex attributes, topology, materials and embedded images are copied from the source.
"""

import argparse
import copy
import hashlib
import json
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
DTYPES = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def crop(source, output, centre, radius):
    with source.open("rb") as handle:
        assert handle.read(4) == b"glTF"
        version, _ = struct.unpack("<II", handle.read(8))
        assert version == 2
        length, kind = struct.unpack("<II", handle.read(8))
        assert kind == 0x4E4F534A
        original = json.loads(handle.read(length))
        _, kind = struct.unpack("<II", handle.read(8))
        assert kind == 0x004E4942
        binary_start = handle.tell()
        # Only the exporter's flat identity transforms are supported deliberately.
        assert all(not any(k in n for k in ["translation", "rotation", "scale", "matrix"]) for n in original["nodes"])
        out = copy.deepcopy(original)
        out["accessors"], out["bufferViews"], out["meshes"] = [], [], []
        binary = bytearray()

        def payload(view):
            handle.seek(binary_start + view.get("byteOffset", 0))
            return handle.read(view["byteLength"])

        def read(index):
            accessor = original["accessors"][index]
            assert not accessor.get("sparse")
            view = original["bufferViews"][accessor["bufferView"]]
            assert "byteStride" not in view
            raw = payload(view)
            a = np.frombuffer(
                raw,
                dtype=DTYPES[accessor["componentType"]],
                offset=accessor.get("byteOffset", 0),
                count=accessor["count"] * WIDTHS[accessor["type"]],
            )
            return a.reshape(accessor["count"], WIDTHS[accessor["type"]])

        def view(raw, target=None):
            offset = len(binary)
            binary.extend(raw)
            binary.extend(bytes(-len(binary) % 4))
            item = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
            if target:
                item["target"] = target
            out["bufferViews"].append(item)
            return len(out["bufferViews"]) - 1

        def accessor(array, old, indices=False):
            a = copy.deepcopy(original["accessors"][old])
            a.pop("byteOffset", None)
            a["bufferView"] = view(np.ascontiguousarray(array).tobytes(), 34963 if indices else 34962)
            a["count"] = len(array)
            if a["type"] == "VEC3":
                a["min"] = array.min(axis=0).tolist()
                a["max"] = array.max(axis=0).tolist()
            else:
                a.pop("min", None)
                a.pop("max", None)
            out["accessors"].append(a)
            return len(out["accessors"]) - 1

        selected = {}
        total = 0
        for mi, mesh in enumerate(original["meshes"]):
            primitives = []
            for p in mesh["primitives"]:
                a = original["accessors"][p["attributes"]["POSITION"]]
                lo, hi = a["min"], a["max"]
                # Preserve only triangles intersecting a real geographic shot window.
                if (
                    hi[0] < centre[0] - radius
                    or lo[0] > centre[0] + radius
                    or -lo[2] < centre[1] - radius
                    or -hi[2] > centre[1] + radius
                ):
                    continue
                xyz = read(p["attributes"]["POSITION"])
                triangles = read(p["indices"]).reshape(-1, 3)
                v = xyz[triangles]
                mask = (
                    (v[:, :, 0].max(1) >= centre[0] - radius)
                    & (v[:, :, 0].min(1) <= centre[0] + radius)
                    & (-v[:, :, 2].min(1) >= centre[1] - radius)
                    & (-v[:, :, 2].max(1) <= centre[1] + radius)
                )
                if not mask.any():
                    continue
                faces = triangles[mask]
                used, inverse = np.unique(faces, return_inverse=True)
                q = copy.deepcopy(p)
                q["attributes"] = {k: accessor(read(i)[used], i) for k, i in p["attributes"].items()}
                dtype = DTYPES[original["accessors"][p["indices"]]["componentType"]]
                q["indices"] = accessor(inverse.astype(dtype).reshape(-1, 1), p["indices"], indices=True)
                primitives.append(q)
                total += len(faces)
            if primitives:
                selected[mi] = len(out["meshes"])
                out["meshes"].append({"primitives": primitives})
        # Keep tree/phase node names and parent grouping, including the root metadata.
        surviving = {i for i, n in enumerate(original["nodes"]) if n.get("mesh") in selected}
        while True:
            parents = {i for i, n in enumerate(original["nodes"]) if any(c in surviving for c in n.get("children", []))}
            if parents <= surviving:
                break
            surviving |= parents
        node_map = {old: new for new, old in enumerate(sorted(surviving))}
        out["nodes"] = []
        for i in sorted(surviving):
            n = copy.deepcopy(original["nodes"][i])
            if "mesh" in n:
                n["mesh"] = selected[n["mesh"]]
            if "children" in n:
                n["children"] = [node_map[c] for c in n["children"] if c in surviving]
            out["nodes"].append(n)
        for scene in out["scenes"]:
            scene["nodes"] = [node_map[i] for i in scene["nodes"] if i in surviving]
        # Images are shared across materials, so preserve their exact bytes as well.
        for image in out.get("images", []):
            image["bufferView"] = view(payload(original["bufferViews"][image["bufferView"]]))
        out["buffers"] = [{"byteLength": len(binary)}]
        encoded = json.dumps(out, separators=(",", ":")).encode()
        encoded += b" " * (-len(encoded) % 4)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as stream:
            stream.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(encoded) + 8 + len(binary)))
            stream.write(struct.pack("<II", len(encoded), 0x4E4F534A))
            stream.write(encoded)
            stream.write(struct.pack("<II", len(binary), 0x004E4942))
            stream.write(binary)
    with source.open("rb") as handle:
        source_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    report = {
        "source": str(source),
        "source_sha256": source_hash,
        "centre_model_m": centre,
        "radius_m": radius,
        "triangles": total,
        "meshes": len(selected),
        "output": str(output),
        "bytes": output.stat().st_size,
        "geometry": "Original intersecting triangles and vertex attributes, no invented replacement buildings",
    }
    output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=PRIMARY / "twin/public/data/seattle/seattle-2080.glb")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--centre", type=float, nargs=2, required=True)
    parser.add_argument("--radius", type=float, default=750)
    args = parser.parse_args()
    crop(args.source, args.out, args.centre, args.radius)
