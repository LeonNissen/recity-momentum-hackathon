"""Adapter for the storm owner's immutable Rain Grove staging snapshot."""
from pathlib import Path
import json
import runpy


def build_scene(job):
    import bpy
    import morning_scene
    from mathutils import Vector
    from look import apply
    assets = Path(job["asset_root"])
    morning_scene.ASSETS = assets / "library"
    original = runpy.run_path(str(assets / "storm_close.py"))
    scene, roots = original["build"](assets / "rain-grove.glb", job["width"], job["samples"])
    # Original 28 poses at 8fps become 84 independent frames at 24fps
    for action in bpy.data.actions:
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                for control in (point.co, point.handle_left, point.handle_right):
                    control.x = 1 + (control.x - 1) * 3
    scene.frame_start, scene.frame_end = 1, 84
    scene.render.fps = 24
    scene.frame_set(1)
    focus = sum((r.location for r in roots), Vector()) / len(roots) + Vector((0, 0, 1))
    # Eye-level framing shows the actual wet walking surface and full figures
    route = json.loads((assets / "rain-grove-route.json").read_text())
    path = route["path"]
    forward = Vector((path[86][0]-path[84][0], path[86][1]-path[84][1], 0)).normalized()
    centre = sum((r.location for r in roots), Vector()) / len(roots)
    cam = scene.camera
    cam.animation_data_clear()
    cam.location = centre-forward*7+Vector((0, 0, 1.6))
    target = centre+forward*7+Vector((0, 0, 1.8))
    cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 28
    cam.keyframe_insert(data_path="location", frame=1)
    cam.location += forward*.45
    cam.keyframe_insert(data_path="location", frame=84)
    scene.frame_set(1)
    provenance = json.loads((assets / "model-source.json").read_text())
    scene.camera.data.clip_end = 400000
    apply(scene, model_commit=provenance["commit"], required_commit=provenance["required_commit"],
          terrain_path=assets / "seattle-horizon.npz", mode="storm", focus=focus, samples=job["samples"],
          hdri=assets / "kloofendal_overcast_puresky_4k.hdr",
          tree_asset=assets / "library/pine_tree_01_1k.blend")
    # A broad break behind the rain gives dielectric droplets a visible glint
    data = bpy.data.lights.new("Storm sky break behind the first rain", "AREA")
    data.energy, data.shape, data.size, data.color = 18000, "DISK", 12, (.65, .8, 1)
    light = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(light)
    light.location = centre+forward*16+Vector((0, 0, 12))
    light.rotation_euler = (centre-light.location).to_track_quat("-Z", "Y").to_euler()
    scene["model_provenance"] = json.dumps(provenance)
    return scene
