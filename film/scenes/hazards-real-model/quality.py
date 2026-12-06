"""Native 1080p/64+ hazard scenes with the shared film look; pack before rendering.

This module makes no cloud calls. Packed Blender files are the handoff to the
separately authorized farm; a local frame is an optional full-quality pilot.
"""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene as staging  # noqa: E402


def fit_context(scene, terrain_path, report, crop):
    """Keep the real DEM outside the actual crop, not the helper's larger hole.

    Same integration as the prompt-reveal owner; preserve the georeferenced
    original vertices, curvature correction, material and compass orientation.
    """
    obj = scene.objects[report["object"]]
    data = np.load(terrain_path)
    x, y = data["x"], data["y"]
    rows, cols = x.shape
    rr, cc = np.indices((rows-1, cols-1))
    a = (rr*cols+cc).ravel()
    cx, cy = (x[:-1, :-1]+x[1:, 1:])/2, (y[:-1, :-1]+y[1:, 1:])/2
    centre, radius = crop["centre_model_m"], crop["radius_m"]
    a = a[((abs(cx-centre[0])>radius) | (abs(cy-centre[1])>radius)).ravel()]
    faces = np.stack([a, a+1, a+cols+1, a+cols], axis=-1)
    old = obj.data
    mesh = bpy.data.meshes.new("Regional DEM outside native city crop")
    mesh.from_pydata([tuple(v.co) for v in old.vertices], [], faces.tolist())
    for material in old.materials:
        mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    obj.data = mesh
    bpy.data.meshes.remove(old)
    return {**report, "faces": len(faces), "city_crop_centre_m": centre, "city_crop_radius_m": radius}


def retime(fps):
    """Preserve the original five-second action at the new native cadence."""
    factor = fps/8
    for action in bpy.data.actions:
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                point.co.x = 1+(point.co.x-1)*factor
                point.handle_left.x = 1+(point.handle_left.x-1)*factor
                point.handle_right.x = 1+(point.handle_right.x-1)*factor


def build(inputs, shot, config, width, samples):
    assert width >= 1920 and samples >= 64, "Felix's native quality floor"
    provenance = json.loads((inputs / "model-source.json").read_text())
    assert provenance["model_commit"] == provenance["required_model_commit"]
    assert len(provenance["model_commit"]) == 40
    terrain = Path(config["terrain"])
    terrain_manifest = json.loads(terrain.with_suffix(".json").read_text())
    assert hashlib.sha256(terrain.read_bytes()).hexdigest() == terrain_manifest["npz_sha256"]
    assert np.allclose(provenance["metadata"]["originUTM"], terrain_manifest["origin_utm"], atol=0.001)
    staging.build(inputs, shot)
    scene = staging.setup(width, samples)
    scene.render.threads = 2
    # The old v3 weather was a flat cloud volume and line streaks. The shared
    # photographed look replaces those effects while retaining city geometry.
    for obj in list(scene.objects):
        if obj.name.startswith(("Approaching storm front", "Local mist", "Weather illustration")):
            bpy.data.objects.remove(obj, do_unlink=True)
    if "film_water_source" in scene:
        del scene["film_water_source"]
    fps = int(config["fps"])
    assert fps == 24
    retime(fps)
    key = "runout" if shot == "landslide" else shot if shot in ("wildfire", "earthquake") else "wetland"
    ring = inputs / "crops" / f"{key}-ring.glb"
    bpy.ops.import_scene.gltf(filepath=str(ring), merge_vertices=False)
    camera = scene.camera
    camera.data.clip_end = 350000
    bpy.context.view_layer.update()
    focus = camera.location + camera.rotation_euler.to_quaternion() @ Vector((0, 0, -140))
    # The hydraulic mesh needs the same dielectric shader as native ponds.
    for material in bpy.data.materials:
        if material.name.startswith("Physical river scenario water"):
            material.name = "Water"
    sys.path.insert(0, str(config["look_root"]))
    import look

    mode = "proposed" if shot == "aftermath" else "today" if shot in ("wildfire", "earthquake") else "storm"
    receipt = look.apply(
        scene, model_commit=provenance["model_commit"], required_commit=provenance["required_model_commit"],
        terrain_path=terrain, hdri=config["hdri"], mode=mode, focus=tuple(focus), samples=samples,
        rain=shot in ("storm", "flood"), tree_asset=None,
    )
    crop = json.loads((inputs / "crops" / f"{key}.json").read_text())
    receipt["terrain"] = fit_context(scene, terrain, receipt["terrain"], crop)
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, fps*5
    scene.render.resolution_x, scene.render.resolution_y = width, width*9//16
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_persistent_data = True
    scene.frame_set(1)
    bpy.context.view_layer.update()
    direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    heading = float(np.degrees(np.arctan2(direction.x, direction.y)) % 360)
    receipt.update({
        "shot": shot, "width": width, "height": width*9//16, "samples": scene.cycles.samples,
        "native_fps": fps, "seconds": 5, "frames": fps*5, "heading_degrees_from_utm_north": heading,
        "model": provenance, "crop": crop, "terrain_sha256": terrain_manifest["npz_sha256"],
        "look_helper_sha256": hashlib.sha256((Path(config["look_root"]) / "look.py").read_bytes()).hexdigest(),
        "vegetation": "Original current-model canopy geometry and UVs; no substituted tree species",
        "scenario_source": json.loads(scene.get("scenario_source", "{}")),
        "water_source": json.loads(scene.get("water_source", "{}")),
        "earth_volume_check": json.loads(scene.get("earth_volume_check", "{}")),
        "cloud_calls": 0,
    })
    scene["hazard_quality_receipt"] = json.dumps(receipt)
    return scene, receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--shot", choices=["storm", "flood", "landslide", "aftermath", "wildfire", "earthquake"], required=True)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--frame", type=int, help="Optional native-quality local pilot after packing")
    args = p.parse_args()
    config = json.loads(args.config.read_text())
    scene, receipt = build(args.inputs, args.shot, config, args.width, args.samples)
    packed = args.inputs / "packed"
    packed.mkdir(parents=True, exist_ok=True)
    path = packed / f"{args.shot}.blend"
    bpy.ops.file.pack_all()
    missing = [image.name for image in bpy.data.images if image.source == "FILE" and not image.packed_file]
    assert not missing, f"Unpacked images: {missing}"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    receipt.update({"blend": str(path), "bytes": path.stat().st_size, "packed_images": True})
    (packed / f"{args.shot}-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    if args.frame is not None:
        assert 1 <= args.frame <= scene.frame_end
        pilots = args.inputs / "pilots"
        pilots.mkdir(exist_ok=True)
        scene.frame_set(args.frame)
        scene.render.filepath = str(pilots / f"{args.shot}-{args.frame:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt["local_frame_seconds"] = time.monotonic()-started
        (packed / f"{args.shot}-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(json.dumps({"shot": args.shot, "blend": str(path), "native_width": args.width, "samples": args.samples}), flush=True)


if __name__ == "__main__":
    main()
