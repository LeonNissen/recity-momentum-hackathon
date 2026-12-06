"""Finale-only native1080/64+sample plates and self-contained packed Blender scenes."""
import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy
import numpy as np

FILM = Path(__file__).resolve().parents[2]
ROOT = FILM.parent
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(FILM))
from rough_scene import camera, material, mesh, setup  # noqa: E402

HELPER = ROOT / "film/modal_render"
TERRAIN = PRIMARY / "runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz"
HDRI = PRIMARY / "runs/film/v4-scenes/modal-proof/input/kloofendal_overcast_puresky_4k.hdr"


def phase(obj):
    while obj.parent:
        obj = obj.parent
    return obj.get("phase", "shared")


def overlay_layers(t):
    xy, z = t["xy"], t["z"]
    colors = {"flood_river_rp100": (.06, .44, .76), "flood_coast": (.02, .65, .72),
              "landslide": (.68, .25, .07), "liquefaction": (.55, .16, .72)}
    layers = []
    _, w = z.shape
    for name, color in colors.items():
        on = t[name] > .1
        cells = on[:-1, :-1] | on[1:, :-1] | on[:-1, 1:] | on[1:, 1:]
        rr, cc = np.where(cells)
        faces = [(int(r*w+c), int((r+1)*w+c), int((r+1)*w+c+1), int(r*w+c+1)) for r, c in zip(rr, cc)]
        lift = np.maximum(t[name], .1) if name == "flood_river_rp100" else .7
        verts = np.dstack([xy, z + lift]).reshape(-1, 3)
        mat = material(name, color, .42, .18)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        transparent = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = .18
        links.new(transparent.outputs[0], mix.inputs[1])
        links.new(nodes.get("Principled BSDF").outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
        layers.append(mesh("Mapped " + name, verts.tolist(), faces, mat))
    return layers


def ignition(t):
    """Authored flame/smoke on mapped forest-risk cells, no spread or impact solver."""
    candidates = np.argwhere((t["wildfire"] > .25) & (t["lc_tree"] > .25))
    if len(candidates) == 0:
        raise ValueError("No source forest/wildfire cells available; do not invent ignition sites")
    xy = t["xy"][candidates[:, 0], candidates[:, 1]]
    selected, layers = [], []
    rng = random.Random(134)
    flame = material("Authored fire / not spread simulation", (.9, .065, .004), .8, 1.6)
    smoke = bpy.data.materials.new("Authored smoke / not atmospheric prediction")
    smoke.use_nodes = True
    nodes, links = smoke.node_tree.nodes, smoke.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (.12, .14, .16, 1)
    volume.inputs["Anisotropy"].default_value = .2
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4
    noise.inputs["Detail"].default_value = 3
    density = nodes.new("ShaderNodeMath")
    density.operation = "MULTIPLY"
    density.inputs[1].default_value = .012
    links.new(noise.outputs["Fac"], density.inputs[0])
    links.new(density.outputs[0], volume.inputs["Density"])
    links.new(volume.outputs["Volume"], out.inputs["Volume"])
    for anchor in [(-2500, -6500), (4500, -3000), (1500, 5000)]:
        distance = np.linalg.norm(xy-np.array(anchor), axis=1)
        if selected:
            for previous in selected:
                distance[np.linalg.norm(xy-previous, axis=1) < 1500] = np.inf
        index = int(np.argmin(distance))
        if not math.isfinite(float(distance[index])):
            continue
        r, c = candidates[index]
        x, y = xy[index]
        ground = float(t["z"][r, c])
        selected.append(xy[index])
        for j in range(7):
            at = (x+rng.uniform(-35, 35), y+rng.uniform(-35, 35), ground+16+j*9)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=at)
            obj = bpy.context.object
            obj.name = "Authored ignition / real mapped forest cell"
            obj.scale = (18-j, 16-j, 28-j*2)
            obj.data.materials.append(flame)
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
            scale = obj.scale.copy()
            for frame in range(16, 74, 6):
                obj.scale = scale * rng.uniform(.88, 1.12)
                obj.keyframe_insert(data_path="scale", frame=frame)
            layers.append(obj)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(x+24, y+15, ground+180))
        obj = bpy.context.object
        obj.name = "Authored local smoke plume"
        obj.scale = (85, 70, 160)
        obj.data.materials.append(smoke)
        layers.append(obj)
    return layers, [point.tolist() for point in selected]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--plates", nargs="+", choices=["on", "off"], default=["on", "off"])
    p.add_argument("--pack-only", action="store_true")
    a = p.parse_args()
    if a.width < 1920 or a.samples < 64:
        p.error("Native1920x1080 and64+samples are the minimum, including proofs")
    provenance = json.loads((a.out / "model-source.json").read_text())
    config = json.loads(Path(__file__).with_name("config.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(a.out / "wide.glb"), merge_vertices=False)
    s = setup(a.width, a.samples)
    s.render.threads, s.render.fps = 2, 24
    s.frame_start, s.frame_end = 1, 72
    cam = config["finale_camera"]
    camera(cam["eye"], cam["target"], cam["lens"])
    s.camera.data.clip_end = 400000
    for obj in s.objects:
        if obj.type == "MESH":
            obj.hide_render = phase(obj) == "today"
    t = dict(np.load(a.out / "hazard-surfaces.npz"))
    layers = overlay_layers(t)
    effects, sites = ignition(t)
    layers += effects
    for obj in layers:
        for frame, hidden in [(1, True), (16, False), (72, False)]:
            obj.hide_render = hidden
            obj.keyframe_insert(data_path="hide_render", frame=frame)
    bpy.context.view_layer.update()
    sys.path.insert(0, str(HELPER))
    from look import apply
    hashes = {name: hashlib.sha256((HELPER / name).read_bytes()).hexdigest() for name in ["look.py", "terrain.py"]}
    # prepare() independently checked input hashes and model-code equality with fetched main
    actual = provenance["producer_model_commit"]
    receipt = apply(s, model_commit=actual, required_commit=actual, terrain_path=TERRAIN,
                    mode="storm", hdri=HDRI, focus=cam["target"], samples=a.samples, rain=True)
    # The shared 35m light is a close-shot rig; add soft district-scale illumination
    fill = bpy.data.lights.new("Wide-scene overcast fill / authored", "SUN")
    fill.energy, fill.angle, fill.color = .65, math.radians(8), (.72, .82, 1)
    fill_obj = bpy.data.objects.new(fill.name, fill)
    s.collection.objects.link(fill_obj)
    fill_obj.rotation_euler = (.6, -.4, -.2)
    receipt.update(helper_sha256=hashes, verified_model=provenance, authored_ignition_cells_model_m=sites,
                   native_resolution=[a.width, a.width*9//16], native_fps=24,
                   camera=cam, wide_fill={"energy": .65, "angle_degrees": 8, "authored": True},
                   terrain_attribution=json.loads(TERRAIN.with_suffix(".json").read_text())["attribution"],
                   hdri="Kloofendal Overcast Pure Sky / Greg Zaal / Poly Haven / CC0",
                   scope="Finale only; risk layers and ignition are illustrations, not joint physical simulation")
    (a.out / "look-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    s.frame_set(1)
    bpy.ops.file.pack_all()
    unpacked = [image.filepath for image in bpy.data.images if image.source == "FILE" and not image.packed_file]
    if unpacked:
        raise ValueError(f"Unpacked image dependencies: {unpacked}")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out / "finale-animated.blend"), compress=True)
    timings = {}
    if not a.pack_only:
        for plate in a.plates:
            s.frame_set(60 if plate == "on" else 1)
            s.render.filepath = str(a.out / f"hazards-{plate}-{a.width}.png")
            start = time.monotonic()
            bpy.ops.render.render(write_still=True)
            timings[plate] = time.monotonic()-start
            (a.out / f"timings-quality-{a.width}.json").write_text(json.dumps(timings, indent=2)+"\n")


if __name__ == "__main__":
    main()
