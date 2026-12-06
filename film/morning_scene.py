"""Downloaded CC0 characters and pines in an eye-level sunrise park study (#i131).

The figures are stylised downloaded rigs adapted to child height, not likenesses.
"""

import argparse
import json
import math
import random
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
ASSETS = PRIMARY / "runs/film/assets"
FPS = 8
PATH_Z = 0.025


def key(obj, prop, value, frame):
    setattr(obj, prop, value)
    obj.keyframe_insert(data_path=prop, frame=frame)


def material(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*colour, 1)
    return mat


def pbr(prefix, repeat=1):
    mat = material(prefix, (0.25, 0.20, 0.12))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    p = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs[3].default_value = repeat
    links.new(tex.outputs["Object"], scale.inputs[0])
    for suffix, target in [("diff", "Base Color"), ("rough", "Roughness")]:
        image = nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(ASSETS / f"{prefix}_{suffix}_1k.jpg"))
        if suffix != "diff":
            image.image.colorspace_settings.name = "Non-Color"
        links.new(scale.outputs[0], image.inputs["Vector"])
        links.new(image.outputs["Color"], p.inputs[target])
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(ASSETS / f"{prefix}_nor_gl_1k.jpg"))
    image.image.colorspace_settings.name = "Non-Color"
    normal = nodes.new("ShaderNodeNormalMap")
    normal.inputs["Strength"].default_value = 0.55
    links.new(scale.outputs[0], image.inputs["Vector"])
    links.new(image.outputs["Color"], normal.inputs["Color"])
    links.new(normal.outputs["Normal"], p.inputs["Normal"])
    return mat


def import_gltf(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return list(set(bpy.data.objects) - old)


def child(name, x, y, height, model, phase):
    imported = import_gltf(ASSETS / "kenney-mini/Models/GLB format" / model)
    # GLB includes only the downloaded model/armature. Remove importer debug sphere if present.
    for obj in imported[:]:
        if obj.name.startswith("Icosphere"):
            bpy.data.objects.remove(obj, do_unlink=True)
            imported.remove(obj)
    rig = next(o for o in imported if o.type == "ARMATURE")
    rig.animation_data_clear()
    action = next(a for a in bpy.data.actions if a.name.split(".")[0] == "walk")
    rig.animation_data_create()
    track = rig.animation_data.nla_tracks.new()
    strip = track.strips.new("Downloaded walk cycle", 1 - phase, action)
    strip.action_frame_start, strip.action_frame_end = action.frame_range[:]
    strip.repeat = 8
    strip.scale = 1.4
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    rig.parent = root
    # Native mini figure height is about 0.65m; preserve the downloaded proportions.
    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    zs = [(o.matrix_world @ Vector(v))[2] for o in meshes for v in o.bound_box]
    factor = height / (max(zs) - min(zs))
    root.scale = (factor, factor, factor)
    root.rotation_euler[2] = math.pi
    key(root, "location", (x, y, -min(zs) * factor + 0.04), 1)
    key(root, "location", (x, y + 3.5, -min(zs) * factor + 0.04), 40)
    for curve in root.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    # The downloaded explorer variants already have backpacks in their meshes.
    return root


def tree_source():
    with bpy.data.libraries.load(str(ASSETS / "pine_tree_01_1k.blend"), link=False) as (_, data):
        data.objects = ["pine_tree_01_a_LOD2"]
    obj = data.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    for image in bpy.data.images:
        if "pine_tree_01" in image.name:
            image.filepath = str(ASSETS / Path(image.filepath).name)
            image.reload()
    return obj


def build(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 5, 8
    scene.render.threads_mode, scene.render.threads = "FIXED", 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, int(width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.3
    world = bpy.data.worlds.new("Bryanston Park sunrise / CC0")
    scene.world, world.use_nodes = world, True
    tex = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    tex.image = bpy.data.images.load(str(ASSETS / "bryanston_park_sunrise_1k.hdr"))
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Strength"].default_value = 0.45
    tint = world.node_tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 0.28
    tint.inputs[2].default_value = (1, 0.83, 0.64, 1)
    world.node_tree.links.new(tex.outputs["Color"], tint.inputs[1])
    world.node_tree.links.new(tint.outputs[0], bg.inputs["Color"])
    light = bpy.data.lights.new("Low sunrise", "SUN")
    light.energy, light.angle, light.color = 3.6, 0.05, (1, 0.66, 0.36)
    sun = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((-0.08, -1, -0.12)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 30, -0.01))
    bpy.context.object.data.materials.append(pbr("forest_floor", 0.42))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 27, PATH_Z))
    path = bpy.context.object
    path.name, path.scale = "Park footpath", (3.3, 75, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    path.data.materials.append(pbr("brown_mud_03", 0.65))
    # A distant lighting disk and thin morning mist provide a calm backlit sunrise.
    glow = material("Distant sunrise glow", (1, 0.52, 0.18))
    glow.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (1, 0.48, 0.13, 1)
    glow.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = 15
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.4, location=(1.5, 150, 6.4))
    bpy.context.object.data.materials.append(glow)
    volume = bpy.data.materials.new("Morning mist")
    volume.use_nodes = True
    nodes, links = volume.node_tree.nodes, volume.node_tree.links
    nodes.clear()
    out, scatter = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeVolumePrincipled")
    scatter.inputs["Density"].default_value = 0.004
    scatter.inputs["Color"].default_value = (0.82, 0.70, 0.54, 1)
    scatter.inputs["Anisotropy"].default_value = 0.5
    links.new(scatter.outputs["Volume"], out.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 25, 8))
    bpy.context.object.scale = (80, 90, 20)
    bpy.context.object.data.materials.append(volume)
    source = tree_source()
    rng = random.Random(131)
    locations = [(side * rng.uniform(3.8, 7), y) for y in range(-5, 56, 7) for side in [-1, 1]]
    locations += [(rng.choice([-1, 1]) * rng.uniform(5, 40), rng.uniform(60, 115)) for _ in range(24)]
    for i, (x, y) in enumerate(locations):
        tree = source if i == 0 else source.copy()
        if i:
            scene.collection.objects.link(tree)
        tree.location = (x, y, 0)
        size = rng.uniform(0.55, 0.9)
        tree.scale = (size, size, size)
        tree.rotation_euler[2] = rng.uniform(0, 6.28)
    grass_objs = import_gltf(ASSETS / "kenney-survival/Models/GLB format/grass.glb")
    grass = next(o for o in grass_objs if o.type == "MESH")
    for i in range(180):
        obj = grass if i == 0 else grass.copy()
        if i:
            scene.collection.objects.link(obj)
        obj.location = (rng.choice([-1, 1]) * rng.uniform(1.8, 8), rng.uniform(-4, 65), 0.025)
        size = rng.uniform(0.8, 1.8)
        obj.scale = (size, size, size)
        obj.rotation_euler[2] = rng.uniform(0, 6.28)
    child("Child A / downloaded stylised rig", -0.58, 2.4, 1.26, "character-female-f.glb", 0)
    child("Child B / downloaded stylised rig", 0.58, 3.0, 1.17, "character-male-f.glb", 4)
    camdata = bpy.data.cameras.new("Following behind at eye level")
    camdata.lens, camdata.clip_end = 30, 250
    cam = bpy.data.objects.new(camdata.name, camdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    key(cam, "location", (0, -6, 1.45), 1)
    key(cam, "location", (0, -2.5, 1.45), 40)
    cam.rotation_euler = (Vector((0, 5.5, 1.12)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for curve in cam.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    scene["shot_caveat"] = (
        "Dedicated illustrative park scene, not georeferenced Seattle; downloaded stylised explorer rigs at child height with original backpacks"
    )
    return scene


def sole_minimum(scene, root):
    scene.view_layers[0].update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bodies = [o for o in root.children_recursive if o.type == "MESH" and o.name.startswith("body-mesh")]
    heights = []
    for body in bodies:
        evaluated = body.evaluated_get(depsgraph)
        data = evaluated.to_mesh()
        used = {i for face in data.polygons for i in face.vertices}
        heights.extend((evaluated.matrix_world @ data.vertices[i].co).z for i in used)
        evaluated.to_mesh_clear()
    return min(heights)


def ground_feet(scene):
    """Calculate the height correction; call bake_grounding before rendering."""
    for root in [o for o in scene.objects if o.name.startswith("Child ")]:
        root.location.z += PATH_Z - sole_minimum(scene, root)
    scene.view_layers[0].update()


def bake_grounding(scene):
    """Persist contact in the Z FCurve because render refreshes animation."""
    roots = [o for o in scene.objects if o.name.startswith("Child ")]
    for frame in range(1, 41):
        scene.frame_set(frame)
        ground_feet(scene)
        for root in roots:
            root.keyframe_insert(data_path="location", index=2, frame=frame)
    for root in roots:
        for curve in root.animation_data.action.fcurves:
            if curve.data_path == "location" and curve.array_index == 2:
                for point in curve.keyframe_points:
                    point.interpolation = "LINEAR"
    audit = []
    for frame in range(1, 41):
        scene.frame_set(frame)
        values = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - PATH_Z) < 1e-5 for z in values.values()), values
        audit.append({"frame": frame, "sole_z": values, "root_z": {root.name: root.location.z for root in roots}})
    return audit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--frame", type=int)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v3-frames/morning")
    args = p.parse_args()
    scene = build(args.width, args.samples)
    grounding = bake_grounding(scene)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "grounding.json").write_text(
        json.dumps({"path_z": PATH_Z, "baked": True, "frames": grounding}, indent=2)
    )
    timings = []
    for frame in [args.frame] if args.frame else range(1, 41):
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"{frame:04d}.png")
        t = time.monotonic()
        bpy.ops.render.render(write_still=True)
        soles = {o.name: sole_minimum(scene, o) for o in scene.objects if o.name.startswith("Child ")}
        assert all(abs(z - PATH_Z) < 1e-5 for z in soles.values()), soles
        timings.append({"frame": frame, "seconds": round(time.monotonic() - t, 4), "post_render_sole_z": soles})
        (args.out / "timings.json").write_text(
            json.dumps(
                {
                    "shot": "morning",
                    "fps": FPS,
                    "width": args.width,
                    "height": scene.render.resolution_y,
                    "samples": args.samples,
                    "frames": timings,
                    "caveat": scene["shot_caveat"],
                    "root_height_baked": True,
                    "path_z": PATH_Z,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
