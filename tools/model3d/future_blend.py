"""Package the same city geometry as the viewer in an editable, georeferenced Blender scene."""

import argparse
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from shots import SHOTS
from future_seismic import add_reinforcement


def collection(name):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll


def build(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    plan = json.loads((source / "seattle-plan.json").read_text())
    scene["model3d_meta"] = json.dumps(
        dict(city="seattle", crs=plan["crs"], origin_lonlat=plan["origin"], origin_utm=plan["originUTM"])
    )
    scene["scenario"] = json.dumps(plan["summary"])
    scene["compare"] = "Keep Shared visible. Switch both viewport and render visibility between Proposed and Today."
    # Blender inserts text character by character. Long contour arrays on
    # one line make that quadratic. Wrap only between complete JSON tokens.
    chunks = []
    width = 0
    for token in json.JSONEncoder(separators=(",", ":")).iterencode(plan):
        if width + len(token) > 180:
            chunks.append("\n")
            width = 0
        chunks.append(token)
        width += len(token)
    bpy.data.texts.new("Seattle population by cell.json").write("".join(chunks))
    del chunks
    groups = {key: collection(name) for key, name in [("shared", "Shared"), ("plan", "Proposed"), ("today", "Today")]}
    groups["ring"] = collection("Ring City")
    groups["ring"].hide_render = groups["ring"].hide_viewport = True
    for file in ["seattle-2080-film.glb", "seattle-today-delta.glb", "seattle-ring-city.glb"]:
        if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str((source / file).resolve()), merge_vertices=False):
            raise RuntimeError(f"Could not import {file}")
    # glTF layer extras tag each parent. Keep the mesh tiles independently editable.
    for obj in list(scene.objects):
        root = obj
        while root.parent:
            root = root.parent
        target = groups[root["phase"]]
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        target.objects.link(obj)
    groups["today"].hide_render = groups["today"].hide_viewport = True
    markers = collection("Planning references · enable in viewport")
    markers.hide_viewport = markers.hide_render = True
    for site in plan["sites"]:
        if site.get("mapped"):
            pin = bpy.data.objects.new(site["name"], None)
            pin.location = (site["x"], site["y"], site["z"])
            pin.empty_display_type = "SINGLE_ARROW"
            pin.empty_display_size = 55
            pin.show_name = True
            pin["reference"] = json.dumps(site)
            markers.objects.link(pin)
    rig = collection("Views and light")

    def camera(name, eye, target, lens):
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_start, data.clip_end = 0.5, 240000
        cam = bpy.data.objects.new(name, data)
        rig.objects.link(cam)
        cam.location = eye
        cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        return cam

    for i, view in enumerate(plan["views"]):
        cam = camera("Seattle Center" if i == 0 else view["name"], view["eye"], view["target"], 32)
        if i == 0:
            scene.camera = cam
    for name in ["downtown_golden", "plan_east", "overview"]:
        key = SHOTS[name]["keys"][0]
        camera(name, key["pos"], key["look"], key["lens"])
    light = bpy.data.lights.new("Afternoon", "SUN")
    light.energy, light.angle, light.color = 3.4, math.radians(4), (1, 0.83, 0.64)
    sun = bpy.data.objects.new(light.name, light)
    rig.objects.link(sun)
    sun.rotation_euler = Vector((5200, 2600, -4800)).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("Pacific sky")
    scene.world.color = (0.52, 0.68, 0.84)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_start, space.clip_end = 0.5, 240000
                space.region_3d.view_perspective = "CAMERA"
                space.shading.color_type = "VERTEX"
                space.overlay.show_overlays = False
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    add_reinforcement(plan)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()), compress=True)
    print({k: len(g.objects) for k, g in groups.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("twin/public/data/seattle"))
    parser.add_argument("--out", type=Path, default=Path("runs/seattle-2080/Seattle-2080.blend"))
    args = parser.parse_args()
    build(args.input, args.out)
