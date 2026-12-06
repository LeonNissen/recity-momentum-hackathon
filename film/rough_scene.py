"""Small serial Cycles POC renders, plus a read-only camera into the shared city.

uv run --no-project --python 3.11 --with 'bpy==4.5.*' python film/rough_scene.py --shot park
All motion beyond source geometry is illustrative. Nothing is written to the source blend.
"""

import argparse
import hashlib
import json
import math
import random
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
FPS = 8
RNG = random.Random(130)


def material(name, color, rough=0.65, emission=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = emission
    return m


def mesh(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.materials.append(mat)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    return obj


def box(name, pos, scale, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    return o


def orb(name, pos, radius, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=radius, location=pos)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    return o


def line(name, coords, mat, radius=0.2):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", radius, 1
    p = c.splines.new("POLY")
    p.points.add(len(coords) - 1)
    for a, v in zip(p.points, coords):
        a.co = (*v, 1)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    c.materials.append(mat)
    return o


def key(o, prop, value, frame):
    setattr(o, prop, value)
    o.keyframe_insert(data_path=prop, frame=frame)


def camera(eye, target, lens=38):
    d = bpy.data.cameras.new("POC camera")
    d.lens, d.clip_start, d.clip_end = lens, 0.1, 100000
    o = bpy.data.objects.new(d.name, d)
    bpy.context.collection.objects.link(o)
    o.location = eye
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def setup(width=640, samples=4):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, True
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 3, 1, 2
    s.render.threads_mode, s.render.threads = "FIXED", 4
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = width, width * 9 // 16
    s.render.resolution_percentage, s.render.fps = 100, FPS
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.view_settings.view_transform = "AgX"
    return s


def bloom():
    s = bpy.context.scene
    s.use_nodes = True
    nodes, links = s.node_tree.nodes, s.node_tree.links
    nodes.clear()
    src, glow, out = (nodes.new(x) for x in ["CompositorNodeRLayers", "CompositorNodeGlare", "CompositorNodeComposite"])
    glow.glare_type, glow.quality, glow.threshold, glow.size = "FOG_GLOW", "MEDIUM", 1.2, 6
    links.new(src.outputs["Image"], glow.inputs["Image"])
    links.new(glow.outputs["Image"], out.inputs["Image"])


def world(storm=False, night=False, sky=True):
    for obj in list(bpy.context.scene.objects):
        if obj.name.startswith("Sun break"):
            bpy.data.objects.remove(obj, do_unlink=True)
    w = bpy.data.worlds.new("POC atmosphere")
    w.use_nodes = True
    bpy.context.scene.world = w
    n, links = w.node_tree.nodes, w.node_tree.links
    bg = n.get("Background")
    bg.inputs["Color"].default_value = (0.055, 0.10, 0.19, 1) if night else (0.22, 0.30, 0.4, 1)
    bg.inputs["Strength"].default_value = 0.3 if night else 0.7
    if sky and not night and not storm:
        sk = n.new("ShaderNodeTexSky")
        sk.sky_type = "NISHITA"
        sk.sun_elevation, sk.sun_rotation = math.radians(10 if storm else 22), math.radians(135)
        sk.air_density, sk.dust_density = 1.2, 2.0
        links.new(sk.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.08 if storm else 0.12
    d = bpy.data.lights.new("Sun break", "SUN")
    d.energy, d.angle = (0.015 if night else 0.45 if storm else 2.2), 0.14
    d.color = (0.64, 0.75, 1) if storm or night else (1, 0.78, 0.50)
    o = bpy.data.objects.new(d.name, d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (0.5, -0.6, -0.4)
    return w


def tree(x, y, z, scale=1):
    trunk = (
        material("trunk", (0.15, 0.085, 0.035)) if "trunk" not in bpy.data.materials else bpy.data.materials["trunk"]
    )
    foliage = (
        material("forest", (0.045, 0.13, 0.065)) if "forest" not in bpy.data.materials else bpy.data.materials["forest"]
    )
    o = bpy.data.objects.new("Wind tree", None)
    bpy.context.collection.objects.link(o)
    o.location = (x, y, z)
    a = box("Trunk", (x, y, z + 3 * scale), (0.35 * scale, 0.35 * scale, 6 * scale), trunk)
    a.parent = o
    a.location = (0, 0, 3 * scale)
    for h, r in [(4, 2.2), (6, 1.8), (8, 1.2)]:
        bpy.ops.mesh.primitive_cone_add(
            vertices=7, radius1=r * scale, radius2=0, depth=4 * scale, location=(x, y, z + h * scale)
        )
        b = bpy.context.object
        b.data.materials.append(foliage)
        b.parent = o
        b.location = (0, 0, h * scale)
    return o


def clouds():
    m = bpy.data.materials.new("Cloud front volume")
    m.use_nodes = True
    n, links = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, vol, noise, ramp = (
        n.new(x)
        for x in ["ShaderNodeOutputMaterial", "ShaderNodeVolumePrincipled", "ShaderNodeTexNoise", "ShaderNodeValToRGB"]
    )
    noise.inputs["Scale"].default_value = 3.3
    noise.inputs["Detail"].default_value = 2
    ramp.color_ramp.elements[0].position = 0.40
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.045, 0.045, 0.045, 1)
    vol.inputs["Color"].default_value = (0.23, 0.29, 0.35, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], vol.inputs["Density"])
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    o = box("Approaching storm front", (0, 70, 45), (300, 140, 25), m)
    key(o, "location", (-80, 110, 48), 1)
    key(o, "location", (30, 40, 40), 48)


def fog(density=0.002):
    m = bpy.data.materials.new("Fog and shafts")
    m.use_nodes = True
    n, links = m.node_tree.nodes, m.node_tree.links
    n.clear()
    o, v = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = (0.47, 0.60, 0.72, 1)
    v.inputs["Anisotropy"].default_value = 0.35
    links.new(v.outputs["Volume"], o.inputs["Volume"])
    return box("Local mist", (0, 30, 25), (230, 220, 65), m)


def park(features=True, storm=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world(storm=storm, sky=features)
    soil, grass = material("earth", (0.10, 0.065, 0.03)), material("wet meadow", (0.12, 0.23, 0.10))
    concrete = material("walk concrete", (0.31, 0.33, 0.29), 0.16 if features else 0.8)
    timber = material("warm timber", (0.36, 0.22, 0.11))
    water = material("Pond water", (0.025, 0.18, 0.24), 0.10 if features else 0.6)
    p = water.node_tree.nodes.get("Principled BSDF")
    p.inputs["Metallic"].default_value = 0.35
    if features:
        n, links = water.node_tree.nodes, water.node_tree.links
        noise, bump = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
        noise.inputs["Scale"].default_value = 3
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.18
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], p.inputs["Normal"])
        noise.noise_dimensions = "4D"
        noise.inputs["W"].default_value = 0
        noise.inputs["W"].keyframe_insert(data_path="default_value", frame=1)
        noise.inputs["W"].default_value = 2
        noise.inputs["W"].keyframe_insert(data_path="default_value", frame=56)
    box("Ground", (0, 0, -2), (300, 260, 3), grass)
    box("Basin bottom", (-20, 15, -0.9), (70, 145, 1), soil)
    # Deliberately a schematic district cutaway: no claim this is surveyed basin geometry.
    for x in [-65, 27]:
        box("Dry occupied terrace", (x, 20, 1.3), (22, 160, 5), concrete)
        for y in range(-35, 95, 20):
            box("Timber housing", (x, y, 10), (13, 13, 14), timber)
            box("Green roof", (x, y, 17.2), (14, 14, 0.8), grass)
            glass = material("Window strip", (0.93, 0.64, 0.25), 0.2, 0.0)
            for h in [5, 9, 13]:
                box("Windows", (x - 6.6 if x > 0 else x + 6.6, y, h), (0.12, 10, 1.4), glass)
            box("Solar roof", (x, y, 18), (8, 9, 0.3), material("Solar", (0.02, 0.065, 0.10), 0.22))
    pond = box("Rising basin water", (-20, 15, -0.3), (69, 144, 0.12), water)
    key(pond, "location", (-20, 15, -0.4), 1)
    key(pond, "location", (-20, 15, 1.8), 56)
    if features:
        foam = material("Foam", (0.68, 0.83, 0.78), 0.6)
        for i in range(65):
            if i % 3:
                x, y = RNG.choice([-53.6, 13.6]), RNG.uniform(-52, 84)
            else:
                x, y = RNG.uniform(-52, 12), RNG.choice([-55.5, 85.5])
            o = box("Water edge foam", (x, y, 1.91), (RNG.uniform(0.2, 1.5), 0.16, 0.04), foam)
            key(o, "location", (x, y, -0.29), 1)
            key(o, "location", (x + RNG.uniform(-0.15, 0.15), y + 0.3, 1.91), 56)
        for i in range(14):
            box(
                "Reflecting puddle",
                (RNG.choice([-55, 17]) + RNG.uniform(-2, 2), RNG.uniform(-30, 90), 3.83),
                (RNG.uniform(0.3, 1.4), RNG.uniform(1, 4), 0.025),
                water,
            )
    box("Elevated footbridge", (-20, 20, 4.3), (94, 4, 0.7), timber)
    for x in [-67, 27]:
        for y in range(-50, 101, 15):
            o = tree(x + RNG.choice([-9, 9]), y, 4, RNG.uniform(0.6, 1.3))
            key(o, "rotation_euler", (0, 0, 0), 1)
            key(o, "rotation_euler", (0.06, 0.12, 0), 24)
            key(o, "rotation_euler", (-0.04, -0.06, 0), 48)
    c = camera((-103, -115, 39), (-14, 26, 6), 36)
    key(c, "location", (-103, -115, 39), 1)
    key(c, "location", (-88, -99, 30), 56)
    if storm and features:
        clouds()
        rain = material("Rain glints", (0.40, 0.57, 0.68), 0.3, 0.25)
        for _ in range(160):
            x, y, z = RNG.uniform(-90, 50), RNG.uniform(-90, 90), RNG.uniform(5, 55)
            o = line("Wind rain", [(0, 0, 0), (-0.7, 0, 2.5)], rain, 0.025)
            key(o, "location", (x, y, z + 15), 1)
            key(o, "location", (x + 20, y, z - 8), 48)
    return pond


def historical_ghosts(ghost):
    path = ROOT / "film/ghost-footprints.json"
    data = json.loads(path.read_text())
    cell = data["cell_xy"]
    for building in data["buildings"]:
        root = bpy.data.objects.new("Historical footprint ghost", None)
        bpy.context.collection.objects.link(root)
        ring = building["xy"]
        local = [(x - cell[0], y - cell[1] + 45) for x, y in ring]
        height = building["height"]
        z = 6 + 0.38 * (sum(p[1] for p in ring) / len(ring) - cell[1] + 45)
        for h in [z, z + height]:
            obj = line(
                "Actual toolkit footprint outline",
                [(x, y, h) for x, y in local] + [(local[0][0], local[0][1], h)],
                ghost,
                0.10,
            )
            obj.parent = root
        for x, y in local[:: max(1, len(local) // 8)]:
            obj = line("Historical house corner", [(x, y, z), (x, y, z + height)], ghost, 0.10)
            obj.parent = root
        key(root, "scale", (1, 1, 1), 1)
        key(root, "scale", (1, 1, 1), 12)
        key(root, "scale", (0.001, 0.001, 0.001), 25)
    bpy.context.scene["film_ghost_source"] = json.dumps(
        {
            "cell": data["cell"],
            "before_residents": data["before_residents"],
            "after_residents": data["after_residents"],
            "footprint_array_indices": [p["array_index"] for p in data["buildings"]],
            "source": str(path),
            "placement": "Real footprint plan positions and heights; vertical bases placed on authored illustrative slope, not actual failure terrain",
        }
    )


def slope():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world(storm=True)
    dirt = material("Ripped earth", (0.21, 0.095, 0.035))
    green = material("Forest floor", (0.075, 0.13, 0.045))
    box("Ground below slide", (0, 30, -5), (260, 250, 6), green)
    points = {}
    for a in range(13):
        for b in range(10):
            x, y = -72 + a * 12 + RNG.uniform(-4, 4), -8 + b * 13 + RNG.uniform(-4, 4)
            points[a, b] = (x, y, 5 + 0.38 * y + RNG.uniform(-1, 1))
    for a in range(12):
        for b in range(9):
            top = [points[a, b], points[a + 1, b], points[a + 1, b + 1], points[a, b + 1]]
            x, y, z = [sum(p[k] for p in top) / 4 for k in range(3)]
            local = [(p[0] - x, p[1] - y, p[2] - z) for p in top]
            o = mesh(
                "Organic slope fracture",
                local + [(u, v, w - 5) for u, v, w in local],
                [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                green,
            )
            o.data.materials.append(dirt)
            for face in list(o.data.polygons)[1:]:
                face.material_index = 1
            start = 14 + int((100 - y) * 0.13) + RNG.randrange(4)
            key(o, "location", (x, y, z), start)
            key(o, "location", (x + RNG.uniform(-10, 10), y - 38, z - 17), 64)
            key(o, "rotation_euler", (0, 0, 0), start)
            key(o, "rotation_euler", (RNG.uniform(-0.4, 0.4), RNG.uniform(-0.35, 0.35), RNG.uniform(-0.3, 0.3)), 64)
            if RNG.random() < 0.6:
                t = tree(x, y, z + 2, RNG.uniform(0.8, 1.4))
                key(t, "location", (x, y, z + 2), start)
                key(t, "location", (x + RNG.uniform(-12, 12), y - 38, z - 12), 64)
                key(t, "rotation_euler", (0, 0, 0), start)
                key(t, "rotation_euler", (RNG.uniform(0.7, 2), RNG.uniform(-0.5, 0.5), 0), 64)
    for _ in range(90):
        x, y = RNG.uniform(-45, 45), RNG.uniform(20, 90)
        z = 5 + 0.38 * y
        o = orb("Flying debris", (x, y, z), RNG.uniform(0.3, 1.6), dirt)
        f = RNG.randint(23, 33)
        key(o, "location", (x, y, z), f)
        key(o, "location", (x + RNG.uniform(-14, 14), y - 15, z + RNG.uniform(4, 12)), f + 9)
        key(o, "location", (x + RNG.uniform(-25, 25), y - 55, -1), 64)
    ghost = material("Historical house outline", (0.5, 0.79, 0.83), 0.5, 2)
    historical_ghosts(ghost)
    fog(0.0018)
    c = camera((-85, -130, 42), (0, 38, 15), 43)
    key(c, "location", (-85, -130, 42), 1)
    key(c, "location", (-73, -114, 36), 64)


def city(shot):
    source = PRIMARY / "runs/seattle-2080/Seattle-2080.blend"
    stat = source.stat()
    with source.open("rb") as handle:
        source_hash = hashlib.file_digest(handle, "sha256").hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source))
    assert source.stat().st_mtime_ns == stat.st_mtime_ns, "Shared export changed while opening; retry this shot"
    s = bpy.context.scene
    s["film_source"] = json.dumps({"path": str(source), "sha256": source_hash, "mtime_ns": stat.st_mtime_ns})
    for o in list(s.objects):
        if o.type == "LIGHT":
            o.hide_render = True
    world(night=shot == "night")
    moon = bpy.data.lights.new("Blue moon", "SUN")
    moon.energy, moon.color = (0.35 if shot == "night" else 0), (0.35, 0.55, 1)
    o = bpy.data.objects.new("Blue moon", moon)
    s.collection.objects.link(o)
    o.rotation_euler = (0.5, -0.5, -0.6)
    # The export's city-colour shader carries most geometry; add subtle warm glazing.
    for m in bpy.data.materials:
        if m.use_nodes and any(k in m.name.lower() for k in ["glazing", "curtain"]):
            p = m.node_tree.nodes.get("Principled BSDF")
            if p:
                p.inputs["Emission Color"].default_value = (1, 0.56, 0.17, 1)
                p.inputs["Emission Strength"].default_value = 0.12
    plan = json.loads((PRIMARY / "runs/seattle-2080/seattle-plan.json").read_text())
    c = camera((800, -5100, 2500), (900, 400, 80), 38)
    key(c, "location", (800, -5100, 2500), 1)
    key(c, "location", (950, -4700, 2300), 40)
    amber = material("Alert gold", (1, 0.30, 0.035), 0.4, 7)
    cyan = material("Shelter cyan", (0.08, 0.8, 1), 0.3, 5)
    sites = [
        p
        for p in plan["sites"]
        if p["kind"] in ["shelter", "stop", "grid"] and abs(p["x"]) < 4000 and -5500 < p["y"] < 4000
    ]
    homes = [p for p in plan["cells"] if p[8] > 30 and abs(p[1]) < 3000 and -3000 < p[2] < 3000][::12][:55]
    for i, p in enumerate(homes):
        x, y, z = p[1], p[2], p[3] + 30
        o = orb("Phone alert light", (x, y, z), 12, amber)
        delay = 1 + (i % 12)
        key(o, "scale", (0.01, 0.01, 0.01), delay)
        key(o, "scale", (1, 1, 1), delay + 3)
        # Flat luminous rectangle evokes a screen without inventing human figures.
        glyph = box("Phone alert glyph", (x, y, z + 24), (16, 4, 28), amber)
        key(glyph, "scale", (0.01, 0.01, 0.01), delay)
        key(glyph, "scale", (16, 4, 28), delay + 4)
    if shot in ["connected", "evacuation"]:
        selected = []
        for kind in ["shelter", "stop", "grid"]:
            selected.extend([p for p in sites if p["kind"] == kind][:5])
        for p in selected:
            target = (p["x"], p["y"], p["z"] + 35)
            orb("Real sited refuge or stop", target, 24, cyan)
            origin = (900, -900, 150)
            if shot == "connected":
                line(
                    "Conceptual response connection",
                    [origin, ((origin[0] + target[0]) / 2, (origin[1] + target[1]) / 2, 350), target],
                    cyan,
                    1,
                )
            else:
                for j in range(3):
                    o = orb("Illustrative evacuation light", origin, 13, cyan)
                    key(o, "location", origin, 1 + j * 3)
                    key(o, "location", target, 37 + j)
        if shot == "evacuation":
            train = box("Concept train", (400, -2700, 80), (130, 22, 18), cyan)
            key(train, "location", (400, -2700, 80), 1)
            key(train, "location", (400, 1700, 110), 40)


def render_frames(args):
    if args.shot in ["night", "connected", "evacuation"]:
        city(args.shot)
    elif args.shot == "landslide":
        slope()
    else:
        park(storm=args.shot in ["storm", "park"])
    s = setup(args.width, args.samples)
    if args.shot in ["night", "connected", "evacuation"]:
        s.view_settings.exposure = 1 if args.shot == "night" else -0.5
        bloom()
    count = {"night": 40, "connected": 40, "evacuation": 40, "storm": 48, "park": 56, "landslide": 64, "aftermath": 48}[
        args.shot
    ]
    folder = args.out / args.shot
    folder.mkdir(parents=True, exist_ok=True)
    timings = []
    for f in [args.frame] if args.frame else range(1, count + 1):
        s.frame_set(f)
        s.render.filepath = str(folder / f"{f:04d}.png")
        t = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": f, "seconds": round(time.monotonic() - t, 4)})
        (folder / "timings.json").write_text(
            json.dumps(
                {
                    "shot": args.shot,
                    "fps": FPS,
                    "width": args.width,
                    "height": s.render.resolution_y,
                    "samples": args.samples,
                    "source": json.loads(s.get("film_source", "{}")),
                    "historical_ghosts": json.loads(s.get("film_ghost_source", "{}")),
                    "frames": timings,
                },
                indent=2,
            )
        )


def look_study(args):
    """Isolated A/B frames; each feature changes only its own component."""
    rows = []
    for effect in ["sky", "clouds", "fog", "godrays", "wet", "water", "windows", "dof", "motion"]:
        pair = []
        for enabled in [False, True]:
            RNG.seed(130)
            park(features=False)
            s = setup(args.width, args.samples)
            s.frame_set(24)
            if effect == "windows":
                world(night=True)
                s.view_settings.exposure = 2
            if enabled:
                if effect == "sky":
                    world(sky=True)
                elif effect == "clouds":
                    clouds()
                elif effect == "fog":
                    fog(0.005)
                elif effect == "godrays":
                    fog(0.002)
                    d = bpy.data.lights.new("Shaft through cloud", "SPOT")
                    d.energy, d.spot_size, d.spot_blend = 250000, 0.5, 0.35
                    o = bpy.data.objects.new(d.name, d)
                    s.collection.objects.link(o)
                    o.location = (-30, 40, 70)
                    o.rotation_euler = (Vector((-20, 5, 0)) - o.location).to_track_quat("-Z", "Y").to_euler()
                elif effect == "wet":
                    p = bpy.data.materials["walk concrete"].node_tree.nodes.get("Principled BSDF")
                    p.inputs["Roughness"].default_value = 0.07
                    water = bpy.data.materials["Pond water"]
                    for i in range(12):
                        box("Puddle", (-55, i * 9 - 40, 3.84), (1.5, 4, 0.03), water)
                elif effect == "water":
                    p = bpy.data.materials["Pond water"].node_tree.nodes.get("Principled BSDF")
                    p.inputs["Roughness"].default_value = 0.08
                    n, links = (
                        bpy.data.materials["Pond water"].node_tree.nodes,
                        bpy.data.materials["Pond water"].node_tree.links,
                    )
                    noise, bump = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
                    noise.inputs["Scale"].default_value = 5
                    bump.inputs["Strength"].default_value = 0.35
                    links.new(noise.outputs["Fac"], bump.inputs["Height"])
                    links.new(bump.outputs["Normal"], p.inputs["Normal"])
                    foam = material("A-B foam", (0.8, 0.9, 0.85))
                    for i in range(45):
                        box("Edge foam", (RNG.choice([-53.6, 13.6]), RNG.uniform(-50, 85), 0.65), (1, 0.2, 0.05), foam)
                elif effect == "windows":
                    for m in bpy.data.materials:
                        if m.name.startswith("Window strip"):
                            m.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = 4
                elif effect == "dof":
                    s.camera.data.dof.use_dof = True
                    s.camera.data.dof.focus_distance = 125
                    s.camera.data.dof.aperture_fstop = 0.7
                elif effect == "motion":
                    s.render.use_motion_blur = True
                    s.render.motion_blur_shutter = 0.8
            s.frame_set(24)
            folder = PRIMARY / "runs/film/look"
            folder.mkdir(parents=True, exist_ok=True)
            p = folder / f"{effect}-{'after' if enabled else 'before'}.png"
            s.render.filepath = str(p)
            t = time.monotonic()
            bpy.ops.render.render(write_still=True)
            pair.append({"file": str(p), "seconds": round(time.monotonic() - t, 4)})
        rows.append({"effect": effect, "before": pair[0], "after": pair[1]})
        (folder / "measurements.json").write_text(
            json.dumps(
                {"width": args.width, "samples": args.samples, "engine": "Cycles CPU / four threads", "pairs": rows},
                indent=2,
            )
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--shot",
        choices=["night", "connected", "evacuation", "storm", "park", "landslide", "aftermath", "look"],
        required=True,
    )
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v2-frames")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=4)
    p.add_argument("--frame", type=int)
    args = p.parse_args()
    look_study(args) if args.shot == "look" else render_frames(args)
