"""Compare Existing oriented triangle positions and vertex colours across phase repartitioning.

Run with the reference and rebuilt Seattle export directories. Group and tile order
can change when more of the original city moves from Shared into the Today delta.
"""

from pathlib import Path
import json
import hashlib
import struct
import sys
import numpy as np
from collections import defaultdict


def inventory(folder):
    groups = defaultdict(list)
    for filename, phase in [("seattle-2080.glb", "shared"), ("seattle-today-delta.glb", "today")]:
        file = Path(folder) / filename
        with file.open("rb") as f:
            size = struct.unpack("<5I", f.read(20))[3]
            doc = json.loads(f.read(size))

        def read(i):
            a = doc["accessors"][i]
            v = doc["bufferViews"][a["bufferView"]]
            return np.memmap(
                file,
                mode="r",
                offset=28 + size + v["byteOffset"],
                dtype={5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]],
                shape=(a["count"], {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "VEC2": 2}[a["type"]]),
            )

        for root in doc["nodes"]:
            if root.get("extras", {}).get("phase") != phase:
                continue
            label = root["name"].replace("Original ground", "Ground")
            for node in root["children"]:
                for p in doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"]:
                    pos = read(p["attributes"]["POSITION"])
                    color = read(p["attributes"]["COLOR_0"])
                    ids = read(p["indices"]).reshape(-1, 3)
                    # Order-independent 64-bit fingerprint of oriented XYZ and vertex colours per face.
                    attr = np.c_[pos.view("<u4"), color.view("<u4")].astype("uint64")
                    h = np.zeros(len(pos), dtype="uint64")
                    for col in attr.T:
                        h = (h ^ col) * 1099511628211
                    a, b, c = h[ids].T
                    groups[label].append((((a * 1099511628211) ^ b) * 1099511628211) ^ c)
    return {
        k: (len(v), hashlib.sha256(np.sort(v).tobytes()).hexdigest())
        for k, parts in groups.items()
        for v in [np.concatenate(parts)]
    }


if __name__ == "__main__":
    a = inventory(sys.argv[1])
    b = inventory(sys.argv[2])
    print("Existing triangles", sum(n for n, h in a.values()), sum(n for n, h in b.values()), "layers", len(a), len(b))
    different = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
    if different:
        raise ValueError(f"Existing differs in {different}")
    print("Matched all oriented positions and vertex colours by layer")
