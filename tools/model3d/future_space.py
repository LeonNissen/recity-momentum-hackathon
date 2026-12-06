"""Shared projected geometry. All distances are metres and checks include strip and crown widths."""

import numpy as np
import shapely as g
from shapely.geometry import Polygon
from model3d.future_design import _Lots


class Index:
    def __init__(self, shapes):
        self.tree = g.STRtree(shapes)
        self.shapes = self.tree.geometries

    def near(self, shape, d=0):
        return self.shapes[self.tree.query(shape, predicate="dwithin", distance=d)]

    def clear(self, shapes, d=0):
        ok = np.ones(len(shapes), bool)
        i, _ = self.tree.query(shapes, predicate="dwithin", distance=d)
        ok[i] = False
        return ok


def parcels(cells):
    lots = _Lots(cells)
    return g.polygons(
        lots.at(
            np.arange(len(cells))[:, None],
            lots.w[:, None] * [-0.5, 0.5, 0.5, -0.5],
            lots.d[:, None] * [-0.5, -0.5, 0.5, 0.5],
        )
    )


def retained_shapes(b, removed):
    rings = g.linearrings(b["xy"], indices=np.repeat(np.arange(len(removed)), np.diff(b["start"])))
    shapes = g.polygons(rings[~removed])
    bad = ~g.is_valid(shapes)
    shapes[bad] = g.buffer(shapes[bad], 0)
    if b.get("fitted"):
        for j, i in enumerate(np.flatnonzero(~removed)):
            if i in b["fitted"] and not b["fitted"][i].is_empty:
                shapes[j] = b["fitted"][i]
    return shapes


def parts(shape, minimum=0):
    return [p for p in g.get_parts(shape) if isinstance(p, Polygon) and p.area > minimum]


class Mesh:
    """Batch by finish before CityFile tiles the city. Avoid a draw call per feature."""

    def __init__(self):
        self.layers = {}

    def add(self, name, v, f, color):
        if not len(f):
            return
        self.layers.setdefault(name, []).append((v, f, np.broadcast_to(color, v.shape)))

    def flush(self, emit):
        while self.layers:
            name, batches = self.layers.popitem()
            v, f, c = zip(*batches)
            offsets = np.cumsum([0] + [len(a) for a in v[:-1]])
            emit(name, np.concatenate(v), np.concatenate([a + i for a, i in zip(f, offsets)]), np.concatenate(c))

    def flat(self, name, shape, z, color):
        tris = g.get_parts(g.constrained_delaunay_triangles(shape))
        if not len(tris):
            return
        xy = g.get_coordinates(g.get_exterior_ring(tris)).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
        xy, inv = np.unique(xy, axis=0, return_inverse=True)
        self.add(name, np.c_[xy, np.broadcast_to(z, len(xy))], inv.reshape(-1, 3)[:, ::-1], color)


def contours(x, y, field):
    from contourpy import contour_generator

    points, offsets = contour_generator(x=x, y=y, z=field, fill_type="OuterOffset", corner_mask=False).filled(0, np.inf)
    result = []
    for xy, ends in zip(points, offsets):
        rings = np.split(xy, ends[1:-1])
        result.extend(parts(g.make_valid(Polygon(rings[0], rings[1:]))))
    return result


def shoreline(t):
    # Split large water polygons into tiles for local queries.
    wet = contours(*np.moveaxis(t["xy"], 2, 0), t["water_level"] - t["z"] - 0.001)
    tiles = []
    for p in wet:
        x, y, X, Y = p.bounds
        for a in np.arange(x, X, 350):
            for b in np.arange(y, Y, 350):
                tiles.extend(parts(p.intersection(g.box(a, b, a + 350, b + 350))))
    return tiles
