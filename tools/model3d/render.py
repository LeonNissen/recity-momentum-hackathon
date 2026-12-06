"""Render a shot of the built scene with Cycles. Runs inside Blender's Python (`bpy`).

    uv run --no-project --python 3.11 --with "bpy==4.5.*" python tools/model3d/render.py \
        --blend runs/model3d/seattle/seattle.blend --shot skyline_push --frame 0 --res 1280x720 --samples 64

Looks and shots: `shots.py`. The look (sky, sun, haze, glow, grade) is invented; the geometry is the data.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shots import LOOKS, SHOTS  # noqa: E402

CAPTION = "Seattle. Data: footprints, heights (67% measured, rest assumed), terrain, tree cover. Invented: facades, single trees, light."
CAPTION_REDESIGN = " New blocks, parks: proposed."
CAPTION_FLOOD = " Water: 1-in-100-year river flood depth."
CAPTION_WAVE = " Water: our own model of the arrival, timing assumed; it ends on the toolkit's 1-in-100-year river flood depth."


def pick_device(scene, want: str = "auto") -> str:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ([want.upper()] if want != "auto" else ["OPTIX", "CUDA", "METAL"]):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return f"{kind}: " + ", ".join(d.name for d in gpus)
    scene.cycles.device = "CPU"
    return "CPU"


def set_look_values(values: dict):
    nodes = bpy.data.node_groups["Look"].nodes
    for key in ("night", "edge_glow", "trails", "window_light", "time", "redesign"):
        nodes[key].outputs[0].default_value = values[key]


def build_world(scene, look: dict):
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    bg = tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = look["sky_strength"]
    tree.links.new(bg.outputs[0], out.inputs["Surface"])
    az = math.radians(look["sun_azimuth"])  # compass bearing of the sun, clockwise from north
    sun_dir = Vector((math.sin(az), math.cos(az), 0.0))
    if look["sky"] == "nishita":
        sky = tree.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "NISHITA"
        sky.sun_elevation = math.radians(look["sun_elevation"])
        sky.sun_rotation = az  # checked by eye: 0 puts the sun in the north (+y), positive turns clockwise
        sky.air_density, sky.dust_density, sky.ozone_density = 1.0, 1.0, 1.0
        sky.sun_size = math.radians(0.8)
        if "backdrop" not in look:
            tree.links.new(sky.outputs[0], bg.inputs["Color"])
            return
        # the sky lights the scene; the camera sees a painted gradient instead (the physical sky turns mustard at low sun)
        geo = tree.nodes.new("ShaderNodeNewGeometry")
        sep = tree.nodes.new("ShaderNodeSeparateXYZ")
        tree.links.new(geo.outputs["Incoming"], sep.inputs[0])
        up = tree.nodes.new("ShaderNodeMath")
        up.operation = "MULTIPLY_ADD"
        up.inputs[1].default_value, up.inputs[2].default_value = -0.5, 0.5
        tree.links.new(sep.outputs[2], up.inputs[0])
        paint = tree.nodes.new("ShaderNodeValToRGB")
        tree.links.new(up.outputs[0], paint.inputs[0])
        cr = paint.color_ramp
        scale = 2.0 ** (-look["exposure"]) * 0.6 / look["sky_strength"]  # colours given as they should look after exposure
        while len(cr.elements) < len(look["backdrop"]):
            cr.elements.new(0.5)
        for el, (pos, colour) in zip(cr.elements, look["backdrop"]):
            el.position, el.color = pos, (*[c * scale for c in colour], 1.0)
        path = tree.nodes.new("ShaderNodeLightPath")
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        tree.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        tree.links.new(sky.outputs[0], mix.inputs[6])
        tree.links.new(paint.outputs[0], mix.inputs[7])
        tree.links.new(mix.outputs[2], bg.inputs["Color"])
        return
    # a painted sky: height above the horizon picks the colour, the side of the sunset warms the horizon
    geo = tree.nodes.new("ShaderNodeNewGeometry")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo.outputs["Incoming"], sep.inputs[0])  # for the world: minus the view direction
    up = tree.nodes.new("ShaderNodeMath")  # 0 straight down, 0.5 the horizon, 1 straight up
    up.operation = "MULTIPLY_ADD"
    up.inputs[1].default_value, up.inputs[2].default_value = -0.5, 0.5
    tree.links.new(sep.outputs[2], up.inputs[0])
    dot = tree.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    tree.links.new(geo.outputs["Incoming"], dot.inputs[0])
    dot.inputs[1].default_value = (-sun_dir.x, -sun_dir.y, 0.0)
    toward = tree.nodes.new("ShaderNodeMapRange")
    tree.links.new(dot.outputs["Value"], toward.inputs[0])
    toward.inputs[1].default_value, toward.inputs[2].default_value = -0.2, 1.0

    def ramp(stops):
        node = tree.nodes.new("ShaderNodeValToRGB")
        tree.links.new(up.outputs[0], node.inputs[0])
        cr = node.color_ramp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for el, (pos, colour) in zip(cr.elements, stops):
            el.position, el.color = pos, (*colour, 1.0)
        return node

    if look["sky"] == "dusk":
        away = ramp([(0.0, (0.005, 0.008, 0.015)), (0.5, (0.06, 0.11, 0.22)), (0.56, (0.035, 0.07, 0.19)), (0.75, (0.012, 0.03, 0.11)), (1.0, (0.004, 0.01, 0.05))])
        sunset = ramp([(0.0, (0.01, 0.008, 0.01)), (0.5, (0.95, 0.30, 0.05)), (0.515, (0.55, 0.22, 0.12)), (0.55, (0.10, 0.12, 0.25)), (0.7, (0.02, 0.045, 0.14)), (1.0, (0.004, 0.01, 0.05))])
    else:  # overcast
        away = ramp([(0.0, (0.03, 0.03, 0.03)), (0.5, (0.30, 0.32, 0.34)), (0.7, (0.22, 0.24, 0.27)), (1.0, (0.16, 0.18, 0.21))])
        sunset = ramp([(0.0, (0.03, 0.03, 0.03)), (0.5, (0.42, 0.42, 0.40)), (0.7, (0.26, 0.27, 0.29)), (1.0, (0.16, 0.18, 0.21))])
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    tree.links.new(toward.outputs[0], mix.inputs[0])
    tree.links.new(away.outputs[0], mix.inputs[6])
    tree.links.new(sunset.outputs[0], mix.inputs[7])
    tree.links.new(mix.outputs[2], bg.inputs["Color"])


def build_compositor(scene, look: dict, bloom: bool = True):
    scene.view_layers[0].use_pass_mist = True
    mist = scene.world.mist_settings
    mist.start, mist.depth, mist.falloff = 300.0, look.get("haze_depth", 22_000.0), "QUADRATIC"
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    out = tree.nodes.new("CompositorNodeComposite")
    scene.view_layers[0].use_pass_z = True
    solid = tree.nodes.new("CompositorNodeMath")  # the sky (no depth) is left alone, it brings its own horizon
    solid.operation = "LESS_THAN"
    solid.inputs[1].default_value = 1.0e6
    tree.links.new(layers.outputs["Depth"], solid.inputs[0])
    near = tree.nodes.new("CompositorNodeMath")
    near.operation = "MULTIPLY"
    tree.links.new(layers.outputs["Mist"], near.inputs[0])
    tree.links.new(solid.outputs[0], near.inputs[1])
    amount = tree.nodes.new("CompositorNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = look["haze"]
    tree.links.new(near.outputs[0], amount.inputs[0])
    haze = tree.nodes.new("CompositorNodeMixRGB")
    # the haze colour is given as it should look after exposure; with a painted backdrop it has to meet the horizon's brightness
    scale = 2.0 ** (-look["exposure"]) * (0.6 if "backdrop" in look else 0.18)
    haze.inputs[2].default_value = (*[c * scale for c in look["haze_colour"]], 1.0)
    tree.links.new(amount.outputs[0], haze.inputs[0])
    tree.links.new(layers.outputs["Image"], haze.inputs[1])
    last = haze.outputs[0]
    if bloom:
        try:
            glare = tree.nodes.new("CompositorNodeGlare")
            glare.glare_type = "BLOOM"
            glare.quality = "HIGH"
            for name, value in (("Threshold", 1.0 * 2.0 ** (-look["exposure"])), ("Strength", 0.6), ("Size", 0.5)):
                if name in glare.inputs:
                    glare.inputs[name].default_value = value
            tree.links.new(last, glare.inputs[0])
            last = glare.outputs[0]
        except Exception as error:  # the glare node changed between Blender versions; a frame without bloom is still a frame
            print("bloom skipped:", error)
    tree.links.new(last, out.inputs[0])


def set_roads(look: dict):
    """With the aerial photo on the ground the streets are in the picture already: keep only what the look adds."""
    if not bpy.context.scene.get("model3d_imagery"):
        return
    for name in ("Roads_minor", "Paths", "Rail"):
        if name in bpy.data.objects:  # at night the streets come back, for their lamp glow
            bpy.data.objects[name].hide_render = not (name == "Roads_minor" and look["night"] > 0.5)
    if "Roads_major" in bpy.data.objects:
        bpy.data.objects["Roads_major"].hide_render = False


def set_wave(progress: float | None):
    """Move the flood surface to its state at `progress` (0 to 1) of the flood arrival of #i111, or to the final map (None).

    Vertices outside the area the wave file covers have no arrival time: their depth grows linearly with progress.
    A dry vertex sits half a metre under the ground.
    """
    for ob in bpy.data.collections["Hazard"].objects if "Hazard" in bpy.data.collections else []:
        me = ob.data
        if "wave_base" not in me.attributes:
            continue

        def read(name):
            values = np.empty(len(me.vertices), np.float32)
            me.attributes[name].data.foreach_get("value", values)
            return values

        base, final = read("wave_base"), read("wave_final")
        if progress is None:
            depth = final
        else:
            at = min(max(progress, 0.0), 1.0) * (ob["wave_frames"] - 1)
            lo = int(at)
            hi = min(lo + 1, ob["wave_frames"] - 1)
            a, b = read(f"wave_{lo:02d}"), read(f"wave_{hi:02d}")
            depth = np.where(a < 0, final * progress, a + (b - a) * (at - lo))
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co[2::3] = np.where(depth > 0.03, base + depth, base - 0.5)
        me.vertices.foreach_set("co", co)
        me.update()


def set_scenario(name: str, below_m: float = 0.0):
    def show(collection_name: str, on: bool):
        coll = bpy.data.collections.get(collection_name)
        if coll:
            coll.hide_render = not on

    redesign = name.startswith("redesign")
    show("Buildings_removed_by_plan", not redesign)
    show("Trees_removed_by_plan", not redesign)
    show("Redesign", redesign)
    for ob in bpy.data.collections["Hazard"].objects if "Hazard" in bpy.data.collections else []:
        ob.hide_render = not name.endswith("flood")
        ob.location.z = below_m  # the water surface rises to the toolkit's depth; the timing of the rise is ours


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def set_camera(scene, shot: dict, t: float):
    keys = shot["keys"]
    f = ease(min(max(t, 0.0), 1.0)) * (len(keys) - 1)
    i = min(int(f), len(keys) - 2)
    a, b, w = keys[i], keys[i + 1], f - i
    pos = Vector(a["pos"]).lerp(Vector(b["pos"]), w)
    look = Vector(a["look"]).lerp(Vector(b["look"]), w)
    cam = scene.camera
    cam.location = pos
    cam.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = a["lens"] + (b["lens"] - a["lens"]) * w
    cam.data.sensor_width = 36.0
    cam.data.clip_start, cam.data.clip_end = 2.0, 300_000.0


def configure(scene, look: dict, res: tuple[int, int], samples: int, device: str, caption: str | None) -> str:
    scene.render.engine = "CYCLES"
    used = pick_device(scene, device)
    c = scene.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, 0.02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 3, 4, 4
    c.sample_clamp_indirect = 8.0
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = res[0], res[1], 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = look["exposure"]
    r = scene.render
    r.use_stamp = bool(caption)
    if caption:
        for key in ("date", "time", "render_time", "frame", "scene", "camera", "filename", "memory", "hostname", "lens", "marker", "sequencer_strip", "frame_range"):
            if hasattr(r, f"use_stamp_{key}"):
                setattr(r, f"use_stamp_{key}", False)
        r.use_stamp_note, r.stamp_note_text, r.use_stamp_labels = True, caption, False
        r.stamp_font_size = max(8, res[1] // 90)
        r.stamp_background, r.stamp_foreground = (0, 0, 0, 0.8), (1, 1, 1, 1.0)
    return used


def render_frame(shot_name: str, frame: int, frames: int, out: Path, res=(1280, 720), samples=64, device="auto",
                 look_name: str | None = None, scenario: str | None = None, caption: bool = True, shot: dict | None = None) -> dict:
    scene = bpy.context.scene
    shot = shot or SHOTS[shot_name]
    look = LOOKS[look_name or shot["look_name"]]
    scenario = scenario or shot["scenario"]
    text = None
    if caption:
        water = "" if not scenario.endswith("flood") else CAPTION_WAVE if shot.get("wave") else CAPTION_FLOOD
        text = CAPTION + (CAPTION_REDESIGN if scenario.startswith("redesign") else "") + water
    used = configure(scene, look, res, samples, device, text)
    progress = frame / max(frames - 1, 1)
    set_look_values({**look, "time": progress * shot.get("seconds", 5.0), "redesign": 1.0 if scenario.startswith("redesign") else 0.0})
    build_world(scene, look)
    build_compositor(scene, look)
    set_scenario(scenario, -shot.get("water_rise_m", 0.0) * (1.0 - ease(progress)))
    set_wave(progress if shot.get("wave") else None)
    set_roads(look)
    set_camera(scene, shot, frame / max(frames - 1, 1))
    out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out.resolve())
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    return {"shot": shot_name, "frame": frame, "frames": frames, "look": look_name or shot["look_name"], "scenario": scenario,
            "res": list(res), "samples": samples, "device": used, "render_seconds": round(time.time() - t0, 2), "file": str(out)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--blend", type=Path, default=Path("runs/model3d/seattle/seattle.blend"))
    ap.add_argument("--shot", default="skyline_push", choices=sorted(SHOTS))
    ap.add_argument("--look", choices=sorted(LOOKS))
    ap.add_argument("--scenario", choices=["today", "flood", "redesign", "redesign_flood"])
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--frames", type=int, default=120)
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--no-caption", action="store_true")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    load = time.time() - t0
    res = tuple(int(v) for v in args.res.split("x"))
    look = args.look or SHOTS[args.shot]["look_name"]
    out = args.out or Path("runs/model3d/seattle/frames") / f"{args.shot}-{look}-{args.frame:04d}.png"
    info = render_frame(args.shot, args.frame, args.frames, out, res, args.samples, args.device, args.look, args.scenario, not args.no_caption)
    info["load_seconds"] = round(load, 1)
    print(json.dumps(info))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
