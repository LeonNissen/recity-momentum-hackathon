"""Storm arrives at the actual Rain Grove skywalk; weather and people illustrated."""

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "film"), str(ROOT / "tools")]
from morning_scene import child, sole_minimum  # noqa: E402
from rough_scene import camera, key, line, material  # noqa: E402

FPS, FRAMES = 8, 28
DECK = 19.7  # Verified against future_grove.DECK in prepare.py route receipt


def sky(scene):
    world = bpy.data.worlds.new("Cloud front from the Sound")
    scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = nodes.get("Background")
    tex = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "ADD"
    links.new(tex.outputs["Normal"], mapping.inputs[0])
    # Sampling at N-offset translates the pattern eastward (+X), from the Sound.
    for frame, offset in [(1, (0.5, 0, 0)), (FRAMES, (-0.4, 0.1, 0))]:
        mapping.inputs[1].default_value = offset
        mapping.inputs[1].keyframe_insert(data_path="default_value", frame=frame)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.7
    links.new(mapping.outputs[0], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.025, 0.04, 0.065, 1)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.42, 0.52, 0.62, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], bg.inputs["Color"])
    for frame, strength in [(1, 0.8), (FRAMES, 0.36)]:
        bg.inputs["Strength"].default_value = strength
        bg.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
    data = bpy.data.lights.new("Fading daylight", "SUN")
    data.angle, data.color = 0.25, (0.76, 0.85, 1)
    sun = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.45, -0.65, -0.4)
    for frame, power in [(1, 1.7), (FRAMES, 0.35)]:
        data.energy = power
        data.keyframe_insert(data_path="energy", frame=frame)


def wind(scene):
    """Bend original nearby foliage with a tiny height-weighted shape key."""
    for obj in list(scene.objects):
        if obj.type != "MESH" or not obj.name.startswith(("Planting", "Existing canopy")):
            continue
        if "grove" in obj.name.lower():
            continue
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        dx = max(min(p.x for p in corners) - 1148.887, 0, 1148.887 - max(p.x for p in corners))
        dy = max(min(p.y for p in corners) + 2669.737, 0, -2669.737 - max(p.y for p in corners))
        if dx * dx + dy * dy > 10000:
            continue
        obj.shape_key_add(name="Original shared model")
        bend = obj.shape_key_add(name="Illustrative gust")
        for vert in bend.data:
            world = obj.matrix_world @ vert.co
            # An original tree's crown bends; trunk bases stay anchored.
            amount = 0.16 * math.sin(world.x * 0.085 + world.y * 0.06)
            vert.co.x += amount * min(1, max(0, world.z - DECK) / 14)
        for frame, value in [(1, 0), (7, 0.5), (13, -0.5), (19, 1), (24, -0.4), (28, 0.7)]:
            bend.value = value
            bend.keyframe_insert(data_path="value", frame=frame)


def build(source, width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=False)
    scene = bpy.context.scene
    assert any(o.name.startswith("Rain Grove skywalk") for o in scene.objects)
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = samples, True
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 3, 1
    scene.cycles.glossy_bounces, scene.cycles.transparent_max_bounces = 2, 16
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16
    scene.render.resolution_percentage, scene.render.fps = 100, FPS
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.view_settings.view_transform = "AgX"
    sky(scene)
    wind(scene)
    # Same western section of the real skywalk as the adjacent children scene.
    route = json.loads(source.with_name("rain-grove-route.json").read_text())
    assert route["deck_z"] == DECK
    path = [Vector(p) for p in route["path"]]
    centre = Vector((*path[85], DECK))
    delta = path[86] - path[84]
    forward = Vector((delta.x, delta.y, 0)).normalized()
    side = Vector((forward.y, -forward.x, 0))
    roots = []
    for name, lateral, height, model in [
        ("Child A pauses", -0.5, 1.26, "character-female-f.glb"),
        ("Child B looks up", 0.5, 1.17, "character-male-f.glb"),
    ]:
        root = child(name, 0, 0, height, model, 0)
        root.animation_data_clear()
        rig = next(o for o in root.children if o.type == "ARMATURE")
        rig.animation_data_clear()
        root.rotation_euler.z = math.pi + math.atan2(-forward.x, forward.y)
        root.location = centre + side * lateral + forward * (0.4 if lateral > 0 else 0)
        scene.view_layers[0].update()
        root.location.z += DECK - sole_minimum(scene, root)
        head = next((b for b in rig.pose.bones if "head" in b.name.lower()), None)
        if head:
            head.rotation_mode = "XYZ"
            for frame, angle in [(1, 0), (8, 0), (20, -0.38), (28, -0.38)]:
                head.rotation_euler.x = angle
                head.keyframe_insert(data_path="rotation_euler", frame=frame)
        roots.append(root)
    cam = camera(centre - forward * 4.3 + side * 0.2 + Vector((0, 0, 1.35)), centre + forward * 6 + Vector((0, 0, 3.8)), 19)
    cam.data.clip_start, cam.data.clip_end = 0.06, 2500
    origin = cam.location.copy()
    key(cam, "location", origin, 1)
    key(cam, "location", origin + forward * 0.55, FRAMES)
    rain = material("First rain glints", (0.50, 0.65, 0.76), 0.25, 0.2)
    rng = random.Random(686)
    for i in range(140):
        at = centre + forward * rng.uniform(-3, 22) + side * rng.uniform(-15, 15) + Vector((0, 0, rng.uniform(2, 19)))
        obj = line("First rain", [(0, 0, 0), (-0.12, 0.04, 0.6)], rain, 0.007)
        for frame in range(1, FRAMES + 1):
            t = (frame - 1) / FPS
            obj.location = at + Vector((0.4 * t, 0, -((t * 12 + i * 0.13) % 17)))
            obj.keyframe_insert(data_path="location", frame=frame)
        key(obj, "hide_render", True, 1)
        key(obj, "hide_render", False, 8 + i % 12)
    return scene, roots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--frame", type=int)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    scene, roots = build(args.source, args.width, args.samples)
    measurements = []
    for frame in [args.frame] if args.frame else range(1, FRAMES + 1):
        scene.frame_set(frame)
        scene.view_layers[0].update()
        soles = {r.name: sole_minimum(scene, r) for r in roots}
        assert all(abs(z - DECK) < 0.02 for z in soles.values()), soles
        scene.render.filepath = str(args.out / f"{frame:04}.png")
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        measurements.append({"frame": frame, "seconds": time.monotonic() - start, "soles": soles})
        (args.out / "render.json").write_text(json.dumps(measurements, indent=2) + "\n")


if __name__ == "__main__":
    main()
