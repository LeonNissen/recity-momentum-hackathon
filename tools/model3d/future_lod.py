"""Keep film massing identical while adding facade and roof detail."""

import json
import struct
from functools import partial

from model3d import future_architecture


def film_export(browser, target, city, buildings, ground, info):
    with browser.open("rb") as stream:
        size = struct.unpack("<5I", stream.read(20))[3]
        city.doc = json.loads(stream.read(size))
    # Drop browser architecture roots; all shared city/landscape/study geometry
    # and material indices are preserved. Unreferenced bytes remain harmless.
    roots = city.doc["scenes"][0]["nodes"]
    keep = []
    for i in roots:
        node = city.doc["nodes"][i]
        if node["name"].startswith("Rebuilt ") or node["name"] == "Solar":
            node["name"] = "Browser LOD omitted · " + node["name"]
        else:
            keep.append(i)
    city.doc["scenes"][0]["nodes"] = keep
    # Compact unused browser massing before adding the film version. Keep exact
    # bytes for terrain, streets, landmarks, heritage, textures and landscapes.
    nodes = set()

    def visit(i):
        nodes.add(i)
        for child in city.doc["nodes"][i].get("children", []):
            visit(child)

    for i in keep:
        visit(i)
    meshes = {city.doc["nodes"][i]["mesh"] for i in nodes if "mesh" in city.doc["nodes"][i]}
    accessors = set()
    for i in meshes:
        for p in city.doc["meshes"][i]["primitives"]:
            accessors.update(p["attributes"].values())
            accessors.add(p["indices"])
    views = {city.doc["accessors"][i]["bufferView"] for i in accessors}
    views.update(image["bufferView"] for image in city.doc["images"])
    remap = {}
    for key, indices in [("nodes", nodes), ("meshes", meshes), ("accessors", accessors), ("bufferViews", views)]:
        indices = sorted(indices)
        remap[key] = {old: new for new, old in enumerate(indices)}
        city.doc[key] = [city.doc[key][i] for i in indices]
    city.doc["scenes"][0]["nodes"] = [remap["nodes"][i] for i in keep]
    for node in city.doc["nodes"]:
        if "children" in node:
            node["children"] = [remap["nodes"][i] for i in node["children"]]
        if "mesh" in node:
            node["mesh"] = remap["meshes"][node["mesh"]]
    for mesh in city.doc["meshes"]:
        for p in mesh["primitives"]:
            p["indices"] = remap["accessors"][p["indices"]]
            p["attributes"] = {k: remap["accessors"][v] for k, v in p["attributes"].items()}
            city.count += city.doc["accessors"][p["indices"]]["count"] // 3
    for accessor in city.doc["accessors"]:
        accessor["bufferView"] = remap["bufferViews"][accessor["bufferView"]]
    for image in city.doc["images"]:
        image["bufferView"] = remap["bufferViews"][image["bufferView"]]
    with browser.open("rb") as stream:
        for view in city.doc["bufferViews"]:
            stream.seek(28 + size + view["byteOffset"])
            payload = stream.read(view["byteLength"])
            view["byteOffset"] = city.data.tell()
            city.data.write(payload)
            city.data.write(bytes(-len(payload) % 4))
    city.finishes = {m["name"]: i for i, m in enumerate(city.doc["materials"])}
    city.groups = {}
    future_architecture.render(buildings, ground, partial(city.emit, "plan"), detail="film")
    city.save(
        target, {**info, "lod": "film", "massing": "Identical to browser; additional floor rims and roof equipment"}
    )
