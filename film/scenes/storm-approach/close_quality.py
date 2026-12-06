"""Packed physical-weather Rain Grove scene for the shared Modal renderer.

Current city/landmark geometry is retained; near tree detail, people and weather
are illustrative. No noise texture is connected to the visible world background.
"""

import argparse
import hashlib
import json
import math
import random
import sys
import importlib.util
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path[:0] = [str(HERE), str(ROOT / "film")]
import close as staging  # noqa: E402
from real_scene import add_tree  # noqa: E402
from rough_scene import key, material, mesh  # noqa: E402
from context import fit_context  # noqa: E402

FPS, FRAMES, DECK = 24, 84, 19.7
RNG = random.Random(60664)
ASSETS = PRIMARY / "runs/film/assets"


def tree_template():
    with bpy.data.libraries.load(str(ASSETS / "pine_tree_01_1k.blend"), link=False) as (source, target):
        assert "pine_tree_01_a_LOD0" in source.objects
        target.objects = ["pine_tree_01_a_LOD0"]
    for image in bpy.data.images:
        if image.source == "FILE" and image.filepath and (local := ASSETS / Path(image.filepath).name).exists():
            image.filepath = str(local)
            image.reload()
    return target.objects[0]


def smooth_animation():
    for action in bpy.data.actions:
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                point.co.x = 1 + (point.co.x - 1) * (FRAMES - 1) / 27
                point.handle_left.x = point.co.x
                point.handle_right.x = point.co.x
                point.interpolation = "LINEAR"


def physical_sky(scene, centre):
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or obj.name.startswith("First rain"):
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Soft overcast ambience — volumes make the clouds")
    world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    env = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(PRIMARY / "runs/film/v4-scenes/storm-approach/quality/kloofendal_overcast_puresky_4k.hdr"))
    coords = world.node_tree.nodes.new("ShaderNodeTexCoord")
    rotation = world.node_tree.nodes.new("ShaderNodeMapping")
    # World environments use the ray direction; no generated geometry substitute.
    world.node_tree.links.new(coords.outputs["Normal"], rotation.inputs["Vector"])
    world.node_tree.links.new(rotation.outputs["Vector"], env.inputs["Vector"])
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    for frame, angle, strength in [(1, 1.7, 0.48), (FRAMES, 1.64, 0.28)]:
        rotation.inputs["Rotation"].default_value.z = angle
        rotation.inputs["Rotation"].keyframe_insert(data_path="default_value", frame=frame)
        bg.inputs["Strength"].default_value = strength
        bg.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
    cloud = bpy.data.materials.new("Three-dimensional condensed cloud volume")
    cloud.use_nodes = True
    n, links = cloud.node_tree.nodes, cloud.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    volume = n.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (0.95, 0.97, 1, 1)
    volume.inputs["Anisotropy"].default_value = 0.25
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 4.5
    noise.inputs["Roughness"].default_value = 0.68
    coords = n.new("ShaderNodeTexCoord")
    links.new(coords.outputs["Generated"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.012, 0.012, 0.012, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    subtract = n.new("ShaderNodeVectorMath")
    subtract.operation = "SUBTRACT"
    subtract.inputs[1].default_value = (0.5, 0.5, 0.5)
    links.new(coords.outputs["Generated"], subtract.inputs[0])
    length = n.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    links.new(subtract.outputs[0], length.inputs[0])
    fade = n.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.12
    fade.inputs["From Max"].default_value = 0.5
    fade.inputs["To Min"].default_value = 1
    fade.inputs["To Max"].default_value = 0
    links.new(length.outputs["Value"], fade.inputs["Value"])
    multiply = n.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    links.new(ramp.outputs[0], multiply.inputs[0])
    links.new(fade.outputs["Result"], multiply.inputs[1])
    links.new(multiply.outputs[0], volume.inputs["Density"])
    links.new(volume.outputs["Volume"], out.inputs["Volume"])
    # Overlapping closed ellipsoids provide a real, shadow-casting cloud front.
    for i in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
        obj = bpy.context.object
        obj.name = "Physical moving cloud shelf"
        obj.data.materials.append(cloud)
        obj.scale = (RNG.uniform(150, 260), RNG.uniform(150, 240), RNG.uniform(25, 50))
        start = centre + Vector((-360 + i % 4 * 200, 320 + i // 4 * 200, RNG.uniform(150, 185)))
        key(obj, "location", start, 1)
        key(obj, "location", start + Vector((180, 0, -12)), FRAMES)
    sun_data = bpy.data.lights.new("Sun diffused by the storm front", "SUN")
    sun_data.angle, sun_data.color = 0.45, (0.79, 0.86, 1)
    sun = bpy.data.objects.new(sun_data.name, sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (0.4, -0.7, -0.4)
    for frame, energy in [(1, 1.5), (FRAMES, 0.45)]:
        sun_data.energy = energy
        sun_data.keyframe_insert(data_path="energy", frame=frame)
    # A broad reflected sky opening lights the wet figures and timber softly.
    data = bpy.data.lights.new("Broad soft sky opening", "AREA")
    data.energy, data.shape, data.size = 1300, "DISK", 10
    data.color = (0.76, 0.84, 1)
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    obj.location = centre + Vector((-7, -4, 10))
    obj.rotation_euler = (centre + Vector((0, 0, 1)) - obj.location).to_track_quat("-Z", "Y").to_euler()


def soften_and_wet(scene, roots):
    for root in roots:
        for obj in root.children_recursive:
            if obj.type != "MESH":
                continue
            # glTF hard normals split adjacent vertices; weld before subdivision
            # so the modifier rounds a connected body rather than separate faces.
            data = bmesh.new()
            data.from_mesh(obj.data)
            bmesh.ops.remove_doubles(data, verts=list(data.verts), dist=0.0001)
            data.to_mesh(obj.data)
            data.free()
            sub = obj.modifiers.new("Rounded original character silhouette", "SUBSURF")
            sub.subdivision_type, sub.levels, sub.render_levels = "CATMULL_CLARK", 2, 2
            for face in obj.data.polygons:
                face.use_smooth = True
            for mat in obj.data.materials:
                if mat.use_nodes and (p := mat.node_tree.nodes.get("Principled BSDF")):
                    p.inputs["Roughness"].default_value = 0.53
                    p.inputs["Coat Weight"].default_value = 0.13
    for obj in list(scene.objects):
        if obj.type == "MESH" and obj.name.startswith("Rain Grove climbers"):
            data = bmesh.new()
            data.from_mesh(obj.data)
            bmesh.ops.remove_doubles(data, verts=list(data.verts), dist=0.0001)
            data.to_mesh(obj.data)
            data.free()
            sub = obj.modifiers.new("Rounded living foliage on original collector", "SUBSURF")
            sub.levels, sub.render_levels = 2, 2
            for face in obj.data.polygons:
                face.use_smooth = True
        if obj.type != "MESH" or not obj.name.startswith(("Rain Grove timber", "Rain Grove skywalk")):
            continue
        bevel = obj.modifiers.new("Small real edge highlights", "BEVEL")
        bevel.width, bevel.segments = 0.035, 3
        for i, original in enumerate(obj.data.materials):
            mat = original.copy()
            obj.data.materials[i] = mat
            if not mat.use_nodes or not (p := mat.node_tree.nodes.get("Principled BSDF")):
                continue
            p.inputs["Roughness"].default_value = 0.23
            p.inputs["Coat Weight"].default_value = 0.82
            p.inputs["Coat Roughness"].default_value = 0.07
            noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 85
            bump = mat.node_tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16
            bump.inputs["Distance"].default_value = 0.001
            mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            mat.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    for mat in list(bpy.data.materials):
        if mat.name.split(".")[0] not in ("water", "pond") or not mat.use_nodes:
            continue
        p = mat.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (0.024, 0.075, 0.085, 1)
        p.inputs["Metallic"].default_value = 0
        p.inputs["IOR"].default_value = 1.333
        p.inputs["Transmission Weight"].default_value = 0.28
        p.inputs["Roughness"].default_value = 0.08
        coords = mat.node_tree.nodes.new("ShaderNodeTexCoord")
        noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.8
        noise.inputs["Detail"].default_value = 4
        mat.node_tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
        wave = mat.node_tree.nodes.new("ShaderNodeTexWave")
        wave.wave_type, wave.bands_direction = "BANDS", "X"
        wave.inputs["Scale"].default_value = 0.65
        wave.inputs["Distortion"].default_value = 5
        mat.node_tree.links.new(coords.outputs["Object"], wave.inputs["Vector"])
        for frame, phase in [(1, 0), (FRAMES, 2.8)]:
            wave.inputs["Phase Offset"].default_value = phase
            wave.inputs["Phase Offset"].keyframe_insert(data_path="default_value", frame=frame)
        combine = mat.node_tree.nodes.new("ShaderNodeMath")
        combine.operation = "MULTIPLY_ADD"
        combine.inputs[1].default_value = 0.35
        mat.node_tree.links.new(wave.outputs["Color"], combine.inputs[0])
        mat.node_tree.links.new(noise.outputs["Fac"], combine.inputs[2])
        bump = mat.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.07
        mat.node_tree.links.new(combine.outputs[0], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])


def detail_nearby_trees(scene, centre):
    """Place fuller CC0 instances at original exported tree-card centres."""
    locations = []
    for obj in list(scene.objects):
        if obj.type != "MESH" or not obj.name.startswith("Planting"):
            continue
        if not any(m.name.split(".")[0] == "foliage" for m in obj.data.materials):
            continue
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        dx = max(min(p.x for p in corners) - centre.x, 0, centre.x - max(p.x for p in corners))
        dy = max(min(p.y for p in corners) - centre.y, 0, centre.y - max(p.y for p in corners))
        if dx * dx + dy * dy > 8100:
            continue
        # Recover each actual vertical card from its two triangles' shared edge.
        # Cropping may leave partial cards at the boundary, so vertex-index strides
        # would lose alignment and produce invented centres further into the tile.
        edges = {}
        cards = []
        for face in obj.data.polygons:
            if len(face.vertices) != 3:
                continue
            points = [obj.matrix_world @ obj.data.vertices[i].co for i in face.vertices]
            middle = sum(points, Vector()) / 3
            if (middle.x - centre.x) ** 2 + (middle.y - centre.y) ** 2 > 8100:
                continue
            ids = list(face.vertices)
            for a, b in zip(ids, ids[1:] + ids[:1]):
                edge = tuple(sorted((a, b)))
                if edge in edges:
                    quad = set(ids) | set(edges[edge])
                    if len(quad) == 4:
                        cards.append(quad)
                else:
                    edges[edge] = ids
        for card in cards:
            points = [obj.matrix_world @ obj.data.vertices[i].co for i in card]
            lo = Vector(tuple(min(v[a] for v in points) for a in range(3)))
            hi = Vector(tuple(max(v[a] for v in points) for a in range(3)))
            at = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
            distance = (Vector((at.x, at.y, centre.z)) - centre).length
            if 5 < distance < 55 and 7 < hi.z - lo.z < 35:
                if all((at - old[0]).length > 5 for old in locations):
                    locations.append((at, hi.z - lo.z))
    locations.sort(key=lambda item: (item[0] - centre).length)
    template = tree_template()
    for at, height in locations[:12]:
        obj = add_tree(template, at, max(24, min(32, height * 1.8)), RNG.uniform(0, math.tau))
        obj.name = "CC0 fuller tree at exported canopy centre"
        base = obj.rotation_euler.copy()
        for frame in (1, 22, 43, 64, 84):
            obj.rotation_euler = (base.x + 0.012 * math.sin(frame * 0.13), base.y + 0.018 * math.sin(frame * 0.17), base.z)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        # Additional crown detail layers reuse the identical high-detail mesh at
        # the same sourced tree centre, filling sparse LOD needles near the lens.
        for angle in (2.1, 4.2):
            crown = obj.copy()
            crown.data = obj.data
            crown.animation_data_clear()
            crown.name = "Fuller crown detail at the same original tree centre"
            scene.collection.objects.link(crown)
            crown.rotation_euler.z += angle
            crown.location.z += 0.35
            crown.scale.x *= 0.94
            crown.scale.y *= 0.94
            for frame in (1, 22, 43, 64, 84):
                crown.rotation_euler = (base.x + 0.012 * math.sin(frame * 0.13), base.y + 0.018 * math.sin(frame * 0.17), base.z + angle)
                crown.keyframe_insert(data_path="rotation_euler", frame=frame)
    scene["nearby_tree_centres"] = json.dumps([(list(at), height) for at, height in locations[:12]])
    return len(locations[:12])


def rain_and_splashes(scene, centre, forward, side):
    water = material("Clear rain water", (0.55, 0.64, 0.69), 0.07)
    p = water.node_tree.nodes.get("Principled BSDF")
    p.inputs["Transmission Weight"].default_value = 0.92
    p.inputs["IOR"].default_value = 1.333
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
    template = bpy.context.object
    template.name = "Rain droplet template — hidden"
    template.hide_render = True
    template.data.materials.append(water)
    for face in template.data.polygons:
        face.use_smooth = True
    for i in range(5000):
        obj = bpy.data.objects.new("Falling water droplet — shutter blurred", template.data)
        scene.collection.objects.link(obj)
        obj.scale = (0.0025, 0.0025, 0.006)
        at = centre + side * RNG.uniform(-5, 5) + forward * RNG.uniform(-5, 15) + Vector((0, 0, RNG.uniform(0, 35)))
        key(obj, "location", at, 1)
        key(obj, "location", at + Vector((2.1, 0, -28)), FRAMES)
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
    # Small crown meshes and expanding rings sit on the actual skywalk surface.
    for i in range(65):
        at = centre + forward * RNG.uniform(-3, 18) + side * RNG.uniform(-1.35, 1.35)
        at.z = DECK + 0.008
        points = []
        count = 20
        for ring in (0, 1):
            for j in range(count):
                a = j * math.tau / count
                radius = 0.04 if ring == 0 else 0.07
                points.append((radius * math.cos(a), radius * math.sin(a), 0 if ring == 0 else 0.028 + (j % 2) * 0.025))
        obj = mesh("Rain impact crown on wet deck", points,
                   [(j, (j + 1) % count, (j + 1) % count + count, j + count) for j in range(count)], water)
        obj.location = at
        for face in obj.data.polygons:
            face.use_smooth = True
        start = RNG.randint(-10, 8)
        for frame, scale in [(start, 0.001), (start + 2, 0.7), (start + 5, 1.2), (start + 9, 0.001)]:
            key(obj, "scale", (scale, scale, scale), frame)
        for curve in obj.animation_data.action.fcurves:
            curve.modifiers.new("CYCLES")


def build(args):
    scene, roots = staging.build(args.source, args.width, args.samples)
    smooth_animation()
    scene.render.fps, scene.frame_start, scene.frame_end = FPS, 1, FRAMES
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 8, 3
    scene.cycles.glossy_bounces, scene.cycles.transmission_bounces = 4, 6
    scene.cycles.volume_bounces, scene.cycles.transparent_max_bounces = 2, 32
    scene.cycles.volume_step_rate = 0.5
    scene.cycles.pixel_filter_type, scene.cycles.filter_width = "BLACKMAN_HARRIS", 1.5
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.65
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35
    route = json.loads(args.source.with_name("rain-grove-route.json").read_text())
    path = [Vector(p) for p in route["path"]]
    centre = Vector((*path[85], DECK))
    delta = path[86] - path[84]
    forward = Vector((delta.x, delta.y, 0)).normalized()
    side = Vector((forward.y, -forward.x, 0))
    physical_sky(scene, centre)
    soften_and_wet(scene, roots)
    count = detail_nearby_trees(scene, centre)
    rain_and_splashes(scene, centre, forward, side)
    cam = scene.camera
    cam.animation_data_clear()
    eye = centre - forward * 5.8 + side * 0.25 + Vector((0, 0, 1.50))
    target = centre + forward * 5 + Vector((0, 0, 3.1))
    cam.location, cam.rotation_euler = eye, (target - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 23
    cam.data.clip_end = 350000
    cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, 6.0, 2.8
    key(cam, "location", eye, 1)
    key(cam, "location", eye + forward * 0.45, FRAMES)
    scene.frame_set(1)
    for root in roots:
        root.location.z += DECK - staging.sole_minimum(scene, root)
    sole_checks = {}
    for frame in (1, 42, 84):
        scene.frame_set(frame)
        sole_checks[frame] = {root.name: staging.sole_minimum(scene, root) for root in roots}
        assert all(abs(z - DECK) < 0.002 for z in sole_checks[frame].values()), sole_checks
    scene["quality_sole_checks"] = json.dumps(sole_checks)
    scene.frame_set(1)
    if args.terrain:
        sys.path.insert(0, str(args.look_helper.parent))
        spec = importlib.util.spec_from_file_location("storm_shared_look", args.look_helper)
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        scene.view_layers[0].update()
        receipt = helper.apply(scene, model_commit=args.model_commit, required_commit=args.required_model_commit,
            terrain_path=args.terrain, mode="storm", hdri=PRIMARY / "runs/film/v4-scenes/storm-approach/quality/kloofendal_overcast_puresky_4k.hdr",
            focus=centre + Vector((0, 0, 1.1)), samples=max(64, args.samples), rain=False)
        scene["regional_terrain"] = json.dumps(receipt["terrain"])
        fit_context(scene, (-2300, 4700, -6200, 800), args.terrain)
        # The close pond needs small irregular ripples. The shared wide-water
        # swell's banded normal was visibly striped at this low grazing angle.
        for mat in bpy.data.materials:
            if mat.name.lower().split(".")[0] not in ("water", "pond") or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BUMP":
                    node.inputs["Strength"].default_value = 0.10
                    node.inputs["Distance"].default_value = 0.025
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Roughness"].default_value = 0.18
        # Use ray directions for a world environment. Generated coordinates are
        # for mesh surfaces and are not a photographed sky projection here.
        nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
        coord = next(n for n in nodes if n.type == "TEX_COORD")
        mapping = next(n for n in nodes if n.type == "MAPPING")
        links.new(coord.outputs["Normal"], mapping.inputs["Vector"])
        bg = nodes.get("Background")
        for frame, angle, strength in [(1, 1.7, 0.48), (FRAMES, 1.64, 0.28)]:
            mapping.inputs["Rotation"].default_value.z = angle
            mapping.inputs["Rotation"].keyframe_insert(data_path="default_value", frame=frame)
            bg.inputs["Strength"].default_value = strength
            bg.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)
        cam.data.dof.aperture_fstop = 2.8
    scene["quality_contract"] = json.dumps({"native_fps": FPS, "frames": FRAMES, "minimum_final_samples": 64,
        "source": str(args.source), "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
        "near_tree_instances": count, "weather": "Physical volumes, geometric rain with shutter blur, contact splashes",
        "illustration": "Authored storm and people, no physical hazard or forecast claim"})
    return scene


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--frame", type=int)
    p.add_argument("--save-blend", type=Path)
    p.add_argument("--terrain", type=Path)
    p.add_argument("--look-helper", type=Path)
    p.add_argument("--model-commit")
    p.add_argument("--required-model-commit")
    p.add_argument("--local-metal", action="store_true")
    args = p.parse_args()
    if args.terrain and not all((args.look_helper, args.model_commit, args.required_model_commit)):
        p.error("Terrain requires the shared look helper and verified source/required model revisions")
    args.out.mkdir(parents=True, exist_ok=True)
    scene = build(args)
    if args.save_blend:
        # Save final-quality settings even when a local low-sample pilot is requested.
        scene.cycles.samples = max(64, args.samples)
        scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
        args.save_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend.resolve()), compress=True)
    if args.frame:
        scene.render.resolution_x, scene.render.resolution_y = args.width, args.width * 9 // 16
        scene.cycles.samples = args.samples
        if args.local_metal:
            preferences = bpy.context.preferences.addons["cycles"].preferences
            preferences.compute_device_type = "METAL"
            preferences.get_devices()
            assert any(d.type == "METAL" for d in preferences.devices), "No local Metal GPU"
            for device in preferences.devices:
                device.use = device.type == "METAL"
            scene.cycles.device = "GPU"
        scene.frame_set(args.frame)
        scene.render.filepath = str(args.out / f"{args.frame:04}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
