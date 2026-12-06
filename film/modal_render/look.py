"""Reusable photographed storm lighting, wet materials, true moving rain and DOF."""
import math
import random
from pathlib import Path


def water_material(mat):
    """Dielectric water with multi-scale waves, Fresnel and coloured absorption."""
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    p = nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (.018, .085, .11, 1)
    p.inputs["Metallic"].default_value = 0
    p.inputs["Roughness"].default_value = .12
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Transmission Weight"].default_value = .72
    coords = nodes.new("ShaderNodeTexCoord")
    swell = nodes.new("ShaderNodeTexWave")
    swell.wave_type, swell.bands_direction = "BANDS", "DIAGONAL"
    swell.inputs["Scale"].default_value = .14
    swell.inputs["Distortion"].default_value = 5
    swell.inputs["Detail"].default_value = 3
    links.new(coords.outputs["Object"], swell.inputs["Vector"])
    ripple = nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 2.2
    ripple.inputs["Detail"].default_value = 4
    links.new(coords.outputs["Object"], ripple.inputs["Vector"])
    small = nodes.new("ShaderNodeBump")
    small.inputs["Strength"].default_value, small.inputs["Distance"].default_value = .3, .035
    links.new(ripple.outputs["Fac"], small.inputs["Height"])
    big = nodes.new("ShaderNodeBump")
    big.inputs["Strength"].default_value, big.inputs["Distance"].default_value = .6, .22
    links.new(swell.outputs["Color"], big.inputs["Height"])
    links.new(small.outputs["Normal"], big.inputs["Normal"])
    links.new(big.outputs["Normal"], p.inputs["Normal"])
    absorption = nodes.new("ShaderNodeVolumeAbsorption")
    absorption.inputs["Color"].default_value = (.08, .38, .5, 1)
    absorption.inputs["Density"].default_value = .045
    links.new(absorption.outputs[0], out.inputs["Volume"])
    links.new(p.outputs[0], out.inputs["Surface"])
    for frame, phase in ((1, 0), (240, 6)):
        swell.inputs["Phase Offset"].default_value = phase
        swell.inputs["Phase Offset"].keyframe_insert(data_path="default_value", frame=frame)


def apply(scene, *, model_commit, required_commit, terrain_path, hdri=None,
          mode="proposed", focus=None, samples=128, rain=True, tree_asset=None):
    """One call for Felix's seven look requirements; geometry provenance is mandatory.

    Model import must precede this call. Pass the exact export commit and freshly
    fetched required origin/main commit; a stale export fails before rendering
    """
    import bpy
    from mathutils import Vector
    try:
        from .terrain import add
    except ImportError:
        from terrain import add
    if len(model_commit) != 40 or model_commit != required_commit:
        raise ValueError("Stale or unverified model export; provide the current origin/main model commit")
    if mode not in ("proposed", "today", "storm"):
        raise ValueError("mode must be proposed, today or storm")
    if mode == "storm":
        if not hdri:
            raise ValueError("Storm look needs a photographed HDRI file")
        storm(scene, hdri, focus, rain_count=2200 if rain else 0)
    else:
        for obj in list(scene.objects):
            if obj.type == "LIGHT":
                bpy.data.objects.remove(obj, do_unlink=True)
        world = bpy.data.worlds.new("Physical Seattle daylight")
        world.use_nodes, scene.world = True, world
        n, links = world.node_tree.nodes, world.node_tree.links
        sky = n.new("ShaderNodeTexSky")
        sky.sky_type, sky.sun_disc = "NISHITA", False
        sky.sun_elevation = math.radians(18 if mode == "proposed" else 9)
        sky.sun_rotation = math.radians(235)
        bg = n.get("Background")
        links.new(sky.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = .18 if mode == "proposed" else .22
        light = bpy.data.lights.new("Low Seattle sun / soft penumbra", "SUN")
        light.energy = 3 if mode == "proposed" else .65
        light.angle = math.radians(1.5 if mode == "proposed" else 8)
        light.color = (1, .83, .65) if mode == "proposed" else (.68, .77, .9)
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.rotation_euler = Vector((.65, .45, -.6)).to_track_quat("-Z", "Y").to_euler()
    water = []
    for mat in list(bpy.data.materials):
        if mat.name.lower().split(".")[0] in ("water", "pond"):
            water_material(mat)
            water.append(mat.name)
    for obj in scene.objects:
        if obj.type == "MESH" and any(m and m.name in water for m in obj.data.materials):
            # Closed optical water volume; 20m is an authored optical depth, not surveyed bathymetry
            modifier = obj.modifiers.new("Optical water depth / illustrative 20m", "SOLIDIFY")
            modifier.thickness = 20
            modifier.offset = -1
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = max(64, samples), True
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
    scene.cycles.filter_width = 1.5
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 8, 3
    scene.cycles.glossy_bounces, scene.cycles.transmission_bounces = 4, 6
    scene.cycles.volume_bounces, scene.cycles.transparent_max_bounces = 2, 16
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, .5
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = {"proposed": .15, "today": -.25, "storm": 0}[mode]
    # Explicit saturation after AgX is left to display; scene-linear grade preserves highlights
    scene.use_nodes = True
    n, links = scene.node_tree.nodes, scene.node_tree.links
    n.clear()
    layers = n.new("CompositorNodeRLayers")
    grade = n.new("CompositorNodeHueSat")
    grade.inputs["Saturation"].default_value = 1.18 if mode != "today" else .82
    output = n.new("CompositorNodeComposite")
    links.new(layers.outputs["Image"], grade.inputs["Image"])
    links.new(grade.outputs["Image"], output.inputs["Image"])
    # Modest local ground haze; real mountains remain in their fixed compass positions
    scene.view_layers[0].update()
    horizon = add(scene, terrain_path)
    if not any(o.name == "Seattle aerial perspective" for o in scene.objects):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 6000))
        fog = bpy.context.object
        fog.name, fog.scale = "Seattle aerial perspective", (350000, 350000, 14000)
        mat = bpy.data.materials.new("Real distance extinction / authored weather")
        mat.use_nodes = True
        fn, fl = mat.node_tree.nodes, mat.node_tree.links
        fn.clear()
        out = fn.new("ShaderNodeOutputMaterial")
        scatter = fn.new("ShaderNodeVolumePrincipled")
        scatter.inputs["Density"].default_value = .000008 if mode == "proposed" else .000018
        scatter.inputs["Color"].default_value = (.6, .7, .84, 1)
        scatter.inputs["Anisotropy"].default_value = .35
        fl.new(scatter.outputs["Volume"], out.inputs["Volume"])
        fog.data.materials.append(mat)
    softened = 0
    for obj in list(scene.objects):
        if obj.type != "MESH" or (obj.matrix_world.translation-scene.camera.location).length > 35:
            continue
        if obj.find_armature():
            if not any(m.type == "SUBSURF" for m in obj.modifiers):
                import bmesh
                data = bmesh.new()
                data.from_mesh(obj.data)
                bmesh.ops.remove_doubles(data, verts=list(data.verts), dist=.0001)
                data.to_mesh(obj.data)
                data.free()
                mod = obj.modifiers.new("Near-camera rounded figure", "SUBSURF")
                mod.levels, mod.render_levels = 1, 2
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
            softened += 1
        elif any(k in obj.name.lower() for k in ("canopy", "foliage", "planting", "tree")):
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
            softened += 1
    fuller = 0
    if tree_asset:
        # Reuse licensed downloaded foliage at original canopy centres, never invent placement
        source_path = Path(tree_asset)
        images_before = set(bpy.data.images)
        with bpy.data.libraries.load(str(source_path), link=False) as (_, loaded):
            loaded.objects = ["pine_tree_01_a_LOD2"]
        template = loaded.objects[0]
        scene.collection.objects.link(template)
        scene.view_layers[0].update()
        for image in set(bpy.data.images) - images_before:
            if image.source == "FILE" and not image.packed_file:
                image.filepath = str(source_path.parent / Path(image.filepath).name)
                image.reload()
        positions = []
        for obj in list(scene.objects):
            if obj == template or obj.type != "MESH" or not obj.name.startswith(("Planting", "Existing canopy")):
                continue
            if not any(m and m.name.split(".")[0] == "foliage" for m in obj.data.materials):
                continue
            # The source generator emits 16 ordered crown vertices per tree
            for i in range(0, len(obj.data.vertices)-15, 16):
                corners = [obj.matrix_world @ v.co for v in obj.data.vertices[i:i+16]]
                low = Vector(tuple(min(c[j] for c in corners) for j in range(3)))
                high = Vector(tuple(max(c[j] for c in corners) for j in range(3)))
                at = Vector(((low.x+high.x)/2, (low.y+high.y)/2, low.z))
                horizontal = Vector((at.x, at.y, scene.camera.location.z))
                if not 5 < (horizontal-scene.camera.location).length < 55 or not 7 < high.z-low.z < 35:
                    continue
                if all((at-p[0]).length > 5 for p in positions):
                    positions.append((at, high.z-low.z))
        positions.sort(key=lambda p: (p[0]-scene.camera.location).length)
        for at, height in positions[:16]:
            tree = template.copy()
            scene.collection.objects.link(tree)
            scale = height / max(template.dimensions.z, .01)
            tree.scale = template.scale * scale
            tree.location = at
            tree.rotation_euler.z = fuller * 2.39996
            fuller += 1
        bpy.data.objects.remove(template, do_unlink=True)
    scene["model_source_commit"] = model_commit
    receipt = {"model_commit": model_commit, "mode": mode, "water_materials": water,
               "terrain": horizon, "near_camera_meshes_smoothed": softened,
               "fuller_tree_instances_at_original_centres": fuller,
               "aa": "Blackman-Harris 1.5px, >=64 full samples, Cycles denoising", "samples": scene.cycles.samples}
    scene["shared_look_receipt"] = __import__("json").dumps(receipt)
    return receipt


def storm(scene, hdri: str | Path, focus=None, rain_count=2200, seed=181):
    import bpy
    from mathutils import Vector
    # Replace the old authored sky and direct sun, retaining source geometry
    for obj in list(scene.objects):
        if obj.type == "LIGHT" or obj.name.startswith("First rain"):
            bpy.data.objects.remove(obj, do_unlink=True)
    world = bpy.data.worlds.new("Photographed approaching storm / Greg Zaal CC0")
    scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(hdri))
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value.z = math.radians(135)
    links.new(coords.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    bg = nodes.get("Background")
    links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .27
    # Broad cool light gives soft shadows and long wet-surface reflections
    light = bpy.data.lights.new("Cloud break / 35m softbox", "AREA")
    light.energy, light.shape, light.size, light.color = 6500, "DISK", 35, (.65, .76, 1)
    obj = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(obj)
    obj.location = scene.camera.location + Vector((-12, 15, 27))
    obj.rotation_euler = (Vector(focus or scene.camera.location) - obj.location).to_track_quat("-Z", "Y").to_euler()
    # Wet only exposed horizontal man-made surfaces; keep foliage/people material identity
    for mat in bpy.data.materials:
        if not mat.use_nodes or not any(k in mat.name.lower() for k in ("deck", "skywalk", "timber", "wood", "concrete", "pav", "asphalt", "path", "stone", "road")):
            continue
        p = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if p:
            # Imported PBR roughness is linked; changing its default alone has no effect
            for link in list(p.inputs["Roughness"].links):
                mat.node_tree.links.remove(link)
            p.inputs["Roughness"].default_value = .085
            p.inputs["Coat Weight"].default_value = .85
            p.inputs["Coat Roughness"].default_value = .035
            p.inputs["Coat IOR"].default_value = 1.333
            n = mat.node_tree.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = 85
            n.inputs["Detail"].default_value = 2
            bump = mat.node_tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = .12
            bump.inputs["Distance"].default_value = .0008
            mat.node_tree.links.new(n.outputs["Fac"], bump.inputs["Height"])
            mat.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 8, 3
    scene.cycles.glossy_bounces, scene.cycles.transmission_bounces = 4, 4
    scene.cycles.volume_bounces, scene.cycles.transparent_max_bounces = 2, 16
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = .6
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .5
    scene.camera.data.dof.use_dof = True
    scene.camera.data.dof.aperture_fstop = 4.5
    scene.camera.data.dof.focus_distance = (Vector(focus) - scene.camera.location).length if focus else 9
    # Small shared glass raindrop mesh; blur is rendered from physical motion
    rain = bpy.data.materials.new("Clear rainwater")
    rain.use_nodes = True
    p = rain.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (.72, .82, .9, 1)
    p.inputs["Roughness"].default_value = .08
    p.inputs["IOR"].default_value = 1.333
    p.inputs["Transmission Weight"].default_value = .9
    bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=1)
    template = bpy.context.object
    mesh = template.data
    mesh.materials.append(rain)
    bpy.data.objects.remove(template, do_unlink=True)
    rng = random.Random(seed)
    origin = scene.camera.location
    forward = scene.camera.rotation_euler.to_quaternion() @ Vector((0, 0, -1))
    forward.z = 0
    forward.normalize()
    side = Vector((forward.y, -forward.x, 0))
    for i in range(rain_count):
        obj = bpy.data.objects.new(f"Physical rain {i:04d}", mesh)
        scene.collection.objects.link(obj)
        radius = rng.uniform(.002, .004)
        obj.scale = (radius, radius, radius * 3)
        at = origin + side*rng.uniform(-12, 12) + forward*rng.uniform(-2, 26) + Vector((0, 0, rng.uniform(-4, 48)))
        obj.location = at
        obj.keyframe_insert(data_path="location", frame=-24)
        obj.location = at + Vector((8, 2, -65))
        obj.keyframe_insert(data_path="location", frame=120)
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"
    return {"hdri": str(hdri), "rain_drops": rain_count, "motion_blur_shutter": .6,
            "wet_surface_roughness": .19, "colour": "AgX / Medium High Contrast"}
