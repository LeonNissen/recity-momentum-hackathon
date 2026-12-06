"""Historical timing prototype; use quality.py for the native-1080p/64-sample handover."""

import argparse
import json
import time
from pathlib import Path

import bpy
from mathutils import Vector

SHOTS = json.loads(Path(__file__).with_name("cameras.json").read_text())["shots"]


def atmosphere():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Seattle low overcast")
    world.use_nodes = True
    scene.world = world
    n, links = world.node_tree.nodes, world.node_tree.links
    coords = n.new("ShaderNodeTexCoord")
    stretch = n.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1, 1, 7)
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 5
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.10, 0.12, 0.15, 1)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (0.31, 0.34, 0.37, 1)
    links.new(coords.outputs["Normal"], stretch.inputs[0])
    links.new(stretch.outputs[0], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    vertical = n.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Normal"], vertical.inputs[0])
    height = n.new("ShaderNodeMath")
    height.operation = "ABSOLUTE"
    links.new(vertical.outputs["Z"], height.inputs[0])
    fade = n.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.08
    fade.inputs["From Max"].default_value = 0.4
    links.new(height.outputs[0], fade.inputs["Value"])
    horizon = n.new("ShaderNodeMixRGB")
    horizon.inputs[1].default_value = (0.18, 0.21, 0.24, 1)
    links.new(fade.outputs[0], horizon.inputs[0])
    links.new(ramp.outputs["Color"], horizon.inputs[2])
    links.new(horizon.outputs[0], n.get("Background").inputs["Color"])
    n.get("Background").inputs["Strength"].default_value = 1
    # Mist is a render pass, avoiding expensive volumes under six concurrent renders.
    bpy.context.view_layer.use_pass_mist = True
    bpy.context.view_layer.use_pass_z = True
    world.mist_settings.start = 1800
    world.mist_settings.depth = 4500
    world.mist_settings.falloff = "LINEAR"
    scene.use_nodes = True
    nodes, links = scene.node_tree.nodes, scene.node_tree.links
    nodes.clear()
    source = nodes.new("CompositorNodeRLayers")
    mix = nodes.new("CompositorNodeMixRGB")
    mix.inputs[2].default_value = (0.18, 0.21, 0.24, 1)
    geometry = nodes.new("CompositorNodeMath")
    geometry.operation = "LESS_THAN"
    geometry.inputs[1].default_value = 1000000
    links.new(source.outputs["Depth"], geometry.inputs[0])
    mist = nodes.new("CompositorNodeMath")
    mist.operation = "MULTIPLY"
    links.new(source.outputs["Mist"], mist.inputs[0])
    links.new(geometry.outputs[0], mist.inputs[1])
    links.new(mist.outputs[0], mix.inputs[0])
    links.new(source.outputs["Image"], mix.inputs[1])
    out = nodes.new("CompositorNodeComposite")
    links.new(mix.outputs[0], out.inputs[0])
    light = bpy.data.lights.new("Diffuse light through cloud", "SUN")
    light.energy = 0.6
    light.angle = 0.65
    light.color = (0.75, 0.82, 0.9)
    obj = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(obj)
    obj.rotation_euler = Vector((0.2, -0.4, -1)).to_track_quat("-Z", "Y").to_euler()


def wet_water():
    """Change only the look of the model's original water surface."""
    mat = bpy.data.materials.new("Cold rain on Elliott Bay")
    mat.use_nodes = True
    n, links = mat.node_tree.nodes, mat.node_tree.links
    p = n.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (0.052, 0.075, 0.085, 1)
    p.inputs["Roughness"].default_value = 0.29
    p.inputs["Metallic"].default_value = 0.28
    geom = n.new("ShaderNodeNewGeometry")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.045
    noise.inputs["Detail"].default_value = 2
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.8
    links.new(geom.outputs["Position"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], p.inputs["Normal"])
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name.startswith(("Lakes and Sound", "Sound beyond city")):
            obj.data.materials.clear()
            obj.data.materials.append(mat)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shots", default="helicopter,water")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--samples", type=int, default=4)
    parser.add_argument("--fps", type=int, default=8)
    parser.add_argument("--seconds", type=float, default=4.5)
    parser.add_argument("--still", type=int)
    args = parser.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("seattle-2080.glb", "seattle-today-delta.glb"):
        bpy.ops.import_scene.gltf(filepath=str((args.source / name).resolve()), merge_vertices=False)
    scene = bpy.context.scene
    phases = set()
    for obj in scene.objects:
        root = obj
        while root.parent:
            root = root.parent
        phases.add(root.get("phase"))
    assert phases == {"shared", "today"}, phases
    atmosphere()
    wet_water()
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 12
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.use_persistent_data = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.15
    data = bpy.data.cameras.new("Documentary slow flight")
    data.clip_start, data.clip_end = 0.5, 500000
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    count = round(args.fps * args.seconds)
    report = {"settings": vars(args) | {"source": str(args.source), "out": str(args.out)}, "phases": sorted(phases), "frames": []}
    for shot in args.shots.split(","):
        config = SHOTS[shot]
        folder = args.out / shot
        folder.mkdir(parents=True, exist_ok=True)
        data.lens = config["lens"]
        for frame in ([args.still] if args.still else range(1, count + 1)):
            t = (frame - 1) / max(1, count - 1)
            camera.location = Vector(config["start"]).lerp(Vector(config["end"]), t)
            camera.rotation_euler = (Vector(config["target"]) - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.frame_set(frame)
            scene.render.filepath = str((folder / f"{frame:04}.png").resolve())
            start = time.monotonic()
            bpy.ops.render.render(write_still=True)
            report["frames"].append({"shot": shot, "frame": frame, "seconds": round(time.monotonic() - start, 3)})
            (args.out / "render.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
