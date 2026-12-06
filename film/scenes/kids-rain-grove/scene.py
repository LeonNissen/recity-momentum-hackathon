"""Seven seconds of the v3 children walking on the real Rain Grove skywalk.

Reuse morning_scene.child and sole_minimum, including the exact downloaded rigs
and native walk action. Only staging, camera, lighting and material microdetail
are authored here. No source model, shared EDL or whole-film assembly is changed.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(ROOT / "film"))
from morning_scene import ASSETS, child, sole_minimum  # noqa: E402
from rough_scene import clouds, key  # noqa: E402

FPS, FRAMES = 8, 56  # v3 native cadence; delivery stays 60 fps


def linear(obj):
    for curve in obj.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"


def sample_path(path, distance):
    for a, b in zip(path, path[1:]):
        delta = b - a
        length = delta.length
        if distance <= length:
            return a + delta * (distance / length), delta.normalized()
        distance -= length
    raise ValueError("Walk extends beyond the actual model path")


def light_scene(scene):
    world = bpy.data.worlds.new("Warm Pacific morning")
    scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(ASSETS / "bryanston_park_sunrise_1k.hdr"))
    ambient = nodes.new("ShaderNodeBackground")
    ambient.inputs["Strength"].default_value = 0.65
    links.new(env.outputs["Color"], ambient.inputs["Color"])
    # The panorama supplies illumination, never a second city/park in the picture.
    sky = nodes.new("ShaderNodeBackground")
    sky.inputs["Color"].default_value = (0.20, 0.48, 0.80, 1)
    sky.inputs["Strength"].default_value = 0.80
    rays = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(rays.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(ambient.outputs[0], mix.inputs[1])
    links.new(sky.outputs[0], mix.inputs[2])
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(mix.outputs[0], output.inputs[0])
    data = bpy.data.lights.new("Soft morning sunlight", "SUN")
    data.energy, data.angle, data.color = 3.4, math.radians(6), (1, 0.86, 0.68)
    sun = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((0.5, 0.8, -0.65)).to_track_quat("-Z", "Y").to_euler()
    return ambient, sky, data


def storm_handoff(scene, ambient, sky, sun):
    """The final 2.5-second angle carries Felix's new approaching-storm beat."""
    for frame, dark in ((1, False), (36, False), (56, True)):
        ambient.inputs["Strength"].default_value = 0.40 if dark else 0.65
        ambient.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
        sky.inputs["Color"].default_value = (0.07, 0.11, 0.17, 1) if dark else (0.20, 0.48, 0.80, 1)
        sky.inputs["Color"].keyframe_insert(data_path="default_value", frame=frame)
        sky.inputs["Strength"].default_value = 0.65 if dark else 0.80
        sky.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
        sun.energy = 1.1 if dark else 3.4
        sun.color = (0.72, 0.82, 1) if dark else (1, 0.86, 0.68)
        sun.keyframe_insert(data_path="energy", frame=frame)
        sun.keyframe_insert(data_path="color", frame=frame)
    linear(scene.world.node_tree)
    linear(sun)
    # Reuse the existing v3 weather shader, positioned beyond the real landmark.
    clouds()
    front = bpy.data.objects["Approaching storm front"]
    nodes, links = front.data.materials[0].node_tree.nodes, front.data.materials[0].node_tree.links
    volume = next(n for n in nodes if n.type == "PRINCIPLED_VOLUME")
    volume.inputs["Color"].default_value = (0.63, 0.68, 0.74, 1)
    density = volume.inputs["Density"].links[0].from_socket
    coords = nodes.new("ShaderNodeTexCoord")
    distance = nodes.new("ShaderNodeVectorMath")
    distance.operation = "DISTANCE"
    distance.inputs[1].default_value = (0.5, 0.5, 0.5)
    links.new(coords.outputs["Generated"], distance.inputs[0])
    falloff = nodes.new("ShaderNodeValToRGB")
    falloff.color_ramp.elements[0].position, falloff.color_ramp.elements[0].color = 0.16, (1, 1, 1, 1)
    falloff.color_ramp.elements[1].position, falloff.color_ramp.elements[1].color = 0.50, (0, 0, 0, 1)
    links.new(distance.outputs["Value"], falloff.inputs[0])
    multiply = nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    links.new(density, multiply.inputs[0])
    links.new(falloff.outputs[0], multiply.inputs[1])
    links.new(multiply.outputs[0], volume.inputs["Density"])
    front.animation_data_clear()
    front.scale = (700, 280, 50)
    key(front, "hide_render", True, 1)
    key(front, "hide_render", False, 37)
    key(front, "location", (1200, -2340, 92), 37)
    key(front, "location", (1200, -2490, 78), 56)
    linear(front)
    for curve in front.animation_data.action.fcurves:
        if curve.data_path == "hide_render":
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT"


def timber_detail(scene):
    """Subtle film-only grain on original timber; preserve its vertex colours."""
    copies = {}
    for obj in scene.objects:
        root = obj
        while root.parent:
            root = root.parent
        if obj.type != "MESH" or not root.name.startswith(("Rain Grove timber", "Rain Grove skywalk")):
            continue
        kind = "deck" if "skywalk" in root.name else "ribs"
        for slot in obj.material_slots:
            original = slot.material
            cache = (original.name, kind)
            if cache not in copies:
                mat = original.copy()
                mat.name = f"{original.name} / Rain Grove {kind} film grain"
                nodes, links = mat.node_tree.nodes, mat.node_tree.links
                bsdf = nodes.get("Principled BSDF")
                position = nodes.new("ShaderNodeNewGeometry")
                scale = nodes.new("ShaderNodeVectorMath")
                scale.operation = "MULTIPLY"
                scale.inputs[1].default_value = (8, 8, 0.14) if kind == "ribs" else (5, 0.18, 8)
                links.new(position.outputs["Position"], scale.inputs[0])
                noise = nodes.new("ShaderNodeTexNoise")
                noise.inputs["Scale"].default_value = 3
                noise.inputs["Detail"].default_value = 2
                links.new(scale.outputs[0], noise.inputs["Vector"])
                bump = nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = 0.18
                bump.inputs["Distance"].default_value = 0.012
                links.new(noise.outputs["Fac"], bump.inputs["Height"])
                links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
                bsdf.inputs["Roughness"].default_value = 0.65
                copies[cache] = mat
            slot.material = copies[cache]
    return len(copies)


def build(source, width, samples, threads, device):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source / "rain-grove.glb"), merge_vertices=False)
    scene = bpy.context.scene
    route = json.loads((source / "route.json").read_text())
    assert any(o.name.startswith("Rain Grove skywalk") for o in scene.objects)
    for obj in scene.objects:
        obj["actual_model_geometry"] = True
    scene.render.engine = "CYCLES"
    if device == "METAL":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        assert any(d.type == "METAL" for d in prefs.devices), "No local Metal GPU"
        for d in prefs.devices:
            d.use = d.type == "METAL"
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 4, 16
    scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 1, 2
    scene.render.threads_mode, scene.render.threads = "FIXED", threads
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, int(width * 9 / 16)
    scene.render.resolution_percentage, scene.render.fps = 100, FPS
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.15
    ambient, sky, sun = light_scene(scene)
    storm_handoff(scene, ambient, sky, sun)
    scene["film_timber_materials"] = timber_detail(scene)
    assert scene["film_timber_materials"] > 0, "Rain Grove timber material was not found"
    # Same downloaded figures, proportions, backpacks and native walk as v3.
    roots = [
        child("Child A", 0, 0, 1.26, "character-female-f.glb", 0),
        child("Child B", 0, 0, 1.17, "character-male-f.glb", 4),
    ]
    for root in roots:
        root.animation_data_clear()
    # On the western portion of the existing loop, looking toward the collectors.
    path = [Vector((x, y, route["deck_z"])) for x, y in route["path"]]
    start = sum((b - a).length for a, b in zip(path[:82], path[1:83]))
    audit, poses = [], {}
    for frame in range(1, FRAMES + 1):
        scene.frame_set(frame)
        centre, forward = sample_path(path, start + (frame - 1) * 0.09)
        side = Vector((forward.y, -forward.x, 0))
        for root, lateral, lead in zip(roots, (-0.49, 0.49), (0, 0.48)):
            root.location = centre + side * lateral + forward * lead
            root.rotation_euler.z = math.pi + math.atan2(-forward.x, forward.y)
            scene.view_layers[0].update()
            root.location.z += route["deck_z"] - sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", frame=frame)
            root.keyframe_insert(data_path="rotation_euler", frame=frame)
        scene.view_layers[0].update()
        soles = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - route["deck_z"]) < 1e-4 for z in soles.values()), soles
        audit.append({"frame": frame, "soles": soles})
        poses[frame] = (centre, forward, side)
    for root in roots:
        linear(root)
    data = bpy.data.cameras.new("Three close angles on the actual skywalk")
    data.clip_start, data.clip_end = 0.06, 1600
    data.dof.use_dof = True
    cam = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for frame in range(1, FRAMES + 1):
        centre, forward, side = poses[frame]
        if frame <= 20:
            # Child-eye following shot, with the native rail leading into the grove.
            eye = centre - forward * 4.1 + side * 0.2 + Vector((0, 0, 1.42))
            target = centre + forward * 2.0 + Vector((0, 0, 0.95))
            lens = 24
        elif frame <= 36:
            # Close over-shoulder view: backpacks and the downloaded walk read clearly.
            eye = centre - forward * 3.35 + side * 0.8 + Vector((0, 0, 1.22))
            target = centre + forward * 0.7 + Vector((0, 0, 1.08))
            lens = 32
        else:
            # Low architectural reveal, still on the same path, rather than an aerial.
            eye = centre - forward * 4.8 - side * 0.5 + Vector((0, 0, 1.18))
            target = centre + forward * 5 + Vector((0, 0, 3.6))
            lens = 18
        cam.location = eye
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        data.lens = lens
        data.dof.focus_distance = (centre + Vector((0, 0, 0.7)) - eye).length
        data.dof.aperture_fstop = 3.5 if 20 < frame <= 36 else 5.6
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)
        data.keyframe_insert(data_path="lens", frame=frame)
        data.dof.keyframe_insert(data_path="focus_distance", frame=frame)
        data.dof.keyframe_insert(data_path="aperture_fstop", frame=frame)
    for obj in (cam, data):
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT"
    return scene, roots, audit, route


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--device", choices=("CPU", "METAL"), default="CPU")
    p.add_argument("--frames", type=int, nargs="+")
    a = p.parse_args()
    scene, roots, audit, route = build(a.source, a.width, a.samples, a.threads, a.device)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "grounding.json").write_text(json.dumps(audit, indent=2) + "\n")
    timings = []
    for frame in a.frames or range(1, FRAMES + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(a.out / f"{frame:04d}.png")
        t = time.monotonic()
        bpy.ops.render.render(write_still=True)
        soles = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - route["deck_z"]) < 1e-4 for z in soles.values()), soles
        timings.append({"frame": frame, "seconds": time.monotonic() - t, "post_render_soles": soles})
        (a.out / "timings.json").write_text(
            json.dumps(
                {
                    "fps": FPS,
                    "width": a.width,
                    "height": scene.render.resolution_y,
                    "samples": a.samples,
                    "threads": a.threads,
                    "device": a.device,
                    "timber_materials": scene["film_timber_materials"],
                    "frames": timings,
                    "source_commit": route["source_commit"],
                    "caveat": route["caveat"],
                },
                indent=2,
            )
            + "\n"
        )


if __name__ == "__main__":
    main()
