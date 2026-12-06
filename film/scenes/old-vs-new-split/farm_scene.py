"""Modal SCRIPT adapter; each full-HD frame supplies one native 960x1080 panel.

The centre crop preserves the original portrait camera: sensor width is doubled
for the uncropped 1920-wide render. Pairing crops is composition, never upscaling.
No cloud call or rendering happens at import.
"""

import json
import sys
from pathlib import Path


def build_scene(job):
    import bpy
    import numpy as np
    from mathutils import Vector

    assets = Path(job["asset_root"])
    config = json.loads(Path(job["source"]).read_text())
    if config["stage"] == "look-test-only" and len(job["frames"]) > 3:
        raise ValueError("Historical model bundle is restricted to look-test stills")
    sys.path.insert(0, str(assets / "library"))
    import render_scene as core
    from look import apply, water_material

    if job["samples"] < 64:
        raise ValueError("Quality scene requires at least 64 samples")
    if (job["width"], job["height"]) != (1920, 1080) and not job.get("internal_api_test"):
        raise ValueError("Quality source frame must be native 1920x1080")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for filename in ["seattle-2080.glb", "seattle-today-delta.glb"]:
        path = config["models"][filename]["path"]
        if not path or path.startswith("UNBOUND"):
            raise ValueError("Shared current-model Volume paths have not been bound")
        bpy.ops.import_scene.gltf(filepath=path, merge_vertices=False)
    for obj in list(bpy.context.scene.objects):
        obj.hide_render = core.phase(obj) == ("plan" if config["side"] == "today" else "today")
    s = core.setup(job["width"], job["samples"])
    s.render.resolution_y = job["height"]
    s.render.fps = job["fps"]
    s.render.threads = 2 if job.get("local_cpu") else 8
    s.render.use_lock_interface = True
    shot = config["shot"]
    camera = core.camera(shot["eye"], shot["target"], shot["lens"])
    camera.data.sensor_fit, camera.data.sensor_width = "HORIZONTAL", 72
    camera.data.clip_end = 350000
    frames = config["native_frames"]
    for frame in range(1, frames + 1):
        progress = (frame - 1) / (frames - 1)
        camera.location = Vector(shot["eye"]).lerp(Vector(shot["target"]), progress * .045)
        camera.rotation_euler = (Vector(shot["target"]) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)
    for curve in camera.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    s.frame_set(1)
    receipt = apply(s, model_commit=config["model_commit"], required_commit=config["required_model_commit"],
                    terrain_path=assets / "seattle-horizon.npz", mode=config["look_mode"],
                    hdri=assets / "sky.hdr", focus=shot["target"], samples=job["samples"], rain=False)
    if config["look_mode"] == "storm":
        # The shared storm softbox is designed for people a few metres away.
        # A broad diffuse sun also lights this wider district consistently.
        light = bpy.data.lights.new("Overcast district fill", "SUN")
        light.energy, light.angle, light.color = .8, .14, (.75, .83, 1)
        obj = bpy.data.objects.new(light.name, light)
        s.collection.objects.link(obj)
        obj.rotation_euler = Vector((.2, .5, -.8)).to_track_quat("-Z", "Y").to_euler()
    # Identical physical weather/grade within each pair. The design is compared
    # under the same event, rather than making the right-hand weather nicer.
    receipt["comparison_lighting"] = "identical within the matched pair"
    receipt["model_sha256"] = {k: v["sha256"] for k, v in config["models"].items()}
    s["shared_look_receipt"] = json.dumps(receipt)
    s.cycles.device = "CPU" if job.get("local_cpu") else "GPU"
    s.cycles.denoiser, s.cycles.denoising_use_gpu = "OPENIMAGEDENOISE", False
    data = dict(np.load(assets / "scene-grid.npz"))
    bvh = core.ground_tree() if config["hazard"] in ("landslide", "wildfire") else None
    if config["hazard"] == "landslide":
        core.slide_ground(data, bvh)
    water = core.material("Physical floodwater", (.018, .085, .11))
    water_material(water)
    soil = core.material("Moving wet earth", (.24, .13, .055), .75)
    coverage = soil.node_tree.nodes.new("ShaderNodeVertexColor")
    coverage.layer_name = "Source thickness coverage"
    soil.node_tree.links.new(coverage.outputs["Alpha"], soil.node_tree.nodes.get("Principled BSDF").inputs["Alpha"])
    burnt = core.material("Consumed vegetation grid", (.035, .025, .018), .95)
    burnt.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .25
    flame = core.material("Vegetation fire glyphs", (1, .065, .002), emission=1)
    nodes, links = flame.node_tree.nodes, flame.node_tree.links
    noise, coords = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeTexCoord")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .25, 3
    links.new(coords.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], nodes.get("Principled BSDF").inputs["Alpha"])
    dynamic = []

    def update(active_scene, depsgraph=None):
        if active_scene != s:
            return
        f = active_scene.frame_current + active_scene.frame_subframe
        progress = min(1, max(0, (f - 1) / (frames - 1)))
        index = shot["start_index"] + progress * (shot["end_index"] - shot["start_index"])
        for obj in dynamic:
            old_mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
        dynamic.clear()
        if config["hazard"] == "river":
            obj = core.water_surface(data, index, config["side"], water)
            optical = obj.modifiers.new("Optical volume / authored depth", "SOLIDIFY")
            optical.thickness, optical.offset = 20, -1
            dynamic.append(obj)
        elif config["hazard"] == "landslide":
            dynamic.append(core.slide_surface(data, index, soil))
        else:
            noise.inputs["W"].default_value = index * .8
            dynamic.extend(core.fire_surface(data, index, config["side"], bvh, [burnt, flame]))
        s["source_frame_index"] = index
        s["source_minute"] = float(np.interp(index, np.arange(len(data["minutes"])), data["minutes"]))

    update(s)
    bpy.app.handlers.frame_change_pre.append(update)
    s.frame_start, s.frame_end = 1, frames
    s["comparison_source"] = json.dumps(config)
    bpy.ops.file.pack_all()
    return s
