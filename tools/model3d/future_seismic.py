"""Build the hidden Proposed reinforcement layer from this export's own roofs."""

import json
import subprocess
import tempfile
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "film/seismic/Reinforcement.blend"
title = "Seismic reinforcement"


def collection(parent, name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def roof_triangles():
    bpy.context.view_layer.update()
    chunks = []
    for obj in bpy.data.objects["Rebuilt roofs"].children:
        mesh = obj.data
        xyz = np.empty(len(mesh.vertices) * 3, "f")
        mesh.vertices.foreach_get("co", xyz)
        world = np.asarray(obj.matrix_world)
        xyz = xyz.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
        indices = np.empty(len(mesh.loop_triangles) * 3, "i")
        mesh.loop_triangles.foreach_get("vertices", indices)
        triangles = xyz[indices.reshape(-1, 3)]
        chunks.append(triangles[np.ptp(triangles[:, :, 2], axis=1) == 0])
    return np.concatenate(chunks)


def placements(plan):
    # Blender uses its own Python. Run GEOS and SciPy in the repository environment.
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "rows.json").write_text(json.dumps(plan["architecture"]["buildings"]))
        np.save(folder / "roofs.npy", roof_triangles())
        subprocess.run(
            ["uv", "run", "python", str(Path(__file__).with_name("seismic_fit.py").resolve()), tmp],
            cwd=ROOT,
            check=True,
        )
        return np.load(folder / "fit.npy")


def batch(c, ng, name, pts, scale, angle, ids):
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(pts))
    m.vertices.foreach_set("co", np.asarray(pts, "f").ravel())
    for k, val in [("rotation", np.column_stack((angle * 0, angle * 0, angle))), ("scale", scale), ("plan_row", ids)]:
        scalar = k == "plan_row"
        a = m.attributes.new(k, "INT" if scalar else "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("value" if scalar else "vector", np.asarray(val, "i" if scalar else "f").ravel())
    m.update()
    o = bpy.data.objects.new("EQ | " + name, m)
    c.objects.link(o)
    o.modifiers.new("Fitted storeys", "NODES").node_group = ng
    return o


def add_reinforcement(plan):
    if title in bpy.data.collections:
        raise ValueError("This city already has a seismic layer")
    data = placements(plan)
    if not len(data):
        raise ValueError("No roofs matched the proposal")
    # Import just the four editable storey assemblies. Never reuse snapshot positions.
    with bpy.data.libraries.load(str(LIBRARY), link=False) as (available, loaded):
        loaded.node_groups = [name for name in available.node_groups if name.startswith("EQ | ")]
    groups = {g.name: g for g in loaded.node_groups}
    root = collection(bpy.data.collections["Proposed"], title)
    root.hide_viewport = root.hide_render = True
    parts = collection(root, "Components · keep disabled")
    parts.hide_viewport = parts.hide_render = True
    root["modelId"] = plan["modelId"]
    sc = bpy.context.scene
    root["buildings"] = len(data)
    root["scope"] = "Illustrative internal reinforcement. No engineering analysis or change to hazard scores."
    sc["seismic_notes"] = (
        "See Seismic reinforcement in the Text Editor. Enable the monitor under Proposed for inspection."
    )
    bpy.data.texts.new(title).write(f"""Seattle 2080   /   Internal seismic reinforcement

The proposal includes {len(data):,} fitted assemblies across {len(plan["architecture"]["buildings"]):,} proposed building records. The {plan["summary"]["protectedRings"]:,} retained footprints stay unchanged. Small roofs and ambiguous matches were skipped. Special landmarks are outside this inventory.

Under Proposed, enable the monitor for Seismic reinforcement. Leave Components disabled. Isolate a tile with Numpad / to see the walls inside the buildings. The camera switch is off to preserve the film renders. Disable the collection again for normal map work.

Timber rows use perpendicular sheathed panels, boundary posts and steel hold-downs on a foundation slab. Other selected buildings have a continuous concrete core with a coupled opening. Each assembly fits inside the top roof outline and follows the building's modelled storey count. The plan_row point attribute indexes architecture.buildings in Seattle population by cell.json, starting at zero.

Concept geometry only. Member sizes, connections, soils, liquefaction, drift and seismic performance have not been engineered or tested. No change to exposure, capacity or planning scores.
""")
    for timber in [True, False]:
        c = collection(root, "Anchored timber shear walls" if timber else "Reinforced concrete cores")
        d = data[data[:, 9] == timber]
        c["buildings"] = len(d)
        tiles = np.floor(d[:, 1:3] / 1600).astype(int)
        keys, inv = np.unique(tiles, axis=0, return_inverse=True)
        inv = inv.ravel()
        for first in [True, False]:
            name = (
                "EQ | "
                + ("Timber shear walls" if timber else "Concrete core")
                + (" · anchored base" if first else " · upper floor")
            )
            ng = groups[name]
            proto = next(n for n in ng.nodes if n.type == "OBJECT_INFO").inputs["Object"].default_value
            parts.objects.link(proto)
            for j, (east, north) in enumerate(keys):
                b = d[inv == j]
                counts = np.ones(len(b), int) if first else b[:, 8].astype(int) - 1
                levels = np.arange(counts.sum()) - np.repeat(np.cumsum(counts) - counts, counts) + int(not first)
                v = np.repeat(b, counts, axis=0)
                dh = v[:, 6] / v[:, 8]
                pts = v[:, 1:4].copy()
                pts[:, 2] += levels * dh
                name = ("Timber" if timber else "Core") + f" {east:+d} {north:+d} " + ("base" if first else "floors")
                batch(c, ng, name, pts, np.column_stack((v[:, 4:6], dh)), v[:, 7], v[:, 0])
    print(f"Fitted {len(data):,} illustrative assemblies")
