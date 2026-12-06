"""A physical CRT in a dark room. No dashboard, overlays or stock assets."""

import argparse
import json
import math
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from evidence import load_evidence


def ease(v):
    v = min(1, max(0, v))
    return v * v * (3 - 2 * v)


def mat(name, color, rough=.5, metallic=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    return m


def box(name, pos, size, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("Soft manufactured edge", "BEVEL")
        mod.width, mod.segments = bevel, 12
    return o


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def light(name, pos, target, color, energy, size):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.color, d.shape, d.size = energy, color, "DISK", size
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = pos
    aim(o, target)
    return o


def surface(material):
    verts, uv, faces = [], [], []
    nx, nz = 64, 48
    for j in range(nz + 1):
        v = j / nz
        for i in range(nx + 1):
            u = i / nx
            x, z = (u - .5) * 2.46, 1.8 + (v - .5) * 1.70
            # The face is a shallow compound curve, like a real glass tube
            y = -1.24 + .105 * ((2*u - 1)**2 + (2*v - 1)**2)
            verts.append((x, y, z))
            uv.append((u, v))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh = bpy.data.meshes.new("Compound curved CRT glass")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.uv_layers.new(name="Tube coordinates")
    for poly in mesh.polygons:
        poly.use_smooth = True
        for idx in poly.loop_indices:
            mesh.uv_layers.active.data[idx].uv = uv[mesh.loops[idx].vertex_index]
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def setup(width, samples, texture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, True
    s.cycles.use_adaptive_sampling = False
    s.cycles.pixel_filter_type, s.cycles.filter_width = "BLACKMAN_HARRIS", 1.5
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 4, 2, 2
    s.render.threads_mode, s.render.threads = "FIXED", 3
    s.render.use_persistent_data = False
    s.render.resolution_x, s.render.resolution_y = width, round(width * 9 / 16)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGB"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .2
    world = bpy.data.worlds.new("Unlit room")
    world.use_nodes = True
    world.node_tree.nodes.get("Background").inputs["Color"].default_value = (.03, .04, .06, 1)
    world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .05
    s.world = world
    case = mat("Aged warm-grey ABS", (.20, .205, .18), .57)
    p = case.node_tree.nodes.get("Principled BSDF")
    noise, bump = case.node_tree.nodes.new("ShaderNodeTexNoise"), case.node_tree.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value = 210
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .13, .018
    case.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    case.node_tree.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    black = mat("Rubber bezel", (.009, .012, .011), .48)
    metal = mat("Brushed dark metal", (.07, .085, .08), .34, .65)
    desk = mat("Old dark desktop", (.065, .045, .028), .36)
    wall = mat("Concrete in shadow", (.055, .064, .062), .9)
    box("Desktop", (0, -.25, .0), (8.5, 5.7, .16), desk, .04)
    box("Back wall", (0, 2.8, 2.9), (12, .2, 6), wall)
    box("Left room wall", (-4.3, 0, 2.9), (.2, 8, 6), wall)
    box("Monitor pedestal", (0, .0, .26), (1.45, 1.20, .35), black, .13)
    box("Deep CRT housing", (0, .06, 1.61), (3.23, 2.25, 2.65), case, .17)
    # Raised bezel encloses the tube; the housing never covers its luminous face
    for name, pos, size in [
        ("Top bezel", (0, -1.125, 2.92), (3.10, .32, .24)),
        ("Bottom bezel", (0, -1.125, .65), (3.10, .32, .47)),
        ("Left bezel", (-1.44, -1.125, 1.8), (.31, .32, 2.25)),
        ("Right bezel", (1.44, -1.125, 1.8), (.31, .32, 2.25)),
    ]:
        box(name, pos, size, case, .06)
    # Black inner frame masks the squared CRT housing aperture
    for pos, size in [((0, -1.155, 2.72), (2.64, .06, .15)),
                      ((0, -1.155, .9), (2.64, .06, .15)),
                      ((-1.30, -1.155, 1.8), (.16, .06, 1.85)),
                      ((1.30, -1.155, 1.8), (.16, .06, 1.85))]:
        box("Inset tube surround", pos, size, black, .035)
    # Cut-like dark ventilation slots on the visible right side
    for i in range(17):
        box("Side ventilation", (1.619, -.50 + i * .10, 2.26), (.012, .055, .43), black, .008)
    for x in (-1.10, -.98, -.86):
        box("Recessed control", (x, -1.301, .65), (.055, .028, .065), black, .009)
    box("Power switch", (1.12, -1.301, .65), (.12, .035, .12), black, .015)
    for x in (-1.44, 1.44):
        for z in (.65, 2.92):
            box("Small captive screw", (x, -1.296, z), (.035, .017, .035), metal, .012)
    box("Keyboard", (-.22, -2.03, .20), (2.68, .76, .18), case, .05)
    for row in range(4):
        for col in range(15):
            box("Old keyboard key", (-1.42 + col * .17, -2.28 + row * .16, .31), (.14, .13, .055), case, .012)
    # Quiet foreground cable: useful depth, no written labels or props with claims
    curve = bpy.data.curves.new("Cable", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", .028, 3
    spline = curve.splines.new("POLY")
    coords = [(1.0 + math.sin(i / 19 * 3.0) * .8, .35 + i / 19 * 1.8, .13) for i in range(20)]
    spline.points.add(len(coords) - 1)
    for pnt, coord in zip(spline.points, coords):
        pnt.co = (*coord, 1)
    curve.materials.append(black)
    cable = bpy.data.objects.new("Trailing cable", curve)
    s.collection.objects.link(cable)
    screen = mat("Luminous phosphor under curved glass", (.008, .018, .012), .16, .12)
    p = screen.node_tree.nodes.get("Principled BSDF")
    image = screen.node_tree.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(texture))
    image.interpolation = "Linear"
    screen.node_tree.links.new(image.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 3.5
    surface(screen)
    spill = light("Screen spill", (0, -1.34, 1.75), (0, -2.3, .1), (.23, 1, .43), 11, 1.8)
    spill.visible_glossy = False
    light("Distant cold window", (-3.3, -.15, 4.7), (0, 0, 1.1), (.32, .45, .65), 65, 3.2)
    light("Barely visible housing edge", (3.2, 1.8, 4), (0, 0, 1.5), (.66, .74, .80), 35, 1.8)
    d = bpy.data.cameras.new("Slow dolly / physical monitor")
    d.lens = 50
    cam = bpy.data.objects.new(d.name, d)
    s.collection.objects.link(cam)
    s.camera = cam
    d.dof.use_dof, d.dof.aperture_fstop = True, 3.8
    focus = bpy.data.objects.new("Glass focus", None)
    s.collection.objects.link(focus)
    focus.location = (0, -1.20, 1.8)
    d.dof.focus_object = focus
    # The very mild compositor glow is optical bloom, never a UI overlay
    s.use_nodes = True
    n, links = s.node_tree.nodes, s.node_tree.links
    n.clear()
    source, glow, grade, output = [n.new(k) for k in ("CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeHueSat", "CompositorNodeComposite")]
    glow.glare_type, glow.quality, glow.threshold, glow.size = "FOG_GLOW", "MEDIUM", 1.5, 7
    links.new(source.outputs["Image"], glow.inputs["Image"])
    grade.inputs["Saturation"].default_value = 1.13
    links.new(glow.outputs["Image"], grade.inputs["Image"])
    links.new(grade.outputs["Image"], output.inputs["Image"])
    s["interior_look"] = "Shared AA/grade settings; preserve authored interior lights. Outdoor water/terrain/sun are inapplicable"
    return s, image, spill, cam


def display(evidence, t, path):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    w, h = 1200, 840
    yy, xx = np.mgrid[:h, :w]
    mask = np.clip(1 - .32 * (((xx - w/2)/(w/2))**2 + ((yy - h/2)/(h/2))**2), .1, 1)
    scan = np.where(yy % 3 == 0, .62, 1.0)
    rgb = np.stack([mask * scan * 1.2, mask * scan * 4.2, mask * scan * 2.0], -1)
    im = Image.fromarray(rgb.astype(np.uint8)).convert("RGB")
    ink = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(ink)
    warning = ease((t - 4.6) / .6)
    color = tuple(round(a + (b-a) * warning) for a, b in zip((67, 220, 108), (255, 119, 30)))
    def point(hour, value):
        return (105 + (hour + 6) / 12 * 990, 738 - (value + 2.7) / 5.6 * 640)
    threshold = evidence["threshold"]
    ty = point(0, threshold)[1]
    d.line([(105, ty), (1095, ty)], fill=tuple(int(c*.28) for c in color), width=2)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New.ttf", 23)
    d.text((108, ty - 36), f"{threshold:.3f}", font=font, fill=tuple(int(c*.5) for c in color))
    d.text((938, 774), "10:00 UTC", font=font, fill=tuple(int(c*.48) for c in color))
    observed = [(-6+i, float(r["level"])) for i, r in enumerate(evidence["past"][-6:])]
    d.line([point(*p) for p in observed], fill=tuple(int(c*.60) for c in color), width=3)
    anchors = evidence["anchors"]
    progress = ease((t - .7) / 3.8)
    hours = np.linspace(-1, -1+7*progress, max(2, round(200*progress)))
    values = np.interp(hours, [a[0] for a in anchors], [a[1] for a in anchors])
    upper = values + np.interp(hours, [a[0] for a in anchors], [a[2] for a in anchors])
    points = [point(x,y) for x,y in zip(hours,values)]
    edge = [point(x,y) for x,y in zip(hours,upper)]
    d.polygon(edge + points[::-1], fill=tuple(int(c*.25) for c in color))
    d.line(points, fill=color, width=4)
    x, y = points[-1]
    d.ellipse((x-4,y-4,x+4,y+4),fill=color)
    # Phosphor softness and faint scanlines, bound to the glass UVs
    im = Image.fromarray(np.clip(np.asarray(im).astype(float) + np.asarray(ink)*.88 + np.asarray(ink.filter(ImageFilter.GaussianBlur(4)))*.6, 0, 255).astype(np.uint8))
    im.save(path)
    return warning


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--width", type=int, default=1920)
    a.add_argument("--samples", type=int, default=64)
    a.add_argument("--metal", action="store_true")
    a.add_argument("--fps", type=int, default=12)
    a.add_argument("--seconds", type=float, default=8)
    a.add_argument("--at", type=float, nargs="*")
    args = a.parse_args()
    if args.width < 1920 or args.samples < 64:
        raise ValueError("Felix's review floor is native 1920x1080 / at least64 full samples")
    args.out.mkdir(parents=True, exist_ok=True)
    evidence = load_evidence()
    texture = args.out / "phosphor.png"
    display(evidence, 0, texture)
    scene, image_node, spill, camera = setup(args.width, args.samples, texture)
    if args.metal:
        preferences = bpy.context.preferences.addons["cycles"].preferences
        preferences.compute_device_type = "METAL"
        preferences.get_devices()
        assert any(d.type == "METAL" for d in preferences.devices)
        for device in preferences.devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    scene.render.fps = args.fps
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, .5
    for frame in range(round(args.seconds * args.fps)):
        push = ease((frame / args.fps) / args.seconds)
        camera.location = (3.30-.50*push, -9.0+1.0*push, 3.25-.14*push)
        aim(camera, (.0, -.45, 1.60))
        camera.keyframe_insert(data_path="location", frame=frame + 1)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame + 1)
    for curve in camera.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = "LINEAR"
    times = args.at if args.at else [i / args.fps for i in range(round(args.seconds * args.fps))]
    timings = []
    for i, t in enumerate(times):
        start = time.monotonic()
        scene.frame_set(1 + round(t * args.fps))
        texture = args.out / f"phosphor-{i:05d}.png"
        warning = display(evidence, t, texture)
        previous = image_node.image
        image_node.image = bpy.data.images.load(str(texture))
        bpy.data.images.remove(previous)
        spill.data.color = tuple(a+(b-a)*warning for a,b in zip((.23,1,.43),(1,.24,.035)))
        spill.data.energy = 11 + warning * 56
        scene.render.filepath = str(args.out / (f"probe-{t:.2f}.png" if args.at else f"{i:05d}.png"))
        bpy.ops.render.render(write_still=True)
        timings.append({"time":t,"seconds":time.monotonic()-start,"warning":warning})
        print(f"CRT {i+1}/{len(times)} t={t:.2f} render={timings[-1]['seconds']:.3f}s", flush=True)
    devices = [(d.name, d.type) for d in bpy.context.preferences.addons["cycles"].preferences.devices if d.use]
    (args.out / "render.json").write_text(json.dumps({"blender_version":bpy.app.version_string,"device":scene.cycles.device,"devices":devices,"width":args.width,"samples":args.samples,"fps":args.fps,"seconds":args.seconds,"timings":timings,"evidence":evidence},indent=2)+"\n")


if __name__ == "__main__":
    main()
