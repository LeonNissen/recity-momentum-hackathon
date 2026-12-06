"""Proposed Seattle display geometry. The population and parcel ledgers stay unchanged."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[2] / "twin/future/cascade"
PAIR = ((114260, 619.29, 1275.19), (114210, 757.66, 1286.31))
VIEWS = [
    dict(name="Cascade towers", landmark="cascade", eye=[401, 619, 309], target=[688, 1281, 247]),
    dict(name="Cascade gardens", landmark="cascade-gardens", eye=[574, 1220, 209], target=[616, 1262, 262]),
    dict(name="Cascade roof", landmark="cascade-roof", eye=[699, 1228, 508], target=[655, 1280, 455]),
    dict(name="Cascade skyline", landmark="waterfront-towers", eye=[-630, -1180, 335], target=[285, 840, 165]),
]


def sites(buildings, records):
    """Keep each street wall. Fit the upper shaft to the inscribed circle of its own podium."""
    support = {i: (x, y) for i, x, y in PAIR}
    roofs, towers, display = {}, [], []
    eligible = 0
    for building, record in zip(buildings, records, strict=True):
        tiers, base, height, family, seed = building
        source = record[0]
        if source in support:
            poly = tiers[-1][0]
            if not poly.covers(shapely.Point(support[source]).buffer(15)):
                raise ValueError(f"Cascade lost podium {source}")
            roofs[source] = float(base + height)
        if height >= 100 and family in ("Point tower", "Sky garden"):
            eligible += 1
            poly, _, podium = tiers[0]
            circle = shapely.maximum_inscribed_circle(poly, tolerance=0.08)
            # Retain narrow buildings and a dispersed sample of conventional towers.
            if circle.length >= 9 and source % 5 != 0:
                x, y = circle.coords[0]
                corners = np.asarray(poly.minimum_rotated_rectangle.exterior.coords)
                edges = np.diff(corners, axis=0)
                axis = edges[np.argmax(np.linalg.norm(edges, axis=1))]
                towers.append(
                    dict(
                        source=int(source),
                        x=x,
                        y=y,
                        radius=min(37, circle.length),
                        angle=float(np.arctan2(axis[1], axis[0])),
                        base=float(base + podium),
                        height=float(height - podium),
                        variant=int(source % 3),
                    )
                )
                building = ([(poly, 0, podium)], base, podium, family, seed)
        display.append(building)
    if len(roofs) != 2 or len(towers) <= eligible / 2:
        raise ValueError("Check Cascade sites after changes to the Seattle survey")
    return display, dict(
        roofs=[roofs[i] for i, _, _ in PAIR], towers=towers, eligible=eligible, bridges=[236.79, 379.53]
    )


def material(city, name, spec):
    pbr = dict(baseColorFactor=spec["color"], metallicFactor=spec["metal"], roughnessFactor=spec["rough"])
    mat = dict(name="Cascade " + name, doubleSided=True, pbrMetallicRoughness=pbr)
    if name == "sprays":
        mat.update(alphaMode="MASK", alphaCutoff=0.31)
    if name == "rail":
        mat.update(alphaMode="BLEND")
    for role in ("baseColorTexture", "metallicRoughnessTexture"):
        if role not in spec:
            continue
        path = ROOT / spec[role]
        data = path.read_bytes()
        offset = city.data.tell()
        city.data.write(data)
        city.data.write(bytes(-len(data) % 4))
        view = len(city.doc["bufferViews"])
        city.doc["bufferViews"].append(dict(buffer=0, byteOffset=offset, byteLength=len(data)))
        city.doc["images"].append(
            dict(
                name="Cascade " + path.stem,
                bufferView=view,
                mimeType="image/png" if path.suffix == ".png" else "image/jpeg",
            )
        )
        pbr[role] = dict(index=len(city.doc["textures"]))
        city.doc["textures"].append(dict(source=len(city.doc["images"]) - 1, sampler=0))
    city.doc["materials"].append(mat)
    return len(city.doc["materials"]) - 1


def bake(city, layout):
    """Read one indexed material batch at a time to bound peak memory during city export."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "cascade.bin"
        subprocess.run(["node", str(ROOT / "export.mjs"), str(path)], input=json.dumps(layout), text=True, check=True)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
            stream.seek(0)
            palette = json.loads(stream.readline())
            materials = {k: material(city, k, v) for k, v in palette.items()}
            while header := stream.read(12):
                index, count, size = struct.unpack("<III", header)
                name = list(palette)[index]
                v = np.fromfile(stream, "<f4", count * 3).reshape(count, 3)
                uv = np.fromfile(stream, "<f4", count * 2).reshape(count, 2)
                tint = np.fromfile(stream, "u1", count * 3).reshape(count, 3)
                faces = np.fromfile(stream, "<u4", size).reshape(-1, 3)
                city.emit("plan", "Cascade " + name, v, faces, tint, uv=uv, material=materials[name])
    return dict(
        **layout,
        sha256=digest,
        pair=[i for i, _, _ in PAIR],
        scope="Illustrative Proposed geometry. Eligible counts rebuilt towers at least 100 m tall before adding the pair.",
    )
