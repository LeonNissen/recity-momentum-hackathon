"""Build the editable Blender scene of a city from the arrays `prep.py` wrote.

Runs inside Blender's Python (the `bpy` module, Blender 4.5):

    uv run --no-project --python 3.11 --with "bpy==4.5.*" python tools/model3d/scene.py \
        --input runs/model3d/seattle/input --out runs/model3d/seattle/seattle.blend

The scene, in metres, x east and y north, origin at the grid centre (meta.json):

    Terrain            one mesh, 25 m cells, colour attribute `lc` = built, tree, grass, bare share
    Water              the water surface, one mesh
    Buildings/         one object per 2 km tile; every building is its own loose part (select with L)
    Roads/             major, minor, paths, rail as ribbons on the ground
    Trees/             one point per tree, drawn as instances of the four tree models in TreeModels
    Hazard/, Redesign/ what a scenario adds; hidden until a shot asks for it

Face attributes on buildings: `bheight` (m), `measured` (1 = height from the data, 0 = assumed),
`bid` (random number per building, drives the look only). Materials are procedural and invented:
they are a look, not data.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import bpy  # noqa: I001  (bpy first: it registers bmesh and mathutils)
import bmesh
import numpy as np
from mathutils import Matrix, Vector


# --- small helpers -----------------------------------------------------------------------------


def collection(name: str, parent=None) -> bpy.types.Collection:
    coll = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    if coll.name not in parent.children:
        parent.children.link(coll)
    return coll


def new_mesh(name, verts, corners, loop_start, loop_total, smooth=False) -> bpy.types.Mesh:
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", np.ascontiguousarray(verts, np.float32).ravel())
    me.loops.add(len(corners))
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(corners, np.int32))
    me.polygons.add(len(loop_start))
    me.polygons.foreach_set("loop_start", np.ascontiguousarray(loop_start, np.int32))
    me.polygons.foreach_set("loop_total", np.ascontiguousarray(loop_total, np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(loop_start), smooth, bool))
    me.update(calc_edges=True)
    return me


def quad_mesh(name, verts, quads, smooth=False) -> bpy.types.Mesh:
    n = len(quads)
    return new_mesh(name, verts, quads.ravel(), np.arange(n) * 4, np.full(n, 4), smooth)


def add_uv(me, uv, name="UVMap"):
    layer = me.uv_layers.new(name=name)
    layer.data.foreach_set("uv", np.ascontiguousarray(uv, np.float32).ravel())


def face_attr(me, name, values, kind="FLOAT"):
    attr = me.attributes.new(name, kind, "FACE")
    attr.data.foreach_set("value", np.ascontiguousarray(values))


def add_object(name, data, coll, materials=()) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, data)
    coll.objects.link(ob)
    for mat in materials:
        ob.data.materials.append(mat)
    return ob


class Graph:
    """A terse way to write shader node maths."""

    def __init__(self, tree):
        self.tree = tree

    def node(self, kind, **props):
        node = self.tree.nodes.new(kind)
        for key, value in props.items():
            setattr(node, key, value)
        return node

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            socket.default_value = value

    def math(self, op, a, b=None, c=None, clamp=False):
        node = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for socket, value in zip(node.inputs, (a, b, c)):
            self.put(socket, value)
        return node.outputs[0]

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def gt(self, a, b):
        return self.math("GREATER_THAN", a, b)

    def lt(self, a, b):
        return self.math("LESS_THAN", a, b)

    def lerp(self, f, a, b):
        node = self.node("ShaderNodeMix", data_type="FLOAT")
        self.put(node.inputs[0], f)
        self.put(node.inputs[2], a)
        self.put(node.inputs[3], b)
        return node.outputs[0]

    def mixc(self, f, a, b, blend="MIX"):
        node = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(node.inputs[0], f)
        self.put(node.inputs[6], a if isinstance(a, bpy.types.NodeSocket) else (*a, 1.0)[:4])
        self.put(node.inputs[7], b if isinstance(b, bpy.types.NodeSocket) else (*b, 1.0)[:4])
        return node.outputs[2]

    def ramp(self, f, a0, a1, b0=0.0, b1=1.0):
        node = self.node("ShaderNodeMapRange", clamp=True)
        for socket, value in zip(node.inputs, (f, a0, a1, b0, b1)):
            self.put(socket, value)
        return node.outputs[0]

    def attr(self, name, out="Fac"):
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def xyz(self, x=None, y=None, z=None):
        node = self.node("ShaderNodeCombineXYZ")
        for socket, value in zip(node.inputs, (x, y, z)):
            self.put(socket, value)
        return node.outputs[0]

    def white(self, vector=None, w=None):
        node = self.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D" if vector is not None else "1D")
        if vector is not None:
            self.put(node.inputs["Vector"], vector)
        else:
            self.put(node.inputs["W"], w)
        return node.outputs["Value"]

    def noise(self, scale, detail=2.0, vector=None, out="Fac"):
        node = self.node("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        self.put(node.inputs["Vector"], vector if vector is not None else self.node("ShaderNodeNewGeometry").outputs["Position"])
        return node.outputs[out]

    def palette(self, f, colours):
        node = self.node("ShaderNodeValToRGB")
        cr = node.color_ramp
        cr.interpolation = "CONSTANT"
        n = len(colours)
        while len(cr.elements) < n:
            cr.elements.new(0.5)
        for i, colour in enumerate(colours):
            cr.elements[i].position = i / n
            cr.elements[i].color = (*colour, 1.0)
        self.put(node.inputs[0], f)
        return node.outputs["Color"]

    def look(self, name):
        node = self.node("ShaderNodeGroup")
        node.node_tree = look_group()
        return node.outputs[name]


LOOK_DEFAULTS = {"night": 0.0, "edge_glow": 0.0, "trails": 0.0, "window_light": 6.0, "time": 0.0, "redesign": 0.0}


def look_group() -> bpy.types.NodeTree:
    """One place the time of day is set: materials read these values, `render.py` writes them."""
    group = bpy.data.node_groups.get("Look")
    if group:
        return group
    group = bpy.data.node_groups.new("Look", "ShaderNodeTree")
    out = group.nodes.new("NodeGroupOutput")
    for name, value in LOOK_DEFAULTS.items():
        group.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
        node = group.nodes.new("ShaderNodeValue")
        node.name = node.label = name
        node.outputs[0].default_value = value
        group.links.new(node.outputs[0], out.inputs[name])
    return group


def imagery_group(input_dir: Path | None = None) -> bpy.types.NodeTree | None:
    """The aerial photo as a colour by world position: the sharp centre tile where it reaches, the city tile elsewhere."""
    group = bpy.data.node_groups.get("Imagery")
    if group or input_dir is None:
        return group
    record = input_dir / "imagery.json"
    if not record.exists():
        return None
    layers = json.loads(record.read_text())["layers"]
    group = bpy.data.node_groups.new("Imagery", "ShaderNodeTree")
    group.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    group.interface.new_socket("Inside", in_out="OUTPUT", socket_type="NodeSocketFloat")
    g = Graph(group)
    out = group.nodes.new("NodeGroupOutput")
    pos = g.node("ShaderNodeSeparateXYZ")
    g.put(pos.inputs[0], g.node("ShaderNodeNewGeometry").outputs["Position"])

    def layer(name):
        x0, y0, x1, y1 = layers[name]["extent_model_m"]
        u, v = g.ramp(pos.outputs[0], x0, x1), g.ramp(pos.outputs[1], y0, y1)
        tex = g.node("ShaderNodeTexImage", extension="EXTEND")
        tex.image = bpy.data.images.load(str((input_dir / layers[name]["file"]).resolve()))
        g.put(tex.inputs["Vector"], g.xyz(u, v, 0.0))
        inside = g.mul(g.mul(g.gt(pos.outputs[0], x0), g.lt(pos.outputs[0], x1)), g.mul(g.gt(pos.outputs[1], y0), g.lt(pos.outputs[1], y1)))
        return tex.outputs["Color"], inside

    colour, inside = layer("city")
    if "centre" in layers:
        sharp, sharp_inside = layer("centre")
        colour = g.mixc(sharp_inside, colour, sharp)
    g.put(out.inputs["Color"], g.mixc(1.0, colour, (0.62, 0.62, 0.62), "MULTIPLY"))  # a sunlit photo is brighter than the surface it shows
    g.put(out.inputs["Inside"], inside)
    return group


def photo(g: Graph):
    """Colour and coverage of the aerial photo at the shading point, or None when the scene has no photo."""
    group = imagery_group()
    if not group:
        return None, None
    node = g.node("ShaderNodeGroup")
    node.node_tree = group
    return node.outputs["Color"], node.outputs["Inside"]


def material(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = Graph(mat.node_tree)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    return mat, g, bsdf


# --- materials (all invented looks) ------------------------------------------------------------


def facade_material():
    mat, g, bsdf = material("Facade")
    uv = g.node("ShaderNodeSeparateXYZ")
    g.put(uv.inputs[0], g.node("ShaderNodeUVMap", uv_map="UVMap").outputs["UV"])
    u, v = uv.outputs[0], uv.outputs[1]
    bid, hgt = g.attr("bid"), g.attr("bheight")
    night = g.look("night")
    tall = g.ramp(hgt, 22.0, 45.0)
    house = g.lt(hgt, 9.5)

    cu, cv = g.math("DIVIDE", u, 1.7), g.math("DIVIDE", v, 3.3)
    fu, fv = g.math("FRACT", cu), g.math("FRACT", cv)
    margin = g.lerp(tall, 0.2, 0.07)
    win_u = g.mul(g.gt(fu, margin), g.lt(fu, g.sub(1.0, margin)))
    win_v = g.mul(g.gt(fv, g.lerp(tall, 0.32, 0.10)), g.lt(fv, g.lerp(tall, 0.78, 0.93)))
    cell = g.xyz(g.math("FLOOR", cu), g.math("FLOOR", cv), g.mul(bid, 997.0))
    rnd = g.white(vector=cell)
    shifted = g.node("ShaderNodeVectorMath", operation="ADD")
    g.put(shifted.inputs[0], cell)
    shifted.inputs[1].default_value = (17.0, 3.0, 5.0)
    rnd2 = g.white(vector=shifted.outputs[0])
    keep = g.math("MAXIMUM", g.sub(1.0, house), g.gt(rnd2, 0.4))
    win = g.mul(g.mul(win_u, win_v), keep)

    tone = g.white(w=g.mul(bid, 131.0))
    wall = g.palette(tone, [
        (0.30, 0.13, 0.09), (0.52, 0.47, 0.38), (0.36, 0.36, 0.35), (0.62, 0.60, 0.55), (0.20, 0.21, 0.22),
        (0.42, 0.30, 0.22), (0.55, 0.52, 0.48), (0.25, 0.30, 0.34), (0.48, 0.20, 0.13), (0.70, 0.68, 0.62),
    ])
    wall = g.mixc(g.mul(tall, 0.75), wall, g.palette(tone, [(0.16, 0.19, 0.22), (0.30, 0.32, 0.34), (0.10, 0.12, 0.15), (0.38, 0.38, 0.36)]))
    wall = g.mixc(g.ramp(g.noise(0.07, 4.0), 0.3, 0.7, 0.0, 0.35), wall, (0.12, 0.11, 0.10), "MULTIPLY")
    blinds = g.mul(g.gt(rnd, 0.72), g.sub(1.0, tall))
    # towers: curtain glass that mirrors the sky, each tower its own tint, each pane a little off plane
    tint = g.palette(g.white(w=g.mul(bid, 57.0)), [(0.30, 0.42, 0.52), (0.42, 0.50, 0.55), (0.22, 0.34, 0.40), (0.50, 0.46, 0.38), (0.34, 0.40, 0.48)])
    glass = g.mixc(blinds, g.mixc(tall, (0.025, 0.03, 0.04), tint), (0.42, 0.40, 0.34))
    g.put(bsdf.inputs["Base Color"], g.mixc(win, wall, glass))
    g.put(bsdf.inputs["Roughness"], g.lerp(win, 0.82, g.lerp(blinds, g.lerp(tall, 0.06, 0.03), 0.6)))
    g.put(bsdf.inputs["Metallic"], g.mul(g.mul(win, g.sub(1.0, blinds)), g.lerp(tall, 0.25, 1.0)))

    # night: some windows are lit; day: none
    lit_share = g.lerp(tall, 0.3, 0.42)
    run = g.white(vector=g.xyz(g.math("FLOOR", g.math("DIVIDE", cu, 4.0)), g.math("FLOOR", cv), g.mul(bid, 313.0)))  # a lit office run
    chance = g.add(g.mul(rnd, 0.45), g.mul(run, 0.55))
    lit = g.mul(win, g.gt(chance, g.sub(1.0, g.mul(night, lit_share))))
    warm = g.mixc(run, (1.0, 0.5, 0.18), (0.95, 0.9, 0.78))
    glow = g.mul(g.mul(lit, g.look("window_light")), g.add(0.15, g.math("POWER", rnd2, 2.0)))

    # hero towers: a light line along roof edge and corners (bluehour look only)
    edge_uv = g.node("ShaderNodeSeparateXYZ")
    g.put(edge_uv.inputs[0], g.node("ShaderNodeUVMap", uv_map="edge").outputs["UV"])
    side = g.math("MINIMUM", edge_uv.outputs[0], g.sub(1.0, edge_uv.outputs[0]))
    corner = g.lt(g.mul(side, edge_uv.outputs[1]), 0.35)
    rim = g.lt(g.sub(hgt, v), 0.6)
    edge = g.mul(g.mul(g.math("MAXIMUM", corner, rim), g.gt(hgt, 120.0)), g.look("edge_glow"))
    g.put(bsdf.inputs["Emission Color"], g.mixc(g.math("MINIMUM", edge, 1.0), warm, (0.55, 0.78, 1.0)))
    g.put(bsdf.inputs["Emission Strength"], g.add(glow, edge))

    bump = g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.12
    g.put(bump.inputs["Height"], g.add(g.sub(1.0, win), g.mul(g.mul(win, tall), g.mul(rnd, 0.25))))
    g.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


def roof_material():
    mat, g, bsdf = material("Roof")
    bid, hgt = g.attr("bid"), g.attr("bheight")
    tone = g.white(w=g.mul(bid, 71.0))
    house = g.palette(tone, [(0.07, 0.07, 0.075), (0.13, 0.10, 0.08), (0.16, 0.16, 0.16), (0.10, 0.12, 0.10), (0.20, 0.13, 0.10), (0.05, 0.05, 0.055)])
    flat = g.palette(tone, [(0.30, 0.30, 0.29), (0.16, 0.16, 0.17), (0.42, 0.41, 0.39), (0.22, 0.22, 0.21), (0.55, 0.55, 0.53)])
    colour = g.mixc(g.gt(hgt, 11.0), house, flat)
    colour = g.mixc(g.ramp(g.noise(0.15, 5.0), 0.35, 0.75, 0.0, 0.4), colour, (0.1, 0.1, 0.1), "MULTIPLY")
    image, inside = photo(g)
    if image is not None:  # the roof as the aerial photo shows it
        colour = g.mixc(g.mul(inside, 0.92), colour, image)
    g.put(bsdf.inputs["Base Color"], colour)
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat


def new_roof_material():
    """Roofs of proposed blocks: planted, with fields of solar panels. Invented."""
    mat, g, bsdf = material("Roof_proposed")
    pos = g.node("ShaderNodeSeparateXYZ")
    g.put(pos.inputs[0], g.node("ShaderNodeNewGeometry").outputs["Position"])
    panel = g.mul(g.gt(g.math("FRACT", g.math("DIVIDE", pos.outputs[0], 2.4)), 0.12), g.gt(g.math("FRACT", g.math("DIVIDE", pos.outputs[1], 4.0)), 0.3))
    field = g.mul(panel, g.gt(g.noise(0.035, 1.0), 0.5))
    green = g.mixc(g.noise(0.4, 3.0), (0.05, 0.10, 0.03), (0.10, 0.14, 0.05))
    g.put(bsdf.inputs["Base Color"], g.mixc(field, green, (0.01, 0.015, 0.04)))
    g.put(bsdf.inputs["Roughness"], g.lerp(field, 0.9, 0.15))
    return mat


def terrain_material():
    mat, g, bsdf = material("Ground")
    lc = g.node("ShaderNodeAttribute", attribute_name="lc")
    rgb = g.node("ShaderNodeSeparateColor")
    g.put(rgb.inputs[0], lc.outputs["Color"])
    built, tree, grass = rgb.outputs[0], rgb.outputs[1], rgb.outputs[2]
    big, small = g.noise(0.004, 6.0), g.noise(0.06, 4.0)
    soil = g.mixc(big, (0.075, 0.065, 0.045), (0.11, 0.10, 0.075))
    yard = g.mixc(small, (0.035, 0.075, 0.022), (0.075, 0.12, 0.04))
    paved = g.mixc(small, (0.10, 0.10, 0.10), (0.17, 0.165, 0.155))
    colour = g.mixc(g.ramp(grass, 0.0, 0.6), soil, yard)
    colour = g.mixc(g.ramp(tree, 0.0, 0.7), colour, g.mixc(small, (0.018, 0.04, 0.014), (0.04, 0.07, 0.025)))
    urban = g.mixc(g.ramp(g.noise(0.025, 3.0), 0.42, 0.6), paved, yard)
    colour = g.mixc(g.ramp(built, 0.15, 0.85), colour, g.mixc(g.ramp(built, 0.5, 1.0), urban, paved))
    image, inside = photo(g)
    if image is not None:
        colour = g.mixc(inside, colour, image)
    # the redesign: plan cells turn into park, wetland or the yard of a new block (attribute `plan`, switched by the look)
    plan = g.node("ShaderNodeSeparateColor")
    g.put(plan.inputs[0], g.node("ShaderNodeAttribute", attribute_name="plan").outputs["Color"])
    on = g.look("redesign")
    pond = g.ramp(g.noise(0.03, 3.0), 0.45, 0.6)
    meadow = g.mixc(g.noise(0.05, 4.0), (0.03, 0.075, 0.02), (0.075, 0.13, 0.035))
    marsh = g.mixc(pond, (0.05, 0.08, 0.03), (0.012, 0.03, 0.035))
    yard = g.mixc(g.noise(0.08, 3.0), (0.16, 0.155, 0.14), (0.06, 0.10, 0.04))
    colour = g.mixc(g.mul(plan.outputs[0], on), colour, yard)
    colour = g.mixc(g.mul(plan.outputs[1], on), colour, meadow)
    colour = g.mixc(g.mul(plan.outputs[2], on), colour, marsh)
    g.put(bsdf.inputs["Base Color"], colour)
    g.put(bsdf.inputs["Roughness"], g.lerp(g.mul(g.mul(plan.outputs[2], on), pond), 0.92, 0.08))
    bump = g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.4
    g.put(bump.inputs["Height"], small)
    g.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


def surroundings_material():
    mat, g, bsdf = material("Surroundings")
    lc = g.node("ShaderNodeAttribute", attribute_name="lc")
    rgb = g.node("ShaderNodeSeparateColor")
    g.put(rgb.inputs[0], lc.outputs["Color"])
    big = g.noise(0.0015, 6.0)
    colour = g.mixc(big, (0.07, 0.065, 0.05), (0.12, 0.11, 0.09))  # rock and soil
    colour = g.mixc(g.ramp(rgb.outputs[2], 0.0, 0.7), colour, (0.07, 0.11, 0.04))  # grass and fields
    colour = g.mixc(g.ramp(rgb.outputs[1], 0.0, 0.8), colour, g.mixc(big, (0.012, 0.03, 0.012), (0.03, 0.055, 0.02)))  # forest
    colour = g.mixc(g.ramp(rgb.outputs[0], 0.1, 0.8), colour, (0.13, 0.13, 0.125))  # towns
    colour = g.mixc(g.ramp(lc.outputs["Alpha"], 0.05, 0.6), colour, (0.85, 0.87, 0.9))  # snow and ice share
    g.put(bsdf.inputs["Base Color"], colour)
    bsdf.inputs["Roughness"].default_value = 0.9
    return mat


def water_material():
    mat, g, bsdf = material("WaterSurface")
    bsdf.inputs["Base Color"].default_value = (0.006, 0.02, 0.03, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.33
    wave = g.add(g.mul(g.noise(0.035, 3.0), 0.7), g.mul(g.noise(0.4, 2.0), 0.3))
    bump = g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.35
    bump.inputs["Strength"].default_value = 0.5
    g.put(bump.inputs["Height"], wave)
    g.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


def flood_material():
    mat, g, bsdf = material("FloodWater")
    bsdf.inputs["Base Color"].default_value = (0.09, 0.075, 0.05, 1.0)  # silty flood water
    bsdf.inputs["Roughness"].default_value = 0.08
    bump = g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.15
    g.put(bump.inputs["Height"], g.noise(0.2, 3.0))
    g.put(bsdf.inputs["Normal"], bump.outputs[0])
    return mat


def road_material(name: str, base, markings: bool):
    mat, g, bsdf = material(name)
    uv = g.node("ShaderNodeSeparateXYZ")
    g.put(uv.inputs[0], g.node("ShaderNodeUVMap", uv_map="UVMap").outputs["UV"])
    u, v = uv.outputs[0], uv.outputs[1]
    colour = g.mixc(g.noise(0.3, 4.0), base, tuple(c * 1.5 for c in base))
    if markings:
        centre = g.lt(g.math("ABSOLUTE", g.sub(u, 0.5)), 0.012)
        dash = g.lt(g.math("FRACT", g.math("DIVIDE", v, 9.0)), 0.35)
        lane = g.mul(g.lt(g.math("ABSOLUTE", g.sub(g.math("ABSOLUTE", g.sub(u, 0.5)), 0.25)), 0.008), dash)
        colour = g.mixc(centre, colour, (0.75, 0.55, 0.08))
        colour = g.mixc(lane, colour, (0.8, 0.8, 0.78))
        # light trails at night: head lights on one side, tail lights on the other, streaked along the road
        flow = g.mul(g.mul(g.look("time"), 22.0), g.sub(g.mul(g.gt(u, 0.5), 2.0), 1.0))  # the two sides run opposite ways
        streak = g.ramp(g.noise(1.0, 2.0, vector=g.xyz(g.mul(u, 6.0), g.mul(g.add(v, flow), 0.012), 0.0)), 0.45, 0.75)
        heads = g.mul(g.lt(g.math("ABSOLUTE", g.sub(u, 0.3)), 0.11), streak)
        tails = g.mul(g.lt(g.math("ABSOLUTE", g.sub(u, 0.7)), 0.11), streak)
        g.put(bsdf.inputs["Emission Color"], g.mixc(tails, (0.55, 0.75, 1.0), (1.0, 0.22, 0.04)))
        g.put(bsdf.inputs["Emission Strength"], g.mul(g.add(heads, tails), g.look("trails")))
    else:
        # minor streets at night: a faint warm wash, as from street lamps
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.6, 0.3, 1.0)
        g.put(bsdf.inputs["Emission Strength"], g.mul(g.look("night"), 0.012 if name == "Road_minor" else 0.0))
    g.put(bsdf.inputs["Base Color"], colour)
    bsdf.inputs["Roughness"].default_value = 0.75
    return mat


def tree_materials():
    leaf, g, bsdf = material("Leaf")
    rand = g.node("ShaderNodeObjectInfo").outputs["Random"]
    # dark, slightly blue conifer green to a duller broadleaf green; low sun turns a saturated green into mustard
    colour = g.mixc(rand, (0.008, 0.022, 0.012), (0.026, 0.042, 0.016))
    colour = g.mixc(g.ramp(g.noise(1.5, 3.0), 0.3, 0.8, 0.0, 0.45), colour, (0.04, 0.055, 0.022))
    g.put(bsdf.inputs["Base Color"], colour)
    bsdf.inputs["Roughness"].default_value = 0.75
    bump = g.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.6
    g.put(bump.inputs["Height"], g.noise(2.5, 3.0))
    g.put(bsdf.inputs["Normal"], bump.outputs[0])
    trunk, _, tb = material("Trunk")
    tb.inputs["Base Color"].default_value = (0.05, 0.035, 0.025, 1.0)
    tb.inputs["Roughness"].default_value = 0.9
    return leaf, trunk


# --- geometry ----------------------------------------------------------------------------------


def build_terrain(t, coll, plan=None):
    z, xy = t["z"], t["xy"]
    h, w = z.shape
    verts = np.concatenate([xy.reshape(-1, 2), z.reshape(-1, 1)], 1)
    r, c = np.meshgrid(np.arange(h - 1), np.arange(w - 1), indexing="ij")
    i = (r * w + c).ravel()
    quads = np.column_stack([i + w, i + w + 1, i + 1, i])  # rows run north to south: this order faces up
    me = quad_mesh("Terrain", verts, quads, smooth=True)
    lc = np.stack([t["lc_built"], t["lc_tree"], t["lc_grass"], t["lc_bare"]], -1).reshape(-1, 4)
    me.color_attributes.new("lc", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.ascontiguousarray(lc, np.float32).ravel())
    kinds = np.zeros((h * w, 4), np.float32)
    if plan is not None:
        for channel, code in enumerate((1, 2, 3)):
            kinds[:, channel] = (plan == code).ravel()
    me.color_attributes.new("plan", "FLOAT_COLOR", "POINT").data.foreach_set("color", kinds.ravel())
    add_object("Terrain", me, coll, [terrain_material()])

    wet = t["wet"]
    cell_wet = (wet[:-1, :-1] | wet[1:, :-1] | wet[:-1, 1:] | wet[1:, 1:]).ravel()
    wverts = np.concatenate([xy.reshape(-1, 2), t["water_level"].reshape(-1, 1)], 1)
    wq = quads[cell_wet]
    used, inverse = np.unique(wq, return_inverse=True)
    wme = quad_mesh("Water", wverts[used], inverse.reshape(-1, 4), smooth=True)
    add_object("Water", wme, coll, [water_material()])

    # beyond the city: the toolkit's 200 m grid out to the mountains, and one sea-level water plane under it all
    x0, x1, y0, y1 = xy[..., 0].min(), xy[..., 0].max(), xy[..., 1].min(), xy[..., 1].max()
    far = 150_000.0
    me = quad_mesh("Beyond_water", np.array([[-far, -far, -0.03], [far, -far, -0.03], [far, far, -0.03], [-far, far, -0.03]]), np.array([[0, 1, 2, 3]]))
    add_object("Beyond_water", me, coll, [bpy.data.materials["WaterSurface"]])
    if "sur_z" in t.files:
        sz, sxy = t["sur_z"], t["sur_xy"]
        sh, sw = sz.shape
        r, c = np.meshgrid(np.arange(sh - 1), np.arange(sw - 1), indexing="ij")
        i = (r * sw + c).ravel()
        me = quad_mesh("Surroundings", np.concatenate([sxy.reshape(-1, 2), sz.reshape(-1, 1)], 1), np.column_stack([i + sw, i + sw + 1, i + 1, i]), smooth=True)
        lc = np.stack([t["sur_built"], t["sur_tree"], t["sur_grass"], t["sur_snow"]], -1).reshape(-1, 4)
        me.color_attributes.new("lc", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.ascontiguousarray(lc, np.float32).ravel())
        add_object("Surroundings", me, coll, [surroundings_material()])
    return {"bounds": [float(x0), float(x1), float(y0), float(y1)], "terrain_quads": int(len(quads)), "water_quads": int(len(wq))}


HOUSE_MAX_M, HOUSE_AREA_M2, ROOF_PITCH, ROOF_RISE_MAX_M = 10.0, (30.0, 450.0), 0.29, 3.5


def building_arrays(xy, start, base, top, height, source, seed):
    """Walls and a roof for a run of footprint rings (all counter-clockwise).

    Houses (low, small footprint) get a hip roof, invented: every corner runs up to a ridge along the long axis of
    the footprint, and the ridge sits at the building's height, so the eaves are lower than the data's height.
    All other buildings keep a flat roof at their height.
    """
    n, b = len(xy), len(start) - 1
    counts = np.diff(start)
    first = start[:-1]
    rid = np.repeat(np.arange(b), counts)
    nxt = np.arange(n) + 1
    nxt[start[1:] - 1] = first
    i = np.arange(n)

    # the long axis of each footprint, and its length and width along and across it
    centre = np.add.reduceat(xy, first) / counts[:, None]
    rel = xy - centre[rid]
    sxx, syy, sxy = (np.add.reduceat(v, first) for v in (rel[:, 0] ** 2, rel[:, 1] ** 2, rel[:, 0] * rel[:, 1]))
    angle = 0.5 * np.arctan2(2 * sxy, sxx - syy)
    along = np.column_stack([np.cos(angle), np.sin(angle)])
    pd = (rel * along[rid]).sum(1)
    ps = rel[:, 1] * along[rid, 0] - rel[:, 0] * along[rid, 1]
    length = np.maximum.reduceat(pd, first) - np.minimum.reduceat(pd, first)
    width = np.maximum.reduceat(ps, first) - np.minimum.reduceat(ps, first)
    area = 0.5 * np.abs(np.add.reduceat(xy[:, 0] * xy[nxt, 1] - xy[nxt, 0] * xy[:, 1], first))
    tall = top - base
    pitched = (height < HOUSE_MAX_M) & (area > HOUSE_AREA_M2[0]) & (area < HOUSE_AREA_M2[1]) & (width > 3.0) & (tall > 3.0)
    rise = np.where(pitched, np.minimum(np.minimum(ROOF_PITCH * width, ROOF_RISE_MAX_M), tall * 0.45), 0.0)
    eave = top - rise
    shrink = np.clip((length - width) / np.maximum(length, 1e-6), 0.0, 1.0)
    ridge_xy = centre[rid] + along[rid] * (pd * shrink[rid])[:, None]

    vp = pitched[rid]
    verts = np.concatenate([np.column_stack([xy, base[rid]]), np.column_stack([xy, eave[rid]]), np.column_stack([ridge_xy, top[rid]])])
    walls = np.column_stack([i, nxt, nxt + n, i + n])
    flat_corners = (i + n)[~vp]
    flat_counts = counts[~pitched]
    slopes = np.column_stack([i + n, nxt + n, nxt + 2 * n, i + 2 * n])[vp]
    corners = np.concatenate([walls.ravel(), flat_corners, slopes.ravel()])
    flat_start = 4 * n + np.concatenate([[0], np.cumsum(flat_counts)[:-1]]) if len(flat_counts) else np.zeros(0, np.int64)
    slope_start = 4 * n + len(flat_corners) + 4 * np.arange(len(slopes))
    loop_start = np.concatenate([i * 4, flat_start, slope_start]).astype(np.int64)
    loop_total = np.concatenate([np.full(n, 4), flat_counts, np.full(len(slopes), 4)]).astype(np.int64)

    seg = np.linalg.norm(xy[nxt] - xy, axis=1)
    cum = np.cumsum(seg) - seg
    cum -= np.repeat(cum[first], counts)
    hh = (eave - base)[rid]
    wall_uv = np.stack([np.column_stack([cum, np.zeros(n)]), np.column_stack([cum + seg, np.zeros(n)]),
                        np.column_stack([cum + seg, hh]), np.column_stack([cum, hh])], 1).reshape(-1, 2)
    roof_xy = np.concatenate([xy, xy, ridge_xy])  # by vertex index, for the roof loops
    uv = np.concatenate([wall_uv, xy[~vp], roof_xy[slopes.ravel()]])
    roof_loops = len(flat_corners) + 4 * len(slopes)
    edge_uv = np.concatenate([np.stack([np.column_stack([np.zeros(n), seg]), np.column_stack([np.ones(n), seg]),
                                        np.column_stack([np.ones(n), seg]), np.column_stack([np.zeros(n), seg])], 1).reshape(-1, 2),
                              np.full((roof_loops, 2), 0.5)])
    rng = np.random.default_rng(seed)
    bid = rng.random(b).astype(np.float32)
    per_face = lambda a: np.concatenate([a[rid], a[~pitched], a[rid][vp]]).astype(np.float32)  # noqa: E731
    faces_roof = int((~pitched).sum()) + len(slopes)
    return {"verts": verts, "corners": corners, "loop_start": loop_start, "loop_total": loop_total, "uv": uv, "edge_uv": edge_uv,
            "bid": per_face(bid), "bheight": per_face(height), "measured": per_face((source == 0).astype(np.float32)),
            "pitched": per_face(pitched.astype(np.float32)),
            "material": np.concatenate([np.zeros(n, np.int32), np.ones(faces_roof, np.int32)]), "houses_with_roof": int(pitched.sum())}


def building_object(name, arrays, coll, materials):
    me = new_mesh(name, arrays["verts"], arrays["corners"], arrays["loop_start"], arrays["loop_total"])
    add_uv(me, arrays["uv"])
    add_uv(me, arrays["edge_uv"], "edge")
    for key in ("bid", "bheight", "measured", "pitched"):
        face_attr(me, key, arrays[key])
    me.polygons.foreach_set("material_index", arrays["material"])
    return add_object(name, me, coll, materials)


def build_buildings(b, coll, materials, mask=None, prefix="Buildings"):
    tiles, first = np.unique(b["tile"], return_index=True)
    bounds = list(first) + [len(b["tile"])]
    start = b["start"]
    made = 0
    for k, tile in enumerate(tiles):
        lo, hi = bounds[k], bounds[k + 1]
        sel = np.arange(lo, hi)
        if mask is not None:
            sel = sel[mask[lo:hi]]
            if not len(sel):
                continue
        counts = (start[sel + 1] - start[sel])
        idx = np.repeat(start[sel] - np.concatenate([[0], np.cumsum(counts)[:-1]]), counts) + np.arange(counts.sum())
        arrays = building_arrays(b["xy"][idx].astype(np.float64), np.concatenate([[0], np.cumsum(counts)]),
                                 b["base"][sel], b["top"][sel], b["height"][sel], b["source"][sel], int(tile))
        building_object(f"{prefix}_{int(tile) // 1000:02d}_{int(tile) % 1000:02d}", arrays, coll, materials)
        made += len(sel)
    return made


def build_roads(r, coll):
    mats = [road_material("Road_major", (0.022, 0.022, 0.024), True), road_material("Road_minor", (0.03, 0.03, 0.032), False),
            road_material("Path", (0.16, 0.155, 0.145), False)]
    counts = {}
    for group, name in enumerate(("Roads_major", "Roads_minor", "Paths")):
        sel = r["road_group"] == group
        quads = r["road_quads"][sel]
        used, inverse = np.unique(quads, return_inverse=True)
        me = quad_mesh(name, r["road_verts"][used], inverse.reshape(-1, 4))
        add_uv(me, r["road_uv"][sel].reshape(-1, 2))
        add_object(name, me, coll, [mats[group]])
        counts[name] = int(sel.sum())
    if "rail_quads" in r.files:
        mat, _, bsdf = material("Rail")
        bsdf.inputs["Base Color"].default_value = (0.05, 0.04, 0.035, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.8
        me = quad_mesh("Rail", r["rail_verts"], r["rail_quads"])
        add_uv(me, r["rail_uv"].reshape(-1, 2))
        add_object("Rail", me, coll, [mat])
        counts["Rail"] = int(len(r["rail_quads"]))
    return counts


def tree_models(coll):
    leaf, trunk = tree_materials()
    rng = np.random.default_rng(3)

    def finish(name, bm):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        ob = add_object(name, me, coll, [leaf, trunk])
        return ob

    def trunk_part(bm, height, radius):
        made = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=radius, radius2=radius * 0.6, depth=height,
                                     matrix=Matrix.Translation((0, 0, height / 2)))
        for face in {f for v in made["verts"] for f in v.link_faces}:
            face.material_index = 1

    for k, (radius, tiers) in enumerate(((0.13, 5), (0.18, 4))):  # conifers: stacked cones, unit height
        bm = bmesh.new()
        trunk_part(bm, 0.3, 0.02)
        for i in range(tiers):
            f = i / tiers
            z0, depth = 0.16 + 0.8 * f * 0.95, 0.42 * (1 - f * 0.45)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=9, radius1=radius * (1 - f * 0.72), radius2=0.004, depth=depth,
                                  matrix=Matrix.Translation((0, 0, min(z0 + depth / 2, 1 - depth / 2))))
        finish(f"tree_{k}_conifer", bm)
    for k, (radius, squash, lobes) in enumerate(((0.30, 0.85, 7), (0.24, 1.15, 5)), start=2):  # broadleaf: a crown of lobes
        bm = bmesh.new()
        trunk_part(bm, 0.45, 0.025)
        mid = 1 - radius * squash
        for j in range(lobes):
            turn = 2 * np.pi * j / (lobes - 1)
            off = Vector((0, 0, radius * 0.25)) if j == 0 else Vector((np.cos(turn) * radius * 0.55, np.sin(turn) * radius * 0.55, rng.normal(0, radius * 0.18)))
            r = radius * (0.72 if j == 0 else rng.uniform(0.5, 0.68))
            made = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(Vector((0, 0, mid)) + off))
            for vert in made["verts"]:
                vert.co.z = (vert.co.z - mid) * squash + mid
                vert.co += Vector(rng.normal(0, r * 0.1, 3))
        finish(f"tree_{k}_broadleaf", bm)


def scatter_group(models) -> bpy.types.NodeTree:
    ng = bpy.data.node_groups.new("TreeScatter", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, link = ng.nodes, ng.links.new
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    points = n.new("GeometryNodeMeshToPoints")
    info = n.new("GeometryNodeCollectionInfo")
    info.inputs["Collection"].default_value = models
    info.inputs["Separate Children"].default_value = True
    info.inputs["Reset Children"].default_value = True
    inst = n.new("GeometryNodeInstanceOnPoints")
    inst.inputs["Pick Instance"].default_value = True

    def named(name, kind):
        node = n.new("GeometryNodeInputNamedAttribute")
        node.data_type = kind
        node.inputs["Name"].default_value = name
        return node.outputs["Attribute"]

    rot, scale = n.new("ShaderNodeCombineXYZ"), n.new("ShaderNodeCombineXYZ")
    wide = n.new("ShaderNodeMath")
    wide.operation = "MULTIPLY"
    link(named("h", "FLOAT"), wide.inputs[0])
    link(named("w", "FLOAT"), wide.inputs[1])
    link(named("rot", "FLOAT"), rot.inputs[2])
    link(wide.outputs[0], scale.inputs[0])
    link(wide.outputs[0], scale.inputs[1])
    link(named("h", "FLOAT"), scale.inputs[2])
    link(gin.outputs[0], points.inputs["Mesh"])
    link(points.outputs[0], inst.inputs["Points"])
    link(info.outputs[0], inst.inputs["Instance"])
    link(named("kind", "INT"), inst.inputs["Instance Index"])
    link(rot.outputs[0], inst.inputs["Rotation"])
    link(scale.outputs[0], inst.inputs["Scale"])
    link(inst.outputs[0], gout.inputs[0])
    return ng


def build_trees(t, coll, group, mask=None, name="Trees", tile_m=4000.0):
    xyz = t["xyz"]
    keep = np.ones(len(xyz), bool) if mask is None else mask
    tile = (np.floor(xyz[:, 0] / tile_m) * 1000 + np.floor(xyz[:, 1] / tile_m)).astype(np.int64)
    for k, tid in enumerate(np.unique(tile[keep])):
        sel = keep & (tile == tid)
        me = bpy.data.meshes.new(f"{name}_{k:02d}")
        me.vertices.add(int(sel.sum()))
        me.vertices.foreach_set("co", xyz[sel].ravel())
        for key, src, kind in (("h", "height", "FLOAT"), ("w", "width", "FLOAT"), ("rot", "rot", "FLOAT"), ("kind", "kind", "INT")):
            me.attributes.new(key, kind, "POINT").data.foreach_set("value", np.ascontiguousarray(t[src][sel]))
        ob = add_object(f"{name}_{k:02d}", me, coll)
        ob.modifiers.new("Scatter", "NODES").node_group = group
    return int(keep.sum())


def build_flood(t, coll, band="flood_river_rp100", min_depth=0.1, wave=None):
    """The toolkit's river flood depth as a water surface: ground height plus depth. Hidden until a shot shows it.

    With the flood arrival of #i111 (`wave`, our own model), every vertex also carries its depth per wave frame
    (`wave_00` ..., metres; -1 outside the area the wave covers), the ground under it (`wave_base`) and the final
    depth (`wave_final`), so render.py can move the surface per film frame without reading files.
    """
    depth, z, xy = t[band], t["z"], t["xy"]
    h, w = z.shape
    wet = depth > min_depth
    r, c = np.meshgrid(np.arange(h - 1), np.arange(w - 1), indexing="ij")
    i = (r * w + c).ravel()
    quads = np.column_stack([i + w, i + w + 1, i + 1, i])
    cell = (wet[:-1, :-1] & wet[1:, :-1] & wet[:-1, 1:] & wet[1:, 1:]).ravel()
    if not cell.any():
        return 0
    verts = np.concatenate([xy.reshape(-1, 2), (np.maximum(z, t["water_level"]) + depth).reshape(-1, 1)], 1)
    used, inverse = np.unique(quads[cell], return_inverse=True)
    me = quad_mesh(f"Hazard_{band}", verts[used], inverse.reshape(-1, 4), smooth=True)
    ob = add_object(f"Hazard_{band}", me, coll, [flood_material()])
    ob.hide_render = ob.hide_viewport = True
    if wave is not None:
        def point_attr(name, values):
            me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", np.ascontiguousarray(values, np.float32))

        r0, r1, c0, c1 = (int(v) for v in wave["window"])
        row, col = used // w, used % w
        inside = (row >= r0) & (row < r1) & (col >= c0) & (col < c1)
        rr, cc = np.clip(row - r0, 0, r1 - r0 - 1), np.clip(col - c0, 0, c1 - c0 - 1)
        inside &= wave["inside"][rr, cc]
        point_attr("wave_base", np.maximum(z, t["water_level"]).ravel()[used])
        point_attr("wave_final", depth.ravel()[used])
        for k, frame in enumerate(wave["depth_cm"]):
            point_attr(f"wave_{k:02d}", np.where(inside, frame[rr, cc] / 100.0, -1.0))
        ob["wave_frames"] = int(len(wave["depth_cm"]))
        ob["wave_minutes"] = float(wave["minutes"][-1])
    return int(cell.sum())


# --- the scene ---------------------------------------------------------------------------------


def build(input_dir: Path, out: Path | None, glb: Path | None = None) -> dict:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    meta = json.loads((input_dir / "meta.json").read_text())
    stats = {}

    look_group()
    stats["imagery"] = bool(imagery_group(input_dir))
    emptied = np.load(input_dir / "redesign.npz") if (input_dir / "redesign.npz").exists() else None
    stats.update(build_terrain(np.load(input_dir / "terrain.npz"), collection("Terrain"), None if emptied is None else emptied["plan"]))
    b = np.load(input_dir / "buildings.npz")
    mats = [facade_material(), roof_material()]
    if emptied is not None:
        gone = emptied["building_removed"]
        stats["buildings"] = build_buildings(b, collection("Buildings"), mats, ~gone)
        stats["buildings_removed_by_plan"] = build_buildings(b, collection("Buildings_removed_by_plan"), mats, gone, "Removed")
    else:
        stats["buildings"] = build_buildings(b, collection("Buildings"), mats)
    stats["road_quads"] = build_roads(np.load(input_dir / "roads.npz"), collection("Roads"))

    models = collection("TreeModels")
    tree_models(models)
    group = scatter_group(models)
    stats["trees"] = build_trees(np.load(input_dir / "trees.npz"), collection("Trees"), group)
    if emptied is not None:
        proposed = collection("Redesign")
        new = {key[3:]: emptied[key] for key in emptied.files if key.startswith("nb_")}
        stats["proposed_bars"] = build_buildings(new, proposed, [mats[0], new_roof_material()], prefix="Proposed")
        park = {"xyz": emptied["tree_xyz"], "height": emptied["tree_height"], "kind": emptied["tree_kind"], "rot": emptied["tree_rot"], "width": emptied["tree_width"]}
        stats["proposed_trees"] = build_trees(park, proposed, group, name="Proposed_trees")
        proposed.hide_render = True
    wave_file = input_dir / "flood_wave.npz"
    stats["flood_quads"] = build_flood(np.load(input_dir / "terrain.npz"), collection("Hazard"),
                                       wave=np.load(wave_file) if wave_file.exists() else None)
    bpy.context.view_layer.layer_collection.children["TreeModels"].exclude = True

    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_start, cam.data.clip_end = 1.0, 200_000.0
    cam.location, cam.rotation_euler = (-2500.0, -9000.0, 900.0), (math.radians(78), 0, math.radians(-12))
    scene.world = bpy.data.worlds.new("World")
    scene["model3d_meta"] = json.dumps({k: meta[k] for k in ("city", "crs", "origin_lonlat", "origin_utm")})

    stats["objects"] = len(bpy.data.objects)
    stats["vertices"] = int(sum(len(m.vertices) for m in bpy.data.meshes))
    stats["faces"] = int(sum(len(m.polygons) for m in bpy.data.meshes))
    stats["build_seconds"] = round(time.time() - t0, 1)
    scene["model3d_imagery"] = stats["imagery"]
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()  # the photo travels inside the file
        bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()), compress=True)
        stats["blend_bytes"] = out.stat().st_size
    if glb:
        t1 = time.time()
        bpy.ops.export_scene.gltf(filepath=str(glb.resolve()), export_format="GLB", export_apply=False, export_cameras=False,
                                  export_lights=False, export_yup=True)
        stats["glb_bytes"] = glb.stat().st_size
        stats["glb_seconds"] = round(time.time() - t1, 1)
    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", type=Path, default=Path("runs/model3d/seattle/input"))
    ap.add_argument("--out", type=Path, default=Path("runs/model3d/seattle/seattle.blend"))
    ap.add_argument("--glb", type=Path)
    args = ap.parse_args()
    stats = build(args.input, args.out, args.glb)
    print(json.dumps(stats, indent=1))
    (args.out.parent / (args.out.stem + ".stats.json")).write_text(json.dumps(stats, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
