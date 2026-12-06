"""Build the optional layer from the same GLB the viewer will display."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model3d import future_city, future_plan, future_ring, prep, ring_clearance
from model3d.future_glb import CityFile


def textured(city, name, vertices, faces, colors):
    if name == "Ring lights":
        city.emit("ring", name, vertices, faces, colors)
        return
    # Keep the semantic parent for Blender and the viewer. Split its children
    # by finish and project each face on its dominant plane, including walls.
    palette = future_ring.COLOR
    finishes = {
        palette["timber"]: ("cedar", 4, 0xE4BC91),
        palette["glass"]: ("glazing", 5, 0x6496AB),
        palette["pv"]: ("photovoltaic", 3.5, 0x597788),
        palette["green"]: ("meadow", 7, 0x90BD8C),
        palette["marsh"]: ("meadow", 7, 0x6C9989),
        palette["plinth"]: ("roof", 7, 0xBAAD98),
        0xD5CEC0: ("ground", 4, 0xE1DBCE),
        0x50616A: ("cladding", 5, 0x677986),
    }
    keys = colors[faces[:, 0]].astype(int) @ [65536, 256, 1]
    for key in np.unique(keys):
        kind, scale, tint = finishes.get(key, ("roof", 5, int(key)))
        f = faces[keys == key]
        a, b, c = vertices[f].transpose(1, 0, 2)
        axis = np.abs(np.cross(b - a, c - a)).argmax(1)
        pairs, inv = np.unique((f * 3 + axis[:, None]).ravel(), return_inverse=True)
        used, axis = np.divmod(pairs, 3)
        v = vertices[used]
        uv = np.c_[np.where(axis == 0, v[:, 1], v[:, 0]), np.where(axis == 2, v[:, 1], -v[:, 2])] / scale
        first = len(city.doc["meshes"])
        city.emit("ring", name, v, inv.reshape(-1, 3), tint, uv=uv)
        material = city.finish(kind)
        for mesh in city.doc["meshes"][first:]:
            mesh["primitives"][0]["material"] = material


def export(out, project, surface, cells, info):
    city = CityFile()
    space = ring_clearance.Space(ring_clearance.batches(out / "seattle-2080.glb", {"shared", "plan"}))
    data = future_ring.build(project, surface, cells, lambda *args: textured(city, *args), space)
    city.save(out / "seattle-ring-city.glb", info)
    (out / "seattle-ring-city.json").write_text(
        json.dumps(dict(planId=info["planId"], modelId=info["modelId"], **data), separators=(",", ":"), allow_nan=False)
    )
    print("Ring City", data["stats"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=future_plan.ROOT / "twin/public/data/seattle")
    parser.add_argument("--input", type=Path, default=future_plan.ROOT / "runs/model3d/seattle-2080/input")
    args = parser.parse_args()
    plan = json.loads((args.out / "seattle-plan.json").read_text())
    project = prep.Projector(32610, *plan["origin"])
    terrain = dict(np.load(args.input / "terrain.npz"))
    surface = future_city.Surface(terrain, [], prep.UP)
    if "coast" in plan["summary"]:
        # Standalone rail rebuilds need the same bank and street grades as future.build.
        from model3d.future_coast import Coast

        coast = Coast(terrain, plan["originUTM"])
        if coast.stats["surveySHA256"] != plan["summary"]["coast"]["surveySHA256"]:
            raise ValueError("Shore survey changed. Rebuild the Seattle model first.")
        coast.grade(terrain, surface)
    cells = future_plan.read_plan(project)[0]
    if "coastResidents" in plan["fields"]:
        key, value = (plan["fields"].index(k) for k in ("id", "coastResidents"))
        residents = {row[key]: row[value] for row in plan["cells"]}
        for cell in cells:
            cell["coastResidents"] = residents[cell["id"]]
    export(args.out, project, surface, cells, {k: plan[k] for k in ("planId", "modelId", "origin", "crs")})
