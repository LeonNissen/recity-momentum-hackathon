"""A low skyline approach shot into the actual proposed Seattle model

Source geometry stays unchanged. Moving cloud cover, lightning and rain are
authored weather illustrations, not output of the water-level forecast.
"""

import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "film"))
from crop_city import crop  # noqa: E402
from rough_scene import camera, key, line, material, setup  # noqa: E402

FPS = 8


def storm_sky(frames):
    """A moving procedural shelf, with a narrow pale strip at the horizon"""
    world = bpy.data.worlds.new("Illustrative Pacific storm shelf")
    world.use_nodes = True
    bpy.context.scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    # A world direction remains stable under the camera move.
    links.new(coord.outputs["Normal"], mapping.inputs["Vector"])
    mapping.inputs["Scale"].default_value = (1.4, 1.4, 4.0)
    mapping.inputs["Location"].default_value = (0.5, 0, 0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mapping.inputs["Location"].default_value = (-0.4, 0, 0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=frames)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.3
    noise.inputs["Detail"].default_value = 4.5
    noise.inputs["Roughness"].default_value = 0.68
    links.new(mapping.outputs[0], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.014, 0.022, 0.035, 1)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.27, 0.32, 0.37, 1)
    middle = ramp.color_ramp.elements.new(0.51)
    middle.color = (0.075, 0.10, 0.135, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    background = nodes.new("ShaderNodeBackground")
    links.new(ramp.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = 1.2
    background.inputs["Strength"].keyframe_insert(data_path="default_value", frame=1)
    background.inputs["Strength"].default_value = 0.55
    background.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frames)
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(background.outputs[0], output.inputs[0])
    light = bpy.data.lights.new("Last diffuse daylight", "SUN")
    light.angle, light.color = math.radians(28), (0.65, 0.77, 1)
    light.energy = 1.15
    light.keyframe_insert(data_path="energy", frame=1)
    light.energy = 0.32
    light.keyframe_insert(data_path="energy", frame=frames)
    obj = bpy.data.objects.new(light.name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(30), math.radians(-35), math.radians(-45))
    return background, light


def weather(frames):
    rng = random.Random(606)
    rain = material("First distant rain", (0.36, 0.46, 0.57), 0.5, 0.12)
    for i in range(120):
        x, y, z = rng.uniform(-800, 1000), rng.uniform(-1800, 1000), rng.uniform(100, 600)
        streak = line("Illustrated distant rain", [(0, 0, 0), (-4, 1, 14)], rain, 0.09)
        key(streak, "location", (x, y, z), 1)
        key(streak, "location", (x + 180, y, z - 180), frames)
        key(streak, "hide_render", True, 1)
        key(streak, "hide_render", False, max(2, round(frames * 0.5) + i % 5))
    bolt_mat = material("Distant lightning glow", (0.66, 0.79, 1.0), 0.5, 8)
    bolt = line("Distant lightning illustration", [(820, 1100, 820), (800, 1100, 710), (828, 1100, 715),
                (780, 1100, 600), (797, 1100, 607), (745, 1100, 490)], bolt_mat, 1.25)
    flash_frame = max(2, round(frames * 0.75))
    for frame, hidden in [(1, True), (flash_frame, False), (flash_frame + 1, True)]:
        key(bolt, "hide_render", hidden, frame)
    return flash_frame


def build(args, source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=False)
    for obj in list(bpy.context.scene.objects):
        root = obj
        while root.parent:
            root = root.parent
        if root.name.startswith("Today"):
            obj.hide_render = True
        obj["actual_model_geometry"] = True
    scene = setup(args.width, args.samples)
    scene.render.threads = 2
    scene.cycles.transparent_max_bounces = 16
    scene.view_settings.exposure = 0.35
    bg, sun = storm_sky(args.frames)
    cam = camera((-1850, -980, 76), (400, 200, 170), 32)
    key(cam, "location", (-1850, -980, 76), 1)
    key(cam, "location", (-1750, -930, 82), args.frames)
    # Keep original actual water topology; only its optical response gets rain ripples.
    for obj in scene.objects:
        root = obj
        while root.parent:
            root = root.parent
        if obj.type != "MESH" or "water" not in root.name.lower():
            continue
        for mat in obj.data.materials:
            if not mat.use_nodes:
                continue
            principled = mat.node_tree.nodes.get("Principled BSDF")
            if not principled:
                continue
            principled.inputs["Roughness"].default_value = 0.21
            coord = mat.node_tree.nodes.new("ShaderNodeTexCoord")
            noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 0.085
            mat.node_tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
            bump = mat.node_tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.25
            bump.inputs["Distance"].default_value = 0.4
            mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            mat.node_tree.links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    flash_frame = weather(args.frames)
    # A momentary distant flash, with no hazard impact or destruction.
    sun.energy = 1.0
    sun.keyframe_insert(data_path="energy", frame=flash_frame)
    sun.energy = 0.45
    sun.keyframe_insert(data_path="energy", frame=flash_frame + 1)
    for obj in (cam,):
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--frames", type=int, default=28)
    parser.add_argument("--frame", type=int)
    parser.add_argument("--cropped", action="store_true", help="Source already covers the skyline window")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.source
    if not args.cropped:
        source = args.out.parent / "skyline.glb"
        if not source.exists():
            crop(args.source, source, (200, -400), 3400)
        else:
            with args.source.open("rb") as source_handle:
                original_hash = hashlib.file_digest(source_handle, "sha256").hexdigest()
            saved = json.loads(source.with_suffix(".json").read_text())
            if saved["source_sha256"] != original_hash:
                raise ValueError("Cached skyline belongs to a different source; use a fresh output directory")
    scene = build(args, source)
    timings = []
    for frame in [args.frame] if args.frame else range(1, args.frames + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"{frame:04d}.png")
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": frame, "seconds": round(time.monotonic() - start, 3)})
    with args.source.open("rb") as source_handle:
        source_hash = hashlib.file_digest(source_handle, "sha256").hexdigest()
    receipt = {"source": str(args.source), "source_sha256": source_hash,
               "crop": str(source), "native_fps": FPS, "frames": args.frames, "width": args.width,
               "height": scene.render.resolution_y, "seconds": args.frames / FPS,
               "samples": args.samples, "threads": 2, "timings": timings,
               "weather": "Authored moving cloud shelf, darkening daylight, first rain and distant lightning",
               "cloud_mapping_location": [[0.5, 0, 0], [-0.4, 0, 0]],
               "geometry": "Original current-city houses and trees, retained triangles and materials"}
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
