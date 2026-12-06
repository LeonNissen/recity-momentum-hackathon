"""Pack a physical storm-approach scene for the authorised Modal quality render

Real current exported Seattle geometry is retained. Cloud volumes, wind-driven rain,
water response and distant intracloud lightning are illustrative weather.
The saved scene is 1080p, 24 fps, 64 samples or higher; local previews are separate.
"""

import argparse
import hashlib
import importlib.util
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(ROOT / "film"))
from crop_city import crop  # noqa: E402
from rough_scene import box, camera, key, mesh, setup  # noqa: E402
from context import fit_context  # noqa: E402

FPS, FRAMES = 24, 84
EYE = Vector((-1350, -1150, 140))
TARGET = Vector((450, 800, 145))


def volume_material(name, density, detail=3.0, envelope=True):
    """A tapered three-dimensional density field; never a camera-facing sky card"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, links = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    output = n.new("ShaderNodeOutputMaterial")
    volume = n.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1)
    volume.inputs["Anisotropy"].default_value = 0.38 if envelope else 0.65
    if envelope:
        coord = n.new("ShaderNodeTexCoord")
        noise = n.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = detail
        noise.inputs["Detail"].default_value = 4
        noise.inputs["Roughness"].default_value = 0.7
        links.new(coord.outputs["Generated"], noise.inputs["Vector"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[1].position = 0.69
        ramp.color_ramp.elements[1].color = (density,) * 3 + (1,)
        links.new(noise.outputs["Fac"], ramp.inputs[0])
        distance = n.new("ShaderNodeVectorMath")
        distance.operation = "DISTANCE"
        distance.inputs[1].default_value = (0.5, 0.5, 0.5)
        links.new(coord.outputs["Generated"], distance.inputs[0])
        edge = n.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value = 0.30
        edge.inputs["From Max"].default_value = 0.54
        edge.inputs["To Min"].default_value = 1
        edge.inputs["To Max"].default_value = 0
        edge.clamp = True
        links.new(distance.outputs["Value"], edge.inputs["Value"])
        multiply = n.new("ShaderNodeMath")
        multiply.operation = "MULTIPLY"
        links.new(edge.outputs["Result"], multiply.inputs[0])
        links.new(ramp.outputs["Color"], multiply.inputs[1])
        links.new(multiply.outputs[0], volume.inputs["Density"])
    else:
        volume.inputs["Density"].default_value = density
    links.new(volume.outputs["Volume"], output.inputs["Volume"])
    return mat


def physical_weather(scene):
    # The same licensed real overcast sky as the Rain Grove close shot supplies
    # coherent illumination/reflections; thin moving 3D banks remain in front.
    world = bpy.data.worlds.new("Real overcast sky beyond physical cloud shelf")
    world.use_nodes = True
    scene.world = world
    background = world.node_tree.nodes.get("Background")
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(PRIMARY / "runs/film/v4-scenes/storm-approach/quality/kloofendal_overcast_puresky_4k.hdr"))
    coord = world.node_tree.nodes.new("ShaderNodeTexCoord")
    mapping = world.node_tree.nodes.new("ShaderNodeMapping")
    world.node_tree.links.new(coord.outputs["Normal"], mapping.inputs["Vector"])
    world.node_tree.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    world.node_tree.links.new(env.outputs["Color"], background.inputs["Color"])
    for frame, angle, strength in [(1, 1.7, 0.48), (FRAMES, 1.64, 0.28)]:
        mapping.inputs["Rotation"].default_value.z = angle
        mapping.inputs["Rotation"].keyframe_insert(data_path="default_value", frame=frame)
        background.inputs["Strength"].default_value = strength
        background.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
    # Keep the camera outside the cloud footprint. Overlapping tapered banks give
    # depth and a broken rolling edge instead of an enclosing black ceiling.
    banks = []
    for index, (position, scale, density, detail) in enumerate([
        ((-1500, 3000, 1070), (2200, 6700, 300), 0.0008, 4.5),
        ((500, 3600, 1320), (3900, 7400, 810), 0.0006, 5.2),
        ((2400, 4600, 1560), (4200, 8000, 950), 0.0005, 4.8),
        ((-2400, 5000, 1770), (4600, 8600, 1050), 0.0005, 5.0),
    ]):
        banks.append(box(f"Physical rolling cloud bank {index}", position, scale,
                         volume_material(f"Three-dimensional cloud density {index}", density, detail)))
    for obj in banks:
        initial = obj.location.copy()
        key(obj, "location", initial, 1)
        key(obj, "location", initial + Vector((1000, 0, -65)), FRAMES)
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
    mist = box("Distant rain curtain volume", (300, 1250, 170), (3300, 3800, 420),
               volume_material("Fine tapered distant rain haze", 0.000035, detail=2.5, envelope=True))
    key(mist, "location", mist.location.copy(), 1)
    key(mist, "location", mist.location + Vector((280, 0, 0)), FRAMES)
    # Broad sources avoid the hard toy-model shadows of the rejected draft.
    sun_data = bpy.data.lights.new("Diffused daylight through shelf", "SUN")
    sun_data.energy, sun_data.angle = 1.1, math.radians(24)
    for frame, energy in [(1, 1.5), (FRAMES, 0.45)]:
        sun_data.energy = energy
        sun_data.keyframe_insert(data_path="energy", frame=frame)
    sun_data.color = (0.78, 0.86, 1.0)
    sun = bpy.data.objects.new(sun_data.name, sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((0.45, 0.5, -1)).to_track_quat("-Z", "Y").to_euler()
    fill_data = bpy.data.lights.new("Large soft silver light over the bay", "AREA")
    fill_data.energy, fill_data.shape, fill_data.size = 4.0e6, "DISK", 850
    fill_data.color = (0.85, 0.91, 1)
    fill = bpy.data.objects.new(fill_data.name, fill_data)
    scene.collection.objects.link(fill)
    fill.location = (-900, -1500, 500)
    fill.rotation_euler = (Vector((300, 500, 0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    # Lightning illuminates the cloud from within rather than a drawn white zigzag.
    flash_data = bpy.data.lights.new("Distant intracloud lightning", "POINT")
    flash_data.shadow_soft_size = 140
    flash_data.color = (0.68, 0.79, 1)
    flash = bpy.data.objects.new(flash_data.name, flash_data)
    scene.collection.objects.link(flash)
    flash.location = (420, 3600, 1320)
    for frame, energy in [(1, 0), (61, 0), (62, 1.4e8), (63, 0), (65, 0.5e8), (66, 0), (FRAMES, 0)]:
        flash_data.energy = energy
        flash_data.keyframe_insert(data_path="energy", frame=frame)
    for curve in flash_data.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "CONSTANT"


def optical_water(scene):
    processed = set()
    for obj in scene.objects:
        root = obj
        while root.parent:
            root = root.parent
        if obj.type != "MESH" or "water" not in root.name.lower():
            continue
        for mat in obj.data.materials:
            if mat.name in processed or not mat.use_nodes:
                continue
            processed.add(mat.name)
            n, links = mat.node_tree.nodes, mat.node_tree.links
            principled = n.get("Principled BSDF")
            if not principled:
                continue
            for connection in list(principled.inputs["Base Color"].links):
                links.remove(connection)
            principled.inputs["Base Color"].default_value = (0.014, 0.045, 0.052, 1)
            principled.inputs["Metallic"].default_value = 0
            principled.inputs["Roughness"].default_value = 0.105
            principled.inputs["IOR"].default_value = 1.333
            principled.inputs["Transmission Weight"].default_value = 0.05
            coord = n.new("ShaderNodeTexCoord")
            wave = n.new("ShaderNodeTexNoise")
            wave.inputs["Scale"].default_value = 0.55
            wave.inputs["Detail"].default_value = 3.5
            links.new(coord.outputs["Object"], wave.inputs["Vector"])
            bump = n.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.35
            bump.inputs["Distance"].default_value = 0.18
            links.new(wave.outputs["Fac"], bump.inputs["Height"])
            fine = n.new("ShaderNodeTexNoise")
            fine.inputs["Scale"].default_value = 9
            links.new(coord.outputs["Object"], fine.inputs["Vector"])
            micro = n.new("ShaderNodeBump")
            micro.inputs["Strength"].default_value = 0.12
            micro.inputs["Distance"].default_value = 0.009
            links.new(fine.outputs["Fac"], micro.inputs["Height"])
            links.new(bump.outputs["Normal"], micro.inputs["Normal"])
            links.new(micro.outputs["Normal"], principled.inputs["Normal"])


def rain_volume(scene):
    """Actual glass droplets moving through the near camera volume, blurred in Cycles"""
    rng = random.Random(6606)
    mat = bpy.data.materials.new("Physical first rain droplets")
    mat.use_nodes = True
    n, links = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    glass = n.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.84, 0.94, 1, 1)
    glass.inputs["Roughness"].default_value = 0.08
    glass.inputs["IOR"].default_value = 1.333
    output = n.new("ShaderNodeOutputMaterial")
    links.new(glass.outputs[0], output.inputs[0])
    forward = (TARGET - EYE).normalized()
    forward.z = 0
    forward.normalize()
    side = Vector((forward.y, -forward.x, 0))
    shape = [Vector(v) for v in [(0, 0, 0.012), (0.003, 0, 0), (0, 0.003, 0),
                                (-0.003, 0, 0), (0, -0.003, 0), (0, 0, -0.012)]]
    faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1),
             (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    vertices, triangles = [], []
    for _ in range(10000):
        centre = EYE + forward * rng.uniform(8, 90) + side * rng.uniform(-55, 55)
        centre.z += rng.uniform(-25, 75)
        offset = len(vertices)
        vertices.extend(tuple(centre + point) for point in shape)
        triangles.extend(tuple(offset + index for index in face) for face in faces)
    rain = mesh("Physical moving near-camera rain volume", vertices, triangles, mat)
    key(rain, "location", (0, 0, 8), 1)
    key(rain, "location", (12.25, 0, -23.5), FRAMES)
    key(rain, "hide_render", True, 1)
    key(rain, "hide_render", False, 25)
    for curve in rain.animation_data.action.fcurves:
        if curve.data_path == "location":
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"


def build(args, source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=False)
    scene = setup(1920, args.samples)
    scene.render.threads = 2
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 8, 3
    scene.cycles.glossy_bounces, scene.cycles.transmission_bounces = 4, 6
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.volume_bounces, scene.cycles.volume_step_rate = 4, 0.75
    scene.cycles.volume_max_steps = 1024
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.pixel_filter_type, scene.cycles.filter_width = "BLACKMAN_HARRIS", 1.5
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.65
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35
    scene.unit_settings.system = "METRIC"
    cam = camera(EYE, TARGET, 32)
    cam.data.clip_end = 350000
    for frame, shift in [(1, Vector((0, 0, 0))), (FRAMES, Vector((42, 30, 2)))]:
        eye = EYE + shift
        cam.location = eye
        cam.rotation_euler = (TARGET - eye).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    for curve in cam.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    physical_weather(scene)
    optical_water(scene)
    rain_volume(scene)
    scene.frame_set(1)
    sys.path.insert(0, str(args.look_helper.parent))
    spec = importlib.util.spec_from_file_location("storm_shared_look", args.look_helper)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    scene.view_layers[0].update()
    shared = helper.apply(scene, model_commit=args.model_commit, required_commit=args.required_model_commit,
                          terrain_path=args.terrain, mode="storm", focus=TARGET,
                          hdri=PRIMARY / "runs/film/v4-scenes/storm-approach/quality/kloofendal_overcast_puresky_4k.hdr",
                          samples=args.samples, rain=False)
    scene["regional_terrain"] = json.dumps(shared["terrain"])
    crop_info = json.loads(source.with_suffix(".json").read_text())
    centre_x, centre_y = crop_info["centre_model_m"]
    radius = crop_info["radius_m"]
    fit_context(scene, (centre_x - radius, centre_x + radius, centre_y - radius, centre_y + radius), args.terrain)
    # Restore shot-specific sky orientation and broad skyline focus after the
    # shared material/AA/grade/fog/terrain contract has been applied.
    world_nodes, world_links = scene.world.node_tree.nodes, scene.world.node_tree.links
    coord = next(node for node in world_nodes if node.type == "TEX_COORD")
    mapping = next(node for node in world_nodes if node.type == "MAPPING")
    world_links.new(coord.outputs["Normal"], mapping.inputs["Vector"])
    background = world_nodes.get("Background")
    for frame, angle, strength in [(1, 1.7, 0.48), (FRAMES, 1.64, 0.28)]:
        mapping.inputs["Rotation"].default_value.z = angle
        mapping.inputs["Rotation"].keyframe_insert(data_path="default_value", frame=frame)
        background.inputs["Strength"].default_value = strength
        background.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
    cam.data.dof.use_dof = False
    cam.data.clip_end = 350000
    # apply() replaces lights; restore the authored distant intracloud flash.
    flash_data = bpy.data.lights.new("Distant intracloud lightning after shared look", "POINT")
    flash_data.shadow_soft_size, flash_data.color = 140, (0.68, 0.79, 1)
    flash = bpy.data.objects.new(flash_data.name, flash_data)
    scene.collection.objects.link(flash)
    flash.location = (420, 3600, 1320)
    for frame, energy in [(1, 0), (61, 0), (62, 1.4e8), (63, 0), (65, 0.5e8), (66, 0), (FRAMES, 0)]:
        flash_data.energy = energy
        flash_data.keyframe_insert(data_path="energy", frame=frame)
    for curve in flash_data.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "CONSTANT"
    scene.cycles.device = "GPU"
    scene["storm_illustration"] = "Physical visual weather only; not a spatial forecast, hydraulic event or impact simulation"
    scene["model_geometry"] = "Original current browser-detail export triangles and trees from the stated producer revision, no replacement buildings"
    scene["source_model_commit"] = args.model_commit or "Unspecified: quality prototype only"
    scene.render.filepath = "//frames/"
    return scene


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def use_local_metal(scene):
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    enabled = []
    for device in preferences.devices:
        device.use = device.type == "METAL"
        if device.use:
            enabled.append(device.name)
    if not enabled:
        raise RuntimeError("Native quality proof requires the verified local Metal GPU; no CPU fallback")
    scene.cycles.device = "GPU"
    return enabled


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--save-blend", type=Path)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--frame", type=int, help="Render only a composition pilot, never the full CPU animation")
    p.add_argument("--preview-width", type=int, default=1920)
    p.add_argument("--preview-samples", type=int, default=64)
    p.add_argument("--cropped", action="store_true")
    p.add_argument("--model-commit", help="Actual producer revision of the model export")
    p.add_argument("--terrain", type=Path, required=True)
    p.add_argument("--terrain-helper", type=Path, required=True)
    p.add_argument("--look-helper", type=Path, required=True)
    p.add_argument("--required-model-commit", required=True)
    args = p.parse_args()
    if args.terrain_helper.resolve() != (args.look_helper.parent / "terrain.py").resolve():
        p.error("Use the terrain.py paired with the shared look helper")
    if args.save_blend and not args.model_commit:
        p.error("Supply --model-commit with the actual export producer revision when packing")
    if args.samples < 64:
        p.error("Quality floor is64samples; use --preview-samples for a local composition pilot")
    if args.frame and (args.preview_width < 1920 or args.preview_samples < 64):
        p.error("Native quality proof floor is1920x1080 and64samples")
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.source if args.cropped else args.out / "city-film.glb"
    if not args.cropped:
        if not source.exists():
            crop(args.source, source, (200, -400), 3400)
        elif json.loads(source.with_suffix(".json").read_text())["source_sha256"] != sha256(args.source):
            raise ValueError("Cached crop belongs to a different model; use a fresh output folder")
    scene = build(args, source)
    receipt = {"source": str(args.source), "source_sha256": sha256(args.source), "crop": str(source),
               "crop_sha256": sha256(source), "native_fps": FPS, "frames": FRAMES, "seconds": FRAMES / FPS,
               "width": 1920, "height": 1080, "samples": args.samples,
               "quality": "Physical cloud volumes, glass rain with true motion blur, reflective original water",
               "source_script_sha256": sha256(Path(__file__))}
    receipt["model_source_commit"] = args.model_commit
    receipt["required_model_commit"] = args.required_model_commit
    receipt["shared_look"] = json.loads(scene["shared_look_receipt"])
    receipt["shared_look_helper_sha256"] = sha256(args.look_helper)
    if args.terrain:
        receipt["terrain"] = {"path": str(args.terrain), "sha256": sha256(args.terrain),
                              "helper_sha256": sha256(args.terrain_helper),
                              "placement": json.loads(scene["regional_terrain"])}
    crop_receipt = source.with_suffix(".json")
    if crop_receipt.exists():
        receipt["original_geometry_crop_receipt"] = json.loads(crop_receipt.read_text())
    receipt["sky_asset"] = {"name": "Kloofendal Overcast Pure Sky", "creator": "Greg Zaal / Poly Haven",
                            "licence": "CC0", "source": "https://polyhaven.com/a/kloofendal_overcast_puresky",
                            "sha256": sha256(PRIMARY / "runs/film/v4-scenes/storm-approach/quality/kloofendal_overcast_puresky_4k.hdr")}
    bpy.data.texts.new("Storm source and render receipt.json").write(json.dumps(receipt, indent=2))
    if args.save_blend:
        args.save_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        missing = [image.name for image in bpy.data.images if image.source == "FILE" and not image.packed_file]
        if missing:
            raise RuntimeError(f"Images were not packed: {missing}")
        scene.frame_set(1)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend.resolve()), compress=True)
        receipt["blend"] = str(args.save_blend.resolve())
        receipt["blend_sha256"] = sha256(args.save_blend)
    if args.frame:
        scene.render.resolution_x = args.preview_width
        scene.render.resolution_y = args.preview_width * 9 // 16
        scene.cycles.samples = args.preview_samples
        devices = use_local_metal(scene)
        scene.frame_set(args.frame)
        scene.render.filepath = str(args.out / f"pilot-{args.frame:04d}.png")
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt["local_native_quality_proof"] = {"frame": args.frame, "width": args.preview_width,
                                               "samples": args.preview_samples,
                                               "metal_devices": devices,
                                               "seconds": round(time.monotonic() - start, 3)}
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
