"""Actual-city transformation, toolkit river heights and five-zone visual stress cue.

The moving light allocation and transitions are illustrated. Source geometry and
water heights are copied, not replaced by procedural buildings or a new solver.
"""

import argparse
import json
import math
import random
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from real_scene import Terrain, atmosphere
from render import PRIMARY
from rough_scene import bloom, camera, key, line, material, mesh, orb, setup, world

SCENES = PRIMARY / "runs/film/v4-scenes"
FPS = 8
RNG = random.Random(4131)


def imported(name, reset=True):
    if reset:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    previous = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SCENES / (name + "-wide.glb")), merge_vertices=False)
    return [o for o in bpy.data.objects if o not in previous]


def opacity(objects, phase, frames):
    copies = {}
    meshes = [o for o in objects if o.type == "MESH"]
    for obj in meshes:
        root = obj
        while root.parent:
            root = root.parent
        if root.get("phase") != phase:
            continue
        for slot in obj.material_slots:
            original = slot.material
            if original is None:
                continue
            if original not in copies:
                mat = original.copy()
                mat.name = phase + " / " + original.name
                nodes, links = mat.node_tree.nodes, mat.node_tree.links
                bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
                alpha = bsdf.inputs["Alpha"]
                fade = nodes.new("ShaderNodeMath")
                fade.operation = "MULTIPLY"
                if alpha.links:
                    previous = alpha.links[0].from_socket
                    links.remove(alpha.links[0])
                    links.new(previous, fade.inputs[0])
                else:
                    fade.inputs[0].default_value = alpha.default_value
                links.new(fade.outputs[0], alpha)
                for frame, value in frames:
                    fade.inputs[1].default_value = value
                    fade.inputs[1].keyframe_insert(data_path="default_value", frame=frame)
                copies[original] = mat
            slot.material = copies[original]
        if phase == "today":
            key(obj, "hide_render", False, 1)
            key(obj, "hide_render", True, 72)
        else:
            key(obj, "hide_render", True, 1)
            key(obj, "hide_render", False, 28)
    return len(copies)


def transformation():
    evidence = json.loads((SCENES / "hero.json").read_text())
    after = imported("after")
    before = imported("before", reset=False)
    layers = {
        "today_materials": opacity(before, "today", [(1, 1), (32, 1), (70, 0), (96, 0)]),
        "plan_materials": opacity(after, "plan", [(1, 0), (28, 0), (70, 1), (96, 1)]),
    }
    assert min(layers.values()) > 0
    atmosphere(False)
    ground = Terrain(SCENES)
    ground.bind_actual_ground()
    light = material("Resident lights / illustrated allocation", (1, 0.58, 0.14), 0.4, 7)
    tailmat = material("Short luminous tails", (0.32, 0.71, 0.65), 0.5, 1.2)
    count = 0
    for j, route in enumerate(evidence["routes"]):
        origin, dest = route["origin"], route["destination"]
        for _ in range(route["tokens"]):
            dx, dy = RNG.uniform(-18, 18), RNG.uniform(-26, 26)
            x, y = origin["x"] + dx, origin["y"] + dy
            ex, ey = dest["x"] + dx * 0.6, dest["y"] + dy * 0.6
            start = 10 + j % 5 * 2 + RNG.randrange(9)
            end = start + RNG.randrange(26, 40)
            obj = orb("Resident light / weight recorded in hero.json", (x, y, ground.height(x, y) + 7), 3.7, light)
            key(obj, "scale", (0.02, 0.02, 0.02), 1)
            key(obj, "scale", (1, 1, 1), start)
            for k in range(9):
                u = k / 8
                px, py = x * (1 - u) + ex * u, y * (1 - u) + ey * u
                key(obj, "location", (px, py, ground.height(px, py) + 7 + math.sin(u * math.pi) * 9), round(start + (end - start) * u))
            key(obj, "scale", (1, 1, 1), end)
            key(obj, "scale", (0.35, 0.35, 0.35), 82)
            # Short tails communicate movement, not a proposed street network.
            tail = line("Illustrated movement tail", [(0, 0, 0), (-12, -5, 0)], tailmat, 0.6)
            tail.parent = obj
            count += 1
    c = camera((1370, -7880, 1070), (2220, -6460, 20), 43)
    key(c, "location", c.location.copy(), 1)
    key(c, "location", (1520, -7680, 870), 96)
    bloom()
    bpy.context.scene["trailer_source"] = json.dumps({"kind": "transformation", "hero": evidence, "layers": layers, "lights": count})


def river_mesh(animated=True):
    data = np.load(SCENES / "river-film.npz")
    vertices, faces = data["position"].copy(), data["index"]
    ground = vertices[:, 2].copy()
    dry = float(data["dry_below"])
    depth = np.maximum(0, data["offsets"] - dry)
    water = material("Actual toolkit RP500 depth on native terrain", (0.045, 0.16, 0.19), 0.14)
    p = water.node_tree.nodes.get("Principled BSDF")
    p.inputs["Metallic"].default_value = 0.25
    noise = water.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.7
    bump = water.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.14, 0.12
    water.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    water.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    obj = mesh("Toolkit RP500 surface / arrival illustrated", vertices.tolist(), faces.tolist(), water)
    for frame in range(1, 33) if animated else [32]:
        factor = (frame - 1) / 31 if animated else 1
        wet = (data["offsets"] > 0) & ((depth * factor > 0.02) | (frame == 32))
        heights = np.where(wet, ground + depth * factor, ground - dry)
        for vert, height in zip(obj.data.vertices, heights):
            vert.co.z = float(height)
            if animated:
                vert.keyframe_insert(data_path="co", frame=frame)
    assert np.max(abs(np.array([v.co.z for v in obj.data.vertices]) - (ground + data["offsets"] - dry))) < 0.011
    return obj


def river():
    imported("after")
    atmosphere(True)
    river_mesh()
    # Look across the low valley toward the actual higher receiving blocks.
    # Retained flooded buildings remain visible; source water heights are unchanged.
    c = camera((2850, -7000, 150), (2200, -6450, 25), 38)
    key(c, "location", c.location.copy(), 1)
    key(c, "location", c.location + Vector((10, 9, -1)), 32)
    bpy.context.scene["trailer_source"] = (SCENES / "river-film.json").read_text()


def context_shot(shot):
    imported("after")
    atmosphere(shot == "storm")
    t = Terrain(SCENES)
    t.bind_actual_ground()
    c = (
        camera((2100, -7150, 700), (2450, -6350, 65), 40)
        if shot == "aftermath"
        else camera((1785, -6545, max(t.height(1785, -6545) + 9, 16)), (1840, -6430, 8), 34)
    )
    key(c, "location", c.location.copy(), 1)
    key(c, "location", c.location + Vector((10, 9, -1)), 32)
    if shot == "aftermath":
        river_mesh(animated=False)
    else:
        rain = material("Illustrative rain", (0.45, 0.60, 0.71), 0.3, 0.12)
        for _ in range(200):
            x, y = RNG.uniform(1670, 1900), RNG.uniform(-6600, -6380)
            obj = line("Illustrative weather", [(0, 0, 0), (0.7, 0, 2.3)], rain, 0.018)
            z = t.height(x, y) + RNG.uniform(4, 35)
            key(obj, "location", (x, y, z + 8), 1)
            key(obj, "location", (x + 15, y, z - 12), 24)
    bpy.context.scene["trailer_source"] = json.dumps({"kind": shot, "actual_city_crop": json.loads((SCENES / "after-wide.json").read_text()), "water": json.loads((SCENES / "river-film.json").read_text()) if shot == "aftermath" else None})


def ribbons(name, segments, width, mat):
    vertices, faces = [], []
    for a, b in segments:
        a, b = np.array(a, float), np.array(b, float)
        a[2] = b[2] = 110
        delta = b - a
        length = float(np.hypot(delta[0], delta[1]))
        if length < 0.1:
            continue
        n = np.array([-delta[1], delta[0], 0]) / length * width
        i = len(vertices)
        vertices.extend([a - n, a + n, b + n, b - n])
        faces.append((i, i + 1, i + 2, i + 3))
    return mesh(name, np.array(vertices).tolist(), faces, mat)


def stress():
    evidence = json.loads((SCENES / "stress.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world(night=True, sky=False)
    bg = bpy.context.scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.004, 0.01, 0.014, 1)
    bg.inputs["Strength"].default_value = 0.4
    points = np.array(evidence["population_cells"])
    # One unified population-light mesh; dot size is visual, not one dot per person.
    vertices, faces = [], []
    for x, y, pop in points:
        radius = 17 + min(20, math.sqrt(pop))
        i = len(vertices)
        vertices.extend([(x - radius, y, 20), (x, y - radius, 20), (x + radius, y, 20), (x, y + radius, 20)])
        faces.append((i, i + 1, i + 2, i + 3))
    mesh("Planned population cell lights / not household counts", vertices, faces, material("Seattle stays lit", (0.05, 0.32, 0.28), 0.5, 1.3))
    colours = {
        "flood_river": (0.06, 0.40, 0.66), "flood_coast": (0.05, 0.65, 0.63),
        "liquefaction": (0.9, 0.52, 0.16), "landslide": (0.65, 0.29, 0.1), "wildfire": (1, 0.15, 0.025),
    }
    for i, (name, raw) in enumerate(evidence["boundaries"].items()):
        mat = material("Source-zone outline / " + name, colours[name], 0.4, 1.4)
        obj = ribbons(name, np.array(raw).reshape(-1, 2, 3), 23, mat)
        key(obj, "hide_render", True, 1)
        key(obj, "hide_render", False, 4 + i * 5)
    all_points = np.vstack([points[:, :2]] + [np.array(raw).reshape(-1, 3)[:, :2] for raw in evidence["boundaries"].values()])
    lo, hi = all_points.min(axis=0), all_points.max(axis=0)
    cx, cy = (lo + hi) / 2
    c = camera((cx, cy - 100, 40000), (cx, cy, 0), 38)
    c.data.type = "ORTHO"
    # Reserve picture space for the delivery caption strip at every dolly key.
    scale = max(float(hi[0] - lo[0]), float((hi[1] - lo[1]) * 16 / 9)) * 1.25
    key(c.data, "ortho_scale", scale * 0.95, 1)
    key(c.data, "ortho_scale", scale, 40)
    bloom()
    bpy.context.scene["trailer_source"] = json.dumps({"kind": "stress", "source": str(SCENES / "stress.json"), "boundary_note": evidence["boundary_note"], "interpretation": evidence["interpretation"], "zone_names": list(evidence["boundaries"])})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shot", choices=["transformation", "river", "stress", "storm", "aftermath"], required=True)
    p.add_argument("--frame", type=int)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-frames")
    args = p.parse_args()
    if args.shot in ["storm", "aftermath"]:
        context_shot(args.shot)
    else:
        {"transformation": transformation, "river": river, "stress": stress}[args.shot]()
    scene = setup(args.width, args.samples)
    scene.view_settings.exposure = 0.7 if args.shot in ["river", "storm"] else 0.2
    total = {"transformation": 96, "river": 32, "stress": 40, "storm": 24, "aftermath": 32}[args.shot]
    out = args.out / args.shot
    out.mkdir(parents=True, exist_ok=True)
    timings = []
    for frame in [args.frame] if args.frame else range(1, total + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(out / f"{frame:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": frame, "seconds": round(time.monotonic() - started, 4)})
        (out / "timings.json").write_text(json.dumps({
            "shot": args.shot, "fps": FPS, "width": args.width, "samples": args.samples,
            "frames": timings, "source": json.loads(scene["trailer_source"]),
        }, indent=2) + "\n")


if __name__ == "__main__":
    main()
