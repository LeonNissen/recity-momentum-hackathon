"""Matched-camera hazard views using untouched current-model triangles and paired arrays."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "film"))
from rough_scene import camera, material, mesh, setup, world  # noqa: E402


def phase(obj):
    while obj.parent:
        obj = obj.parent
    return obj.get("phase", "shared")


def ground_tree():
    vertices, faces = [], []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render or not obj.name.startswith(("Ground", "Plan ground")):
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    if not faces:
        raise ValueError("Actual city ground required")
    return BVHTree.FromPolygons(vertices, faces)


def water_surface(data, index, side, water):
    suffix = "_plan" if side == "plan" else ""
    # Interpolate saved physical surfaces only. NaN remains dry; the event clock
    # is shared by the two views and never phase-shifted to exaggerate benefits.
    low, high = int(index), min(int(index) + 1, len(data["minutes"]) - 1)
    t = index - low
    z0, z1 = data["surface_m" + suffix][[low, high]]
    z = np.where(np.isfinite(z0) & np.isfinite(z1), z0 * (1 - t) + z1 * t,
                 np.where(t < .5, z0, z1))
    corners = data["corners_xy"]
    rows, cols = np.nonzero(np.isfinite(z) & data["crop_mask"])
    # Shared corner interpolation removes artificial vertical seams between
    # adjacent source cells. Wet extent is still the original coarse raster.
    total = np.zeros(corners.shape[:2])
    count = np.zeros(corners.shape[:2])
    valid = np.isfinite(z)
    for dr, dc in [(0, 0), (0, 1), (1, 1), (1, 0)]:
        total[dr:dr + z.shape[0], dc:dc + z.shape[1]] += np.nan_to_num(z)
        count[dr:dr + z.shape[0], dc:dc + z.shape[1]] += valid
    height = total / np.maximum(count, 1)
    vertices = np.concatenate([corners, height[..., None]], axis=2).reshape(-1, 3).tolist()
    faces = []
    width = corners.shape[1]
    for row, col in zip(rows, cols):
        i = row * width + col
        # North-first rows run toward -Y. Counter-clockwise top faces are
        # essential for optical Solidify to extend DOWN, never over the roofs.
        faces.append((i, i + width, i + 1 + width, i + 1))
    return mesh("Physical water / source-grid surfaces", vertices, faces, water)


def fire_surface(data, index, side, bvh, materials):
    suffix = "_plan" if side == "plan" else ""
    state = data["state" + suffix][min(round(index), len(data["minutes"]) - 1)]
    burnt, flame = materials
    vertices, faces, fvertices, ffaces = [], [], [], []
    for row, col in zip(*np.nonzero((state >= 2) & data["crop_mask"])):
        xy = data["centres_xy"][row, col]
        hit, _, _, _ = bvh.ray_cast(Vector((*xy, 1000)), Vector((0, 0, -1)), 2000)
        if hit is None:
            continue
        z = hit.z + .35
        i = len(vertices)
        vertices.extend((*data["corners_xy"][r, c], z) for r, c in
                        [(row, col), (row, col + 1), (row + 1, col + 1), (row + 1, col)])
        faces.append((i, i + 1, i + 2, i + 3))
        if state[row, col] == 2:
            # Sourced active vegetation cells, stylised flame glyphs within them;
            # no structural ignition, lost building or burnt-tree claim.
            rng = np.random.default_rng(row * 1000 + col)
            for _ in range(9):
                x, y = xy + rng.uniform([-26, -39], [26, 39])
                hit, _, _, _ = bvh.ray_cast(Vector((x, y, 1000)), Vector((0, 0, -1)), 2000)
                if hit is None:
                    continue
                base = hit.z
                height = rng.uniform(12, 24) * (1 + .15 * math.sin(index * 4 + x))
                i = len(fvertices)
                for level, radius in [(0, 2.8), (.3, 4.2), (.65, 2), (1, .04)]:
                    for angle in np.arange(8) * math.pi / 4:
                        bend = level ** 2 * 7
                        fvertices.append((x - bend + radius * math.cos(angle), y + radius * math.sin(angle), base + height * level))
                for ring in range(3):
                    for k in range(8):
                        ffaces.append((i + ring * 8 + k, i + ring * 8 + (k + 1) % 8,
                                       i + (ring + 1) * 8 + (k + 1) % 8, i + (ring + 1) * 8 + k))
    return [mesh("Consumed vegetation cells", vertices, faces, burnt),
            mesh("Active vegetation cells / flame glyphs", fvertices, ffaces, flame)]


def slide_ground(data, bvh):
    """Drape source thickness/scarp on the actual exported model's ground.

    The solver DSM and the display terrain have different interpolation. Keep
    the original visible surface continuous rather than inserting a floating
    rectangular DSM plate. Horizontal flow and all thicknesses remain sourced.
    """
    xy = data["centres_xy"]
    ground = data["elevation_m"].copy()
    for row, col in np.ndindex(ground.shape):
        hit, _, _, _ = bvh.ray_cast(Vector((*xy[row, col], 1000)), Vector((0, 0, -1)), 2000)
        if hit is not None:
            ground[row, col] = hit.z
    data["render_bed_m"] = ground - data["release_m"]
    inverse = np.linalg.inv(np.stack([xy[0, 1] - xy[0, 0], xy[1, 0] - xy[0, 0]], axis=1))
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.name.startswith(("Ground", "Plan ground")):
            continue
        world_inverse = obj.matrix_world.inverted()
        for vertex in obj.data.vertices:
            p = obj.matrix_world @ vertex.co
            c, r = inverse @ (np.asarray(p[:2]) - xy[0, 0])
            if not (0 <= r < xy.shape[0] - 1 and 0 <= c < xy.shape[1] - 1):
                continue
            row, col = int(r), int(c)
            u, v = c - col, r - row
            release = data["release_m"][row:row + 2, col:col + 2]
            p.z -= float(release[0, 0] * (1 - u) * (1 - v) + release[0, 1] * u * (1 - v)
                         + release[1, 0] * (1 - u) * v + release[1, 1] * u * v)
            vertex.co = world_inverse @ p


def slide_surface(data, index, soil):
    low, high = int(index), min(int(index) + 1, len(data["seconds"]) - 1)
    t = index - low
    thickness = data["thickness_m"][low] * (1 - t) + data["thickness_m"][high] * t
    vertices = np.concatenate([data["centres_xy"], (data["render_bed_m"] + thickness + .20)[..., None]], axis=2)
    rows, cols = thickness.shape
    faces = [(r * cols + c, r * cols + c + 1, (r + 1) * cols + c + 1, (r + 1) * cols + c)
             for r in range(rows - 1) for c in range(cols - 1)
             if thickness[r:r + 2, c:c + 2].max() >= .04]
    obj = mesh("Moving soil / physical runout", vertices.reshape(-1, 3).tolist(), faces, soil)
    color = obj.data.color_attributes.new(name="Source thickness coverage", type="FLOAT_COLOR", domain="POINT")
    rgba = np.ones((*thickness.shape, 4), dtype=np.float32)
    rgba[..., 3] = np.clip(thickness / .3, 0, 1)
    color.data.foreach_set("color", rgba.ravel())
    return obj


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--hazard", choices=["river", "coast", "wildfire", "landslide"], required=True)
    p.add_argument("--side", choices=["today", "plan"], required=True)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--fps", type=int, default=12)
    p.add_argument("--frames", type=int, default=72)
    p.add_argument("--still", type=int)
    p.add_argument("--version", default="scout")
    args = p.parse_args()
    if args.version != "scout" and not args.version.startswith("scout-"):
        p.error("Internal render requires a scout/scout-<name> output label")
    config = json.loads((args.out / "shots.json").read_text())[args.hazard]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for file in [f"{args.hazard}-city.glb", f"{args.hazard}-today.glb"]:
        bpy.ops.import_scene.gltf(filepath=str(args.out / "crops" / file), merge_vertices=False)
    for obj in list(bpy.context.scene.objects):
        obj.hide_render = phase(obj) == ("plan" if args.side == "today" else "today")
    world(storm=args.hazard != "wildfire")
    s = setup(args.width, args.samples)
    s.render.resolution_y = args.width * 1080 // 960
    s.render.threads = 2
    s.render.fps = args.fps
    s.view_settings.exposure = .8 if args.hazard != "wildfire" else 0
    cam = camera(config["eye"], config["target"], config["lens"])
    cam.data.sensor_fit = "HORIZONTAL"
    bvh = ground_tree()
    data = dict(np.load(args.out / "grids" / f"{args.hazard}.npz"))
    if args.hazard == "landslide":
        slide_ground(data, bvh)
    soil = material("Moving wet earth", (.24, .13, .055), .75)
    coverage = soil.node_tree.nodes.new("ShaderNodeVertexColor")
    coverage.layer_name = "Source thickness coverage"
    soil.node_tree.links.new(coverage.outputs["Alpha"], soil.node_tree.nodes.get("Principled BSDF").inputs["Alpha"])
    water = material("Storm water", (.025, .16, .19), .21)
    water.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = .32
    noise = water.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = .5
    bump = water.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .25
    bump.inputs["Distance"].default_value = .16
    water.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    water.node_tree.links.new(bump.outputs["Normal"], water.node_tree.nodes.get("Principled BSDF").inputs["Normal"])
    burnt = material("Consumed vegetation grid", (.055, .035, .025), .95)
    burnt.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .25
    flame = material("Active vegetation orange", (1, .065, .002), emission=1)
    flame_noise = flame.node_tree.nodes.new("ShaderNodeTexNoise")
    flame_noise.noise_dimensions = "4D"
    flame_noise.inputs["Scale"].default_value = .25
    flame_noise.inputs["Detail"].default_value = 3
    flame_coords = flame.node_tree.nodes.new("ShaderNodeTexCoord")
    flame.node_tree.links.new(flame_coords.outputs["Object"], flame_noise.inputs["Vector"])
    flame.node_tree.links.new(flame_noise.outputs["Fac"], flame.node_tree.nodes.get("Principled BSDF").inputs["Alpha"])
    folder = args.out / args.version / args.hazard / args.side
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.json").write_text(json.dumps(vars(args), default=str, indent=2) + "\n")
    timings = []
    dynamic = []
    frame_ids = [args.still] if args.still is not None else range(args.frames)
    for f in frame_ids:
        for obj in dynamic:
            bpy.data.meshes.remove(obj.data, do_unlink=True)
        start = time.monotonic()
        progress = f / max(1, args.frames - 1)
        index = config["start_index"] + progress * (config["end_index"] - config["start_index"])
        flame_noise.inputs["W"].default_value = index * .8
        if args.hazard == "landslide":
            dynamic = [slide_surface(data, index, soil)]
        elif args.hazard == "wildfire":
            dynamic = fire_surface(data, index, args.side, bvh, [burnt, flame])
        else:
            dynamic = [water_surface(data, index, args.side, water)]
        # Subtle identical dolly in both halves; saved camera coordinates are
        # shared, and the side never participates in the camera calculation.
        cam.location = Vector(config["eye"]).lerp(Vector(config["target"]), progress * .045)
        cam.rotation_euler = (Vector(config["target"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = str(folder / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": f, "source_index": index, "source_minute": float(np.interp(index, np.arange(len(data["minutes"])), data["minutes"])),
                        "seconds": time.monotonic() - start})
        (folder / "timings.json").write_text(json.dumps(timings, indent=2) + "\n")


if __name__ == "__main__":
    main()
