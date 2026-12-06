"""Wide city/water/mountain proof using an explicitly pinned current export."""
import json
from pathlib import Path


def build_scene(job):
    import bpy
    from mathutils import Vector
    from look import apply
    assets = Path(job["asset_root"])
    provenance = json.loads((assets / "model-source.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=job["source"], merge_vertices=False)
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("Seattle water and Cascades")
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = (-2500, -1800, 65)
    target = Vector((800, 350, 85))
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.lens, camera_data.clip_end = 40, 400000
    camera_data.dof.use_dof = True
    camera_data.dof.focus_distance, camera_data.dof.aperture_fstop = (target-camera.location).length, 8
    apply(scene, model_commit=provenance["commit"], required_commit=provenance["required_commit"],
          terrain_path=assets / "seattle-horizon.npz", mode="proposed", samples=job["samples"])
    scene["model_provenance"] = json.dumps(provenance)
    return scene
