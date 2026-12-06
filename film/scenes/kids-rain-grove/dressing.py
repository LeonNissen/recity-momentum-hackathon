"""Close forest and real plank detail on Rain Grove's existing elevated walk.

All additions are authored film dressing. Original houses, landmark geometry,
path alignment and source terrain remain in place; no planning quantity changes.
"""

import math
import random
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def material(name, color, roughness=0.65):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    return m


def wood(name, color):
    m = material(name, color, 0.64)
    n, links = m.node_tree.nodes, m.node_tree.links
    p = n.get("Principled BSDF")
    tex = n.new("ShaderNodeTexCoord")
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (0.8, 44, 18)
    links.new(tex.outputs["Generated"], scale.inputs[0])
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4
    noise.inputs["Detail"].default_value = 3
    noise.inputs["Roughness"].default_value = 0.72
    links.new(scale.outputs[0], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = tuple(v * 0.58 for v in color) + (1,)
    ramp.color_ramp.elements[1].color = tuple(min(v * 1.45, 1) for v in color) + (1,)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], p.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.24, 0.0015
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs[0], p.inputs["Normal"])
    return m


def bark_material(asset_root):
    m = material("Scanned natural trunk bark / Poly Haven CC0", (0.10, 0.06, 0.028), 0.88)
    n, links = m.node_tree.nodes, m.node_tree.links
    p = n.get("Principled BSDF")
    coords = n.new("ShaderNodeTexCoord")
    image = n.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(asset_root / "pine_tree_01_bark_diff_1k.png"), check_existing=True)
    image.projection, image.projection_blend = "BOX", 0.18
    links.new(coords.outputs["Object"], image.inputs["Vector"])
    links.new(image.outputs["Color"], p.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.017
    links.new(image.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs[0], p.inputs["Normal"])
    return m


class Mesh:
    def __init__(self):
        self.v, self.f, self.mi = [], [], []

    def tube(self, a, b, r1, r2, material_index=0, sides=10):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.cross(Vector((0, 0, 1)))
        if u.length < 0.01:
            u = axis.cross(Vector((1, 0, 0)))
        u.normalize()
        v = axis.cross(u).normalized()
        start = len(self.v)
        for center, radius in ((a, r1), (b, r2)):
            self.v.extend(
                center + radius * (u * math.cos(i * math.tau / sides) + v * math.sin(i * math.tau / sides))
                for i in range(sides)
            )
        for i in range(sides):
            self.f.append((start + i, start + (i + 1) % sides, start + sides + (i + 1) % sides, start + sides + i))
            self.mi.append(material_index)

    def leaf(self, center, length, width, rng, mat_index=0, lobed=False):
        a = rng.uniform(0, math.tau)
        u = Vector((math.cos(a), math.sin(a), rng.uniform(-0.45, 0.45))).normalized()
        v = Vector((-math.sin(a), math.cos(a), rng.uniform(-0.3, 0.3))).normalized()
        outline = [
            (-0.30, -0.45),
            (-0.13, -0.16),
            (-0.55, -0.20),
            (-0.30, 0.10),
            (-0.48, 0.34),
            (-0.15, 0.30),
            (0, 0.70),
            (0.15, 0.30),
            (0.48, 0.34),
            (0.30, 0.10),
            (0.55, -0.20),
            (0.13, -0.16),
            (0.30, -0.45),
        ]
        if not lobed:
            outline = [(-0.22, -0.5), (-0.48, -0.1), (-0.35, 0.30), (0, 0.60), (0.35, 0.30), (0.48, -0.1), (0.22, -0.5)]
        start = len(self.v)
        c = Vector(center)
        self.v.append(c + Vector((0, 0, length * 0.045)))
        self.v.extend(c + u * x * width + v * y * length for x, y in outline)
        for i in range(len(outline)):
            self.f.append((start, start + 1 + i, start + 1 + (i + 1) % len(outline)))
            self.mi.append(mat_index)

    def object(self, name, materials):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.v, [], self.f)
        for mat in materials:
            data.materials.append(mat)
        for face, index in zip(data.polygons, self.mi):
            face.material_index = index
            face.use_smooth = True
        obj = bpy.data.objects.new(name, data)
        obj["film_added_planting"] = True
        return obj


def leaf_materials():
    colors = (
        (0.028, 0.095, 0.012),
        (0.055, 0.17, 0.018),
        (0.085, 0.22, 0.027),
        (0.13, 0.28, 0.045),
        (0.045, 0.14, 0.025),
    )
    mats = []
    for i, color in enumerate(colors):
        m = material(f"Living leaf / varied chlorophyll {i}", color, 0.48)
        p = m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Subsurface Weight"].default_value = 0.06
        p.inputs["Subsurface Scale"].default_value = 0.006
        p.inputs["Coat Weight"].default_value = 0.15
        p.inputs["Coat Roughness"].default_value = 0.34
        n, links = m.node_tree.nodes, m.node_tree.links
        output = n.get("Material Output")
        translucent = n.new("ShaderNodeBsdfTranslucent")
        translucent.inputs["Color"].default_value = (*color, 1)
        mix = n.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = 0.20
        links.new(p.outputs[0], mix.inputs[1])
        links.new(translucent.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs["Surface"])
        mats.append(m)
    return mats


def broadleaf(height, leaves, seed, mats, bark):
    rng, mesh = random.Random(seed), Mesh()
    tip = Vector((height * 0.025, height * 0.035, height * 0.78))
    mesh.tube((0, 0, 0), tip, height * 0.019, height * 0.006, 0, 18)
    crowns = []
    for i in range(35):
        angle = i * 2.39996 + rng.uniform(-0.2, 0.2)
        z = rng.uniform(0.36, 0.78) * height
        radius = rng.uniform(0.15, 0.34) * height * (1.1 - z / height * 0.3)
        end = Vector((math.cos(angle) * radius, math.sin(angle) * radius, z + height * rng.uniform(0.07, 0.21)))
        base = tip * (z / tip.z)
        elbow = base.lerp(end, 0.58) + Vector((0, 0, -0.025 * height))
        mesh.tube(base, elbow, height * 0.006, height * 0.0026)
        mesh.tube(elbow, end, height * 0.0026, height * 0.0007)
        crowns.append(end)
        for j in range(3):
            split = elbow.lerp(end, rng.uniform(0.15, 0.8))
            twig = split + Vector(
                (rng.uniform(-0.12, 0.12) * height, rng.uniform(-0.12, 0.12) * height, rng.uniform(0.01, 0.10) * height)
            )
            mesh.tube(split, twig, height * 0.0015, height * 0.00025, sides=6)
            crowns.append(twig)
    size = 0.12 if height > 10 else 0.085
    for i in range(leaves):
        center = rng.choice(crowns) + Vector((rng.gauss(0, 0.055), rng.gauss(0, 0.055), rng.gauss(0, 0.035))) * height
        mesh.leaf(
            center,
            size * rng.uniform(0.65, 1.4),
            size * rng.uniform(0.7, 1.3),
            rng,
            1 + rng.randrange(len(mats)),
            lobed=seed % 2 == 0,
        )
    return mesh.object(f"Detailed broadleaf {height:g}m / seed {seed}", [bark] + mats)


def fern(mats):
    rng, mesh = random.Random(943), Mesh()
    for i in range(11):
        a = i * 2.39996
        reach = rng.uniform(0.40, 0.75)
        previous = Vector((0, 0, 0.02))
        for j in range(1, 22):
            t = j / 22
            point = Vector(
                (math.cos(a) * reach * t, math.sin(a) * reach * t, 0.03 + 0.75 * math.sin(t * math.pi * 0.73))
            )
            mesh.tube(previous, point, 0.003, 0.0018, sides=4)
            for side in (-1, 1):
                leaflet = point + Vector((-math.sin(a), math.cos(a), 0.15)) * side * (0.03 + 0.11 * (1 - t))
                mesh.leaf(leaflet, 0.11 * (1 - 0.65 * t), 0.04, rng, rng.randrange(len(mats)))
            previous = point
    return mesh.object("Arching sword fern / individual leaflets", mats)


def replace_faceted_climbers(scene, leaf_mats, bark):
    """Replace source octahedral plant markers with foliage in the same bounds."""
    rng, foliage = random.Random(179), Mesh()
    clusters = 0
    for obj in list(scene.objects):
        if obj.type != "MESH" or not obj.name.startswith("Rain Grove climbers"):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0001)
        seen = set()
        for vertex in bm.verts:
            if vertex in seen:
                continue
            todo, group = [vertex], []
            while todo:
                v = todo.pop()
                if v in seen:
                    continue
                seen.add(v)
                group.append(obj.matrix_world @ v.co)
                todo.extend(edge.other_vert(v) for edge in v.link_edges)
            if not group:
                continue
            center = sum(group, Vector()) / len(group)
            radius = max((p - center).length for p in group)
            near = math.hypot(center.x - 1153, center.y + 2640) < 65
            for _ in range(56 if near else 14):
                at = (
                    center
                    + Vector((rng.uniform(-0.40, 0.40), rng.uniform(-0.40, 0.40), rng.uniform(-0.65, 0.65))) * radius
                )
                foliage.leaf(
                    at,
                    rng.uniform(0.10, 0.18),
                    rng.uniform(0.08, 0.14),
                    rng,
                    1 + rng.randrange(len(leaf_mats)),
                    lobed=True,
                )
            foliage.tube(center - Vector((0, 0, radius * 0.6)), center + Vector((0, 0, radius * 0.6)), 0.008, 0.003)
            clusters += 1
        bm.free()
        obj.hide_render = True
    plant = foliage.object("Living climbers / original source cluster positions", [bark] + leaf_mats)
    scene.collection.objects.link(plant)
    return clusters


def ground_index(scene, water=False):
    vertices, faces = [], []
    for obj in scene.objects:
        if obj.type != "MESH" or not obj.get("actual_model_geometry"):
            continue
        root = obj
        while root.parent:
            root = root.parent
        include = (
            any(m and m.name.lower().split(".")[0] in ("water", "pond") for m in obj.data.materials)
            if water
            else root.name.startswith(("Ground", "Plan ground"))
        )
        if not include:
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset + i for i in face.vertices) for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, faces) if faces else None


def instance(template, name, at, scale=1, rotation=0):
    obj = template.copy()
    obj.name = name
    bpy.context.scene.collection.objects.link(obj)
    obj.location, obj.scale, obj.rotation_euler.z = at, (scale,) * 3, rotation
    return obj


def box(name, at, size, mat, bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    modifier = obj.modifiers.new("Small rounded real edges", "BEVEL")
    modifier.width, modifier.segments = bevel, 3
    return obj


def dress(scene, route, asset_root: Path, sample_path, start):
    rng = random.Random(178)
    ground, water = ground_index(scene), ground_index(scene, water=True)
    assert ground, "Actual city ground is needed for tree footings"
    path = [Vector((x, y, route["deck_z"])) for x, y in route["path"]]
    woods = [
        wood(f"Weathered cedar board {i}", tuple(c * f for c in (0.23, 0.14, 0.075)))
        for i, f in enumerate((0.75, 0.86, 0.95, 1.02, 1.1, 1.18))
    ]
    soil = material("Planter humus / small mineral grains", (0.038, 0.028, 0.017), 0.94)
    # Individual planks, visible joints, slight wear and softened edges; no rock map.
    offset = 0.045
    for i in range(360):
        distance = max(0, start - 14) + i * 0.205
        p, forward = sample_path(path, distance)
        plank = box(
            f"Cedar walk plank {i:04d}",
            (p.x, p.y, route["deck_z"] + offset / 2),
            (3.32, 0.198, offset),
            rng.choice(woods),
            0.004,
        )
        plank.rotation_euler.z = math.atan2(-forward.x, forward.y)
    mats = leaf_materials()
    bark = bark_material(asset_root)
    clusters = replace_faceted_climbers(scene, mats, bark)
    maple = broadleaf(18, 17000, 192, mats, bark)
    alder = broadleaf(13, 14500, 193, mats, bark)
    sapling = broadleaf(3.4, 4200, 194, mats, bark)
    shrub = broadleaf(0.85, 850, 195, mats, bark)
    frond = fern(mats)
    # The existing downloaded CC0 tree provides fine needles and real bark maps.
    with bpy.data.libraries.load(str(asset_root / "pine_tree_01_1k.blend"), link=False) as (_, data):
        data.objects = ["pine_tree_01_a_LOD2"]
    pine = data.objects[0]
    for image in bpy.data.images:
        if image.source == "FILE" and image.filepath and "pine_tree_01" in image.name:
            image.filepath = str(asset_root / Path(image.filepath).name)
            image.reload()
    trees, planters, understory = 0, 0, 0
    for i, distance in enumerate(range(-16, 67, 6)):
        p, forward = sample_path(path, max(0, start + distance))
        side = Vector((forward.y, -forward.x, 0))
        for sign in (-1, 1):
            chosen = None
            # Keep mature crowns outside the architecture/people sight corridor.
            for spacing in (14, 19, 24, 29):
                at = p + side * sign * (spacing + rng.uniform(-1, 1)) + forward * rng.uniform(-2, 2)
                hit = ground.ray_cast(Vector((at.x, at.y, 300)), Vector((0, 0, -1)), 500)[0]
                wet = water.ray_cast(Vector((at.x, at.y, 300)), Vector((0, 0, -1)), 500)[0] if water else None
                if hit is None or (wet is not None and wet.z > hit.z + 0.10):
                    continue
                if any(math.hypot(at.x - x, at.y - y) < 6 for x, y, *_ in route["collectors"]):
                    continue
                chosen = (at.x, at.y, hit.z)
                break
            if chosen:
                template = (pine, maple, pine, alder)[(i + sign) % 4]
                height = rng.uniform(23, 32) if template == pine else rng.uniform(19, 25)
                native = 20.4 if template == pine else 18 if template == maple else 13
                instance(template, f"Mixed park tree {trees:03d}", chosen, height / native, rng.uniform(0, math.tau))
                trees += 1
    # Dense low planting and younger trees along both sides of the real skywalk.
    for i, distance in enumerate(range(-11, 45, 2)):
        p, forward = sample_path(path, max(0, start + distance))
        side = Vector((forward.y, -forward.x, 0))
        for sign in (-1, 1):
            at = p + side * sign * 1.50
            planter = box(
                f"Timber edge planter {planters:03d}",
                (at.x, at.y, route["deck_z"] + 0.26),
                (0.42, 1.58, 0.46),
                woods[1],
                0.018,
            )
            planter.rotation_euler.z = math.atan2(-forward.x, forward.y)
            dirt = box("Recessed real soil", (at.x, at.y, route["deck_z"] + 0.49), (0.37, 1.49, 0.025), soil, 0.006)
            dirt.rotation_euler.z = planter.rotation_euler.z
            for j, delta in enumerate((-0.48, 0.02, 0.50)):
                pos = at + forward * delta
                pos.z = route["deck_z"] + 0.51
                template = frond if j % 2 == 0 else shrub
                instance(
                    template,
                    f"Understory fern/shrub {understory:03d}",
                    pos,
                    rng.uniform(0.60, 0.95),
                    rng.uniform(0, math.tau),
                )
                understory += 1
            if i % 3 == 1:
                pos = at.copy()
                pos.z = route["deck_z"] + 0.52
                young = instance(
                    sapling if (i + sign) % 2 else pine,
                    f"Young edge tree {planters:03d}",
                    pos,
                    rng.uniform(0.68, 0.94) if (i + sign) % 2 else rng.uniform(0.11, 0.16),
                    rng.uniform(0, math.tau),
                )
                if (i + sign) % 2:
                    young.scale.x *= 0.48
                    young.scale.y *= 0.48
                trees += 1
            planters += 1
    # Templates stay unlinked; all visible copies share mesh data and packed textures.
    return {
        "trees": trees,
        "planters": planters,
        "understory_clumps": understory,
        "walk_z": route["deck_z"] + offset,
        "planks": 360,
        "source_vine_clusters_detailed": clusters,
        "scope": "Authored close planting and cedar wear over the original Rain Grove path; no scored planting credit",
    }
