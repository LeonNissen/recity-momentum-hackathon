"""Clearance against the actual proposal meshes, in local east/north/up metres."""

import json
import struct

import numpy as np
import shapely as g
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from collections import defaultdict
from functools import lru_cache

from model3d.check_future import triangles

GROUND = {"Proposed water", "Ground", "Plan ground", "Cascades", "Cascades edge", "Sound beyond city", "Reed banks"}
PAVING = {"Streets", "Arterials", "Street links", "Greenways", "Paths", "Park trails"}
WATER = {"Proposed lakes", "Lakes and Sound", "Canals", "Ponds", "Marsh"}


def batches(path, phases):
    with path.open("rb") as stream:
        doc = json.loads(stream.read(struct.unpack("<5I", stream.read(20))[3]))
    for node in doc["nodes"]:
        phase = node.get("extras", {}).get("phase")
        name = node["name"]
        if phase in phases and name not in GROUND:
            for t in triangles(path, doc["extras"]["planId"], name, phase):
                yield name, t[:, :, [0, 2, 1]] * [1, -1, 1]


def tiles(bounds):
    """Include every tile touched by a bounding box, including seam crossings."""
    xy = np.floor(bounds / 350).astype(int)
    count = xy[:, 2:] - xy[:, :2] + 1
    n = count.prod(1)
    ids = np.repeat(np.arange(len(n)), n)
    k = np.arange(len(ids)) - np.repeat(np.cumsum(n) - n, n)
    x = xy[ids, 0] + k % count[ids, 0]
    y = xy[ids, 1] + k // count[ids, 0]
    key = x * 100000 + y
    order = np.argsort(key)
    for part in np.split(order, np.flatnonzero(np.diff(key[order])) + 1):
        if len(part):
            yield key[part[0]], ids[part]


class Space:
    """Index only nearby triangles as GEOS objects. Keep the rest packed."""

    def __init__(self, batches):
        self.parts = defaultdict(list)
        self.paving = defaultdict(list)
        for name, t in batches:
            xy = t[:, :, :2]
            packed = np.column_stack(
                [xy.reshape(-1, 6), t[:, :, 2].max(1), np.full(len(t), 2 if name in PAVING else int(name in WATER))]
            ).astype("f4")
            for key, ids in tiles(np.c_[xy.min(1), xy.max(1)]):
                self.parts[key].append(packed[ids])
                if name in PAVING:
                    self.paving[key].append(t[ids].astype("f4"))
        self.index = lru_cache(48)(self._index)
        self.vertices = lru_cache(24)(lambda key: cKDTree(np.concatenate(self.parts[key])[:, :6].reshape(-1, 2)))
        self.reserved = []
        self.extra = None

    def _index(self, key):
        t = np.concatenate(self.parts[key])
        # Vertical walls and crossed canopy cards can project to lines.
        shapes = g.convex_hull(g.polygons(t[:, :6].reshape(-1, 3, 2)))
        return g.STRtree(shapes), t[:, 6], t[:, 7]

    def reserve(self, shapes, heights):
        self.reserved.extend(zip(shapes, np.broadcast_to(heights, len(shapes)), strict=True))
        self.extra = None

    def pavement_height(self, point, expected):
        """Interpolate the actual pavement face, including sloping road edges."""
        heights = []
        for key, _ in tiles(np.array([g.Point(point).buffer(0.01).bounds])):
            if key not in self.paving:
                continue
            triangles = np.concatenate(self.paving[key]).astype(float)
            xy = triangles[:, :, :2]
            nearby = ((xy.min(1) - 0.01 <= point) & (point <= xy.max(1) + 0.01)).all(1)
            for tri in triangles[nearby]:
                if g.Polygon(tri[:, :2]).distance(g.Point(point)) > 0.002:
                    continue
                a, b, c = tri
                normal = np.cross(b - a, c - a)
                if abs(normal[2]) > 1e-8:
                    heights.append(a[2] - (point - a[:2]) @ normal[:2] / normal[2])
        if not heights:
            raise ValueError(f"Walk misses pavement at {point}")
        return min(heights, key=lambda z: abs(z - expected))

    def street_walk(self, foot, radius=110):
        """Reach the edge of a real street from a lift, avoiding buildings, trees and water."""
        from model3d.future_space import Index
        from model3d.future_walks import detour

        start = g.Point(foot)
        roads, obstacles = [], []
        for key, _ in tiles(np.array([start.buffer(radius).bounds])):
            if key not in self.parts:
                continue
            tree, _, kind = self.index(key)
            ids = tree.query(start, predicate="dwithin", distance=radius)
            roads.extend(tree.geometries[ids[kind[ids] == 2]])
            obstacles.extend(tree.geometries[ids[kind[ids] != 2]])
        obstacles.extend(shape for shape, _ in self.reserved if shape.distance(start) < radius)
        if not roads:
            return None
        barriers = Index(obstacles)
        targets = np.asarray(roads)[np.argsort(g.distance(roads, start))]
        paths = g.shortest_line(start, targets)
        clear = barriers.clear(paths, 1.3)
        if clear.any():
            return paths[np.argmax(clear)]
        walk = detour(start, targets[:12], barriers)
        return walk if walk is not None and walk.length <= radius else None

    def tops(self, shapes, gap=0, *, allow_water=False, allow_paving=False):
        result = np.full(len(shapes), -np.inf)
        shapes = np.asarray(shapes)
        for key, ids in tiles(g.bounds(shapes) + np.array([-gap, -gap, gap, gap])):
            if key not in self.parts:
                continue
            tree, z, kind = self.index(key)
            i, j = tree.query(shapes[ids], predicate="dwithin", distance=gap)
            if allow_water or allow_paving:
                mask = ~(((kind[j] == 1) & allow_water) | ((kind[j] == 2) & allow_paving))
                i, j = i[mask], j[mask]
            np.maximum.at(result, ids[i], z[j])
        if self.reserved:
            if self.extra is None:
                footprints, heights = zip(*self.reserved)
                self.extra = g.STRtree(footprints), np.array(heights)
            tree, z = self.extra
            i, j = tree.query(shapes, predicate="dwithin", distance=gap)
            np.maximum.at(result, i, z[j])
        return result


def segments(xy):
    return g.linestrings(np.stack([xy[:-1], xy[1:]], 1))


def smooth_grade(xy, floor, grade=0.055, loop=False):
    """Smooth grade-limited upper envelope with clearance at every sample."""
    if loop:
        floor = np.tile(np.maximum(floor[:-1], np.r_[floor[-1], floor[1:-1]]), 3)
        xy = np.vstack([xy[:-1], xy[:-1], xy[:-1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    # A smooth upper envelope of cones. Every term has slope at most grade,
    # and the term at the sample itself guarantees the local minimum height.
    z = np.asarray(floor, float).copy()
    step = grade * np.diff(d)
    for i, dh in enumerate(step):
        z[i + 1] = np.logaddexp(z[i + 1], z[i] - dh)
    back = -np.inf
    for i in range(len(step) - 1, -1, -1):
        back = np.logaddexp(back, floor[i + 1]) - step[i]
        z[i] = np.logaddexp(z[i], back)
    if loop:
        n = len(z) // 3
        return z[n : 2 * n + 1]
    return z


def profile(space, ground, xy, width, lift, *, loop=False, grade=0.055):
    # Both ends clear the highest intersecting triangle over the ENTIRE
    # segment. This also protects against narrow towers between samples.
    top = space.tops(segments(xy), width) + 7
    mid = (xy[:-1] + xy[1:]) / 2
    top = np.maximum(top, ground(*mid.T) + lift)
    floor = np.maximum(ground(*xy.T) + lift, np.maximum(np.r_[top[0], top], np.r_[top, top[-1]]))
    return smooth_grade(xy, floor, grade, loop)


def rounded(points, step=6, radius=65, loop=False):
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    d = np.linspace(0, length[-1], max(3, int(np.ceil(length[-1] / step)) + 1))
    xy = np.column_stack([np.interp(d, length, axis) for axis in np.asarray(points).T])
    sigma = radius / (d[1] - d[0])
    if loop:
        xy = gaussian_filter1d(xy[:-1], sigma, axis=0, mode="wrap")
        return np.vstack([xy, xy[0]])
    smooth = gaussian_filter1d(xy, sigma, axis=0, mode="nearest")
    blend = np.minimum(1, np.minimum(d, d[-1] - d) / (3 * radius))
    return xy + (smooth - xy) * blend[:, None]


def normals(xy, loop=False):
    tangent = np.gradient(xy, axis=0)
    if loop:
        tangent[0] = tangent[-1] = xy[1] - xy[-2]
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    return np.c_[-tangent[:, 1], tangent[:, 0]]


def fit(space, centre, width, depth, reach, ground, *, zones=None, angles=(0,), relief=4):
    """Nearest vacant, reasonably level plot. Test the whole rotated roof."""
    step = max(3, min(9, depth / 3))
    axis = np.arange(-int(reach / step), int(reach / step) + 1) * step
    delta = np.stack(np.meshgrid(axis, axis), -1).reshape(-1, 2)
    distance = np.linalg.norm(delta, axis=1)
    order = np.argsort(distance)
    candidates = centre + delta[order[distance[order] <= reach]]
    # A vertex inside the inscribed circle rules out every rotation cheaply.
    viable = np.ones(len(candidates), bool)
    for key, ids in tiles(np.tile(candidates, (1, 2))):
        if key in space.parts:
            viable[ids] = space.vertices(key).query(candidates[ids])[0] > min(width, depth) / 2
    candidates = candidates[viable]
    for start in range(0, len(candidates), 96):
        points = np.repeat(candidates[start : start + 96], len(angles), axis=0)
        yaw = np.resize(angles, len(points))
        a = np.c_[np.cos(yaw), np.sin(yaw)] * width / 2
        b = np.c_[-np.sin(yaw), np.cos(yaw)] * depth / 2
        corners = points[:, None] + np.stack([a + b, a - b, -a - b, -a + b], 1)
        shapes = g.polygons(corners)
        ok = ~np.isfinite(space.tops(shapes, 0.65))
        if not ok.any():
            continue
        samples = np.concatenate([points[:, None], corners], axis=1)
        z = ground(*samples.transpose(2, 0, 1))
        ok &= np.ptp(z, axis=1) <= relief
        if zones is not None:
            ok &= zones.clear(samples.reshape(-1, 2)).reshape(len(points), -1).all(1)
            ok &= ~zones.heritage(samples.reshape(-1, 2)).reshape(len(points), -1).any(1)
        if ok.any():
            i = np.flatnonzero(ok)[0]
            return points[i], yaw[i], z[i].min() - 0.6, z[i].max(), shapes[i]
    return None


def steer(space, ground, xy, loop=False):
    """Prefer lower corridors, penalising lateral travel and sudden bends."""
    side = normals(xy, loop)
    ids = np.arange(0, len(xy) - 1, 6)
    offsets = np.arange(-108, 109, 9)
    sites = xy[ids, None] + side[ids, None] * offsets[:, None]
    p = sites.reshape(-1, 2)
    high = space.tops(g.points(p), 12)
    rise = np.maximum(0, high - ground(*p.T) - 9).reshape(sites.shape[:2])
    cost = rise**2 + (offsets / 9) ** 2
    transition = ((offsets[:, None] - offsets) / 2.8) ** 2
    transition[np.abs(offsets[:, None] - offsets) > 27] = np.inf
    # The loop must meet itself with a continuous tangent at Westlake.
    if loop:
        seam = np.argmin(cost[0] + cost[-1])
        cost[[0, -1]] += (offsets - offsets[seam]) ** 2 * 100
    parents = []
    for i in range(1, len(ids)):
        prev = cost[i - 1, :, None] + transition
        parents.append(prev.argmin(0))
        cost[i] += prev.min(0)
    route = [cost[-1].argmin()]
    for parent in reversed(parents):
        route.append(parent[route[-1]])
    shift = np.interp(np.arange(len(xy)), ids, offsets[route[::-1]])
    if loop:
        shift[:-1] = gaussian_filter1d(shift[:-1], 10, mode="wrap")
        shift[-1] = shift[0]
    else:
        shift = gaussian_filter1d(shift, 10)
    return xy + side * shift[:, None]


def street_loop(space, ground, anchors):
    """Thread the downtown loop through low gaps before rounding its corners."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra

    pitch = 5
    x, y = [np.arange(lo - 210, hi + 211, pitch) for lo, hi in zip(anchors.min(0), anchors.max(0))]
    grid = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
    height = space.tops(g.points(grid), 5) - ground(*grid.T)
    cost = 1 + (np.maximum(height - 10, 0) / 8) ** 2
    stops = [np.argmin(np.linalg.norm(grid - p, axis=1) + 90 * (cost - 1)) for p in anchors]
    ids = np.arange(len(grid)).reshape(len(y), len(x))
    links = []
    for dy, dx in [(1, 0), (0, 1), (1, 1), (1, -1)]:
        a, b = ids[: len(y) - dy], ids[dy:]
        if dx:
            a, b = (a[:, :-1], b[:, 1:]) if dx > 0 else (a[:, 1:], b[:, :-1])
        links.append(np.stack([a.ravel(), b.ravel()]))
    i, j = np.hstack(links)
    weight = np.linalg.norm(grid[i] - grid[j], axis=1) * (cost[i] + cost[j]) / 2
    graph = csr_matrix((weight, (i, j)), shape=(len(grid), len(grid)))
    route = []
    for a, b in zip(stops, stops[1:] + stops[:1]):
        _, prev = dijkstra(graph, directed=False, indices=a, return_predecessors=True)
        leg = [b]
        while leg[-1] != a:
            leg.append(prev[leg[-1]])
        route.extend(leg[::-1][:-1])
    # Adjacent shortest paths can double back at an anchor. Erase these
    # spurs before smoothing, including the join at the first stop.
    for _ in range(2):
        middle = len(route) // 2
        route = route[middle:] + route[:middle]
        simple = []
        for node in route:
            if node in simple:
                simple = simple[: simple.index(node)]
            simple.append(node)
        route = simple
    return rounded(grid[route + route[:1]], step=4, radius=24, loop=True)


def detour(space, ground, xy, width, loop=False):
    """Try broad lateral bends around isolated towers before raising the deck."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]

    def rises(path):
        return np.maximum(0, space.tops(segments(path), width) - ground(*path[:-1].T) - 32)

    high = rises(xy)
    skipped = np.zeros(len(high), bool)
    for _ in range(10):
        k = np.argmax(np.where(skipped, 0, high))
        if skipped[k] or high[k] < 1:
            break
        distance = abs(d - d[k])
        if loop:
            distance = np.minimum(distance, d[-1] - distance)
        skipped |= distance[:-1] < 55
        # Move a whole neighbourhood in one direction. The compact cosine
        # taper joins the old centreline with zero slope at both ends.
        radius = 190
        weight = (1 + np.cos(np.pi * np.minimum(1, distance / radius))) / 2
        direction = normals(xy, loop)[k]
        ids = np.flatnonzero((weight[:-1] + weight[1:]) > 0)
        best = high[ids] @ high[ids]
        chosen = xy
        for amount in [s * m for m in range(10, 91, 10) for s in (-1, 1)]:
            candidate = xy + weight[:, None] * direction * amount
            if not g.LineString(candidate).is_simple:
                continue
            edges = segments(candidate)[ids]
            risk = np.maximum(0, space.tops(edges, width) - ground(*candidate[ids].T) - 32)
            score = risk @ risk + 0.04 * amount**2
            if score < best:
                best, chosen = score, candidate
                if not risk.any():
                    break
        if chosen is not xy:
            xy = chosen
            high = rises(xy)
    return xy
