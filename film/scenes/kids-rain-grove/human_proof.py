"""Fresh native Blender append/render verification; MPFB is never imported here."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from humans import ASSETS, LIBRARY, OUT, build_child, fabric, sole_minimum


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT / "append-proof-native24")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--frames", type=int, nargs="+", default=[13, 43])
    p.add_argument("--device", choices=("CPU", "METAL"), default="CPU")
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.frame_end = 24, 168
    roots = [build_child("Child A", 1.38, 0, 0), build_child("Child B", 1.29, 1, 12)]
    assert not any(name == "mpfb" or name.startswith("mpfb.") for name in sys.modules)
    for root, x in zip(roots, (-0.37, 0.37)):
        root.location.x = x
    contacts = []
    for frame in range(1, 169):
        scene.frame_set(frame)
        for root in roots:
            root.location.z -= sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", index=2, frame=frame)
        values = {root.name: sole_minimum(scene, root) for root in roots}
        assert max(map(abs, values.values())) < 1e-5, values
        contacts.append({"frame": frame, "minimum_z": values})
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "grounding.json").write_text(json.dumps(contacts, indent=2) + "\n")
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(fabric("Neutral proof floor", (0.055, 0.07, 0.05)))
    data = bpy.data.cameras.new("Native character verification")
    data.lens = 48
    cam = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(cam)
    cam.location = (2.6, 4.7, 1.8)
    cam.rotation_euler = (Vector((0, 0, 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    world = bpy.data.worlds.new("Native character daylight")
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
    if a.device == "METAL":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    scene.cycles.samples, scene.cycles.use_denoising = a.samples, True
    scene.cycles.pixel_filter_type, scene.cycles.filter_width = "BLACKMAN_HARRIS", 1.5
    scene.cycles.max_bounces = 6
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.resolution_x, scene.render.resolution_y = a.width, int(a.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    bpy.ops.file.pack_all()
    assert all(image.packed_file or image.source != "FILE" or not image.users for image in bpy.data.images)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out / "native-proof.blend"))
    for frame in a.frames:
        scene.frame_set(frame)
        scene.render.filepath = str(a.out / f"proof-{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    sources = [
        "mpfb2/LICENSE.ASSETS.md",
        "makehuman-system/clothes/male_casualsuit05/male_casualsuit05.mhclo",
        "makehuman-system/clothes/shoes05/shoes05.mhclo",
        "makehuman-system/hair/ponytail01/ponytail01.mhclo",
        "makehuman-system/hair/short04/short04.mhclo",
    ]
    receipt = {
        "library": str(LIBRARY),
        "library_sha256": hashlib.sha256(LIBRARY.read_bytes()).hexdigest(),
        "mpfb_imported": False,
        "fps": 24,
        "duration_seconds": 7,
        "frames": 168,
        "sampled_contacts": len(contacts) * 2,
        "max_contact_error_m": max(abs(z) for f in contacts for z in f["minimum_z"].values()),
        "proof_width": a.width,
        "proof_height": scene.render.resolution_y,
        "samples": a.samples,
        "asset_license": "CC0 1.0; MPFB program GPL3 is not imported by the renderer",
        "source_files": {s: hashlib.sha256((ASSETS / s).read_bytes()).hexdigest() for s in sources},
        "source_urls": [
            "https://github.com/makehumancommunity/mpfb2",
            "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html",
        ],
        "caveat": "Generated ordinary clothed characters; authored gait, not recorded people or observed pedestrian motion",
    }
    (a.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
