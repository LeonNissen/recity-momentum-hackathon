"""Geographic replacements: original Seattle wetland geometry and a real emptied bluff.

Water arrival and soil failure are illustrations. The model geometry, terrain,
retained footprint outlines and sampled tree positions come from the actual export.
"""

import argparse
import json
import random
import time
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from rough_scene import camera, clouds, fog, key, line, material, mesh, orb, setup, world

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
ASSETS = PRIMARY / "runs/film/assets"
INPUT = PRIMARY / "runs/model3d/seattle-2080/input"
SCENES = PRIMARY / "runs/film/v3-scenes"
FPS = 8
RNG = random.Random(131)
BLUFF = (-1837.549, -6505.075)
WETLAND = (1812.398, -6474.187)


class Terrain:
    def __init__(self, input_dir=INPUT):
        self.data = dict(np.load(input_dir / "terrain.npz"))
        self.xy = self.data["xy"]
        self.origin = self.xy[0, 0].astype(float)
        self.matrix = np.stack([self.xy[0, 1] - self.xy[0, 0], self.xy[1, 0] - self.xy[0, 0]], axis=1)
        self.inverse = np.linalg.inv(self.matrix)
        self.actual_ground = None

    def bind_actual_ground(self):
        """Sample the export's triangular ground, preserving its original diagonals."""
        vertices, faces = [], []
        for obj in bpy.context.scene.objects:
            if obj.type != "MESH" or not root_name(obj).startswith(("Ground", "Plan ground")):
                continue
            offset = len(vertices)
            vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
        assert faces, "Actual ground is required for the slope replacement"
        self.actual_ground = BVHTree.FromPolygons(vertices, faces)

    def height(self, x, y):
        if self.actual_ground:
            hit, _, _, _ = self.actual_ground.ray_cast(Vector((x, y, 1000)), Vector((0, 0, -1)), 2000)
            if hit is not None:
                return float(hit.z)
        col, row = self.inverse @ (np.array([x, y]) - self.origin)
        c, r = int(np.clip(col, 0, self.xy.shape[1] - 2)), int(np.clip(row, 0, self.xy.shape[0] - 2))
        u, v = col - c, row - r
        z = self.data["z"]
        return float(
            z[r, c] * (1 - u) * (1 - v)
            + z[r, c + 1] * u * (1 - v)
            + z[r + 1, c] * (1 - u) * v
            + z[r + 1, c + 1] * u * v
        )


def source_scene(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = SCENES / (name + ".glb")
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    bpy.context.scene["film_actual_model"] = path.with_suffix(".json").read_text()
    for o in bpy.context.scene.objects:
        o["actual_model_geometry"] = True


def root_name(obj):
    while obj.parent:
        obj = obj.parent
    return obj.name


def texture_material(name, kind, rough=0.85):
    m = material(name, (0.16, 0.10, 0.045), rough)
    n, links = m.node_tree.nodes, m.node_tree.links
    p = n.get("Principled BSDF")
    coords = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeVectorMath")
    mapping.operation = "SCALE"
    mapping.inputs[3].default_value = 0.3
    links.new(coords.outputs["Object"], mapping.inputs[0])
    for channel, socket in [("diff", "Base Color"), ("rough", "Roughness")]:
        path = ASSETS / f"{kind}_{channel}_1k.jpg"
        tex = n.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path), check_existing=True)
        tex.projection = "BOX"
        tex.projection_blend = 0.2
        if channel != "diff":
            tex.image.colorspace_settings.name = "Non-Color"
        links.new(mapping.outputs[0], tex.inputs["Vector"])
        if channel == "diff" and kind == "forest_floor":
            tint = n.new("ShaderNodeMixRGB")
            tint.blend_type = "MULTIPLY"
            tint.inputs[0].default_value = 0.72
            tint.inputs[2].default_value = (0.28, 0.62, 0.25, 1)
            links.new(tex.outputs["Color"], tint.inputs[1])
            links.new(tint.outputs["Color"], p.inputs[socket])
        else:
            links.new(tex.outputs["Color"], p.inputs[socket])
    # Real scanned soil relief supplies small detail without changing terrain elevations.
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(ASSETS / f"{kind}_nor_gl_1k.jpg"), check_existing=True)
    tex.image.colorspace_settings.name = "Non-Color"
    tex.projection = "BOX"
    tex.projection_blend = 0.2
    normal = n.new("ShaderNodeNormalMap")
    normal.inputs["Strength"].default_value = 0.45
    links.new(mapping.outputs[0], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], normal.inputs["Color"])
    links.new(normal.outputs["Normal"], p.inputs["Normal"])
    return m


def tree_template():
    path = ASSETS / "pine_tree_01_1k.blend"
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        assert "pine_tree_01_a_LOD2" in source.objects
        target.objects = ["pine_tree_01_a_LOD2"]
    template = target.objects[0]
    for image in bpy.data.images:
        if image.source == "FILE" and image.filepath:
            local = ASSETS / Path(image.filepath).name
            if local.exists():
                image.filepath = str(local)
                image.reload()
    return template


def add_tree(template, pos, height=15, rotation=0):
    o = template.copy()
    o.data = template.data
    bpy.context.collection.objects.link(o)
    o.location = pos
    o.scale = (height / 20.40,) * 3
    o.rotation_euler = (0, 0, rotation)
    return o


def atmosphere(storm):
    world(storm=storm)
    if storm:
        # Volumes are in real model coordinates and metres, not a floating stage set.
        clouds()
        cloud = bpy.data.objects["Approaching storm front"]
        cloud.animation_data_clear()
        cloud.scale = (1700, 1200, 70)
        cloud.data.materials[0].node_tree.nodes.get("Color Ramp").color_ramp.elements[1].color = (
            0.007,
            0.007,
            0.007,
            1,
        )
        for f, offset in [(1, -150), (48, 80)]:
            key(cloud, "location", (WETLAND[0] + offset, WETLAND[1] + 300, 150), f)
        mist = fog(0.0008)
        mist.location = (WETLAND[0], WETLAND[1], 35)
        mist.scale = (1800, 1500, 130)
    else:
        w = bpy.context.scene.world
        n, links = w.node_tree.nodes, w.node_tree.links
        tex = n.new("ShaderNodeTexEnvironment")
        tex.image = bpy.data.images.load(str(ASSETS / "bryanston_park_sunrise_1k.hdr"), check_existing=True)
        links.new(tex.outputs["Color"], n.get("Background").inputs["Color"])
        n.get("Background").inputs["Strength"].default_value = 0.45


def wetland(shot, t):
    source_scene("wetland")
    atmosphere(shot != "aftermath")
    # The whole original neighbourhood stays: no substitute houses, roads or terraces.
    c = camera((1785, -6545, max(t.height(1785, -6545) + 9, 16)), (1840, -6430, 8), 34)
    a = c.location.copy()
    b = a + Vector((16, 13, -2))
    key(c, "location", a, 1)
    key(c, "location", b, 48)
    rain = material("Rain", (0.45, 0.60, 0.71), 0.3, 0.12)
    if shot != "aftermath":
        for _ in range(200):
            x, y = RNG.uniform(1670, 1900), RNG.uniform(-6600, -6380)
            o = line("Weather illustration", [(0, 0, 0), (0.7, 0, 2.3)], rain, 0.018)
            z = t.height(x, y) + RNG.uniform(4, 35)
            key(o, "location", (x, y, z + 8), 1)
            key(o, "location", (x + 15, y, z - 12), 48)
    wave = np.load(INPUT / "flood_wave.npz")
    r0, r1, c0, c1 = wave["window"]
    xy = t.xy[r0:r1, c0:c1]
    ground = t.data["z"][r0:r1, c0:c1]
    depth = wave["depth_cm"].astype(float) / 100
    mask = (abs(xy[:, :, 0] - WETLAND[0]) < 430) & (abs(xy[:, :, 1] - WETLAND[1]) < 420)
    rr, cc = np.where(mask)
    rs = slice(rr.min(), rr.max() + 1)
    cs = slice(cc.min(), cc.max() + 1)
    points = xy[rs, cs]
    z = ground[rs, cs]
    d = depth[:, rs, cs]
    rows, cols = z.shape
    vertices = np.dstack([points, z]).reshape(-1, 3)
    faces = []
    for row in range(rows - 1):
        for col in range(cols - 1):
            if d[-1, row : row + 2, col : col + 2].max() > 0.03:
                k = row * cols + col
                faces.append((k, k + 1, k + cols + 1, k + cols))
    m = material("Actual river-wave water", (0.035, 0.16, 0.19), 0.11)
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Metallic"].default_value = 0.28
    noise = m.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.65
    bump = m.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.13
    m.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    m.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    water = mesh("River-wave depth on actual terrain", vertices.tolist(), faces, m)
    frames = 48 if shot in ["storm", "aftermath"] else 32
    for f in range(1, frames + 1):
        index = 60 if shot == "aftermath" else 0 if shot == "storm" else round((f - 1) / (frames - 1) * 60)
        heights = z + d[index] + 0.025
        heights = np.where(d[index] > 0.02, heights, z - 0.2)
        for vert, h in zip(water.data.vertices, heights.ravel()):
            vert.co.z = float(h)
            vert.keyframe_insert(data_path="co", frame=f)
    bpy.context.scene["film_water_source"] = json.dumps(
        {
            "depth": str(INPUT / "flood_wave.npz"),
            "actual_wetland_cell": "r206c157",
            "centre": WETLAND,
            "timing": "Compressed #i111 assumed arrival, not a hydrodynamic re-simulation",
            "return_period": 100,
            "depth_fields": 61,
        }
    )


def remove_inside(obj, centre, rx, ry, intersecting=False, intact_until=None):
    data = bmesh.new()
    data.from_mesh(obj.data)
    faces = []
    for face in data.faces:
        points = [obj.matrix_world @ v.co for v in face.verts]
        p = obj.matrix_world @ face.calc_center_median()
        nearest_x = max(min(v.x for v in points), min(centre[0], max(v.x for v in points)))
        nearest_y = max(min(v.y for v in points), min(centre[1], max(v.y for v in points)))
        intersects = ((nearest_x - centre[0]) / rx) ** 2 + ((nearest_y - centre[1]) / ry) ** 2 < 1
        if intersects if intersecting else ((p.x - centre[0]) / rx) ** 2 + ((p.y - centre[1]) / ry) ** 2 < 1:
            faces.append(face)
    if intact_until is not None and faces:
        # Keep the exact exported surface until the authored failure begins.
        # Its original triangles close the seam before the moving pieces appear.
        data.faces.index_update()
        keep = {face.index for face in faces}
        cap = data.copy()
        cap.faces.index_update()
        bmesh.ops.delete(cap, geom=[face for face in cap.faces if face.index not in keep], context="FACES")
        cap_mesh = bpy.data.meshes.new("Intact exported slope surface")
        cap.to_mesh(cap_mesh)
        cap.free()
        cap_mesh.color_attributes.active_color_index = obj.data.color_attributes.active_color_index
        cap_mesh.color_attributes.render_color_index = obj.data.color_attributes.render_color_index
        for mat in obj.data.materials:
            cap_mesh.materials.append(mat)
        intact = obj.copy()
        intact.data = cap_mesh
        intact.name = "Actual ground before illustrative failure"
        bpy.context.collection.objects.link(intact)
        key(intact, "hide_render", False, 1)
        key(intact, "hide_render", True, intact_until)
    bmesh.ops.delete(data, geom=faces, context="FACES")
    data.to_mesh(obj.data)
    data.free()
    obj.data.update()


def landslide(t):
    source_scene("slope")
    t.bind_actual_ground()
    world(storm=True)
    x0, y0 = BLUFF
    # Real mapped grade and elevations; a fixed earth mass remains beneath the failure.
    topmat = texture_material("Scanned forest floor", "forest_floor")
    soil = texture_material("Exposed earth cross-section", "brown_mud_03")
    rx, ry = 85, 110
    for o in list(bpy.context.scene.objects):
        if o.type != "MESH":
            continue
        name = root_name(o)
        if name.startswith(("Ground", "Plan ground")):
            remove_inside(o, BLUFF, rx, ry, intersecting=True, intact_until=14)
        elif name.startswith(("Planting", "Existing canopy")):
            remove_inside(o, BLUFF, 220, 240)
    # A continuous solid soil volume follows sampled terrain, extending 18 m down.
    ncols, nrows = 25, 29
    surface = [
        (x, y, t.height(x, y) - 1.8)
        for y in np.linspace(y0 - 150, y0 + 150, nrows)
        for x in np.linspace(x0 - 135, x0 + 135, ncols)
    ]
    count = len(surface)
    vertices = surface + [(x, y, z - 18) for x, y, z in surface]
    faces = []
    intact = []
    for row in range(nrows - 1):
        for col in range(ncols - 1):
            i = row * ncols + col
            q = (i, i + 1, i + ncols + 1, i + ncols)
            faces.append(q)
            faces.append(tuple(j + count for j in reversed(q)))
            x, y, _ = np.mean([surface[j] for j in q], axis=0)
            if ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2 > 1.03:
                intact.append(q)
    perimeter = (
        list(range(ncols))
        + [r * ncols + ncols - 1 for r in range(1, nrows)]
        + list(range(count - 2, count - ncols - 1, -1))
        + [r * ncols for r in range(nrows - 2, 0, -1)]
    )
    faces += [(j, i, i + count, j + count) for i, j in zip(perimeter, perimeter[1:] + perimeter[:1])]
    solid = mesh("Solid remaining earth beneath slope", vertices, faces, soil)
    check = bmesh.new()
    check.from_mesh(solid.data)
    assert all(edge.is_manifold for edge in check.edges), "Earth must be a closed volume, not a hollow surface"
    bpy.context.scene["film_earth_volume_check"] = json.dumps(
        {
            "manifold_edges": len(check.edges),
            "boundary_edges": sum(e.is_boundary for e in check.edges),
            "illustrative_volume_m3": round(abs(check.calc_volume()), 2),
            "depth_m": 18,
        }
    )
    check.free()
    pieces = []
    # Shared irregular corners preserve the measured surface before movement.
    grid = {}
    for a in range(15):
        for b in range(18):
            x = x0 - 84 + a * 12 + RNG.uniform(-2.5, 2.5)
            y = y0 - 102 + b * 12 + RNG.uniform(-2.5, 2.5)
            grid[a, b] = (x, y, t.height(x, y))
    for a in range(14):
        for b in range(17):
            top = [grid[a, b], grid[a + 1, b], grid[a + 1, b + 1], grid[a, b + 1]]
            x, y, z = np.mean(top, axis=0)
            if ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2 > 0.96:
                continue
            local = [(u - x, v - y, w - z) for u, v, w in top]
            o = mesh(
                "Measured ground fracture",
                local + [(u, v, w - 1.7) for u, v, w in local],
                [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                topmat,
            )
            o.data.materials.append(soil)
            key(o, "hide_render", True, 1)
            key(o, "hide_render", False, 14)
            for p in list(o.data.polygons)[1:]:
                p.material_index = 1
            f = 14 + RNG.randrange(8)
            key(o, "location", (x, y, z), f)
            # Actual local downhill is eastwards toward the Duwamish valley.
            endx = x + RNG.uniform(24, 52)
            endy = y + RNG.uniform(-10, 10)
            key(o, "location", (endx, endy, t.height(endx, endy) + RNG.uniform(0.5, 2)), 64)
            key(o, "rotation_euler", (0, 0, 0), f)
            key(o, "rotation_euler", (RNG.uniform(-0.5, 0.5), RNG.uniform(0.2, 0.9), RNG.uniform(-0.4, 0.4)), 64)
            pieces.append((o, (x, y, z), f))
    # Downloaded high-detail pine instances use sampled existing forest positions.
    template = tree_template()
    trees = np.load(INPUT / "trees.npz")
    xyz = trees["xyz"]
    planned = np.load(INPUT / "redesign.npz")
    points = np.vstack([xyz, planned["tree_xyz"]])
    heights = np.r_[trees["height"], planned["tree_height"]]
    rotations = np.r_[trees["rot"], planned["tree_rot"]]
    tree_ids = np.where((abs(points[:, 0] - x0) < 210) & (abs(points[:, 1] - y0) < 235))[0]
    tree_ids = tree_ids[:: max(1, len(tree_ids) // 150)][:150]
    for i in tree_ids:
        x, y, z = map(float, points[i])
        height = min(21, max(11, float(heights[i])))
        o = add_tree(template, (x, y, t.height(x, y)), height, float(rotations[i]))
        if ((x - x0) / rx) ** 2 + ((y - y0) / ry) ** 2 < 0.8:
            f = 17 + RNG.randrange(8)
            key(o, "location", o.location.copy(), f)
            key(o, "location", (x + 45, y + RNG.uniform(-8, 8), t.height(x + 45, y) + 4), 64)
            key(o, "rotation_euler", o.rotation_euler.copy(), f)
            key(o, "rotation_euler", (RNG.uniform(-0.4, 0.4), RNG.uniform(0.8, 1.6), o.rotation_euler.z), 64)
    # Historical houses genuinely removed in this geographic patch.
    buildings = np.load(INPUT / "buildings.npz")
    st = buildings["start"]
    xy = buildings["xy"]
    centres = np.add.reduceat(xy.astype(float), st[:-1], axis=0) / np.diff(st)[:, None]
    removed = np.load(INPUT / "redesign.npz")["building_removed"]
    ids = np.where(removed & (abs(centres[:, 0] - x0) < 75) & (abs(centres[:, 1] - y0) < 100))[0]
    ghost = material("Historical house outline", (0.64, 0.86, 0.9), 0.5, 2)
    for i in ids[:: max(1, len(ids) // 5)][:5]:
        root = bpy.data.objects.new("Today house ghost", None)
        bpy.context.collection.objects.link(root)
        ring = xy[st[i] : st[i + 1]]
        z = float(buildings["base"][i])
        height = float(buildings["height"][i])
        cx, cy = map(float, centres[i])
        root.location = (cx, cy, z)
        for h in [z, z + height]:
            o = line(
                "Sourced house footprint",
                [(float(x) - cx, float(y) - cy, h - z) for x, y in ring]
                + [(float(ring[0, 0]) - cx, float(ring[0, 1]) - cy, h - z)],
                ghost,
                0.18,
            )
            o.parent = root
        for x, y in ring[:: max(1, len(ring) // 6)]:
            o = line(
                "House ghost corner",
                [(float(x) - cx, float(y) - cy, 0), (float(x) - cx, float(y) - cy, height)],
                ghost,
                0.18,
            )
            o.parent = root
        key(root, "scale", (1, 1, 1), 1)
        key(root, "scale", (1, 1, 1), 12)
        key(root, "scale", (0.001, 0.001, 0.001), 25)
    for _ in range(60):
        x = x0 + RNG.uniform(-50, 50)
        y = y0 + RNG.uniform(-80, 80)
        z = t.height(x, y)
        o = orb("Flying earth debris", (x, y, z), RNG.uniform(0.3, 1.1), soil)
        f = RNG.randint(20, 30)
        key(o, "location", (x, y, z), f)
        key(o, "location", (x + 20, y, z + RNG.uniform(5, 12)), f + 9)
        key(o, "location", (x + 55, y + RNG.uniform(-12, 12), t.height(x + 55, y) + 1), 64)
    dustmat = bpy.data.materials.new("Illustrative soil dust")
    dustmat.use_nodes = True
    nodes, links = dustmat.node_tree.nodes, dustmat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    noise = nodes.new("ShaderNodeTexNoise")
    amount = nodes.new("ShaderNodeMath")
    noise.inputs["Scale"].default_value = 2
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = 0.016
    volume.inputs["Color"].default_value = (0.24, 0.17, 0.10, 1)
    links.new(noise.outputs["Fac"], amount.inputs[0])
    links.new(amount.outputs[0], volume.inputs["Density"])
    links.new(volume.outputs["Volume"], output.inputs["Volume"])
    for i in range(5):
        x, y = x0 + RNG.uniform(20, 70), y0 + RNG.uniform(-75, 75)
        z = t.height(x, y) + 7
        o = orb("Authored earth dust", (x, y, z), 1, dustmat)
        key(o, "scale", (0.01, 0.01, 0.01), 18 + i * 2)
        key(o, "scale", (26, 21, 12), 48)
        key(o, "scale", (35, 27, 16), 64)
    c = camera((x0 + 210, y0 - 210, t.height(x0 + 210, y0 - 210) + 38), (x0, y0, t.height(x0, y0) - 3), 42)
    fill = bpy.data.lights.new("Broad storm bounce", "AREA")
    fill.energy = 250000
    fill.shape = "DISK"
    fill.size = 250
    fill.color = (1, 0.9, 0.75)
    light = bpy.data.objects.new(fill.name, fill)
    bpy.context.collection.objects.link(light)
    light.location = (x0 + 220, y0 - 200, 170)
    light.rotation_euler = (Vector((x0, y0, 70)) - light.location).to_track_quat("-Z", "Y").to_euler()
    key(c, "location", c.location.copy(), 1)
    key(c, "location", c.location + Vector((-18, 15, 0)), 64)
    bpy.context.scene["film_slope_source"] = json.dumps(
        {
            "cell": "r206c103",
            "centre": BLUFF,
            "terrain": str(INPUT / "terrain.npz"),
            "ground": "Original GLO-30 sampled surface, no invented mountain",
            "close_surface_sampling": "Actual exported ground triangles, with grid fallback outside the crop",
            "solid_earth_depth_m": 18,
            "failure": "Authored failure of top1.7m, underlying volume remains; not a slide solver",
            "historical_footprint_array_indices": [int(i) for i in ids],
            "forest_tree_samples": len(tree_ids),
        }
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shot", choices=["park", "storm", "aftermath", "landslide"], required=True)
    p.add_argument("--frame", type=int)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v3-frames")
    args = p.parse_args()
    t = Terrain()
    landslide(t) if args.shot == "landslide" else wetland(args.shot, t)
    s = setup(args.width, args.samples)
    s.render.fps = FPS
    s.view_settings.exposure = 0.4 if args.shot == "landslide" else 0.7 if args.shot != "aftermath" else 0
    total = {"park": 32, "storm": 48, "aftermath": 48, "landslide": 64}[args.shot]
    end = args.end or total
    assert 1 <= args.start <= end <= total
    folder = args.out / args.shot
    folder.mkdir(parents=True, exist_ok=True)
    timings = []
    for f in [args.frame] if args.frame else range(args.start, end + 1):
        s.frame_set(f)
        s.render.filepath = str(folder / f"{f:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": f, "seconds": round(time.monotonic() - started, 4)})
        meta = {
            k: json.loads(s[k])
            for k in ["film_actual_model", "film_water_source", "film_slope_source", "film_earth_volume_check"]
            if k in s
        }
        (folder / "timings.json").write_text(
            json.dumps(
                {
                    "shot": args.shot,
                    "fps": FPS,
                    "width": args.width,
                    "height": s.render.resolution_y,
                    "samples": args.samples,
                    "frames": timings,
                    "source": meta,
                },
                indent=2,
            )
        )
    print(json.dumps(meta, indent=2), flush=True)


if __name__ == "__main__":
    main()
