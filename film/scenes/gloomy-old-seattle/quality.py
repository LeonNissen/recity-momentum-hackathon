"""Pack the two full-quality flights with the shared film look, without starting cloud work."""

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_scene(job):
    assert job["width"] >= 1920 and job["height"] >= 1080, "Native quality floor is 1920x1080"
    assets = Path(job["asset_root"])
    config = json.loads((assets / "quality-config.json").read_text())
    provenance = json.loads((assets / "model-source.json").read_text())
    source = assets / "city"
    sources = json.loads((source / "sources.json").read_text())
    assert all(s["model_id"] == provenance["modelId"] for s in sources["sources"])
    helper = assets / "look-helper"
    sys.path.insert(0, str(helper))
    from look import apply

    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("seattle-2080.glb", "seattle-today-delta.glb"):
        bpy.ops.import_scene.gltf(filepath=str(source / name), merge_vertices=False)
    scene = bpy.context.scene
    phases = set()
    for obj in list(scene.objects):
        root = obj
        while root.parent:
            root = root.parent
        phases.add(root.get("phase"))
        # Replace the old regional crop with the shared, georeferenced full horizon.
        if obj.type == "MESH" and root.name.startswith("Cascades"):
            bpy.data.objects.remove(obj, do_unlink=True)
    assert phases == {"shared", "today"}, phases
    data = bpy.data.cameras.new("Gloomy Seattle documentary flight")
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    shot = config["shot"]
    frame_count = round(config["seconds"] * config["fps"])
    data.lens, data.clip_start, data.clip_end = shot["lens"], 0.5, 400000
    start, end = Vector(shot["start"]), Vector(shot["end"])
    step = (end-start) / (frame_count-1)
    for frame, eye in [(0, start-step), (1, start), (frame_count, end), (frame_count+1, end+step)]:
        camera.location = eye
        camera.rotation_euler = (Vector(shot["target"]) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
    for curve in camera.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    scene.frame_start, scene.frame_end = 1, frame_count
    scene.render.fps = config["fps"]
    scene.frame_set(1)
    scene.render.resolution_x = job["width"]
    scene.render.resolution_y = job["height"]
    scene.render.resolution_percentage = 100
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    receipt = apply(
        scene, model_commit=provenance["producer_model_commit"], required_commit=config["required_model_revision"],
        terrain_path=assets / "seattle-horizon.npz", mode="today", samples=max(64, job["samples"]), rain=False,
    )
    receipt["denoiser"] = scene.cycles.denoiser
    receipt["aa"] = "Blackman-Harris 1.5px, >=64 full samples; denoiser recorded separately"
    # Today's opening is overcast, while the prompt's new city remains the bright contrast.
    world = bpy.data.worlds.new("Photographed Seattle-like overcast / CC0 Poly Haven")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    environment = nodes.new("ShaderNodeTexEnvironment")
    environment.image = bpy.data.images.load(str(assets / "kloofendal_overcast_puresky_4k.hdr"))
    links.new(environment.outputs["Color"], nodes.get("Background").inputs["Color"])
    nodes.get("Background").inputs["Strength"].default_value = 0.35
    # Broad cloudy fill, cool sun and real volume haze retain silhouettes at distance.
    scene.view_settings.exposure = -0.25
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene["gloomy_source"] = json.dumps(provenance)
    heading = math.degrees(math.atan2(shot["target"][0]-shot["start"][0], shot["target"][1]-shot["start"][1])) % 360
    scene["gloomy_look"] = json.dumps(receipt | {"camera_heading_from_utm_north": heading, "background": "Cascades east/northeast, no rotated mountains", "hdri_sha256": digest(assets / "kloofendal_overcast_puresky_4k.hdr")})
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--shot", choices=("helicopter", "water"), required=True)
    parser.add_argument("--required-model-revision", required=True)
    parser.add_argument("--frame", type=int)
    args = parser.parse_args()
    from scene import SHOTS

    config = {"shot": SHOTS[args.shot], "fps": 24, "seconds": 4.5, "required_model_revision": args.required_model_revision}
    (args.assets / "quality-config.json").write_text(json.dumps(config, indent=2) + "\n")
    scene = build_scene({"asset_root": str(args.assets), "width": 1920, "height": 1080, "samples": 64})
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    missing = [im.filepath for im in bpy.data.images if im.source == "FILE" and im.filepath and not im.packed_file]
    assert not missing, f"Unpacked textures: {missing}"
    blend = args.out / f"{args.shot}-packed.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend.resolve()), compress=True)
    report = {"blend": str(blend), "sha256": digest(blend), "look": json.loads(scene["gloomy_look"]), "model": json.loads(scene["gloomy_source"]), "camera": config}
    report_path = args.out / f"{args.shot}-packed.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    if args.frame:
        scene.frame_set(args.frame)
        scene.render.filepath = str((args.out / f"{args.shot}-{args.frame:04d}.png").resolve())
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        report["local_probe_seconds"] = time.monotonic() - started
    report_path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
