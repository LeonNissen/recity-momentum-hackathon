"""Fully clothed, child-proportioned CC0 MakeHuman characters for Rain Grove.

MPFB runs only in this headless process, with its state in the task output tree.
The addon is GPL3; its bundled art and the system asset pack are CC0. No addon
is installed into Blender's persistent user configuration.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
ASSETS = PRIMARY / "runs/film/assets"
OUT = PRIMARY / "runs/film/v4-scenes/kids-rain-grove/characters"
LIBRARY = OUT / "native24-v1/children-clothed.blend"
_READY = False


def finish_mpfb():
    """The headless service path registers no addon UI or app handlers."""


def mpfb_services():
    global _READY
    if not _READY:
        sys.path.insert(0, str(ASSETS / "mpfb2/src"))
        import mpfb

        state = OUT / "runtime"
        state.mkdir(parents=True, exist_ok=True)
        preferences = {
            "mpfb_user_data": str(state),
            "mh_user_data": str(ASSETS / "makehuman-system"),
            "mh_auto_user_data": False,
            "mpfb_second_root": "",
        }
        mpfb.get_preference = lambda name: preferences.get(name)
        mpfb.MPFB_CONTEXTUAL_INFORMATION = {
            "__package__": "mpfb",
            "__package_short__": "mpfb",
            "__file__": mpfb.__file__,
        }
        old = bpy.utils.extension_path_user
        bpy.utils.extension_path_user = lambda *args, **kwargs: str(state)
        try:
            # Only the services are needed. Registering MPFB's hundreds of UI
            # classes in a PyPI bpy process caused a verified shutdown crash.
            import importlib

            importlib.import_module("mpfb.services")
            from mpfb.services.locationservice import LocationService

            LocationService.get_second_root = lambda: None
            from mpfb.services.clothesservice import ClothesService

            def render_metadata(obj, mhclo, delete_group_name=None):
                for key in ("author", "description", "homepage", "license", "name", "z_depth"):
                    value = getattr(mhclo, key, None)
                    if value is not None:
                        obj["asset_" + key] = value
                if delete_group_name:
                    obj["asset_delete_group"] = delete_group_name

            ClothesService.set_makeclothes_object_properties_from_mhclo = staticmethod(render_metadata)
        finally:
            bpy.utils.extension_path_user = old
        _READY = True
    from mpfb.services.humanservice import HumanService
    from mpfb.services.targetservice import TargetService
    from mpfb.services.assetservice import AssetService

    return HumanService, TargetService, AssetService


def sole_minimum(scene, root):
    scene.view_layers[0].update()
    graph = bpy.context.evaluated_depsgraph_get()
    low = float("inf")
    for obj in root.children_recursive:
        if obj.type != "MESH" or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        used = {i for face in mesh.polygons for i in face.vertices}
        if used:
            low = min(low, min((evaluated.matrix_world @ mesh.vertices[i].co).z for i in used))
        evaluated.to_mesh_clear()
    return low


def fabric(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    p = nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Roughness"].default_value = 0.72
    p.inputs["Sheen Weight"].default_value = 0.22
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 210
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.22, 0.0008
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return mat


def backpack(rig, height, variant):
    body = fabric(
        "Ochre woven rucksack" if not variant else "Blue grey woven rucksack",
        (0.24, 0.12, 0.035) if not variant else (0.035, 0.08, 0.105),
    )
    trim = fabric("Backpack dark webbing", (0.018, 0.021, 0.019))
    ratio = height / 1.38
    parts = []

    def rounded(name, location, scale, mat, width):
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.object
        obj.name, obj.scale = name, scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel = obj.modifiers.new("Soft sewn corners", "BEVEL")
        bevel.width, bevel.segments = width, 5
        obj.data.materials.append(mat)
        for face in obj.data.polygons:
            face.use_smooth = True
        parts.append(obj)
        return obj

    rounded(
        "Fabric school backpack",
        (0, 0.185 * ratio, 0.70 * height),
        (0.25 * ratio, 0.145 * ratio, 0.32 * ratio),
        body,
        0.035 * ratio,
    )
    rounded(
        "Backpack outer pocket",
        (0, 0.269 * ratio, 0.655 * height),
        (0.205 * ratio, 0.045 * ratio, 0.13 * ratio),
        body,
        0.016 * ratio,
    )
    for side in (-1, 1):
        rounded(
            "Padded shoulder strap",
            (side * 0.095 * ratio, 0.11 * ratio, 0.742 * height),
            (0.037 * ratio, 0.025 * ratio, 0.23 * ratio),
            trim,
            0.009 * ratio,
        )
    rounded(
        "Rucksack top loop",
        (0, 0.18 * ratio, 0.832 * height),
        (0.09 * ratio, 0.022 * ratio, 0.025 * ratio),
        trim,
        0.008 * ratio,
    )
    for obj in parts:
        group = obj.vertex_groups.new(name="spine_03")
        group.add(list(range(len(obj.data.vertices))), 1, "REPLACE")
        mod = obj.modifiers.new("Backpack follows upper back", "ARMATURE")
        mod.object = rig
        obj.parent = rig


def joint(rig, name, world_axis, radians):
    bone = rig.pose.bones.get(name)
    if not bone:
        return
    basis = bone.bone.matrix_local.to_quaternion()
    axis = basis.inverted() @ Vector(world_axis)
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = Quaternion(axis, radians)


def walk(rig, phase=0):
    """Authored 24fps gait with knee flexion, opposing arms and small torso sway."""
    rest_arm = {}
    for side in ("l", "r"):
        b = rig.data.bones[f"upperarm_{side}"]
        direction = (b.tail_local - b.head_local).normalized()
        target = Vector((0.06 if side == "l" else -0.06, -0.025, -1)).normalized()
        rest_arm[side] = direction.rotation_difference(target)
    # Six full 33-frame cycles preserve the original 11-frame/8fps walking
    # period, with enough overlap for a phase-shifted seven-second scene.
    for frame in range(1, 200):
        angle = 2 * math.pi * ((frame - 1 + phase) / 33.0)
        for side, offset in (("l", 0), ("r", math.pi)):
            s = math.sin(angle + offset)
            joint(rig, f"thigh_{side}", (1, 0, 0), -0.36 * s)
            joint(rig, f"calf_{side}", (1, 0, 0), 0.70 * max(0, s) ** 2 + 0.06)
            joint(rig, f"foot_{side}", (1, 0, 0), -0.10 * s)
            arm = rig.pose.bones[f"upperarm_{side}"]
            q = arm.bone.matrix_local.to_quaternion()
            world = Quaternion(Vector((1, 0, 0)), 0.19 * s) @ rest_arm[side]
            arm.rotation_mode = "QUATERNION"
            arm.rotation_quaternion = q.inverted() @ world @ q
            joint(rig, f"lowerarm_{side}", (1, 0, 0), -0.23 - 0.045 * s)
        joint(rig, "spine_01", (0, 0, 1), 0.025 * math.sin(angle))
        joint(rig, "spine_03", (0, 0, 1), -0.045 * math.sin(angle))
        joint(rig, "head", (0, 0, 1), 0.017 * math.sin(angle))
        for name in (
            "thigh_l",
            "thigh_r",
            "calf_l",
            "calf_r",
            "foot_l",
            "foot_r",
            "upperarm_l",
            "upperarm_r",
            "lowerarm_l",
            "lowerarm_r",
            "spine_01",
            "spine_03",
            "head",
        ):
            rig.pose.bones[name].keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for curve in rig.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
        curve.modifiers.new("CYCLES")


def create_child(name, height=1.38, variant=0, phase=0):
    """Asset-build function; normal renderers should call build_child instead."""
    HumanService, TargetService, _ = mpfb_services()
    before = set(bpy.data.objects)
    macro = TargetService.get_default_macro_info_dict()
    macro.update(
        age=0.1875 if not variant else 0.17,
        gender=0.1 if not variant else 0.9,
        muscle=0.35,
        weight=0.42,
        height=0.5,
        proportions=0.5,
    )
    macro["race"] = (
        {"caucasian": 0.6, "asian": 0.3, "african": 0.1}
        if not variant
        else {"caucasian": 0.25, "asian": 0.35, "african": 0.4}
    )
    base = HumanService.create_human(macro_detail_dict=macro)
    base.name = name + " body"
    rig = HumanService.add_builtin_rig(base, "game_engine")
    assert rig is not None
    skin = "young_caucasian_female.mhmat" if not variant else "young_asian_male.mhmat"
    path = ASSETS / "makehuman-system/skins" / Path(skin).stem / skin
    assert path.is_file(), skin
    HumanService.set_character_skin(str(path), base, skin_type="MAKESKIN")
    items = [
        ("clothes", "male_casualsuit05.mhclo", "Clothes"),
        ("clothes", "shoes05.mhclo", "Clothes"),
        ("hair", "ponytail01.mhclo" if not variant else "short04.mhclo", "Hair"),
        ("eyes", "high-poly.mhclo", "Eyes"),
        ("eyebrows", "eyebrow001.mhclo", "Eyebrows"),
        ("eyelashes", "eyelashes01.mhclo", "Eyelashes"),
    ]
    for folder, asset, atype in items:
        asset_path = ASSETS / "makehuman-system" / folder / Path(asset).stem / asset
        assert asset_path.is_file(), asset
        HumanService.add_mhclo_asset(str(asset_path), base, asset_type=atype, material_type="MAKESKIN", subdiv_levels=1)
    imported = set(bpy.data.objects) - before
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    for obj in imported:
        if obj.parent is None:
            obj.parent = root
        if obj.type == "MESH":
            for face in obj.data.polygons:
                face.use_smooth = True
            subs = [m for m in obj.modifiers if m.type == "SUBSURF"]
            if obj == base and not subs:
                subs = [obj.modifiers.new("Smooth human surface", "SUBSURF")]
                subs[0].render_levels = 1
            for modifier in subs:
                modifier.levels = modifier.render_levels
    bpy.context.view_layer.update()
    lo = sole_minimum(bpy.context.scene, root)
    graph = bpy.context.evaluated_depsgraph_get()
    top = max(
        (obj.evaluated_get(graph).matrix_world @ Vector(c)).z
        for obj in root.children_recursive
        if obj.type == "MESH"
        for c in obj.evaluated_get(graph).bound_box
    )
    current_height = top - lo
    backpack(rig, current_height, variant)
    root.scale = (height / current_height,) * 3
    root.location.z = -lo * root.scale.z
    root["asset_license"] = "CC0 MakeHuman base/targets/system assets; authored fabric backpack and walk"
    root["human_rig"] = rig.name
    root["height_m"] = height
    root["age_macro"] = macro["age"]
    root["walk_phase"] = phase
    walk(rig, phase)
    return root


def build_child(name, height=1.38, variant=0, phase=None, library=LIBRARY):
    """Append a native packed character, without importing/registering MPFB.

    Returns the character root facing -Y. Its location action is cleared for the
    caller's path/foot-contact bake; the native24fps armature gait is retained.
    """
    library = Path(library)
    manifest = json.loads(library.with_name("characters.json").read_text())
    source_name = "Child A" if not variant else "Child B"
    names = manifest["objects"][source_name]
    with bpy.data.libraries.load(str(library), link=False) as (_, data):
        data.objects = names
    imported = data.objects
    assert all(obj is not None for obj in imported), "Incomplete native child library"
    for obj in imported:
        bpy.context.scene.collection.objects.link(obj)
    root = next(obj for obj in imported if obj.name.startswith(source_name) and obj.type == "EMPTY")
    rig = next(obj for obj in imported if obj.type == "ARMATURE")
    root.name = name
    root.animation_data_clear()
    root.location, root.rotation_euler = (0, 0, 0), (0, 0, 0)
    scale = height / float(root["height_m"])
    root.scale *= scale
    root["height_m"], root["human_rig"] = height, rig.name
    if phase is not None:
        delta = phase - float(root["walk_phase"])
        for curve in rig.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.co.x -= delta
        root["walk_phase"] = phase
    return root


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--frame", type=int, default=1)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--build-only", action="store_true")
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.frame_end = 24, 168
    roots = [create_child("Child A", 1.38, 0, 0), create_child("Child B", 1.29, 1, 12)]
    finish_mpfb()
    for root, x in zip(roots, (-0.37, 0.37)):
        root.location.x = x
    for frame in range(1, 169):
        scene.frame_set(frame)
        for root in roots:
            root.location.z -= sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", index=2, frame=frame)
    scene.frame_set(a.frame)
    a.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out / "children-clothed.blend"))
    report = {
        "roots": [r.name for r in roots],
        "rigs": [r["human_rig"] for r in roots],
        "objects": {r.name: [r.name] + [o.name for o in r.children_recursive] for r in roots},
        "body_assets": "MakeHuman system CC0",
        "mpfb_commit": "3dd4b202ab5c2f1ac47e391d89302e0258ca3803",
        "walk": "Authored 24fps gait, same cycle speed as 11-frame/8fps draft; not motion capture",
        "fps": 24,
        "frames": 168,
    }
    (a.out / "characters.json").write_text(json.dumps(report, indent=2) + "\n")
    if a.build_only:
        return
    bpy.ops.mesh.primitive_plane_add(size=200)
    floor = bpy.context.object
    floor.data.materials.append(fabric("Neutral proof floor", (0.055, 0.07, 0.05)))
    data = bpy.data.cameras.new("Character proof camera")
    data.lens = 48
    cam = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(cam)
    cam.location = (2.6, 4.7, 1.8)
    cam.rotation_euler = (Vector((0, 0, 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    world = bpy.data.worlds.new("Character proof daylight")
    world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type, sky.sun_elevation, sky.sun_disc = "NISHITA", math.radians(28), False
    world.node_tree.links.new(sky.outputs[0], world.node_tree.nodes.get("Background").inputs["Color"])
    world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.25
    scene.world = world
    light = bpy.data.lights.new("Soft morning sun", "SUN")
    light.energy, light.angle, light.color = 2, math.radians(2), (1, 0.87, 0.72)
    sun = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((-0.3, -0.5, -1)).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = a.samples, True
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y = a.width, int(a.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.filepath = str(a.out / f"proof-{a.frame:04d}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
