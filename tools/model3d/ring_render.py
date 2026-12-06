"""Path-traced stills of Seattle 2080 with the Ring City layer. Runs inside Blender's Python (`bpy`).

    uv run --no-project --python 3.11 --with "bpy==4.5.*" python tools/model3d/ring_render.py \
        --shot commons --res 1600x900 --samples 96

Reads the viewer's own files (`seattle-2080.glb`, `seattle-ring-city.glb`, `seattle-ring-city.json`), so what you see is
the model the plan and the viewer carry. Light, sky, haze and glass are invented, as in `render.py`; the geometry is data.
Cameras start from the viewer's four Ring City views; `SHOTS` below adds lens and look.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import build_compositor, build_world, configure  # noqa: E402
from shots import LOOKS  # noqa: E402

CAPTION = ("Seattle 2080 proposal with the Ring City layer (illustrative). Data: plan, footprints, terrain. "
           "Invented: light, sky, facades, glass.")

# Ring City looks: the sunset look of the film plus a lit-up blue hour; both come from shots.LOOKS and are only tuned here
RING_LOOKS = {
    "sunset": {**LOOKS["sunset"], "haze": 0.6, "haze_depth": 22_000.0, "glow": 40.0},
    "bluehour": {**LOOKS["bluehour"], "exposure": 0.3, "glow": 14.0},
}

# view = key in seattle-ring-city.json; `eye`/`target` override it. Lens in mm.
SHOTS = {
    "overview": {"view": None, "eye": (-2700, -3300, 950), "target": (1000, 600, 40), "lens": 30, "look": "sunset", "glow": 220.0},
    "commons": {"view": "commons", "lens": 30, "look": "sunset"},
    "sky": {"view": "sky", "lens": 26, "look": "sunset"},
    "valley": {"view": None, "eye": (-250, -2500, 240), "target": (600, -1100, 20), "lens": 32, "look": "sunset"},
    "commons_blue": {"view": "commons", "lens": 30, "look": "bluehour"},
    "sky_blue": {"view": "sky", "lens": 26, "look": "bluehour"},
}

# layers that give light (names of glTF parent nodes); the strength comes from the look
GLOW = ("Ring lights",)


def mesh_layer(obj) -> str:
    return obj.parent.name if obj.parent else obj.name


def glow_material(strength: float):
    mat = bpy.data.materials.new("Ring glow")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength
    colour = nodes.new("ShaderNodeVertexColor")
    links.new(colour.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def load(source: Path, glow: float):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("seattle-2080.glb", "seattle-ring-city.glb"):
        if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str((source / name).resolve()), merge_vertices=False):
            raise RuntimeError(f"Could not import {name}")
    glows = {name: glow_material(glow) for name in GLOW}
    counts = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        layer = mesh_layer(obj)
        counts[layer] = counts.get(layer, 0) + 1
        if layer in glows:
            obj.data.materials.clear()
            obj.data.materials.append(glows[layer])
            obj.visible_shadow = False
    return counts


def add_camera(scene, eye, target, lens: float):
    data = bpy.data.cameras.new("Ring camera")
    data.lens, data.sensor_width = lens, 36.0
    data.clip_start, data.clip_end = 2.0, 300_000.0
    cam = bpy.data.objects.new("Ring camera", data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def render(source: Path, shot_name: str, out: Path, res: tuple[int, int], samples: int, device: str, look_name: str | None):
    t0 = time.time()
    shot = SHOTS[shot_name]
    look = RING_LOOKS[look_name or shot["look"]]
    layers = load(source, shot.get("glow", look["glow"]))
    ring = json.loads((source / "seattle-ring-city.json").read_text())
    views = ring["views"]
    view = views.get(shot["view"]) if shot["view"] else None
    eye = shot.get("eye") or view["eye"]
    target = shot.get("target") or view["target"]
    scene = bpy.context.scene
    used = configure(scene, look, res, samples, device, CAPTION)
    build_world(scene, look)
    build_compositor(scene, look)
    add_camera(scene, eye, target, shot["lens"])
    out.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out.resolve())
    loaded = time.time() - t0
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    return {"shot": shot_name, "look": look_name or shot["look"], "res": list(res), "samples": samples, "device": used,
            "load_seconds": round(loaded, 1), "render_seconds": round(time.time() - t1, 1), "file": str(out),
            "ring_layers": {k: v for k, v in layers.items() if k.startswith("Ring")}}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", type=Path, default=Path("twin/public/data/seattle"))
    ap.add_argument("--shot", default="commons", choices=sorted(SHOTS))
    ap.add_argument("--look", choices=sorted(RING_LOOKS))
    ap.add_argument("--res", default="1280x720")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    res = tuple(int(v) for v in args.res.split("x"))
    out = args.out or Path("runs/ring") / f"ring-{args.shot}.png"
    print(json.dumps(render(args.input, args.shot, out, res, args.samples, args.device, args.look)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
