"""Self-contained farm adapter; pre-rasterized data, no Pillow needed remotely."""

import importlib.util
import json
import sys
from pathlib import Path


def build_scene(job):
    import bpy

    root = Path(job["asset_root"])
    sys.path.insert(0, str(root))
    spec = json.loads((root / "scene.json").read_text())
    scene_module = spec.get("scene_module", "crt_scene")
    assert scene_module in ("crt_scene", "variant_b")
    module_spec = importlib.util.spec_from_file_location("crt_packet_scene", root / f"{scene_module}.py")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    assert job["width"] == 1920 and job["height"] == 1080 and job["samples"] >= 64
    assert job["fps"] == spec["fps"]
    scene, node, spill, camera = module.setup(job["width"], job["samples"], root / "phosphor-00001.png")
    scene.render.fps = spec["fps"]
    scene.render.use_lock_interface = True
    scene.frame_start, scene.frame_end = 1, spec["frames"]
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, .5
    assert all((root / f"phosphor-{f:05d}.png").is_file() for f in range(1, spec["frames"]+1))
    node.image.source = "SEQUENCE"
    node.image_user.frame_duration = spec["frames"]
    node.image_user.frame_start, node.image_user.frame_offset = 1, 0
    node.image_user.use_auto_refresh, node.image_user.use_cyclic = True, False
    for row in spec["timeline"]:
        frame, t, warning = row["frame"], row["time"], row["warning"]
        push = module.ease(t / spec["seconds"])
        camera.location = (3.30-.50*push, -9.0+1.0*push, 3.25-.14*push)
        module.aim(camera, (.0, -.45, 1.60))
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
        spill.data.color = tuple(a+(b-a)*warning for a,b in zip((.23,1,.43),(1,.24,.035)))
        spill.data.energy = 11 + warning * 56
        spill.data.keyframe_insert(data_path="color", frame=frame)
        spill.data.keyframe_insert(data_path="energy", frame=frame)
    for obj in (camera, spill.data):
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"

    scene["model_source_commit"] = "not-applicable-authored-CRT-interior"
    scene["shared_look_receipt"] = json.dumps({
        "interior":True, "city_geometry":False, "samples":job["samples"],
        "aa":"Blackman-Harris1.5px; full samples; denoising", "grade":"AgX Medium High Contrast; saturation1.13",
        "screen":"Native Blender sequence, auto-refresh; unique raster per exact saved-forecast frame", "source_hashes":spec["evidence"]["sources"],
    })
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return scene
