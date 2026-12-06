"""Rain Grove, an unscored architectural proposal in the SoDo pond chain.

Coordinates are local east and north metres. Heights, diameters and access are
design choices. No flood, foundation or storage performance is inferred.
"""

import numpy as np
import shapely as g
from scipy.interpolate import CubicSpline

from model3d.future_ring import Mesh

# Clockwise from the tallest collector. Each row gives east, north, height, crown radius.
TREES = (
    (1227, -2705, 66, 31),
    (1251, -2748, 36, 15),
    (1206, -2752, 40, 17),
    (1151, -2709, 46, 19),
    (1153, -2640, 49, 20),
    (1210, -2630, 43, 18),
    (1235, -2665, 35, 15),
)
DECK = 19.7
ENTRY = np.array([1221.0, -2778.0])
APPROACH = np.linspace(ENTRY, [1228.6, -2789], 10)
WOOD, BRONZE, LIGHT = 0xDB974C, 0x77513A, 0xFFCC70
VIEW = dict(name="Rain Grove", landmark="rain-grove", eye=[1008, -2733, 196], target=[1204, -2698, 29])
TRI = [[0, 1, 2], [0, 2, 3]]


def climbers(mesh, rings, seed):
    """Small evergreen clusters follow selected ribs, leaving the upper canopy open."""
    rng = np.random.default_rng(seed)
    faces = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
    leaf = np.vstack([np.eye(2, 3), -np.eye(2, 3), [0, 0, 1], [0, 0, -1]])
    for i in rng.choice(24, 9, replace=False):
        end = rng.uniform(1.3, 5.6)
        for t in np.arange(0.2, end, 0.085):
            j = int(t)
            centre = rings[j, i] + (t - j) * (rings[j + 1, i] - rings[j, i])
            centre += rng.uniform(-0.35, 0.35, 3)
            scale = rng.uniform(0.45, 1.15) * (1 - 0.55 * t / end)
            mesh.add(
                centre + leaf * [scale, scale, 1.65 * scale],
                faces,
                int(rng.choice([0x355C3D, 0x52804A, 0x739547, 0x94A84D])),
            )


def collector(frame, glass, lights, foliage, x, y, z, height, radius):
    # A narrow open waist flares into a shallow, faceted catchment. Leave
    # radial skylights between the glazed petals so the lattice reads from below.
    levels = np.array([0, 0.14, 0.28, 0.43, 0.56, 0.66, 0.74, 0.81, 0.87, 0.92, 0.96, 0.985, 1])
    spread = np.array([0.20, 0.16, 0.135, 0.13, 0.14, 0.17, 0.22, 0.30, 0.40, 0.52, 0.66, 0.82, 1])
    angles = np.arange(24) * np.pi / 12
    radial = np.c_[np.cos(angles), np.sin(angles)]
    rings = np.empty((len(levels), 24, 3))
    rings[:, :, :2] = [x, y] + spread[:, None, None] * radius * radial
    rings[:, :, 2] = z + levels[:, None] * height
    rings[0, :, 2] -= 1
    climbers(foliage, rings, height)
    for j, (low, high) in enumerate(zip(rings, rings[1:])):
        for i in range(24):
            a, b, c, d = low[i - 1], low[i], high[i], high[i - 1]
            frame.rod(a, d, 0.30, 0.27, WOOD, 5)
            frame.rod(d, c, 0.14, 0.14, BRONZE, 4)
            if j < 8:
                frame.rod(a if (i + j) % 2 else b, c if (i + j) % 2 else d, 0.11, 0.11, 0xAC703B, 4)
            else:
                glass.add(
                    [a + 0.06 * (b - a), b - 0.06 * (b - a), c - 0.06 * (c - d), d + 0.06 * (c - d)],
                    TRI,
                    [0x87B5BE, 0xA7CBD0, 0x6696A2][i % 3],
                )
                mid = (a + b) / 2
                frame.rod(mid, d, 0.10, 0.08, WOOD, 4)
                frame.rod(mid, c, 0.10, 0.08, WOOD, 4)
            if j == len(levels) - 2:
                lights.rod(d, c, 0.17, 0.17, LIGHT, 5)
            if i % 4 == 0 and j >= 6:
                lights.rod(a + [0, 0, -0.28], d + [0, 0, -0.28], 0.10, 0.10, LIGHT, 4)
    # Central downpipe and a circular basalt receiving basin.
    frame.rod([x, y, z - 0.6], [x, y, z + 0.55], 2.1, 2.1, 0x414849, 24)
    frame.rod([x, y, z + 0.55], [x, y, z + 0.58], 1.86, 1.86, 0x418990, 24)
    frame.rod([x, y, z], [x, y, z + 0.87 * height], 0.22, 0.14, BRONZE)
    for pt in rings[8, ::3]:
        frame.rod(pt, [x, y, z + 0.83 * height], 0.15, 0.10, WOOD)


def loop():
    # Offset inward so visitors pass beside the trunks and the central drains.
    xy = np.asarray(TREES, dtype=float)[:, :2]
    tangent = np.roll(xy, -1, axis=0) - np.roll(xy, 1, axis=0)
    inward = tangent[:, [1, 0]] * [1, -1] / np.linalg.norm(tangent, axis=1)[:, None]
    points = xy + inward * np.array([7.6, 5.8, 5.8, 6, 6, 6, 5.8])[:, None]
    closed = np.vstack([points, points[0]])
    spline = CubicSpline(np.arange(len(closed)), closed, bc_type="periodic")
    return spline(np.linspace(0, len(xy), len(xy) * 24 + 1))


def deck(mesh, lights, path, opening=None):
    h = np.full(len(path), DECK)
    mesh.ribbon(path, h, 3.6, 0.55, 0xD69B5C)
    tangent = np.gradient(path, axis=0)
    normal = tangent[:, [1, 0]] / np.linalg.norm(tangent, axis=1)[:, None]
    for side in (-1, 1):
        edge = path + side * 1.73 * normal
        for a, b in zip(edge, edge[1:]):
            if opening is not None and opening.distance(g.Point((a + b) / 2)) < 2.8:
                continue
            mesh.rod([*a, DECK], [*a, DECK + 1.14], 0.07, 0.07, BRONZE, 4)
            mesh.rod([*a, DECK + 1.14], [*b, DECK + 1.14], 0.085, 0.085, BRONZE, 4)
            lights.rod([*a, DECK - 0.16], [*b, DECK - 0.16], 0.08, 0.08, LIGHT, 4)


def dry_land():
    """Reserve foundations and the lift approach before routing surface water."""
    return [g.Point(x, y).buffer(0.20 * r + 0.5) for x, y, _, r in TREES] + [
        g.Point(ENTRY).buffer(3.6),
        g.LineString(APPROACH).buffer(2),
    ]


def build(cells, ground, barriers, emit):
    """Reserve only the actual feet and access route on land. The walk spans ponds."""
    frame, glass, lights, walk = Mesh(), Mesh(), Mesh(), Mesh()
    foliage = Mesh()
    path = loop()
    landing = path[np.argmin(np.linalg.norm(path - ENTRY, axis=1))]
    spur = np.linspace(landing, ENTRY, 16)
    pads = []
    for i, (x, y, h, r) in enumerate(TREES):
        cell = min(cells, key=lambda c: (c["x"] - x) ** 2 + (c["y"] - y) ** 2)
        if (
            abs(x - cell["x"]) > cell["width"] / 2
            or abs(y - cell["y"]) > cell["depth"] / 2
            or cell["measure"] != "wetland and pond chain"
            or cell["after"]
            or cell["held"]
        ):
            raise ValueError(f"Rain Grove needs an empty wetland cell at {(x, y)}")
        z = float(ground(x, y))
        pads.append(g.Point(x, y).buffer(0.20 * r + 0.5))
        collector(frame, glass, lights, foliage, x, y, z, h, r)
        anchor = path[i * 24]
        for dz in (2, 7):
            walk.rod([x, y, DECK - dz], [*anchor, DECK - 0.45], 0.35, 0.24, BRONZE)
    pads.append(g.Point(ENTRY).buffer(3.6))
    if not barriers.clear(pads).all():
        raise ValueError("Rain Grove footings conflict with buildings, transport or water")
    deck(walk, lights, path, g.LineString(spur))
    deck(walk, lights, spur, g.LineString(path))
    # The south lift meets the local path. Access and foundations are conceptual.
    x, y = ENTRY
    z = float(ground(x, y))
    walk.box(x, y, z - 0.6, DECK + 3, 4.6, 4.6, 0, 0x547D80)
    for dx in (-2.32, 2.32):
        for dy in (-2.32, 2.32):
            walk.rod([x + dx, y + dy, z - 0.6], [x + dx, y + dy, DECK + 3], 0.20, 0.20, WOOD)
    walk.box(x, y, DECK + 3, DECK + 3.3, 5.4, 5.4, 0, WOOD)
    approach = APPROACH
    walk.ribbon(approach, ground(*approach.T) + 0.27, 4, 0.45, 0xD5B381)
    foliage.emit(emit, "Rain Grove climbers")
    frame.emit(emit, "Rain Grove timber")
    glass.emit(emit, "Rain Grove glazing")
    walk.emit(emit, "Rain Grove skywalk")
    lights.emit(emit, "Rain Grove lights")
    return pads + [g.LineString(a).buffer(2) for a in (path, spur, approach)]


def materials(city):
    """Keep glazing and amber edge lights in both the browser and the standalone GLB."""
    for name, properties in (
        (
            "Rain Grove glazing",
            dict(
                alphaMode="BLEND",
                pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 0.55], metallicFactor=0.12, roughnessFactor=0.26),
            ),
        ),
        ("Rain Grove lights", dict(emissiveFactor=[1, 0.46, 0.10], pbrMetallicRoughness=dict(metallicFactor=0))),
    ):
        group = city.groups["plan", name]
        index = len(city.doc["materials"])
        city.doc["materials"].append(dict(name=name, doubleSided=True, **properties))
        for child in group["children"]:
            mesh = city.doc["meshes"][city.doc["nodes"][child]["mesh"]]
            for primitive in mesh["primitives"]:
                primitive["material"] = index
