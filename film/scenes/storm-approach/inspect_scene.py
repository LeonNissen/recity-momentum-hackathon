"""Write camera/look handover metadata from an existing blend without rendering."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blend", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    assert (scene.render.resolution_x, scene.render.resolution_y) == (1920, 1080)
    assert scene.cycles.samples >= 64
    images = [{"name": im.name, "packed": bool(im.packed_file)} for im in bpy.data.images if im.source == "FILE"]
    assert all(im["packed"] for im in images), "External image dependency in handover"
    cameras = []
    for frame in (1, 45, 62, 84):
        scene.frame_set(frame)
        scene.view_layers[0].update()
        cam = scene.camera
        direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        cameras.append({"frame": frame, "eye_model_m": list(cam.matrix_world.translation),
            "view_direction": list(direction), "heading_clockwise_from_UTM_north_degrees": math.degrees(math.atan2(direction.x, direction.y)) % 360,
            "lens_mm": cam.data.lens, "clip_end_m": cam.data.clip_end, "dof": cam.data.dof.use_dof,
            "focus_distance_m": cam.data.dof.focus_distance, "f_stop": cam.data.dof.aperture_fstop})
    metadata = {}
    for key in ("model_source_commit", "source_model_commit", "quality_contract", "quality_sole_checks",
                "shared_look_receipt", "regional_terrain", "nearby_tree_centres", "model_geometry", "storm_illustration"):
        if key in scene:
            value = scene[key]
            try:
                value = json.loads(value)
            except (TypeError, json.JSONDecodeError):
                pass
            metadata[key] = value
    with args.blend.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    report = {"blend_path_on_Felix_Mac": str(args.blend), "blend_sha256": digest,
        "blend_bytes": args.blend.stat().st_size, "blender": bpy.app.version_string,
        "resolution": [1920, 1080], "saved_samples": scene.cycles.samples,
        "native_fps": scene.render.fps, "frame_range": [scene.frame_start, scene.frame_end],
        "motion_blur": scene.render.use_motion_blur, "shutter": scene.render.motion_blur_shutter,
        "display": {"transform": scene.view_settings.view_transform, "look": scene.view_settings.look,
                    "exposure": scene.view_settings.exposure},
        "cameras": cameras, "packed_images": images, "scene_metadata": metadata,
        "action": "Inspection only; this command did not render any frame"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(args.out)


if __name__ == "__main__":
    main()
