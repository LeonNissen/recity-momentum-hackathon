"""Exercise the actual Blender node graph and one CPU pixel render, without GPU spend."""
import argparse
import json
from pathlib import Path

import bpy
from mathutils import Vector

from look import apply


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--terrain", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    data = bpy.data.cameras.new("Check camera")
    camera = bpy.data.objects.new("Check camera", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = (-2000, -2000, 120)
    camera.rotation_euler = (Vector((1000, 1000, 80))-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.clip_end = 350000
    bpy.ops.mesh.primitive_plane_add(size=10000)
    water = bpy.context.object
    material = bpy.data.materials.new("water")
    water.data.materials.append(material)
    original_vertices = len(water.data.vertices)
    try:
        apply(scene, model_commit="a"*40, required_commit="b"*40, terrain_path=args.terrain)
    except ValueError:
        pass
    else:
        raise AssertionError("Stale model was accepted")
    receipt = apply(scene, model_commit="a"*40, required_commit="a"*40, terrain_path=args.terrain)
    assert len(water.data.vertices) == original_vertices
    assert any(n.type == "VOLUME_ABSORPTION" for n in material.node_tree.nodes)
    assert scene.render.use_motion_blur
    assert receipt["terrain"]["faces"] > 100000
    args.out.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.filepath = str(args.out / "node-check.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "node-check.blend"))
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2))
    print("Blender look check: stale-export rejection, 4 structural assertions and actual 32px/128-sample render completed")


if __name__ == "__main__":
    main()
