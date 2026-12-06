"""Photographic Rain Grove: native human rigs, dense planting and a low canopy view.

Build a packed native Blender scene for the shared render farm. A scout flag is
explicitly internal; deliverable frames require native1080p and64+samples.
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(HERE))
from dressing import dress  # noqa: E402
from humans import build_child, sole_minimum  # noqa: E402
from scene import linear, sample_path, timber_detail  # noqa: E402

FPS, FRAMES = 24, 168


def key_value(socket, value, frame):
    socket.default_value = value
    socket.keyframe_insert(data_path="default_value", frame=frame)


def weather_handoff(scene, hdri):
    """A photographed cloud sky replaces polygonal/box-shaped weather."""
    nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
    bg = nodes.get("Background")
    daylight = bg.inputs["Color"].links[0].from_socket
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(hdri), check_existing=True)
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value.z = math.radians(135)
    links.new(coords.outputs["Normal"], mapping.inputs["Vector"])
    links.new(mapping.outputs[0], env.inputs["Vector"])
    mix = nodes.new("ShaderNodeMixRGB")
    links.new(daylight, mix.inputs[1])
    links.new(env.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], bg.inputs["Color"])
    sun = bpy.data.lights.get("Low Seattle sun / soft penumbra")
    for frame, dark in ((1, False), (108, False), (168, True)):
        key_value(mix.inputs[0], 1 if dark else 0, frame)
        key_value(bg.inputs["Strength"], 0.26 if dark else 0.35, frame)
        sun.energy = 0.75 if dark else 2.2
        sun.angle = math.radians(10 if dark else 1.5)
        sun.color = (0.70, 0.80, 1) if dark else (1, 0.83, 0.65)
        for prop in ("energy", "angle", "color"):
            sun.keyframe_insert(data_path=prop, frame=frame)
    linear(scene.world.node_tree)
    linear(sun)


def fill_near_context(scene, terrain_path, camera):
    """Fill the helper's city exclusion outside this crop using the same real DEM."""
    data = np.load(terrain_path)
    x, y, z = data["x"], data["y"], data["elevation"]
    z = z - ((x - camera.location.x) ** 2 + (y - camera.location.y) ** 2) / (2 * 6371000)
    h, w = x.shape
    r, c = np.indices((h - 1, w - 1))
    a = (r * w + c).ravel()
    cx, cy = (x[:-1, :-1] + x[1:, 1:]) / 2, (y[:-1, :-1] + y[1:, 1:]) / 2
    keep = (abs(cx) < 9000) & (cy > -15000) & (cy < 12000) & ((abs(cx - 1200) > 650) | (abs(cy + 2700) > 650))
    a = a[keep.ravel()]
    faces = np.stack((a, a + 1, a + w + 1, a + w), axis=-1)
    used, indices = np.unique(faces, return_inverse=True)
    xyz = np.stack((x, y, z), axis=-1).reshape(-1, 3)
    mesh = bpy.data.meshes.new("Real DEM between local crop and regional mountains")
    mesh.from_pydata(xyz[used].tolist(), [], indices.reshape(-1, 4).tolist())
    mesh.materials.append(bpy.data.materials["Forested foothills rock and alpine snow"])
    for face in mesh.polygons:
        face.use_smooth = True
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    return len(faces)


def physical_glazing():
    for material in bpy.data.materials:
        if not material.name.startswith("Rain Grove glazing") or not material.use_nodes:
            continue
        p = material.node_tree.nodes.get("Principled BSDF")
        p.inputs["Transmission Weight"].default_value = 0.82
        p.inputs["IOR"].default_value = 1.46
        p.inputs["Roughness"].default_value = 0.10
        p.inputs["Alpha"].default_value = 1
        p.inputs["Coat Weight"].default_value = 0.25


def build(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(args.source / "rain-grove.glb"), merge_vertices=False)
    scene = bpy.context.scene
    camera_config = json.loads((HERE / "camera.json").read_text())
    route = json.loads((args.source / "route.json").read_text())
    assert route["source_commit"] == args.model_commit and len(args.model_commit) == 40
    for obj in scene.objects:
        obj["actual_model_geometry"] = True
    path = [Vector((x, y, route["deck_z"])) for x, y in route["path"]]
    index = camera_config["path_index"]
    start = sum((b - a).length for a, b in zip(path[:index], path[1 : index + 1]))
    planted = dress(scene, route, PRIMARY / "runs/film/assets", sample_path, start)
    roots = [build_child("Child A", 1.38, 0), build_child("Child B", 1.29, 1)]
    poses, audit = {}, []
    # Root translations and contact are evaluated at the real24fps output cadence.
    for frame in range(1, FRAMES + 1):
        scene.frame_set(frame)
        center, forward = sample_path(path, start + (frame - 1) / FPS * camera_config["walk_speed_m_s"])
        center.z = planted["walk_z"]
        side = Vector((forward.y, -forward.x, 0))
        for root, lateral, lead in zip(roots, (-0.45, 0.45), (0, 0.48)):
            root.location = center + side * lateral + forward * lead
            root.rotation_euler.z = math.pi + math.atan2(-forward.x, forward.y)
            scene.view_layers[0].update()
            root.location.z += planted["walk_z"] - sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", frame=frame)
            root.keyframe_insert(data_path="rotation_euler", frame=frame)
        soles = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - planted["walk_z"]) < 0.0001 for z in soles.values()), soles
        audit.append({"frame": frame, "soles": soles})
        poses[frame] = (center, forward, side)
    for root in roots:
        linear(root)
    data = bpy.data.cameras.new("Low Rain Grove canopy / children in lower third")
    data.clip_start, data.clip_end, data.dof.use_dof = 0.04, 350000, True
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for frame in range(1, FRAMES + 1):
        center, forward, side = poses[frame]
        shot = next(s for s in camera_config["shots"] if s["start"] <= frame <= s["end"])
        eye = center + forward * shot["along"] + side * shot["side"] + Vector((0, 0, shot["eye_height"]))
        target = (
            Vector(shot["target_world"])
            if "target_world" in shot
            else center + forward * shot["target_along"] + Vector((0, 0, shot["target_height"]))
        )
        lens, aperture, focus = shot["lens_mm"], shot["fstop"], shot["focus_m"]
        camera.location = eye
        camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        data.lens, data.dof.aperture_fstop, data.dof.focus_distance = lens, aperture, focus
        for prop in ("location", "rotation_euler"):
            camera.keyframe_insert(data_path=prop, frame=frame)
        data.keyframe_insert(data_path="lens", frame=frame)
        for prop in ("aperture_fstop", "focus_distance"):
            data.dof.keyframe_insert(data_path=prop, frame=frame)
    for obj in (camera, data):
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT" if round(point.co.x) in (60, 108) else "LINEAR"
    scene.frame_set(1)
    scene.view_layers[0].update()
    sys.path.insert(0, str(args.look_root))
    from look import apply

    look = apply(
        scene,
        model_commit=route["source_commit"],
        required_commit=args.model_commit,
        terrain_path=args.terrain,
        mode="proposed",
        focus=poses[1][0],
        samples=max(64, args.samples),
    )
    look["near_context_faces"] = fill_near_context(scene, args.terrain, camera)
    physical_glazing()
    timber_detail(scene)
    weather_handoff(scene, args.hdri)
    # Final contact must include any subdivisions introduced by the shared look.
    audit = []
    for frame in range(1, FRAMES + 1):
        scene.frame_set(frame)
        for root in roots:
            root.location.z += planted["walk_z"] - sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", index=2, frame=frame)
        soles = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - planted["walk_z"]) < 0.0001 for z in soles.values()), soles
        audit.append({"frame": frame, "soles": soles})
    for frame, shutter in (
        (1, 0.5),
        (59, 0.5),
        (60, 0),
        (61, 0),
        (62, 0.5),
        (107, 0.5),
        (108, 0),
        (109, 0),
        (110, 0.5),
        (168, 0.5),
    ):
        scene.render.motion_blur_shutter = shutter
        scene.render.keyframe_insert(data_path="motion_blur_shutter", frame=frame)
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.width * 9 // 16
    scene.render.resolution_percentage, scene.render.fps = 100, FPS
    scene.render.threads_mode, scene.render.threads = "FIXED", args.threads
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if args.scout:
        scene.cycles.samples = args.samples
    if args.device == "METAL":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "METAL"
        assert any(device.type == "METAL" for device in prefs.devices)
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
    provenance = {
        "model_commit": args.model_commit,
        "crop": json.loads((args.source / "rain-grove.json").read_text()),
        "look": look,
        "dressing": planted,
        "fps": FPS,
        "frames": FRAMES,
        "characters": "CC0 MakeHuman native24fps fully clothed library; anonymous synthetic children",
        "internal_scout": args.scout,
        "no_scored_claims": True,
        "camera": "0.50m above actual boardwalk, canopy hero, children in lower third",
    }
    scene["kids_rain_grove_provenance"] = json.dumps(provenance)
    return scene, roots, audit, provenance


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model-commit", required=True)
    p.add_argument("--look-root", type=Path, default=ROOT / "film/modal_render")
    p.add_argument(
        "--terrain", type=Path, default=PRIMARY / "runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz"
    )
    p.add_argument(
        "--hdri",
        type=Path,
        default=PRIMARY / "runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr",
    )
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--device", choices=("CPU", "METAL"), default="CPU")
    p.add_argument("--frames", type=int, nargs="+")
    p.add_argument("--scout", action="store_true", help="Internal layout work only; never a user-quality delivery")
    p.add_argument("--blend", type=Path)
    p.add_argument("--build-only", action="store_true")
    args = p.parse_args()
    assert args.scout or (args.width >= 1920 and args.samples >= 64), "User-quality floor is native1080p/64samples"
    args.out.mkdir(parents=True, exist_ok=True)
    scene, roots, audit, provenance = build(args)
    (args.out / "grounding.json").write_text(json.dumps(audit, indent=2) + "\n")
    (args.out / "scene.json").write_text(json.dumps(provenance, indent=2) + "\n")
    if args.blend:
        scene.frame_set(1)
        bpy.ops.file.pack_all()
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()), compress=True)
    if args.build_only:
        return
    timings = []
    for frame in args.frames or range(1, FRAMES + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"{frame:04d}.png")
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        soles = {root.name: sole_minimum(scene, root) for root in roots}
        assert all(abs(z - provenance["dressing"]["walk_z"]) < 0.0001 for z in soles.values()), soles
        timings.append({"frame": frame, "seconds": time.monotonic() - start, "post_render_soles": soles})
        (args.out / "timings.json").write_text(
            json.dumps(
                {
                    "fps": FPS,
                    "width": args.width,
                    "height": scene.render.resolution_y,
                    "samples": scene.cycles.samples,
                    "device": args.device,
                    "frames": timings,
                    "internal_scout": args.scout,
                    "model_commit": args.model_commit,
                },
                indent=2,
            )
            + "\n"
        )


if __name__ == "__main__":
    main()
