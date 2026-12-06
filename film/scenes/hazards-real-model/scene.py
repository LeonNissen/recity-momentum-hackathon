"""Isolated real-model hazard shots; reuse the v3 scene helpers, never its edit."""

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "film"))
import real_scene as real  # noqa: E402
from rough_scene import camera, key, material, mesh, setup, line, world  # noqa: E402


def physical_water(out, shot, terrain):
    """Use the hydraulic scenario's absolute surfaces, not an invented basin fill."""
    data = np.load(out / "physical-water.npz")
    xy, surface = data["xy"], data["surface"]
    rows, cols = xy.shape[:2]
    bed = np.array([terrain.height(float(x), float(y)) for x, y in xy.reshape(-1, 2)]).reshape(rows, cols)
    valid = np.isfinite(surface[-1])
    faces = []
    for r in range(rows - 1):
        for c in range(cols - 1):
            if valid[r:r+2, c:c+2].any():
                i = r * cols + c
                faces.append((i, i+cols, i+cols+1, i+1))
    mat = material("Physical river scenario water", (0.025, 0.12, 0.16), 0.16)
    principled = mat.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Metallic"].default_value = 0.32
    noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.42
    bump = mat.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.10
    mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    water = mesh("Physical surface / compressed assumed forcing", np.dstack([xy, bed-1]).reshape(-1, 3), faces, mat)
    for f in range(1, 41):
        index = len(surface)-1 if shot == "aftermath" else round((f-1)/39*(len(surface)-1))
        heights = np.where(np.isfinite(surface[index]), surface[index]+0.035, bed-1)
        for vertex, z in zip(water.data.vertices, heights.ravel(), strict=True):
            vertex.co.z = float(z)
            vertex.keyframe_insert(data_path="co", index=2, frame=f)
    bpy.context.scene["water_source"] = (out / "physical-water.json").read_text()


def native_tree_motion(terrain, centre, motion):
    """Move original atlas geometry with failed ground; do not substitute tree species."""
    x0, y0 = centre
    moved = 0
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not real.root_name(obj).startswith(("Planting", "Existing canopy")):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        buckets = {}
        for face in bm.faces:
            p = obj.matrix_world @ face.calc_center_median()
            if ((p.x-x0)/65)**2 + ((p.y-y0)/85)**2 < 0.8:
                buckets.setdefault((round((p.x-x0)/24), round((p.y-y0)/24)), []).append(face)
        bm.faces.index_update()
        remove = []
        for (a, b), faces in buckets.items():
            ids = {f.index for f in faces}
            part = bm.copy()
            part.faces.index_update()
            bmesh.ops.delete(part, geom=[f for f in part.faces if f.index not in ids], context="FACES")
            data = bpy.data.meshes.new("Original tree triangles on moving slope")
            part.to_mesh(data)
            part.free()
            data.color_attributes.active_color_index = obj.data.color_attributes.active_color_index
            data.color_attributes.render_color_index = obj.data.color_attributes.render_color_index
            for mat in obj.data.materials:
                data.materials.append(mat)
            child = obj.copy()
            child.data = data
            bpy.context.collection.objects.link(child)
            start = child.location.copy()
            x, y = x0+a*24, y0+b*24
            for frame, (dx, dy) in enumerate(motion, 1):
                delta = Vector((dx, dy, terrain.height(x+dx, y+dy)-terrain.height(x, y)))
                if child.parent:
                    delta = child.parent.matrix_world.inverted().to_3x3() @ delta
                key(child, "location", start+delta, frame)
            remove.extend(faces)
            moved += 1
        bmesh.ops.delete(bm, geom=remove, context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
    bpy.context.scene["native_tree_motion_groups"] = moved


def runout(out, terrain):
    real.source_scene("runout")
    terrain.bind_actual_ground()
    world(storm=True)
    data = np.load(out / "runout-field.npz")
    xy, bed, depth = data["xy"], data["bed_m"], data["thickness_m"]
    rows, cols = bed.shape
    release = data["release_m"]
    affected = data["max_depth_m"] > 0.025
    expanded = affected.copy()
    expanded[1:] |= affected[:-1]
    expanded[:-1] |= affected[1:]
    expanded[:, 1:] |= affected[:, :-1]
    expanded[:, :-1] |= affected[:, 1:]
    centre = (xy*release[..., None]).sum(axis=(0, 1))/release.sum()
    origin = xy[0, 0]
    inverse = np.linalg.inv(np.stack([xy[0, 1]-origin, xy[1, 0]-origin], axis=1))
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not real.root_name(obj).startswith(("Ground", "Plan ground")):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        cut = []
        for face in bm.faces:
            p = obj.matrix_world @ face.calc_center_median()
            c, r = np.rint(inverse @ (np.array([p.x, p.y])-origin)).astype(int)
            if 0 <= r < rows and 0 <= c < cols and expanded[r, c]:
                cut.append(face)
        bmesh.ops.delete(bm, geom=cut, context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
    soil = real.texture_material("Runout source soil", "brown_mud_03")
    top = np.dstack([xy, bed]).reshape(-1, 3)
    bottom = np.dstack([xy, data["soil_bottom_m"]]).reshape(-1, 3)
    count = len(top)
    quads, flow_faces, boundary, cover_faces = [], [], {}, []
    for r in range(rows-1):
        for c in range(cols-1):
            i = r*cols+c
            q = (i, i+cols, i+cols+1, i+1)
            if expanded[r:r+2, c:c+2].any():
                if release[r:r+2, c:c+2].max() <= 0.04:
                    cover_faces.append(len(quads))
                quads += [q, tuple(j+count for j in reversed(q))]
                for a, b in zip(q, q[1:]+q[:1]):
                    edge = tuple(sorted((a, b)))
                    if edge in boundary:
                        del boundary[edge]
                    else:
                        boundary[edge] = (a, b)
            if data["max_depth_m"][r:r+2, c:c+2].max() > 0.01:
                flow_faces.append(q)
    quads += [(j, i, i+count, j+count) for i, j in boundary.values()]
    solid = mesh("Closed source soil volume / assumed display bottom", np.vstack([top, bottom]), quads, soil)
    solid.data.materials.append(real.texture_material("Source ground cover", "forest_floor"))
    for i in cover_faces:
        solid.data.polygons[i].material_index = 1
    check = bmesh.new()
    check.from_mesh(solid.data)
    assert all(e.is_manifold for e in check.edges)
    bpy.context.scene["earth_volume_check"] = json.dumps({"edges": len(check.edges), "boundary_edges": sum(e.is_boundary for e in check.edges)})
    check.free()
    flow = mesh("Physical runout surface from saved thickness", top, flow_faces, soil)
    motion = []
    cm0 = (xy*depth[0, ..., None]).sum(axis=(0, 1))/depth[0].sum()
    for f in range(1, 41):
        source_frame = (f-1)/39*30
        lo, hi = int(source_frame), min(int(source_frame)+1, 120)
        a = source_frame-lo
        h = depth[lo]*(1-a)+depth[hi]*a
        z = np.where(h > 0.015, bed+h+0.025, bed-0.15)
        for vertex, height in zip(flow.data.vertices, z.ravel(), strict=True):
            vertex.co.z = float(height)
            vertex.keyframe_insert(data_path="co", index=2, frame=f)
        cm = (xy*h[..., None]).sum(axis=(0, 1))/h.sum()
        motion.append(cm-cm0)
    native_tree_motion(terrain, centre, motion)
    x, y = centre
    eye = (x+150, y-120, terrain.height(x+150, y-120)+75)
    camera(eye, (x+35, y+20, terrain.height(x, y)-2), 42)
    bpy.context.scene["scenario_source"] = (out / "runout-source.json").read_text()


def vegetation_cues(data):
    """Source fire states tint the original foliage; no invented structural fire."""
    xy = data["xy"]
    origin = xy[0, 0]
    inverse = np.linalg.inv(np.stack([xy[0, 1]-origin, xy[1, 0]-origin], axis=1))
    focus = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not real.root_name(obj).startswith(("Planting", "Existing canopy")):
            continue
        materials = {}
        for face in obj.data.polygons:
            p = obj.matrix_world @ face.center
            c, r = np.rint(inverse @ (np.array([p.x, p.y])-origin)).astype(int)
            if not (0 <= r < xy.shape[0] and 0 <= c < xy.shape[1]) or not (data["state"][:, r, c] >= 2).any():
                continue
            source_index = face.material_index
            token = (r, c, source_index)
            if token not in materials:
                if data["state"][37, r, c] == 2:
                    focus.append((p.x, p.y))
                mat = obj.data.materials[source_index].copy()
                mat.name = "Native vegetation / source fire state"
                shader = mat.node_tree.nodes.get("Principled BSDF")
                color = shader.inputs["Base Color"]
                tint = mat.node_tree.nodes.new("ShaderNodeMixRGB")
                tint.blend_type = "MULTIPLY"
                tint.inputs[0].default_value = 1
                if color.is_linked:
                    mat.node_tree.links.new(color.links[0].from_socket, tint.inputs[1])
                else:
                    tint.inputs[1].default_value = color.default_value
                mat.node_tree.links.new(tint.outputs[0], color)
                shader.inputs["Emission Color"].default_value = (1, 0.085, 0.003, 1)
                for f in range(1, 41):
                    state = int(data["state"][round((f-1)/39*72), r, c])
                    tint.inputs[2].default_value = (0.13, 0.10, 0.07, 1) if state == 3 else (1, 1, 1, 1)
                    tint.inputs[2].keyframe_insert(data_path="default_value", frame=f)
                    shader.inputs["Emission Strength"].default_value = 3.5 if state == 2 else 0
                    shader.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)
                materials[token] = len(obj.data.materials)
                obj.data.materials.append(mat)
            face.material_index = materials[token]
    assert focus, "The wildfire close view needs native vegetation in an active source cell"
    return np.mean(focus, axis=0)


def scenario_field(out, shot, terrain):
    """Source-driven geographic cues, not invented structure damage or fire physics."""
    real.source_scene(shot)
    world(storm=True)
    data = np.load(out / f"{shot}-field.npz")
    fire_focus = None
    if shot == "wildfire":
        fire_focus = vegetation_cues(data)
    terrain.bind_actual_ground()
    x0, y0 = data["centre"]
    xy = data["xy"]
    for r in range(xy.shape[0]):
        for c in range(xy.shape[1]):
            x, y = xy[r, c]
            if shot == "wildfire":
                if not (data["state"][:, r, c] >= 2).any():
                    continue
                m = material("Baseline vegetation spread", (0.55, 0.08, 0.008), 0.7, 2)
            else:
                if data["probability"][:, r, c].max() == 0:
                    continue
                m = material("Conditional loss probability cue", (0.65, 0.16, 0.015), 0.7, 1)
            corners = [(x-28, y-40), (x+28, y-40), (x+28, y+40), (x-28, y+40), (x-28, y-40)]
            marker = line("Source geographic cell cue", [(a, b, terrain.height(float(a), float(b))+0.4) for a, b in corners], m, 0.35)
            for f in range(1, 41):
                if shot == "wildfire":
                    state = int(data["state"][round((f-1)/39*72), r, c])
                    key(marker, "hide_render", state < 2, f)
                    color = (0.7, 0.16, 0.012, 1) if state == 2 else (0.08, 0.035, 0.015, 1)
                else:
                    index = min(2, (f-1)*3//40)
                    prob = float(data["probability"][index, r, c])
                    color = (0.18+0.7*prob, 0.32*(1-prob), 0.02, 1)
                shader = m.node_tree.nodes.get("Principled BSDF")
                shader.inputs["Base Color"].default_value = color
                shader.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=f)
                shader.inputs["Emission Color"].default_value = color
                shader.inputs["Emission Color"].keyframe_insert(data_path="default_value", frame=f)
    if shot == "wildfire":
        x0, y0 = fire_focus
    dx, dy, height = (100, -130, 24) if shot == "wildfire" else (250, -285, 26)
    eye = (x0+dx, y0+dy, terrain.height(float(x0+dx), float(y0+dy))+height)
    camera(eye, (x0, y0, terrain.height(float(x0), float(y0))+3), 34)
    bpy.context.scene["scenario_source"] = (out / f"{shot}-source.json").read_text()


def build(out, shot):
    real.SCENES = out / "crops"
    terrain = real.Terrain()
    if shot in ["wildfire", "earthquake"]:
        scenario_field(out, shot, terrain)
    elif shot == "landslide":
        runout(out, terrain)
    else:
        real.wetland("aftermath" if shot == "aftermath" else "storm", terrain)
        for o in list(bpy.context.scene.objects):
            if o.name.startswith("River-wave depth"):
                bpy.data.objects.remove(o, do_unlink=True)
        if shot == "flood":
            physical_water(out, shot, terrain)
        if shot == "aftermath":
            world(storm=False)
        # Low path-level look across the actual wetland, not the old aerial crop.
        eye = (1785, -6545, max(terrain.height(1785, -6545)+3.2, 11.5))
        target = (1840, -6430, 10)
        camera(eye, target, 30)
    c = bpy.context.scene.camera
    start = c.location.copy()
    key(c, "location", start, 1)
    key(c, "location", start+Vector((6, 5, 0.8)), 40)
    return terrain


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shot", choices=["storm", "flood", "landslide", "wildfire", "earthquake", "aftermath"], required=True)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--preview", action="store_true")
    p.add_argument("--frame", type=int)
    args = p.parse_args()
    build(args.out, args.shot)
    scene = setup(args.width, args.samples)
    scene.cycles.transparent_max_bounces = 64
    scene.render.threads = args.threads
    scene.render.fps = 8
    scene.view_settings.exposure = 0.45 if args.shot == "landslide" else 0.7 if args.shot != "aftermath" else 0
    directory = args.out / ("preview" if args.preview else "frames") / args.shot
    directory.mkdir(parents=True, exist_ok=True)
    timings = []
    # Preserve v3's native 8 fps, delivering exactly 5 s.
    for number in ([args.frame] if args.frame else [1, 21, 40] if args.preview else range(1, 41)):
        frame = number
        scene.frame_set(int(frame), subframe=frame-int(frame))
        scene.render.filepath = str(directory / f"{number:04d}.png")
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        timings.append({"frame": number, "scene_frame": frame, "seconds": time.monotonic()-started})
        (directory / "timings.json").write_text(json.dumps({
            "shot": args.shot, "width": args.width, "height": args.width*9//16,
            "native_fps": 8, "delivery_fps": 60, "samples": args.samples,
            "threads": args.threads, "frames": timings,
            "native_tree_motion_groups": scene.get("native_tree_motion_groups", 0),
            "water_source": json.loads(scene.get("water_source", "{}")),
            "scenario_source": json.loads(scene.get("scenario_source", "{}")),
            "earth_volume_check": json.loads(scene.get("earth_volume_check", "{}")),
        }, indent=2)+"\n")


if __name__ == "__main__":
    main()
