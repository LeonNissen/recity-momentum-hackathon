"""One fresh scene per quality plate; real regional terrain and shared physical look.

No cloud calls. Two background plates become the same 6s/4s prompt animation.
"""

import argparse
import hashlib
import json
import math
import marshal
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FILM = HERE.parents[1]
sys.path.insert(0, str(FILM))
from rough_scene import camera, setup  # noqa: E402


def phase(obj):
    while obj.parent:
        obj = obj.parent
    return obj.get("phase", "shared")


def fit_context(scene, terrain_path, report, config):
    """Use native DEM vertices outside the actual city crop, closing the old gap.

    The shared terrain helper excludes a much larger central rectangle. The crop's
    real city ends at its own rectangle; only distant context outside it is filled.
    """
    obj = scene.objects[report["object"]]
    raw = np.load(terrain_path)
    x, y = raw["x"], raw["y"]
    h, w = x.shape
    rr, cc = np.indices((h - 1, w - 1))
    a = (rr * w + cc).ravel()
    cx = (x[:-1, :-1] + x[1:, 1:]) / 2
    cy = (y[:-1, :-1] + y[1:, 1:]) / 2
    centre, radius = config["crop_centre"], config["crop_radius"]
    keep = (abs(cx - centre[0]) > radius) | (abs(cy - centre[1]) > radius)
    a = a[keep.ravel()]
    # Mapzen rows run north-to-south; this winding gives upward-facing normals.
    faces = np.stack((a, a + w, a + w + 1, a + 1), axis=-1)
    corrections = json.loads((HERE / "terrain-corrections.json").read_text())
    assert hashlib.sha256(terrain_path.read_bytes()).hexdigest() == corrections["terrain_sha256"]
    removed_water_quads = 0
    for cell in corrections["exclude_over_mapped_water"]:
        row, col = cell["row"], cell["column"]
        assert float(raw["elevation"][row, col]) == cell["raw_elevation_m"]
        drop = np.any(faces == row * w + col, axis=1)
        removed_water_quads += int(drop.sum())
        faces = faces[~drop]
    old = obj.data
    materials = list(old.materials)
    vertices = [tuple(v.co) for v in old.vertices]
    mesh = bpy.data.meshes.new("Regional DEM outside actual city crop")
    mesh.from_pydata(vertices, [], faces.tolist())
    for mat in materials:
        mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj.data = mesh
    bpy.data.meshes.remove(old)
    report["faces"] = len(faces)
    report["city_exclusion_centre_m"] = centre
    report["city_exclusion_radius_m"] = radius
    report["removed_dem_quads_over_verified_mapped_water"] = removed_water_quads
    report["terrain_correction_source"] = "film/scenes/prompt-reveal/terrain-corrections.json"
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, required=True)
    p.add_argument("--phase", choices=["today", "plan"], required=True)
    p.add_argument("--look-root", type=Path, default=FILM / "modal_render")
    p.add_argument("--terrain", type=Path, required=True)
    p.add_argument("--hdri", type=Path, required=True)
    p.add_argument("--model-commit", required=True)
    p.add_argument("--required-commit", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--width", type=int, default=2560)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--save-blend", type=Path)
    p.add_argument("--pack-only", action="store_true")
    args = p.parse_args()
    sys.path.insert(0, str(args.look_root))
    import look

    helper_functions = {
        name: hashlib.sha256(marshal.dumps(getattr(look, name).__code__)).hexdigest()
        for name in ("apply", "water_material", "storm")
    }

    config = json.loads((args.inputs / "camera.json").read_text())
    provenance = json.loads((args.inputs / "model-provenance.json").read_text())
    terrain_manifest = json.loads(args.terrain.with_suffix(".json").read_text())
    terrain_sha = hashlib.sha256(args.terrain.read_bytes()).hexdigest()
    assert terrain_sha == terrain_manifest["npz_sha256"]
    if "origin_utm" in provenance:
        assert np.allclose(provenance["origin_utm"], terrain_manifest["origin_utm"], atol=0.001)
    assert args.model_commit == args.required_commit and len(args.model_commit) == 40
    assert all(item["match"] for item in provenance["source_checks"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.inputs / "city-crop.glb"), merge_vertices=False)
    layers = ["today-crop.glb"] if args.phase == "today" else ["ring-crop.glb"]
    for name in layers:
        bpy.ops.import_scene.gltf(filepath=str(args.inputs / name), merge_vertices=False)
    allowed = ("shared", "today") if args.phase == "today" else ("shared", "plan", "ring")
    removed, kept = {}, {}
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH":
            continue
        tag = phase(obj)
        if tag not in allowed:
            removed[tag] = removed.get(tag, 0) + 1
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        else:
            kept[tag] = kept.get(tag, 0) + 1
    scene = setup(args.width, args.samples)
    scene.render.threads = 2
    cam = camera(config["eye"], config["target"], config["lens"])
    cam.data.clip_end = 350000
    # Set camera world matrix before heading and Earth-curvature calculations.
    bpy.context.view_layer.update()
    receipt = look.apply(
        scene,
        model_commit=args.model_commit,
        required_commit=args.required_commit,
        terrain_path=args.terrain,
        hdri=args.hdri,
        mode="storm" if args.phase == "today" else "proposed",
        focus=config["target"],
        samples=args.samples,
        rain=False,
    )
    receipt["terrain"] = fit_context(scene, args.terrain, receipt["terrain"], config)
    # This is an architectural plate. Keep the whole skyline in focus.
    cam.data.dof.use_dof = False
    scene.render.use_motion_blur = False
    if args.phase == "today":
        scene.view_settings.exposure = -0.3
        grade = next(n for n in scene.node_tree.nodes if n.type == "HUE_SAT")
        grade.inputs["Saturation"].default_value = 0.72
    else:
        # Clear morning from the south-east; restrained sky fill makes native
        # facades and long soft shadows read against cool mountain context.
        from mathutils import Vector

        scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.15
        sky = next(n for n in scene.world.node_tree.nodes if n.type == "TEX_SKY")
        sky.air_density, sky.dust_density = 0.85, 0.4
        sky.sun_rotation = math.radians(315)
        for obj in scene.objects:
            if obj.type == "LIGHT" and obj.data.type == "SUN":
                obj.data.energy, obj.data.angle = 2.8, math.radians(1.2)
                obj.data.color = (1, 0.9, 0.75)
                obj.rotation_euler = Vector((-0.664, 0.664, -0.342)).to_track_quat("-Z", "Y").to_euler()
        scene.view_settings.exposure = 0
        grade = next(n for n in scene.node_tree.nodes if n.type == "HUE_SAT")
        grade.inputs["Saturation"].default_value = 1.18
    # A still-specific limit leaves local CPU previews practical; final remains >=64 samples.
    scene.cycles.samples = args.samples
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.frame_set(1)
    args.out.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.out / f"{args.phase}.png")
    direction = np.array(config["target"]) - np.array(config["eye"])
    heading = math.degrees(math.atan2(direction[0], direction[1])) % 360
    receipt.update(
        {
            "camera": config,
            "heading_degrees_from_utm_north": heading,
            "clip_end_m": cam.data.clip_end,
            "terrain_sha256": terrain_sha,
            "terrain_manifest": terrain_manifest,
            "width": args.width,
            "samples": args.samples,
            "engine": scene.render.engine,
            "cycles_device": scene.cycles.device,
            "denoiser": scene.cycles.denoiser,
            "blender_version": bpy.app.version_string,
            "phase": args.phase,
            "kept_meshes": kept,
            "removed_inactive_meshes": removed,
            "model": provenance,
            "look_helper_file_sha256_at_build": hashlib.sha256((args.look_root / "look.py").read_bytes()).hexdigest(),
            "loaded_helper_function_sha256": helper_functions,
            "local_only": True,
            "aa": "Blackman-Harris 1.5px, supersampled plates, Lanczos delivery downsample",
        }
    )
    if args.save_blend:
        args.save_blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(args.save_blend))
    if not args.pack_only:
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        receipt["render_seconds"] = time.monotonic() - start
    (args.out / f"{args.phase}-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
