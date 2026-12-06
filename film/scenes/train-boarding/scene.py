"""Close boarding/departure at a real exported Seattle Sky Rail station.

Reuses the film's downloaded Kenney rigs and native walk actions. Train dimensions,
colours and four-coach consist follow twin/future/rail.js; doors/interior are an
authored film extension. Passenger motion is illustrative, not an evacuation model.
"""

import argparse
import bisect
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT
sys.path.insert(0, str(ROOT / "film"))
from morning_scene import child, key, material, sole_minimum  # noqa: E402

OUT = PRIMARY / "runs/film/v4-scenes/train-boarding"
DURATION = 8
CONTACT_TOLERANCE = 1e-4


class Route:
    def __init__(self, points):
        self.points = [Vector(p) for p in points]
        self.distances = [0.0]
        for a, b in zip(self.points, self.points[1:]):
            self.distances.append(self.distances[-1] + (b - a).length)

    def at(self, distance):
        distance = min(max(distance, 0), self.distances[-1] - 1e-6)
        i = min(len(self.points) - 2, max(0, bisect.bisect_right(self.distances, distance) - 1))
        f = (distance - self.distances[i]) / (self.distances[i + 1] - self.distances[i])
        return self.points[i].lerp(self.points[i + 1], f)

    def axes(self, distance):
        along = self.at(distance + 2) - self.at(distance - 2)
        along.z = 0
        along.normalize()
        return along, Vector((-along.y, along.x, 0))


def station(model, wanted):
    info = json.loads((model / "seattle-ring-city.json").read_text())
    candidates = []
    for line in info["lines"]:
        if line["kind"] != "sky":
            continue
        route = Route(line["pts"])
        for stop, sid in zip(line.get("stops", []), line.get("stationIds", [])):
            s = next(x for x in info["stations"] if x["id"] == sid)
            if wanted and sid != wanted:
                continue
            # Prefer intermediate platforms: no headhouse obstructing the departure.
            margin = min(stop, route.distances[-1] - stop)
            if margin < 90:
                continue
            along, side = route.axes(stop)
            p = route.at(stop)
            foot = Vector((s["x"], s["y"], p.z))
            sign = 1 if (foot - p).dot(side) > 0 else -1
            candidates.append((0 if sid == "T03" else 1, -margin, sid, stop, sign, route, s))
    if not candidates:
        raise RuntimeError("No intermediate raised platform found in the current Ring City export")
    _, _, sid, stop, sign, route, s = min(candidates, key=lambda x: x[:3])
    return sid, stop, sign, route, s


def box(name, position, size, mat, parent=None, bevel=0):
    # Direct mesh creation avoids repeatedly refreshing the imported city for
    # each carriage panel while building the shot.
    x, y, z = (v / 2 for v in size)
    vertices = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Soft edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 3
        obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    if parent:
        obj.parent = parent
    return obj


def glow(name, colour, strength):
    mat = material(name, colour)
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Emission Color"].default_value = (*colour, 1)
    p.inputs["Emission Strength"].default_value = strength
    return mat


def coach(index, sign, mats):
    """Same 17 x 3.04 m Sky Rail body as rail.js, with functional boarding gaps."""
    root = bpy.data.objects.new(f"Sky Rail coach {index + 1}", None)
    bpy.context.collection.objects.link(root)
    cream, teal, glass, steel, warm, floor = mats
    for m in (cream, teal, steel):
        m.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.36
    def panel(name, p, size, mat, bevel=0):
        return box(name, p, size, mat, root, bevel)

    panel("Original cream roof", (0, 0, 3.37), (17, 3.04, 0.30), cream, 0.14)
    panel("Boarding floor", (0, 0, 0.91), (16.9, 2.98, 0.22), floor, 0.08)
    panel("Teal sill", (0, 0, 0.64), (16.7, 2.88, 0.25), teal, 0.10)
    panel("Roof equipment", (0, 0, 3.57), (9.18, 1.86, 0.24), steel, 0.09)
    for x in (-5.44, 5.44):
        panel("Bogie", (x, 0, 0.41), (2.7, 2.05, 0.5), steel, 0.08)
    # Doors occupy exactly the i=+/-3 bays used by the browser's coach.
    pitch, bay = (17 - 1.4) / 9, (17 - 1.4) / 9 - 0.10
    doors = []
    for side_sign in (-1, 1):
        y = side_sign * 1.52
        for i in range(-4, 5):
            x = i * pitch
            is_door = abs(i) == 3
            if not is_door:
                panel("Cream side below window", (x, y, 1.44), (pitch, 0.14, 0.88), cream)
                panel("Teal lower stripe", (x, y + side_sign * 0.08, 1.22), (pitch, 0.026, 0.24), teal)
                panel("Window", (x, y + side_sign * 0.08, 2.36), (bay, 0.035, 1.04), glass, 0.04)
            panel("Cream window pillar", (x - pitch / 2, y, 2.16), (0.11, 0.15, 2.3), cream, 0.02)
            panel("Warm upper window strip", (x, y, 2.99), (bay, 0.12, 0.06), warm)
            if is_door:
                for half in (-1, 1):
                    door = panel("Sliding teal door", (x + half * bay / 4, y, 1.96), (bay / 2, 0.10, 2.04), teal, 0.04)
                    window = box("Door window", (0, side_sign * 0.063, 0.38), (bay * 0.35, 0.03, 0.91), glass, door, 0.025)
                    # Parenting preserves the door's existing dimensions and transforms.
                    window.location = (0, side_sign * 0.063, 0.38)
                    if side_sign == sign:
                        doors.append((door, door.location.copy(), half * bay * 0.53))
        for end in (-1, 1):
            panel("Cab side cheek", (end * 8.05, y, 2.10), (0.84, 0.15, 2.3), cream, 0.08)
        # Interior seats are visible through an open door rather than an empty shell.
        panel("Longitudinal interior seat", (0, -side_sign * 0.93, 1.35), (7.5, 0.56, 0.20), teal, 0.08)
        panel("Interior seat back", (0, -side_sign * 1.20, 1.68), (7.5, 0.11, 0.64), teal, 0.04)
    for end in (-1, 1):
        panel("Cab end", (end * 8.44, 0, 2.02), (0.18, 2.95, 2.40), cream, 0.08)
        panel("Cab windscreen", (end * 8.55, 0, 2.38), (0.04, 2.43, 1.21), glass, 0.02)
        for side_sign in (-1, 1):
            panel("Cab light", (end * 8.58, side_sign * 0.89, 1.36), (0.07, 0.51, 0.14), warm)
    return root, doors


def linear(obj):
    if obj.animation_data and obj.animation_data.action:
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"


def complete_horizon(scene, model, terrain_path, receipt):
    """Fill the helper's broad central hole outside this shot's actual city crop."""
    source = json.loads((model / "station-city.json").read_text())
    data = np.load(terrain_path)
    x, y = data["x"], data["y"]
    h, w = x.shape
    row, col = np.indices((h - 1, w - 1))
    index = (row * w + col).ravel()
    cx, cy = source["centre_model_m"]
    mx, my = (x[:-1, :-1] + x[1:, 1:]) / 2, (y[:-1, :-1] + y[1:, 1:]) / 2
    keep = (abs(mx - cx) > source["radius_m"]) | (abs(my - cy) > source["radius_m"])
    index = index[keep.ravel()]
    faces = np.stack((index, index + 1, index + w + 1, index + w), axis=-1)
    obj = bpy.data.objects[receipt["terrain"]["object"]]
    old = obj.data
    assert len(old.vertices) == h * w
    mesh = bpy.data.meshes.new("Original regional DEM outside actual city crop")
    mesh.from_pydata([tuple(v.co) for v in old.vertices], [], faces.tolist())
    for mat in old.materials:
        mesh.materials.append(mat)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj.data = mesh
    bpy.data.meshes.remove(old)
    receipt["terrain"]["faces"] = len(faces)
    receipt["terrain"]["city_crop_gap_filled_with_original_DEM"] = True
    scene["shared_look_receipt"] = json.dumps(receipt)


def build(args):
    sid, stop, sign, route, s = station(args.model, args.station)
    point = route.at(stop)
    along, side = route.axes(stop)
    outward = side * sign
    # Keep the original Seattle local UTM frame for the georeferenced horizon.
    origin = Vector((0, 0, 0))
    base_z = point.z
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for path in (args.model / "station-city.glb", args.model / "station-rail.glb"):
        bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    # Preserve every source triangle/material and its original coordinates.
    for obj in list(scene.objects):
        obj["actual_model_geometry"] = True
        if obj.parent is None:
            obj.location -= origin
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = args.samples, True
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 4, 8
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.width * 9 // 16
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.1
    scene.world = bpy.data.worlds.new("Pacific morning")
    scene.world.use_nodes = True
    nodes = scene.world.node_tree.nodes
    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation, sky.sun_rotation = math.radians(12), math.radians(135)
    sky.air_density, sky.dust_density = 1.2, 2.0
    scene.world.node_tree.links.new(sky.outputs["Color"], nodes.get("Background").inputs["Color"])
    nodes.get("Background").inputs["Strength"].default_value = 0.12
    light = bpy.data.lights.new("Morning soft sun", "SUN")
    light.energy, light.angle, light.color = 2.4, 0.12, (1, 0.88, 0.70)
    sun = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((along.x * 0.4 - outward.x, along.y * 0.4 - outward.y, -0.65)).to_track_quat("-Z", "Y").to_euler()
    mats = [material("Rail cream", (0.855, 0.825, 0.745)), material("Rail teal", (0.007, 0.18, 0.19)),
            material("Rail smoked glass", (0.011, 0.041, 0.066)), material("Rail steel", (0.11, 0.15, 0.17)),
            glow("Rail amber lights", (1, 0.68, 0.28), 2), material("Interior floor", (0.28, 0.28, 0.25))]
    glass = mats[2].node_tree.nodes.get("Principled BSDF")
    glass.inputs["Roughness"].default_value = 0.12
    glass.inputs["Transmission Weight"].default_value = 0.5
    glass.inputs["IOR"].default_value = 1.45
    cars, door_keys = [], []
    # Place the selected door of coach 2 in front of the camera. Train centre follows
    # the exported 3D guideway, including both sampled bogie positions for each car.
    boarding_offset = -9.05 + 5.2
    for i in range(4):
        car, doors = coach(i, sign, mats)
        cars.append(car)
        door_keys.extend(doors)
    frames = round(DURATION * args.fps)
    for f in range(1, frames + 1):
        t = (f - 1) / args.fps
        distance = 3.5 * max(0, t - 4.85) ** 2
        for i, car in enumerate(cars):
            pos = stop + distance + (i - 1.5) * 18.1
            a, b = route.at(pos - 5.44), route.at(pos + 5.44)
            key(car, "location", (a + b) / 2 - origin, f)
            key(car, "rotation_euler", (0, -math.atan2((b - a).z, math.hypot((b - a).x, (b - a).y)), math.atan2((b - a).y, (b - a).x)), f)
        open_fraction = 1 if t < 4.1 else max(0, 1 - (t - 4.1) / 0.65)
        for door, closed, offset in door_keys:
            p = closed.copy()
            p.x += offset * open_fraction
            key(door, "location", p, f)
    door_s = stop + boarding_offset
    door_point = route.at(door_s) - origin
    door_along, door_side = route.axes(door_s)
    door_out = door_side * sign
    # Same explorer rigs, backpacks, native walks and height proportions as the kids.
    passengers = []
    specs = [("A", 1.65, "character-female-f.glb", 0, 0.05, 0),
             ("B", 1.26, "character-male-f.glb", 4, 0.7, 1.4),
             ("C", 1.70, "character-male-a.glb", 7, 1.35, 2.8)]
    audit = []
    contact_targets = {}
    for name, height, model, phase, delay, lateral in specs:
        previous_actions = set(bpy.data.actions)
        root = child("Passenger " + name, 0, 0, height, model, phase)
        root.animation_data_clear()
        rig = next(o for o in root.children_recursive if o.type == "ARMATURE")
        native_walk = next(action for action in bpy.data.actions
                           if action not in previous_actions and action.name.split(".")[0] == "walk")
        for track in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(track)
        track = rig.animation_data.nla_tracks.new()
        strip = track.strips.new("This variant's original walk", round(1 + delay * args.fps), native_walk)
        strip.action_frame_start, strip.action_frame_end = native_walk.frame_range[:]
        strip.scale = 0.40 * args.fps / 8
        strip.repeat = 2.25 * args.fps / (16 * strip.scale)
        start = door_point + door_out * 3.1 + door_along * lateral
        waypoint = door_point + door_out * 2.5
        end = door_point + door_out * 0.45
        first_length, last_length = (waypoint - start).length, (end - waypoint).length
        for f in range(1, frames + 1):
            t = (f - 1) / args.fps
            u = min(1, max(0, (t - delay) / 2.25))
            travelled = (first_length + last_length) * u
            if travelled < first_length:
                p = start.lerp(waypoint, travelled / first_length)
                direction = (waypoint - start).normalized()
            else:
                p = waypoint.lerp(end, (travelled - first_length) / last_length)
                direction = (end - waypoint).normalized()
            p.z = route.at(door_s + (p - door_point).dot(door_along)).z - origin.z + 1.025
            key(root, "location", p, f)
            contact_targets[f, root.name] = p.z
            key(root, "rotation_euler", (0, 0, math.atan2(direction.x, -direction.y)), f)
            # Fully inside before departure; hidden only after crossing the doorway.
            root.hide_render = False
            for obj in root.children_recursive:
                obj.hide_render = u >= 1
                obj.keyframe_insert(data_path="hide_render", frame=f)
        passengers.append(root)
    for obj in cars + passengers + [x[0] for x in door_keys]:
        linear(obj)
    camdata = bpy.data.cameras.new("Platform eye level / boarding")
    camdata.lens, camdata.clip_end, camdata.clip_start = 28, 350000, 0.08
    cam = bpy.data.objects.new(camdata.name, camdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    # Find an unobstructed carriage-eye-height view on the opposite side.
    # Preserve the city rather than hiding a house that blocks the camera.
    scene.view_layers[0].update()
    vertices, faces = [], []
    for obj in scene.objects:
        if obj.type == "MESH" and obj.get("actual_model_geometry"):
            offset = len(vertices)
            vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            faces.extend(tuple(offset + i for i in p.vertices) for p in obj.data.polygons)
    obstacles = BVHTree.FromPolygons(vertices, faces)
    targets = []
    for time_s in (5, DURATION - 1 / args.fps):
        advance = 3.5 * max(0, time_s - 4.85) ** 2
        for i in range(4):
            target = route.at(stop + advance + (i - 1.5) * 18.1) - origin
            target.z += 2.35
            targets.append(target)
    candidates = []
    peaks = json.loads(args.terrain.with_suffix(".json").read_text())["peaks"]
    rainier = peaks["Rainier"]
    mountain_bearing = math.degrees(math.atan2(rainier["x"] - door_point.x, rainier["y"] - door_point.y)) % 360
    for height in (2.75, 5.5, 9.0):
        for across in (-55, -45, -35, -25, -18, -12, -8, 8, 12, 18, 25, 35, 45, 55):
            for back in (-100, -70, -50, -35, -20, 20, 35, 50, 70, 100):
                eye = door_point - door_along * back - door_out * across
                eye.z = base_z + height
                clear = 0
                for target in targets:
                    ray = target - eye
                    hit, _, _, distance = obstacles.ray_cast(eye, ray.normalized(), ray.length - 2)
                    clear += hit is None
                aim = door_point + door_along * 8 - eye
                heading = math.degrees(math.atan2(aim.x, aim.y)) % 360
                difference = abs((heading - mountain_bearing + 180) % 360 - 180)
                score = (clear >= 7, -difference, clear, -abs(height - 5.5), -abs(aim.length - 80))
                candidates.append((score, clear, eye.copy(), heading))
    _, visible, exterior, exterior_heading = max(candidates, key=lambda row: row[0])
    if visible < 6:
        raise RuntimeError(f"Departure camera still blocked by native model: {visible}/8 sight lines clear")
    # Standing on the actual platform at 1.62m above its cedar deck.
    for f in range(1, frames + 1):
        t = (f - 1) / args.fps
        if t < 5:
            eye = door_point - door_along * (8.8 - t * 0.13) + door_out * 5.8
            eye.z = route.at(door_s - 8.8 + t * 0.13).z - origin.z + 2.64
            target = door_point + door_out * 1.2
            target.z = base_z + 2.05
        else:
            # Carriage-eye departure insert reveals the actual tall piers, lift,
            # trees and surrounding homes after the close boarding action.
            eye = exterior + door_along * ((t - 5) * 0.4)
            target = door_point + door_along * (8 + (t - 5) * 2)
            target.z = base_z + 1.3
        key(cam, "location", eye, f)
        key(cam, "rotation_euler", (target - eye).to_track_quat("-Z", "Y").to_euler(), f)
    linear(cam)
    scene.frame_start, scene.frame_end = 1, frames
    provenance = json.loads((args.model / "scene-source.json").read_text())
    sys.path.insert(0, str(args.look_root))
    from look import apply

    scene.frame_set(1)
    scene.view_layers[0].update()
    look_receipt = apply(scene, model_commit=provenance["producer_model_commit"],
                         required_commit=provenance["look_required_model_commit"],
                         terrain_path=args.terrain, mode="proposed", samples=args.samples,
                         focus=tuple(door_point + Vector((0, 0, 2))))
    complete_horizon(scene, args.model, args.terrain, look_receipt)
    # Match evaluated and rendered subdivision before baking shoe contact.
    for obj in scene.objects:
        for modifier in obj.modifiers:
            if modifier.type == "SUBSURF":
                modifier.levels = modifier.render_levels
    for f in range(1, frames + 1):
        scene.frame_set(f)
        for root in passengers:
            target_z = contact_targets[f, root.name]
            root.location.z += target_z - sole_minimum(scene, root)
            root.keyframe_insert(data_path="location", index=2, frame=f)
            sole = sole_minimum(scene, root)
            assert abs(sole - target_z) < CONTACT_TOLERANCE, (f, root.name, sole, target_z)
            audit.append({"frame": f, "passenger": root.name, "sole_z": sole, "deck_z": target_z})
    cut = 5 * args.fps + 1
    # Disable shutter only across the hard camera cut, avoiding a smeared teleport.
    for frame, shutter in ((1, .5), (cut - 2, .5), (cut - 1, 0), (cut, 0), (cut + 1, .5), (frames, .5)):
        key(scene.render, "motion_blur_shutter", shutter, frame)
    scene.frame_set(1)
    return scene, {"station": sid, "station_source": s, "stop_distance_m": stop, "platform_side": sign,
                   "model_source": provenance,
                   "shared_look": look_receipt,
                   "departure_camera_eye_model_m": list(exterior), "departure_clear_sight_lines": visible,
                   "departure_heading_degrees": exterior_heading, "rainier_bearing_degrees": mountain_bearing,
                   "origin_model_m": list(origin), "native_fps": args.fps, "seconds": DURATION,
                   "width": args.width, "samples": args.samples, "grounding": audit,
                   "train_source": "twin/future/rail.js:coach / four 17m coaches, 18.1m pitch; opening doors and interior added for film",
                   "caveat": "Actual model station/city; authored boarding, door operation and departure; no evacuation capacity or journey-time claim"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, default=OUT / "quality-v2/model")
    p.add_argument("--out", type=Path, default=OUT / "quality-v2/frames")
    p.add_argument("--station")
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--frames", type=int, nargs="*")
    p.add_argument("--look-root", type=Path, default=ROOT / "film/modal_render")
    p.add_argument("--terrain", type=Path, default=PRIMARY / "runs/film/v4-scenes/modal-proof/terrain/seattle-horizon.npz")
    p.add_argument("--blend", type=Path)
    p.add_argument("--pack-only", action="store_true")
    args = p.parse_args()
    if args.width < 1920 or args.samples < 64:
        raise ValueError("Felix's quality floor: native width >=1920 and >=64 samples")
    args.out.mkdir(parents=True, exist_ok=True)
    scene, report = build(args)
    report["source_hashes"] = {}
    for path in (args.model / "station-city.glb", args.model / "station-rail.glb", ROOT / "twin/future/rail.js",
                 args.terrain, args.look_root / "look.py", args.look_root / "terrain.py", Path(__file__)):
        with path.open("rb") as handle:
            report["source_hashes"][path.name] = hashlib.file_digest(handle, "sha256").hexdigest()
    report["timings"] = []
    if args.blend:
        args.blend.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        missing = [im.name for im in bpy.data.images if im.source == "FILE" and not im.packed_file]
        assert not missing, f"Unpacked external images: {missing}"
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()), compress=True)
        report["packed_blend"] = str(args.blend.resolve())
        (args.out / "package.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.pack_only:
        assert args.blend, "--pack-only requires --blend"
        return
    contacts = {(item["frame"], item["passenger"]): item["deck_z"] for item in report["grounding"]}
    for frame in args.frames or range(1, scene.frame_end + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"{frame:04d}.png")
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        errors = {root.name: abs(sole_minimum(scene, root) - contacts[frame, root.name])
                  for root in scene.objects if root.name.startswith("Passenger ")}
        assert max(errors.values()) < CONTACT_TOLERANCE, errors
        report["timings"].append({"frame": frame, "seconds": time.monotonic() - start,
                                  "post_render_sole_error_m": errors})
        (args.out / "render.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
